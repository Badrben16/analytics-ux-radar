"""Read the latest public GitHub snapshots without restarting Codespaces."""
import json
from pathlib import Path
import requests
import streamlit as st
BASE="https://raw.githubusercontent.com/Badrben16/analytics-ux-radar/main/data/"
ROOT=Path(__file__).resolve().parent
@st.cache_data(ttl=300,show_spinner=False)
def snapshot(name,default):
    try:
        local=json.loads((ROOT/"data"/name).read_text(encoding="utf-8"))
    except (OSError,ValueError):
        local=default
    try:
        response=requests.get(BASE+name,timeout=(3,8),headers={"Cache-Control":"no-cache"})
        response.raise_for_status()
        remote=response.json()
        if not isinstance(remote,dict): raise ValueError("Invalid snapshot")
        if not isinstance(remote.get("jobs" if name=="jobs.json" else "items"),list): raise ValueError("Invalid snapshot")
        if (remote.get("generated_at") or "") >= (local.get("generated_at") or ""):
            return remote,"GitHub · données synchronisées"
    except (requests.RequestException,ValueError,TypeError):
        return local,"Copie locale · synchronisation GitHub indisponible"
    return local,"Copie locale plus récente"
