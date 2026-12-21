#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The environment is scoped to this operator's terminal. Nothing is written to disk.
read -rs -p 'USAJOBS registered email (hidden): ' USAJOBS_USER_AGENT
echo
read -rs -p 'USAJOBS API key (hidden): ' USAJOBS_API_KEY
echo
export USAJOBS_USER_AGENT USAJOBS_API_KEY
.venv/bin/python -m scripts.local_feeds --usajobs --apply
./stop.sh
./start.sh
