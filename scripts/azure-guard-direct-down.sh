#!/usr/bin/env bash
# Refuse direct azd teardown: deletion must use the controller's reviewed destroy plan.
set -euo pipefail
# Send operator guidance to stderr, then return nonzero so azd stops before deletion.
printf '%s\n' 'Use make azure-plan-down and azure-down: exact reviewed Terraform destroy plan required.' >&2
exit 2
