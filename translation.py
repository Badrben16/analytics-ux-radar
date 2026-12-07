from functools import lru_cache
import requests

@lru_cache(maxsize=512)
def translate_to_french(text: str) -> str:
    """Translate short public excerpts with bounded timeouts and a fallback."""
    text=(text or "").strip()
    if not text: return ""
    text=text[:450]
    try:
        r=requests.get("https://translate.googleapis.com/translate_a/single",params={"client":"gtx","sl":"auto","tl":"fr","dt":"t","q":text},timeout=(3,8))
        r.raise_for_status()
        result="".join(part[0] for part in r.json()[0] if part and part[0])
        if result.strip(): return result
    except (requests.RequestException,ValueError,TypeError,IndexError,KeyError):
        pass
    # Public MyMemory endpoint is limited to 500 bytes and English inputs.
    if len(text.encode("utf-8"))<=500:
        try:
            r=requests.get("https://api.mymemory.translated.net/get",params={"q":text,"langpair":"en|fr"},timeout=(3,8))
            r.raise_for_status()
            data=r.json()
            result=data.get("responseData",{}).get("translatedText","")
            if str(data.get("responseStatus"))=="200" and result.strip(): return result
        except (requests.RequestException,ValueError,TypeError):
            pass
    raise RuntimeError("Services de traduction indisponibles")
