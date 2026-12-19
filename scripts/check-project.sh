#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  "") exec .venv/bin/python -B scripts/project_memory.py check ;;
  --checkpoint) exec .venv/bin/python -B scripts/project_memory.py checkpoint ;;
  --full)
    .venv/bin/python -B scripts/project_memory.py check
    ./scripts/migrate.sh check
    ./scripts/test.sh
    .venv/bin/python tests/browser_smoke.py
    .venv/bin/python scripts/check_site.py
    ;;
  *) echo "Use check-project.sh [--checkpoint|--full]" >&2; exit 2 ;;
esac
