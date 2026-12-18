#!/usr/bin/env bash
# Compatibility entry point; one owned deployment implementation.
# Stop on command errors, unset variables, or a failed command in a pipeline.
set -euo pipefail
# Resolve the repository root even when this wrapper is called from another folder.
cd "$(dirname "$0")/.."
# Replace this shell so the app-only controller's exit status/signals pass through.
exec uv run --locked python scripts/demo.py up --profile app
