# Optional Azure preparation: static validation only

Cloud operations are outside `make demo-*` and ordinary CI; CI runs only
`make azure-validate` without Azure credentials. **No AKS deployment was run.**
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


## Unified application integration commands

All six Make targets call `uv run --locked python scripts/azure.py ACTION`:
`azure-doctor`, `azure-validate`, `azure-check`, `azure-deploy`, `azure-verify`,
`azure-down`. `azure-deploy` deploys the application into **already provisioned**
Bicep resources; provisioning remains separately explicit through `azd provision`.
The azd hooks are wrappers around this same controller, not competing Helm owners.

Doctor checks pinned compatibility baselines declared in `scripts/azure.py`:
Azure CLI2.74.0, azd1.41.0, Bicep0.50.24, Helm3.19.0 and kubectl presence. Newer
Azure CLI releases exist; a baseline is not a claim to use the latest release.
[CLI version command](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli)
and [azd exact release](https://github.com/Azure/azure-dev/releases/tag/azure-dev-cli_1.41.0)
are upstream references. CLI version agreement is not authentication. Validate
compiles Bicep and lints the shared chart/configuration without Azure credentials.

Check requires AZURE_SUBSCRIPTION_ID, AZURE_ENV_NAME, AZURE_LOCATION,
AZURE_KUBERNETES_VERSION and the four Bicep output names shown above. Export these
from the trusted selected azd environment; do not source untrusted shell output.
It checks selected subscription, actual token acquisition, resource group owner/
environment/application tags, resource IDs/names and actual registry endpoint.
It does not establish deployment/delete permissions or quota. Missing config fails
before CLI calls. No token or account record is written to reports.

Deploy additionally requires BLUECREST_ENABLE_AZURE=1, clean committed source and
the checked tools/sandbox. It builds the current Git-SHA image in ACR and passes
that exact repository/tag to the shared chart. Verification checks rollout, installed image identity and actual rendered
application through a temporary loopback API-server port-forward. It does not
establish ClusterIP dataplane routing. Existing verify requires the dedicated `.local/azure/kubeconfig`.
Down checks authentication and resource-group ownership without requiring AKS/ACR
to survive a partial provisioning failure. Authenticated absence is idempotent.
It additionally requires
`BLUECREST_AZURE_DELETE_ENV` to equal AZURE_ENV_NAME before bounded resource-group
deletion. It never deletes the currently selected subscription or unrelated groups.

Every CLI subprocess receives an argument list and deadline; nonzero exits remain
failures. Diagnostics omit unrestricted stderr and credentials. Machine-readable
results are stored at `.local/azure/{action}.json`. Static/controlled tests do not
prove Azure deployment or effective cloud permissions.


The exact-tag azd1.41.0 JSON schema is vendored as
`infra/azure/azure-yaml.schema.json` from
https://raw.githubusercontent.com/Azure/azure-dev/azure-dev-cli_1.41.0/schemas/v1.0/azure.yaml.json
(upstream MIT license). Static validation applies this complete schema, the pinned
azd requirement and compiled ARM-template output names/types before Helm lint.
Version checks require complete version tokens, not substring prefixes.
Application verification closes the forwarding process on success, failure, timeout
or cancellation. Browser execution uses the fixed existing repository smoke script
with a bounded180s deadline; no paid model is involved.

## Proposed enterprise agent integration

The [production roadmap](PRODUCTION_ROADMAP.md) separates three choices: keep the
application-owned runtime with an approved model endpoint, adapt it for Foundry
hosted agents, or integrate scoped tools with Azure SRE Agent. None is established
by deploying this application chart to AKS.

The current operations gateway has deliberate local-kind guards. A production
cluster adapter needs explicit trusted identity, scope and endpoint configuration
plus refusal tests; do not remove those guards to make an arbitrary cluster work.
The current enforcing egress policy also does not supply hosted-model connectivity.
Plan and verify a constrained model path, private DNS/routes where chosen, and
local disclosure controls before sending sensitive telemetry.

Keep the existing Bicep/azd and Helm ownership model for this prototype. Foundry
credentials, private networking, production memory, delegated Teams/Copilot access
and cloud budget controls remain separately specified work, subject to actual
feature/region availability and the organisation's approved architecture.

## Optional AKS Automatic profile — specified, not implemented

[AKS_AUTOMATIC_AND_QUALITY.md](AKS_AUTOMATIC_AND_QUALITY.md) defines the next
profile. The existing sandbox is Base/Free AKS with one fixed system pool and
local-admin operator access; its Azure values disable the gateway, monitoring and
application NetworkPolicy. It must not be described as an enterprise deployment.

Automatic needs compatible CLI/Bicep contracts, Entra-based operator access,
explicit workload permissions and Cilium/admission compatibility. The currently
tested Azure CLI 2.74.0 baseline is below the Automatic quickstart's 2.86.0 minimum.
Preserve CLI authentication → azd lifecycle → Bicep resources → shared Helm release.
Avoid a second imperative cluster creator or an in-place environment conversion.

Kind stays the default reviewer path; no cloud profile is provisioned in ordinary
CI. Test both Bicep profiles offline when implemented. Actual Automatic identity,
admitted workloads, Service routing, policies, browser behaviour and cleanup need
a separately authorised sandbox run. No such cloud execution is claimed here.
