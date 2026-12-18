#!/usr/bin/env bash
# Compatibility entry point; one owned deployment implementation.
# Stop on command errors, unset variables, or a failed command in a pipeline.
set -euo pipefail
# Resolve relative config paths from the repository, not the caller's directory.
cd "$(dirname "$0")/.."
# The full profile includes monitoring; exec preserves the controller's exit status.
exec uv run --locked python scripts/demo.py up --profile full
