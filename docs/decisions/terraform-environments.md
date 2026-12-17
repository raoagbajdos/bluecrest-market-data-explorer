# One Terraform infrastructure owner

Accepted for the new development path: Terraform replaces active Bicep selection.
A single reusable module provisions only the explicitly selected dev/uat/prod.
Separate cluster/network/state identities are stronger than namespace-only labels.
Existing Bicep resources require an import/state migration, not automatic recreation.
Helm remains owned by the existing application controller. Terraform does not own
the same release. azd orchestrates infrastructure with explicit environment flags;
normal down delegates to Terraform rather than orphaning state with group deletion.
The trade-off is Terraform beta azd integration, backend bootstrap/authentication,
private-network prerequisites and deliberate state recovery responsibilities.
