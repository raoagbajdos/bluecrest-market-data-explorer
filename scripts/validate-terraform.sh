#!/usr/bin/env bash
# Offline only. Checkov findings retain their non-zero exit code; no suppressions.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${1:?Select dev, uat or prod explicitly}"
uv run --locked python scripts/azure.py validate --environment "$1"
exec uv tool run --from checkov==3.4.15 checkov \
  --directory infra/terraform --framework terraform --skip-download --compact
