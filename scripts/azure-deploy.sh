#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${AZURE_ENV_NAME:?Select dev, uat or prod explicitly}"
exec uv run --locked python scripts/azure.py deploy --environment "$AZURE_ENV_NAME"
