#!/bin/bash
source "$(dirname "$0")/common.sh"
.venv/bin/python -m pytest -q
cd frontend
npm run lint
npm run typecheck
npm run build
