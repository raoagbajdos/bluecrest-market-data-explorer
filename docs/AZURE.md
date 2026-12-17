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
RS_RESOURCE_GROUP in the selected trusted environment. Provision exports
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
Prometheus/Grafana approach. A trusted owner must bootstrap namespace bluecrest
with bluecrest.environment=ENV and bluecrest.owner=azd-bluecrest-demo labels.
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
no Kubernetes service-account token. A bluecrest client checks actual Service
HTTP and an authenticated gateway observation. A separate monitoring client
requires fresh successful Prometheus scrapes for both application and gateway;
`timestamp(up)` checks source scrape age independently of query evaluation time.
Each Job has zero retries, a 150-second active deadline and is removed in a
`finally` block. Positive connectivity does not establish deny-path CNI policy
enforcement. These commands are implemented and provider-mocked tests pass;
AKS execution remains unverified without approved subscription, network access
and spend configuration.
