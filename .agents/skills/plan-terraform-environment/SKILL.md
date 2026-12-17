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
