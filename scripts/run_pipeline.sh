#!/bin/sh
# Suitable for a scheduler; no schedule is enabled by this script.
set -eu
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$PROJECT_DIR"
exec "$PROJECT_DIR/.venv/bin/python3" -m src.run_all
