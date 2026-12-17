# One Terraform infrastructure owner

Accepted for the new development path: Terraform replaces active Bicep selection.
A single reusable module provisions only the explicitly selected dev/uat/prod.
Separate cluster/network/state identities are stronger than namespace-only labels.
Existing Bicep resources require an import/state migration, not automatic recreation.
Helm remains owned by the existing application controller. Terraform does not own
the same release. The controller invokes azd metadata/hooks with explicit environment flags, then
applies the exact reviewed Terraform binary. Direct azd provision/up/down are
guarded because their implicit planning would replace the reviewed artifact.
Normal down consumes a separately reviewed Terraform destroy plan, preserving
remote state and backend ownership instead of deleting resource groups directly.
The trade-off is Terraform beta azd integration, backend bootstrap/authentication,
private-network prerequisites and deliberate state recovery responsibilities.


The private backend is a separate protected owner. Private endpoint/DNS, Entra-only
access, ZRS/versioning and soft deletion are implemented. Enterprise security
scanner findings remain failures: no suppression turns proposed CMKs, managed
audit logs, HA or image signing/quarantine into working capabilities. The offline
controller validation and external security lint intentionally report different
properties; the latter currently blocks a clean cloud promotion gate.
