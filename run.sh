#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 is not installed."
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "Creating local virtual environment..."
  python3 -m venv .venv
fi

if [ ! -f ".venv/.deps_installed" ]; then
  echo "Installing dependencies (first run only)..."
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
  touch .venv/.deps_installed
fi

exec .venv/bin/python app.py "$@"
