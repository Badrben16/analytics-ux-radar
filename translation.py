from __future__ import annotations

from functools import lru_cache

@lru_cache(maxsize=512)
def translate_to_french(text: str) -> str:
    """Return a successful translation; never cache a failed request."""
    text=(text or "").strip()
    if not text:
        return ""
    from deep_translator import GoogleTranslator
    result=GoogleTranslator(source="auto",target="fr").translate(text[:4500])
    if not result or not result.strip():
        raise RuntimeError("Service de traduction indisponible")
    return result.strip()
