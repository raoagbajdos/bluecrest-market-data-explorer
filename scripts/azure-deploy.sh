#!/usr/bin/env bash
# azd postprovision hook: delegate application deployment to the Azure controller.
# Fail on command errors, unset variables, or failed pipeline commands.
set -euo pipefail
# The controller and its configuration are addressed from the repository root.
cd "$(dirname "$0")/.."
# Refuse an unset/empty environment; Python validates the explicit dev/uat/prod target.
: "${AZURE_ENV_NAME:?Select dev, uat or prod explicitly}"
# exec replaces the shell, preserving the controller's signals and failure status.
exec uv run --locked python scripts/azure.py deploy --environment "$AZURE_ENV_NAME"
