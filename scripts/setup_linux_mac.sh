#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
"$PY" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev,plots]'
.venv/bin/python -m pytest -q
printf 'Environment ready. Run: .venv/bin/python -m leo_graph_rl.smoke\n'
