#!/bin/bash
source "$(dirname "$0")/common.sh"
umask 077
exec .venv/bin/python -m backend.backup
