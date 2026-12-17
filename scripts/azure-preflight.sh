#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${BLUECREST_ENABLE_AZURE:-}" == 1 ]] || { echo 'Explicit Azure spend opt-in required' >&2; exit 2; }
: "${AZURE_ENV_NAME:?Select dev, uat or prod explicitly}"
exec uv run --locked python scripts/azure.py preflight --environment "$AZURE_ENV_NAME"
