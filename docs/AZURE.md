# Selected Terraform environments

Terraform is the active azd provider. Bicep under infra/azure is inactive reference
material; it must not manage these resources. No cloud resources were provisioned
in this implementation. Local kind remains the credential-free default.

Use exactly dev, uat or prod. Prod is a synthetic assignment demonstration, not
BlueCrest production or a highly available service. One fixed node and one Streamlit
replica preserve the tested session model. No HPA or session-sharing claim is made.

Each environment has its own resource group, private AKS, network and Premium ACR,
Entra access, and backend key bluecrest/ENV/infrastructure.tfstate. The shared
backend is a separate owner under infra/terraform/backend-bootstrap with deletion
protection. Application teardown never removes it. Backend access uses Entra and
Blob leases, not committed storage keys. State, plans and kubeconfigs contain
sensitive material and belong in ignored per-environment directories.

## Commands

```sh
make azure-doctor AZURE_ENV=prod
make azure-validate AZURE_ENV=prod
make azure-plan AZURE_ENV=prod
make azure-plan-down AZURE_ENV=prod # separately review the destroy plan
make azure-provision AZURE_ENV=prod
make azure-deploy AZURE_ENV=prod
make azure-verify AZURE_ENV=prod
make azure-access AZURE_ENV=prod
make azure-down AZURE_ENV=prod
```

Doctor/validate are offline. Plan is authenticated and must have explicit tenant,
subscription, location, regional Kubernetes version, owner-selected name suffix,
operator groups and backend configuration. No default subscription is selected.
No apply/destroy runs without BLUECREST_ENABLE_AZURE=1. Deletion additionally needs
BLUECREST_AZURE_DELETE_ENV matching the selection; prod also requires the separate
BLUECREST_AZURE_PROD_REVIEW=destroy-reviewed-prod confirmation. These local operator
controls are not an enterprise approval service. Review permissions before use.

Set AZURE_ENV_NAME, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID, AZURE_RESOURCE_GROUP,
AZURE_LOCATION, AZURE_KUBERNETES_VERSION, TF_VAR_name_suffix,
TF_VAR_operator_group_ids (JSON array), RS_STORAGE_ACCOUNT, RS_CONTAINER_NAME and
RS_RESOURCE_GROUP in the selected trusted environment. The controller exports
AZURE_AKS_NAME, AZURE_CLUSTER_RESOURCE_ID, AZURE_CONTAINER_REGISTRY_NAME and
AZURE_CONTAINER_REGISTRY_ENDPOINT. Missing values block dependent commands.

Use Azure CLI and azd authentication independently; azd1.41.0 Terraform integration
is beta and its provider does not consume azd's credential cache. Alternatively an
operator may deliberately configure azd auth.useAzCliAuth. This repository changes
no global authentication configuration. Terraform1.17.3 and AzureRM4.78.0 are pinned;
provider locks include macOS/Linux checksums. Namespace/bootstrap operator grants
and private DNS/VNet reviewer connectivity must be reviewed before live acceptance.
Existing Bicep-owned groups are refused until an import/state plan is approved.

Deploy requires BLUECREST_IMAGE_DIGEST=REGISTRY/market-explorer@sha256:DIGEST.
Promotion reuses that digest; deploy does not rebuild content. An authorised image
build/push is separate from deployment. Private ACR requires an authorised builder
with private network access; disabling its firewall is not a workaround.

The existing controller owns Helm. Terraform never declares helm_release. Azure
values enable gateway, monitoring and policy using the shared chart and existing
Prometheus/Grafana approach. Explicitly authorised deployment bootstraps a missing
bluecrest namespace after checking the exact ARM identity, private TLS endpoint
and kube-system UID. Creation attaches bluecrest.environment=ENV and
bluecrest.owner=azd-bluecrest-demo labels. It uses create rather than apply so a
concurrent namespace is never silently relabelled; existing foreign or unlabelled
namespaces are refused. The created namespace UID is then read and validated.
Controller verifies ARM identity, private endpoint, cluster and namespace UIDs and
writes .local/azure/ENV/target-registry.json before application observations.
Credentials use Entra/kubelogin, never --admin, in an environment-specific file.
Streamlit and investigation Pods do not receive Kubernetes credentials.

## Evidence and remaining acceptance

Executed Terraform fmt/init(-backend=false)/validate validates provider schemas,
not regional versions, quota, identity grants or cloud connectivity. Provider-
mocked tests are labelled as such. Actual plan/apply, ACR image pull, enforcing
Cilium policy, DNS, service dataplane, live scrape/alerts and browser acceptance
need the approved private sandbox. No paid resources, models or notifications ran.
Remote backend creation requires a separate reviewed scope and cost estimate;
changing backends never triggers teardown. AKS Automatic remains optional/planned.

References: [azd Terraform beta/auth/backend](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/use-terraform-for-azd),
[AKS resource provider](https://registry.terraform.io/providers/hashicorp/azurerm/4.78.0/docs/resources/kubernetes_cluster).

The selected-environment controller now installs the same pinned
`kube-prometheus-stack` chart (`infra/monitoring/chart-version`, currently 96.5.0)
with the existing monitoring values, CRDs, dashboards and rules before enabling
application ServiceMonitors. Helm configuration and cache directories remain
inside that environment's ignored directory. Gateway and Grafana credentials are
random local files with mode 0600; private temporary Secret manifests are removed
after apply. They are never Terraform inputs or command-line values. The reviewed
operator must have the permissions to manage the monitoring installation; the
application and investigation worker do not inherit those permissions.

Verification creates short-lived Jobs using the deployed application digest and
no Kubernetes service-account token. A bluecrest client with a distinct bluecrest-acceptance app label checks actual Service
HTTP and an authenticated gateway observation. A separate monitoring client
requires fresh successful Prometheus scrapes for both application and gateway;
`timestamp(up)` checks source scrape age independently of query evaluation time.
Each Job has zero retries, a 150-second active deadline and is removed in a
`finally` block. Positive connectivity does not establish deny-path CNI policy
enforcement. These commands are implemented and provider-mocked tests pass;
AKS execution remains unverified without approved subscription, network access
and spend configuration.


## Exact plan approval and azd delegation

Use the Make/controller entry points. `azure-plan` records a binary plan and a
private review record under `.local/azure/ENV/`. Inspect it locally with
`terraform show .local/azure/ENV/provision.tfplan`; plan contents can be sensitive
and must not be committed or exported as evidence. After independent review, set
`BLUECREST_AZURE_REVIEWED_PLAN` to the reported SHA256 and separately enable the
approved spend scope with `BLUECREST_ENABLE_AZURE=1`. Approval expires after one
hour and binds environment, tenant/subscription, backend identity, all Terraform
inputs and implementation bytes. Any mismatch fails before apply. Provision
applies exactly that saved binary and consumes approval; Terraform additionally
checks remote state lineage/serial. It never creates a replacement plan during
apply. An altered remote state must be planned and reviewed again.

`azd1.41.0 hooks run preprovision --environment ENV` is the explicitly invoked
metadata/hook wrapper; `azd env set ... --environment ENV` records named outputs.
Direct `azd provision`, `azd up` and `azd down` are unsupported: provision's
prehook refuses the secondary azd-generated apply path. Do not bypass it.
Authenticate the Azure CLI and azd independently and initialise only the named
local azd environment before use. `azd hooks run --help` was inspected against
the installed 1.41.0 binary. Hooks have not been exercised with cloud credentials.

Teardown requires a separate `azure-plan-down` reviewed destroy binary and its
own digest, plus the environment/prod confirmations above. An absent resource
group does not prove that remote state is clean and is not reported as success.
Backend subscription and tenant are explicit, as well as the environment key.
No command deletes a group outside Terraform or destroys backend-bootstrap.

Regional preflight reads stable patch availability, SKU restrictions and both
regional/Dsv5-family vCPU quotas from the selected subscription. Four free cores
are required for the two-core node and one upgrade surge. This is a current
observation, not a reservation or a guarantee that a subsequent allocation works.
Kubelogin0.2.22 is pinned for Entra exec authentication; see the
[official release](https://github.com/Azure/kubelogin/releases/tag/v0.2.22).

## Offline security evidence and costs

`bash scripts/validate-terraform.sh dev` executes provider/schema checks, all
three chart renders, targeted mocked dev/uat/prod resource-policy plans, and
Checkov3.4.15. Checkov failures remain failures. There are no global exclusions
or per-resource suppression annotations. The native Terraform mocks target the
AKS/ACR/VNet resources because the provider mock does not synthesize the computed
kubelet identity consumed by AcrPull; AcrPull/private DNS/endpoints/NSG binding
plans still require an authenticated full plan. The initial unbounded mock plan
failed on that missing computed identity; this is not cloud acceptance.

Backend bootstrap now requires reviewed existing `backend_subnet_id` and
`backend_virtual_network_id`, a private Blob endpoint/DNS, Entra-only access,
ZRS, infrastructure encryption, versioning and seven-day soft deletion. It has
a separate owner, and the existing backend network is never owned by app teardown.
The bootstrap identity must have reviewed data-plane access from that private
network; no firewall bypass is introduced. ZRS and private endpoints incur costs.

AKS explicitly configures Cilium policy, host encryption, a patch upgrade channel,
Azure Policy and 50 pods per node. Private subnets are associated with NSGs that
retain Azure's default VNet rules. NSG existence does not establish a tight
allowlist or Cilium deny enforcement. Azure Policy consumes additional node
capacity; validate a real plan and actual allocatable/requested memory before
provisioning. Premium ACR, private endpoints, the node, backend storage and
monitoring all incur costs. No estimate or budget authorisation is invented.

External lint still identifies controls that are not implemented or need a
reviewed compatibility decision: customer-managed disk/state keys, managed audit
logging, dedicated system nodes, AKS SLA, ACR geo replication,
signature/quarantine policy and retention.
These are unresolved findings, not accepted exceptions. Automatically enabling
ACR quarantine without a reviewed scanning/promotion path would prevent the
promoted image from being pulled; a retention policy can also remove untagged
promoted digests. Resolve those release controls together before paid use. Adding
paid enterprise features merely to clear a scanner is not evidence of working
operations. See the final scan summary in the implementation report.

The initial Checkov result was 82 passed, 15 failed, 0 skipped and 0 parsing
errors; exit 1. Its immutable evidence remains in the implementation report. The subsequent
explicit zone-flag correction passed 83 checks and retained 14 failures, no skips
or parsing errors, exit 1; see [the current scan](evidence/azure-sre/iac-zone-review.json). Python controller/chart checks: 53 passed. Offline controller validation
passed; native targeted mocked plans: 3 passed, 0 failed. All these checks ran
without an Azure login, authenticated plan or paid resources.


## Review boundary fixes

`azure-verify` includes finite Kubernetes acceptance Jobs and therefore requires
`BLUECREST_ENABLE_AZURE=1` before any provider command, even when deployments
already exist. The lower-level Job and manifest helpers independently enforce the
same guard. It creates and deletes only its randomly named temporary clients.
Without opt-in, it performs no API reads, Job creation or cleanup. `azure-check`
is the read-only resource identity alternative.

Acceptance clients use `app=bluecrest-acceptance` and `access=market-explorer`,
with dedicated network-policy permissions. They never match the application's
serving Service or scrape selectors. A test renders the actual Azure chart and
checks the generated probe labels against those selectors. Reused kubeconfigs
with TLS verification disabled, a TLS hostname override, an unapproved port or
extra URL credentials/query/path are refused before namespace identity reads.

Plan approval is additional to enforceable resource ownership. Before a plan can
be recorded and again before it can be applied, the controller parses
`terraform show -json` and checks the fixed managed module addresses, types,
resource names, exact ARM identities, selected subscription/resource group,
required ownership/environment tags and write references. Provider-computed IDs
are allowed only on explicit create actions; names/groups/tags must remain known.
A dev state containing imported prod resources, shared backend resources, unknown
addresses or unidentified existing resources fails even if its saved-plan digest
has been approved. Infrastructure renames/imports or new resource types require
a reviewed change to this ownership policy rather than automatic adoption.


## Retained IaC findings and closure requirements

These are **blocked**, unresolved findings, not accepted exceptions. The platform
owner must obtain the named configuration/design and budget before implementation;
the security owner must verify each acceptance criterion and policy compatibility.
The existing non-zero security gate stays in place. An unavailable optional
enterprise feature is not evidence that the corresponding control works.

The Premium ACR configuration now explicitly enables zone redundancy for new
environments. Microsoft's [current zone guidance](https://learn.microsoft.com/en-us/azure/container-registry/zone-redundancy)
explains that the service property is now a legacy flag in supported regions.
However, **AzureRM 4.78.0 treats a change to this property as replacement**:
[the pinned provider contract](https://raw.githubusercontent.com/hashicorp/terraform-provider-azurerm/v4.78.0/website/docs/r/container_registry.html.markdown).
This repository has not provisioned an ACR. For any existing registry, review the
saved plan and a digest-preserving migration first; never apply a replacement
merely to clear a scanner. The flag does not prove live regional availability.

| Checkov finding | Dependency and reason it remains blocked | Required acceptance |
| --- | --- | --- |
| `CKV_AZURE_33` | Approved diagnostic destination, retention and private access for an unused Queue service; the provider's Queue Analytics settings are deprecated. | Observe bounded read/write/delete diagnostic events while retaining Entra-only state access. |
| `CKV_AZURE_206` | Current state ZRS covers zones; the rule requires cross-region replication. Paired-region residency, recovery and costs need approval. | Verify reviewed regional failover and Terraform lease/state integrity. |
| `CKV_AZURE_167` | Release-aware retention and digest protection are absent. [Microsoft warns](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-retention-policy) that untagged retention can break digest pulls. | Demonstrate promoted and rollback digests survive cleanup; do not enable blind deletion. |
| `CKV_AZURE_164` | The rule expects legacy Docker Content Trust; its [new enablement deadline](https://learn.microsoft.com/en-us/azure/container-registry/container-registry-content-trust-deprecation) has passed. Modern signing needs signer identity and admission policy. | Accept an approved signed digest and reject tampered/unsigned content; resolve scanner compatibility separately. |
| `CKV_AZURE_165` | A second region, registry replica, private DNS and associated spend need an approved regional recovery design. | Fail over and pull exactly the promoted digest from the approved region. |
| `CKV_AZURE_166` | No reviewed scanner, quarantine or promotion identity exists. Enabling quarantine alone can block the application's image. | Deny unverified/malicious content and permit the approved scanned digest. |
| `CKV_AZURE_170` | The paid control-plane SLA SKU needs explicit budget approval. | Verify the approved tier; a paid control plane still does not make one worker node highly available. |
| `CKV_AZURE_172` | The unused Secrets Store CSI add-on needs a real Key Vault/identity/private-access and consumer reload design. | Rotate a sample secret and verify the consumer reloads it using restricted access. |
| `CKV_AZURE_117` | Disk encryption set, key ownership, private Key Vault access, rotation and recovery are unspecified. [AKS OS-disk CMK](https://learn.microsoft.com/en-us/azure/aks/azure-disk-customer-managed-keys) affects cluster creation/migration. | Verify disk encryption identity and actual key rotation/recovery without inventing key IDs. |
| `CKV_AZURE_232` | Tainting the only mixed system pool would strand the app/Prometheus; a separate user pool requires capacity and budget approval. | Verify app scheduling on the user pool and critical system workload health. |
| `CKV_AZURE_226` | Selected D2s_v5 has no local storage. Ephemeral OS disks require reviewed compatible size, image, disk capacity and quota. | Verify actual ephemeral OS configuration and reimage/restart behaviour. |
| `CKV_AZURE_4` | Managed collection needs an approved Log Analytics workspace, data collection rules, private egress, retention and budget. | Observe correctly scoped, minimised cluster logs in that destination. |
| `CKV2_AZURE_1` | The separately owned state backend needs reviewed CMK identity, key, rotation and recovery ownership. | Verify key version/rotation and state availability during recovery. |
| `CKV2_AZURE_21` | The rule expects Storage Insights; the [pinned provider resource](https://raw.githubusercontent.com/hashicorp/terraform-provider-azurerm/v4.78.0/website/docs/r/log_analytics_storage_insights.html.markdown) requires a storage account key, conflicting with Entra-only state access. | Verify modern Entra-aware Blob read diagnostics in an approved destination and resolve legacy policy compatibility without enabling Shared Key or suppressing the finding. |

No additional pool, region, key, logging destination, quarantine or cloud resource
was created to satisfy these policies. A future specific policy review must retain
its rationale and evidence; neither this table nor a mocked plan clears a finding.
