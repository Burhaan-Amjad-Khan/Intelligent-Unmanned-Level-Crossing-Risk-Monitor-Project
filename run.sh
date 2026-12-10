#!/usr/bin/env bash
# One-command launcher for the Intelligent Unmanned Level-Crossing Risk Monitor.
# Creates/activates the venv, installs anything missing, then runs the app.
set -euo pipefail
cd "$(dirname "$0")"

# Best-effort self-update: silently skipped when offline or not a git clone.
git pull --ff-only --quiet >/dev/null 2>&1 || true

if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 not found — install Python 3.11+ from https://www.python.org/downloads/" >&2
    exit 1
fi

if [ ! -d .venv ]; then
    echo "[setup] creating virtual environment (.venv)…"
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

if ! python -c "import streamlit" >/dev/null 2>&1; then
    echo "[setup] installing dependencies (first run only, ~5 min)…"
    python -m pip install --upgrade pip
    pip install -r requirements.txt
fi

echo "[run] opening http://localhost:8501  (stop with Ctrl+C)"
python -m streamlit run app.py
