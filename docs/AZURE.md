# Optional Azure preparation: static validation only

This path is outside `make demo-*` and ordinary CI. **No AKS deployment was run.**
AKS Free tier means free cluster management, not free VMs, disks, IPs, load
balancers, registry storage or ACR remote image builds. Review regional pricing,
quota and subscription policy before opting in. The named local kind environment
remains the default reviewer path.

## Ownership and trade-off

Bicep exclusively owns a dedicated `bluecrest-<environment>` resource group, one
AKS cluster (one system VM, Standard_D2s_v5 default), managed identity, Basic ACR
and kubelet AcrPull assignment. Its tag identifies this demonstration. Bicep was
chosen for azd's default support and no separate Terraform state/authentication
surface. Helm exclusively owns the `market-explorer` release in namespace bluecrest,
using **the same** `infra/helm/market-explorer` chart as kind and an Azure values
overlay. There is no second application Deployment manifest.

`azure.yaml` uses a postprovision hook, not native azd Helm deployment; no Helm
alpha flag is required. Native azd Helm remains documented behind
`azd config set alpha.aks.helm on`; switching to it would require a deliberate
ownership change rather than enabling a second deployment manager. See
[Helm support](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/helm-kustomize-support).
The hook builds in ACR, obtains a dedicated operator
kubeconfig and runs Helm with an explicit context/file. It is an implementation
with syntax/static evidence, not a verified live hook. One Streamlit replica
preserves the tested session model. Gateway, monitoring and desk extensions are
not enabled in this optional Azure profile. Service remains ClusterIP; no public
reviewer endpoint is provisioned.

Pinned azd: **1.41.0**, actually executed `azd version` locally; supported local
Helm remains 3.19.0. Install the platform-appropriate azd release from
[the exact upstream tag](https://github.com/Azure/azure-dev/releases/tag/azure-dev-cli_1.41.0).
Bicep CLI 0.50.24 compiled the infrastructure without errors or warnings.

## Prerequisites and deliberate opt-in

An operator needs approval to create/delete the dedicated resource group and
create role assignments (Contributor alone is insufficient for the AcrPull role),
plus ACR image build and AKS admin-credential permissions. Register the
Microsoft.ContainerService and Microsoft.ContainerRegistry providers. Confirm VM
SKU capacity, vCPU quota and supported Kubernetes version in the selected region;
there is no assumed universally available region/version or free hardware.
Azure CLI, azd, Helm and kubectl are required. No credentials belong in source.

These commands are instructions for an approved future deployment; they were
**not executed** during this task:

```sh
az login
azd auth login
azd env new YOUR_UNIQUE_ENVIRONMENT
azd env set AZURE_SUBSCRIPTION_ID APPROVED_SUBSCRIPTION
azd env set AZURE_LOCATION APPROVED_REGION
az aks get-versions --subscription APPROVED_SUBSCRIPTION --location APPROVED_REGION -o table
azd env set AZURE_KUBERNETES_VERSION SELECTED_SUPPORTED_VERSION
export BLUECREST_ENABLE_AZURE=1
azd provision
```

The preprovision hook requires opt-in, subscription, region and explicit version.
Postprovision expects azd outputs as environment variables and checks the resource
ownership tag. ACR build produces an immutable Git-SHA tag; kubelet pulls via
AcrPull. Runtime workload Pods retain the chart's no-token/non-root settings.
Admin kubeconfig is operator-only at `.local/azure/kubeconfig`, never mounted into
the application. Local AKS admin accounts are enabled for this demonstration;
this is not enterprise Entra access design. Never run the hook against company or
unrelated clusters. No global kubeconfig is modified.

Hook failures preserve command exit codes. Role propagation, regional APIs,
capacity, ACR build support and AKS image pulls need live validation. If repeating
application deployment separately, use the azd-loaded environment; do not source
untrusted shell text. The documented postprovision lifecycle is the intended path.

## Reviewer access, inventory and cleanup

The hook prints an explicit `kubectl --kubeconfig ... --context
bluecrest-azure-review -n bluecrest port-forward --address 127.0.0.1
service/market-explorer 18501:8501`. Open localhost:18501. This is an operator's
local forward, not a persistent URL. No model API key is required.

Review inventory before deletion with `az resource list --subscription ID
--resource-group bluecrest-ENV -o table`. AKS also creates a managed node resource
group containing its VMs/network/disks. Review that associated group too. Only an
approved operator should invoke `azd down` for this environment; inspect its plan
and verify these are the intended dedicated resources. No cleanup command is run
by local demo teardown. After Azure deletion, verify both application and managed
node resources are gone and billing has stopped. `.azure/` environment state,
`.local/azure/kubeconfig`, local reports and any local images remain until removed
locally. Remove retained credentials when finished; do not commit them.

## Executed checks and limitations

- azd1.41.0 binary version verified (no login/provision).
- azure.yaml validated with jsonschema against the exact azd1.41.0 upstream schema.
- `bicep build infra/azure/main.bicep --outfile .local/azure-static.json`: passed.
- `bash -n scripts/azure-*.sh`: passed.
- Existing chart lint + Azure overlay render: passed.
- Strict kubeconform Kubernetes1.35: **4 valid, zero invalid/errors/skips**.
- Unset Azure opt-in fails preflight with exit2 before Azure commands.

No ARM server-side what-if, credentials, API compatibility, registry push/pull,
Helm install or AKS readiness was verified. Kubernetes1.35 is a static resource
schema target; the actual AKS version must be selected from regional availability.

References: [azd schema](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/azd-schema),
[Terraform support/auth requirements](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/use-terraform-for-azd).
Terraform is an alternative, not implemented here; official guidance says its
Azure provider requires Azure CLI sign-in even when azd is authenticated.
