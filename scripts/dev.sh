#!/bin/bash
source "$(dirname "$0")/common.sh"
scripts/init-db.sh
scripts/backend.sh &
api=$!
scripts/frontend.sh &
web=$!
cleanup() {
  trap - EXIT INT TERM
  kill "$api" "$web" 2>/dev/null || true
  wait "$api" "$web" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
while kill -0 "$api" 2>/dev/null && kill -0 "$web" 2>/dev/null; do sleep 1; done
