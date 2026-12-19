#!/bin/bash
source "$(dirname "$0")/common.sh"
exec .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port "$JOBFINDER_PORT" --no-proxy-headers --no-access-log
