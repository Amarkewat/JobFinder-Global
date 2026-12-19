#!/bin/bash
source "$(dirname "$0")/common.sh"
cd frontend
exec node node_modules/next/dist/bin/next dev --hostname localhost --port 3000
