#!/bin/bash
source "$(dirname "$0")/common.sh"
case "${1:-upgrade}" in
  upgrade) exec .venv/bin/python -m alembic upgrade head ;;
  check) exec .venv/bin/python -m alembic check ;;
  revision) exec .venv/bin/python -m alembic revision --autogenerate -m "${2:?Provide a revision description}" ;;
  *) echo "Use upgrade, check or revision"; exit 1 ;;
esac
