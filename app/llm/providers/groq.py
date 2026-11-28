import httpx

from app.core.config import Settings
from app.core.constants import HTTP_TIMEOUT, LLM_MAX_TOKENS

URL = "https://api.groq.com/openai/v1/chat/completions"
FALLBACK_MODELS = ("llama-3.3-70b-versatile", "openai/gpt-oss-120b", "llama-3.1-8b-instant")


def _call_model(model: str, system: str, user: str, s: Settings) -> tuple[str, int, int]:
    r = httpx.post(
        URL,
        headers={"Authorization": f"Bearer {s.groq_api_key}"},
        timeout=HTTP_TIMEOUT,
        json={
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_object"},
            "max_tokens": LLM_MAX_TOKENS,
            "temperature": 0.4,
        },
    )
    r.raise_for_status()
    d = r.json()
    return d["choices"][0]["message"]["content"], d["usage"]["prompt_tokens"], d["usage"]["completion_tokens"]


def complete(system: str, user: str, s: Settings) -> tuple[str, int, int]:
    models = [s.groq_model] + [m for m in FALLBACK_MODELS if m != s.groq_model]
    last_err: httpx.HTTPStatusError | None = None
    for idx, model in enumerate(models):
        try:
            return _call_model(model, system, user, s)
        except httpx.HTTPStatusError as e:
            last_err = e
            if e.response.status_code not in (400, 404, 503) or idx == len(models) - 1:
                raise
    assert last_err is not None
    raise last_err
