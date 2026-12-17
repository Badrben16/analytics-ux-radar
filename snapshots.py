"""Synchronize public GitHub snapshots with validated last-known-good local data."""
import json
from pathlib import Path
import requests
import streamlit as st
from radar_core import valid_snapshot, snapshot_stamp

BASE = "https://raw.githubusercontent.com/Badrben16/analytics-ux-radar/main/data/"
ROOT = Path(__file__).resolve().parent

@st.cache_data(ttl=300, show_spinner=False)
def snapshot(name, default):
    if name not in ("news.json", "jobs.json", "history.json", "market_history.json"):
        raise ValueError("Unsupported snapshot")
    try:
        local = json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
        if not valid_snapshot(name, local):
            raise ValueError("Invalid local snapshot")
    except (OSError, ValueError, TypeError):
        local = default
    try:
        response = requests.get(BASE + name, timeout=(3, 8), headers={"Cache-Control": "no-cache"})
        response.raise_for_status()
        remote = response.json()
        if not valid_snapshot(name, remote):
            raise ValueError("Invalid remote snapshot")
        if snapshot_stamp(name, remote) >= snapshot_stamp(name, local):
            return remote, "GitHub · données synchronisées"
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        return local, "Copie locale · synchronisation GitHub indisponible"
    return local, "Copie locale plus récente"
