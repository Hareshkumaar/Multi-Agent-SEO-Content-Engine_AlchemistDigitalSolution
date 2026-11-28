"""The only place that talks to an LLM provider. Returns text plus telemetry."""
import time
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.core.constants import HTTP_BACKOFF, HTTP_RETRIES, RETRY_STATUS
from app.llm.providers import PROVIDERS

FALLBACK_STATUS = (400, 401, 402, 403, 404, 429, 500, 502, 503)


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: int


def _provider_chain(s) -> list[str]:
    if s.llm_provider not in PROVIDERS:
        raise ValueError(f"LLM_PROVIDER must be one of {list(PROVIDERS)}")
    keys = {"groq": s.groq_api_key.strip(), "gemini": s.gemini_api_key.strip()}
    ordered = [s.llm_provider] + [p for p in PROVIDERS if p != s.llm_provider]
    available = [p for p in ordered if keys.get(p)]
    if not available:
        raise RuntimeError("No LLM API key configured. Set GROQ_API_KEY or GEMINI_API_KEY in .env.")
    return available


def call_llm(system: str, user: str) -> LLMResult:
    s = get_settings()
    chain = _provider_chain(s)
    start = time.perf_counter()
    last_err: Exception | None = None

    for idx, provider in enumerate(chain):
        complete = PROVIDERS[provider]
        has_fallback = idx < len(chain) - 1
        for attempt in range(HTTP_RETRIES):
            try:
                text, tin, tout = complete(system, user, s)
                return LLMResult(text, tin, tout, int((time.perf_counter() - start) * 1000))
            except httpx.HTTPStatusError as e:
                last_err = e
                code = e.response.status_code
                if has_fallback and code in FALLBACK_STATUS:
                    break  # immediately shift to the next configured provider (e.g. Groq 429 -> Gemini)
                if code not in RETRY_STATUS or attempt == HTTP_RETRIES - 1:
                    break
                time.sleep(HTTP_BACKOFF * 2**attempt)
            except httpx.RequestError as e:
                last_err = e
                if has_fallback or attempt == HTTP_RETRIES - 1:
                    break
                time.sleep(HTTP_BACKOFF * 2**attempt)

    assert last_err is not None
    raise last_err
