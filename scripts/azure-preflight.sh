#!/usr/bin/env bash
# azd hook: validate the chosen Azure target before the controller proceeds.
# Fail on command errors, unset variables, or failed pipeline commands.
set -euo pipefail
# Keep repository-relative paths stable when azd invokes the hook.
cd "$(dirname "$0")/.."
# ${NAME:-} treats an unset opt-in as empty rather than bypassing the check.
[[ "${BLUECREST_ENABLE_AZURE:-}" == 1 ]] || { echo 'Explicit Azure spend opt-in required' >&2; exit 2; }
# Require the controller's hook marker and parent lock; never create a fresh plan here.
[[ "${BLUECREST_AZURE_HOOK_ONLY:-}" == 1 && -n "${BLUECREST_AZURE_PARENT_LOCK:-}" ]] || { echo 'Use make azure-provision: direct azd provision would replace the reviewed plan' >&2; exit 2; }
# : is a shell no-op; ${NAME:?message} first rejects an unset or empty target.
: "${AZURE_ENV_NAME:?Select dev, uat or prod explicitly}"
# Python validates the target; exec forwards its exit status without another wrapper.
exec uv run --locked python scripts/azure.py preflight --environment "$AZURE_ENV_NAME"
