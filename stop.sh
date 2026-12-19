#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/usr/sbin"
exec .venv/bin/python scripts/services.py stop
