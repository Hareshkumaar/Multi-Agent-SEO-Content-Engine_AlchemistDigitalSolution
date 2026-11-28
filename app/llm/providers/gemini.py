import httpx

from app.core.config import Settings
from app.core.constants import HTTP_TIMEOUT, LLM_MAX_TOKENS

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
FALLBACK_MODELS = ("gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash")


def _generation_config(model: str) -> dict:
    cfg: dict = {
        "responseMimeType": "application/json",
        "maxOutputTokens": LLM_MAX_TOKENS,
        "temperature": 0.4,
    }
    if "lite" not in model:
        cfg["thinkingConfig"] = {"thinkingLevel": "minimal"}
    return cfg


def _call_model(model: str, system: str, user: str, s: Settings, timeout: int) -> tuple[str, int, int]:
    r = httpx.post(
        URL.format(model=model),
        headers={"x-goog-api-key": s.gemini_api_key},
        timeout=timeout,
        json={
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": _generation_config(model),
        },
    )
    r.raise_for_status()
    d = r.json()
    u = d.get("usageMetadata", {})
    parts = d["candidates"][0]["content"]["parts"]
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    return text, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0)


def complete(system: str, user: str, s: Settings) -> tuple[str, int, int]:
    models = [s.gemini_model] + [m for m in FALLBACK_MODELS if m != s.gemini_model]
    last_err: Exception | None = None
    for idx, model in enumerate(models):
        is_last = idx == len(models) - 1
        timeout = HTTP_TIMEOUT if is_last else min(HTTP_TIMEOUT, 30)
        try:
            return _call_model(model, system, user, s, timeout)
        except httpx.HTTPStatusError as e:
            last_err = e
            if e.response.status_code not in (400, 404, 503) or is_last:
                raise
        except httpx.RequestError as e:
            last_err = e
            if is_last:
                raise
    assert last_err is not None
    raise last_err
