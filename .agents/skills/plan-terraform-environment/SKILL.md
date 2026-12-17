---
name: plan-terraform-environment
description: Validate or plan this repository's selected dev, uat or prod Terraform environment without implicit cloud mutation.
---
Read docs/AZURE.md and scripts/azure.py. Select exactly one environment explicitly;
validate all three configurations offline. Verify tenant/subscription, backend key,
resource ownership and private endpoint identity before authenticated planning.
Existing Bicep ownership requires an import/state plan. Keep backend bootstrap and
Helm ownership separate. Never delete a group to change backend configuration.
Run Terraform fmt/init with backend=false/validate for offline evidence. A successful
schema check is not an authenticated plan, apply or cloud acceptance. Preserve
failed prerequisites; no secrets or raw plans in exported reports. Use actual
approved scope/spend authorisation for live steps, not a prod-named demo assumption.

Use scripts/validate-terraform.sh ENV for all three chart/profile checks and pinned
Checkov; retain its nonzero findings. Native provider mocks target policy-bearing
resources and exclude computed kubelet-identity/AcrPull integration. Require an
independently reviewed binary-plan digest bound to selected configuration/source,
with one-hour expiry. Provision applies that exact binary through the controller;
direct azd provision/up/down bypasses the intended review path and is guarded.
Destroy uses plan-down and a separately reviewed saved plan, never a fresh implicit
plan. Keep paid cloud execution blocked without the owner's actual scope/budget.
