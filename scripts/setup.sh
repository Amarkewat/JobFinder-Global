#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then python3.12 -m venv .venv; fi
.venv/bin/python -m pip install -r requirements.txt
npm --prefix frontend ci --no-audit --no-fund
exec scripts/init-db.sh
