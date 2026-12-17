#!/usr/bin/env bash
# Compatibility entry point; one owned deployment implementation.
set -euo pipefail
cd "$(dirname "$0")/.."
exec uv run --locked python scripts/demo.py up --profile full
