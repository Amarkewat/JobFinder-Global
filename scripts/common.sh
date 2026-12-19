#!/bin/bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export NEXT_TELEMETRY_DISABLED=1
export PYTHONDONTWRITEBYTECODE=1
export NODE_OPTIONS="${NODE_OPTIONS:---max-old-space-size=2304}"
export JOBFINDER_API="${JOBFINDER_API:-$(.venv/bin/python -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("JOBFINDER_API") or "http://127.0.0.1:8000")')}"
if [[ ! "$JOBFINDER_API" =~ ^http://(127\.0\.0\.1|localhost):([1-9][0-9]{0,4})/?$ ]]; then
  echo "JOBFINDER_API must be a local HTTP origin such as http://127.0.0.1:8000" >&2
  exit 1
fi
export JOBFINDER_PORT="${BASH_REMATCH[2]}"
if (( JOBFINDER_PORT == 3000 || JOBFINDER_PORT > 65535 )); then
  echo "Choose a valid API port other than the frontend port 3000." >&2
  exit 1
fi
# Match Uvicorn's IPv4 loopback binding, including when localhost resolves to ::1.
export JOBFINDER_API="http://127.0.0.1:$JOBFINDER_PORT"
