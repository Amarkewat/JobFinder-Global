#!/bin/bash
source "$(dirname "$0")/common.sh"
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m alembic current
