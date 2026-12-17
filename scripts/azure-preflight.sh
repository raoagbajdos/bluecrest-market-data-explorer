#!/usr/bin/env bash
# An explicit extra opt-in before azd creates chargeable resources.
set -euo pipefail
[[ "${BLUECREST_ENABLE_AZURE:-}" == 1 ]] || { echo 'Azure provisioning is opt-in: review docs/AZURE.md and set BLUECREST_ENABLE_AZURE=1.' >&2; exit 2; }
[[ "$(azd version)" == *'1.41.0'* ]] || { echo 'Required azd: 1.41.0' >&2; exit 2; }
: "${AZURE_SUBSCRIPTION_ID:?Approved subscription required}"
: "${AZURE_LOCATION:?Approved region required}"
: "${AZURE_KUBERNETES_VERSION:?Select a supported regional AKS version}"
