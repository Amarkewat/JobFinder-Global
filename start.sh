#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/usr/sbin"

if ! node -e 'process.exit(Number(process.versions.node.split(".")[0]) < 22 ? 1 : 0)' || ! command -v npm >/dev/null; then
  echo "JobFinder needs Node.js 22 or newer and npm." >&2
  exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
  python3.12 -m venv .venv
fi
if ! .venv/bin/python -c 'import alembic, dotenv, pypdf, pypdfium2, fastapi, pydantic_settings, sqlalchemy, uvicorn' 2>/dev/null; then
  .venv/bin/python -m pip install -r requirements.txt
fi
if [[ ! -d frontend/node_modules ]]; then
  npm --prefix frontend ci
elif ! npm --prefix frontend ls --depth=0 >/dev/null 2>&1; then
  npm --prefix frontend install
fi
source ./scripts/common.sh
exec .venv/bin/python scripts/services.py start
