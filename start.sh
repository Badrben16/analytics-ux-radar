#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
git pull --ff-only
python -m pip install -r requirements.txt
# Stop only the existing Streamlit instance serving this repository.
pkill -f '[s]treamlit run app.py' || true
exec python -m streamlit run app.py --server.address 0.0.0.0 --server.port 8501
