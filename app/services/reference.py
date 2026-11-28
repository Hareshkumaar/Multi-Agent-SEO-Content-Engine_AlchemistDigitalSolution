"""Fetch and trim text from optional reference URLs for the Researcher."""
import re

import httpx

from app.core.constants import MAX_REF_URLS, REF_CHARS


def fetch_text(urls: list[str]) -> str:
    chunks = []
    for url in urls[:MAX_REF_URLS]:
        if not url.startswith(("http://", "https://")):
            continue
        try:
            html = httpx.get(url, timeout=15, follow_redirects=True).text
            text = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", html)
            text = re.sub(r"\s+", " ", text)[:REF_CHARS]
            chunks.append(f"[{url}]\n{text}")
        except httpx.HTTPError:
            chunks.append(f"[{url}] could not be fetched.")
    return "\n\n".join(chunks) or "None provided."
