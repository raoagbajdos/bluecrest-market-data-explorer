#!/usr/bin/env bash
# Provisioning hook guard; output-dependent checks happen after Bicep provisioning.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${BLUECREST_ENABLE_AZURE:-}" == 1 ]] || { echo 'Azure provisioning requires explicit BLUECREST_ENABLE_AZURE=1' >&2; exit 2; }
: "${AZURE_SUBSCRIPTION_ID:?Explicit sandbox subscription required}"
: "${AZURE_ENV_NAME:?Explicit sandbox environment required}"
: "${AZURE_LOCATION:?Explicit region required}"
: "${AZURE_KUBERNETES_VERSION:?Explicit regional AKS version required}"
exec uv run --locked python scripts/azure.py doctor
