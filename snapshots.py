"""Synchronize public GitHub snapshots with validated last-known-good local data."""
import json
from pathlib import Path
import requests
import streamlit as st
from radar_core import valid_snapshot, snapshot_stamp, age_hours

BASE = "https://raw.githubusercontent.com/Badrben16/analytics-ux-radar/main/data/"
DEV_BASE = "https://raw.githubusercontent.com/Badrben16/analytics-ux-radar/radar-v9-market-intelligence/data/"
ROOT = Path(__file__).resolve().parent

def choose_snapshot(name,candidates):
    """Prefer a fresh enriched recruitment snapshot over a legacy title-only
    feed. Never overwrite local evidence with a newer V8 scrape."""
    def priority(item):
        payload,_=item
        enhanced=(name=="jobs.json" and isinstance(payload,dict) and
                  (payload.get("collector_version") or any(j.get("analysis") for j in payload.get("jobs",[]))))
        age=age_hours(payload.get("generated_at")) if isinstance(payload,dict) else None
        return (int(bool(enhanced and age is not None and age<=48)),snapshot_stamp(name,payload))
    return max(candidates,key=priority)

@st.cache_data(ttl=300, show_spinner=False)
def snapshot(name, default):
    if name not in ("news.json", "jobs.json", "history.json", "market_history.json"):
        raise ValueError("Unsupported snapshot")
    candidates=[]
    try:
        local=json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
        if valid_snapshot(name,local):
            candidates.append((local,"Copie locale"))
    except (OSError,ValueError,TypeError):
        pass
    sources=[(BASE,"GitHub · main")]
    if name in ("jobs.json","market_history.json"):
        sources.insert(0,(DEV_BASE,"GitHub · branche Radar"))
    for base,label in sources:
        try:
            response=requests.get(base+name,timeout=(3,8),headers={"Cache-Control":"no-cache"})
            response.raise_for_status()
            remote=response.json()
            if valid_snapshot(name,remote):
                candidates.append((remote,label))
        except (requests.RequestException,ValueError,TypeError,AttributeError):
            continue
    if not candidates:
        return default,"Aucune collecte disponible"
    return choose_snapshot(name,candidates)
