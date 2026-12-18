# Run the application on Azure AKS

[Start here](START_HERE.md) · [Repository map](REPOSITORY_GUIDE.md) · [Local Kubernetes](REVIEWER_ENVIRONMENT.md) · [Executed evidence](../REPORT.md)

Use this guide when you specifically want the **optional Azure deployment**.
For the fastest way to see the dashboard, use the local application or kind
instructions in [Start here](START_HERE.md). Neither requires an Azure account.

**Current status:** Terraform configuration and a guarded Azure controller are
implemented. No live Azure provisioning or end-to-end Azure acceptance is recorded
for this implementation. The remaining security findings below are unresolved.
AKS Automatic is still planned; these commands create the standard AKS profile.
kagent is not installed by this path.

Jump to: [tools](#4-prepare-the-tools-and-run-offline-checks) →
[configuration](#5-set-private-configuration-in-your-terminal) →
[plan](#6-create-and-inspect-the-infrastructure-plan) →
[provision](#7-provision-the-approved-aks-infrastructure) →
[deploy](#8-supply-the-image-then-deploy-the-application) →
[open the app](#9-verify-and-open-the-application).

## 1. Where to work, and what each component does

Open the repository folder in VS Code and use its integrated terminal.
**Run every command below from the repository root**, the folder containing
`Makefile`, `azure.yaml`, `pyproject.toml` and `scripts/`. Do not first change
into `infra/` or `src/`.

| Open this file or folder | What it is for |
| --- | --- |
| [Makefile](../Makefile) | Short commands such as `make azure-plan AZURE_ENV=prod`. |
| [scripts/azure.py](../scripts/azure.py) | Checks configuration, authenticates, verifies ownership, plans infrastructure, deploys the chart and records outcomes. This is the authoritative command implementation. |
| [azure.yaml](../azure.yaml) | Selects Terraform and the azd hooks. azd is Azure Developer CLI; `az` is Azure CLI. They are different tools. |
| [infra/terraform/main.tf](../infra/terraform/main.tf) | Root Terraform configuration and outputs. Terraform records which Azure resources it manages in a state file. |
| [infra/terraform/modules/platform/main.tf](../infra/terraform/modules/platform/main.tf) | Reusable resource definitions: private AKS, network, ACR and permissions. |
| [infra/terraform/environments](../infra/terraform/environments) | Named dev/uat/prod selectors. The controller supplies the actual `TF_VAR_*` inputs from your exported environment; these files are not complete subscription configuration. |
| [infra/terraform/backend-bootstrap](../infra/terraform/backend-bootstrap) | Separately owned private storage for Terraform state. Application teardown does not create or remove it. |
| [infra/helm/market-explorer](../infra/helm/market-explorer) | Shared Kubernetes application chart: Deployments, Services, gateway, permissions, policies and optional Jobs. |
| [infra/azure/values.yaml](../infra/azure/values.yaml) | Active Azure overrides for that chart. This file is used even though the adjacent Bicep files are inactive references. |
| [infra/monitoring](../infra/monitoring) | Prometheus/Grafana values, rules and dashboards used by Azure deployment. |
| `.local/azure/prod/` | Generated private plans, reports, kubeconfig, credentials and caches for prod. Ignored by Git. Substitute dev or uat for those environments. |
| `.azure/prod/` | azd's local environment metadata and stored output values. Also ignored by Git. |

### Provisioning and application deployment are separate operations

`azure-provision` creates the Azure infrastructure from an already reviewed plan.
It does **not** start the dashboard. `azure-deploy` installs monitoring and the
application using an image that is already in the selected registry.

```mermaid
flowchart TD
  M["Make command from repository root"] --> C["scripts/azure.py"]
  C -->|Provision preflight| A["azd named environment and hook"]
  A --> P["Authenticated preflight checks"]
  C -->|Apply reviewed plan| T["Terraform"]
  T --> I["Private AKS, ACR and network"]
  C -->|Deploy existing image digest| H["Helm"]
  H --> W["Monitoring and application workloads"]
  I -. provides platform .-> W
```

Terraform owns Azure resources. The controller owns Helm releases. The inactive
Bicep files must not manage the same resources. Direct `azd up`, `azd provision`
and `azd down` are unsupported here: the hooks deliberately prevent a second
unreviewed infrastructure apply path.

## 2. Choose one environment

The accepted names are exactly **dev**, **uat** and **prod**. `test` and
`production` are not accepted aliases. Only the selected environment is created;
running the prod commands does not also create dev and uat.

| Selection | Resource group | AKS name | Remote state key | Dedicated kubeconfig |
| --- | --- | --- | --- | --- |
| dev | `bluecrest-dev` | `bluecrest-dev-aks` | `bluecrest/dev/infrastructure.tfstate` | `.local/azure/dev/kubeconfig` |
| uat | `bluecrest-uat` | `bluecrest-uat-aks` | `bluecrest/uat/infrastructure.tfstate` | `.local/azure/uat/kubeconfig` |
| prod | `bluecrest-prod` | `bluecrest-prod-aks` | `bluecrest/prod/infrastructure.tfstate` | `.local/azure/prod/kubeconfig` |

In this repository, **prod means the synthetic assignment demonstration**. It is
not BlueCrest production. The current module uses one fixed node and one Streamlit
replica; it does not demonstrate high availability or shared session state.

The examples below use prod consistently. To choose dev or uat, change both
`AZURE_ENV_NAME` and every `AZURE_ENV=` command argument, and use that environment's
own configuration. Conflicting selections are rejected.

## 3. Understand the prerequisites before creating resources

There are three separate prerequisites beyond having an Azure login:

1. **A private state backend.** The reviewed Blob container must already exist.
   The controller uses the selected tenant/subscription, Entra authentication and
   an environment-specific state key. It does not bootstrap the backend for you.
2. **Private network access.** The operator needs routing and DNS to the private
   state endpoint and AKS API. The image builder/publisher needs access to private
   ACR. Authentication alone does not provide this connectivity.
3. **An approved image in ACR.** Application deployment consumes an existing
   `market-explorer@sha256:...` image. It never builds or pushes that image.

A laptop on ordinary internet access is therefore not sufficient for the full
Azure path. Use a reviewed VPN/peered-network/operator-host arrangement. Those
connections and the private image publishing workflow are not automatically
established by this application module. Do not disable private access to get
past a failed command.

The separately owned backend module requires an existing reviewed subnet/VNet,
a backend owner, and the inputs below:

| Backend input | Meaning |
| --- | --- |
| `subscription_id`, `tenant_id`, `location` | Approved backend scope; the application controller currently uses its selected tenant/subscription for backend access too. |
| `storage_account_name` | Globally unique approved account name. |
| `state_operator_object_id` | Identity receiving Blob data access. |
| `backend_subnet_id` | Existing subnet for the private Blob endpoint. |
| `backend_virtual_network_id` | Existing VNet for the private DNS link. |

The module creates `bluecrest-state-backend`, an Entra-only private ZRS storage
account, `tfstate` container, private endpoint/DNS, versioning and seven-day soft
deletion. Its resources have deletion protection. Bootstrap has its own state,
review and cost scope; it is not an extra step hidden inside `azure-provision`.
Do not run a bootstrap apply with guessed network or identity IDs.

## 4. Prepare the tools and run offline checks

Complete the Python/uv setup in [Start here](START_HERE.md) first.
Azure deployment also runs browser smoke verification. Install the browser before
any paid step, even if you skipped local Kubernetes:

```sh
# Installs the test browser on your operator machine, not in AKS.
uv run --locked python -m playwright install chromium
```

On Linux, use `--with-deps chromium` if required OS libraries are absent. The
current Azure doctor checks tool versions but does not establish browser readiness.
The current Azure controller checks **exact versions**, not minimum versions:

| Tool | Current required version |
| --- | --- |
| Azure CLI, `az` | 2.74.0 |
| Azure Developer CLI, `azd` | 1.41.0 |
| Terraform | 1.17.3 |
| Helm | 3.19.0 |
| kubelogin | 0.2.22 |
| kubectl | Must run successfully; the repository's local installer supplies 1.35.0. |

A newer Azure CLI currently fails the exact-version check. Do not read this table
as general vendor compatibility advice or downgrade your global tools blindly:
use a dedicated toolchain, or change and validate the repository's version contract
as a separate code change. Automatic's future requirements are different.

```sh
# Install the repository's workspace-only Terraform binary.
# This downloads a checked archive; it does not authenticate or provision.
bash scripts/install-terraform.sh

# Make workspace-local tools visible to commands run directly in this terminal.
export PATH="$PWD/.local/bin:$PATH"

# Checks executable versions only. No Azure login is needed.
make azure-doctor AZURE_ENV=prod

# Validates Terraform schemas/mocked plans and renders all three chart selections.
# Downloads may be needed; this makes no authenticated Azure plan.
make azure-validate AZURE_ENV=prod

# Adds the existing Checkov security scan. Its unresolved findings return nonzero.
bash scripts/validate-terraform.sh prod
```

Do not mistake a successful `azure-validate` for a successful security scan:
they are different commands. The recorded scan still has **14 failed checks**.
See [retained findings](#retained-iac-findings-and-closure-requirements) before any
paid use. Nothing in this guide clears those findings.

## 5. Set private configuration in your terminal

The controller reads **exported process environment variables**. It does not
automatically load an `.env` file or read azd's stored values.

For convenience, create `.local/azure/prod/operator.env` in VS Code, with the
following content after replacing every placeholder. This is a local operator
file, not a new committed repository template. It must contain only configuration
you have reviewed.

```sh
# One selected environment; the resource-group name must match it exactly.
export AZURE_ENV_NAME='prod'
export AZURE_RESOURCE_GROUP='bluecrest-prod'

# Canonical UUIDs from the approved Azure tenant/subscription.
export AZURE_TENANT_ID='<tenant-uuid>'
export AZURE_SUBSCRIPTION_ID='<subscription-uuid>'

# Choose an approved region and an exact supported regional Kubernetes patch.
export AZURE_LOCATION='<approved-region>'
export AZURE_KUBERNETES_VERSION='<supported-major.minor.patch>'

# The registry name becomes bcprod + this lowercase alphanumeric suffix.
# The suffix must be 4–10 characters and give a globally available registry name.
export TF_VAR_name_suffix='<reviewed-suffix>'

# JSON array of reviewed Microsoft Entra group object IDs.
export TF_VAR_operator_group_ids='["<operator-group-object-id>"]'

# Existing private state backend, reachable from the operator's network.
export RS_STORAGE_ACCOUNT='<existing-state-storage-account>'
export RS_CONTAINER_NAME='tfstate'
export RS_RESOURCE_GROUP='bluecrest-state-backend'
```

Then load it in the same terminal where you will run Make:

```sh
# Restrict access to your local configuration and source only your reviewed file.
chmod 600 .local/azure/prod/operator.env
source .local/azure/prod/operator.env
```

Do not put permanent cloud-mutation opt-ins or reviewed-plan approvals into this
file. Later examples scope them to a single command.

Authenticate both CLIs and initialise the named azd metadata once:

```sh
# Azure CLI supplies credentials used by the controller and Terraform.
az login --tenant "$AZURE_TENANT_ID"

# azd authentication is separate in the current supported setup.
azd auth login --tenant-id "$AZURE_TENANT_ID"

# Run once if this named local environment does not already exist.
# This creates local azd metadata, not an AKS cluster.
azd env new prod --location "$AZURE_LOCATION" --subscription "$AZURE_SUBSCRIPTION_ID"
```

The commands use explicit environment/subscription arguments; no global
`az account set` or Kubernetes context change is required. An operator may
deliberately configure azd to use Azure CLI authentication instead; this repository
does not change that global setting. See Microsoft's
[azd Terraform authentication guidance](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/use-terraform-for-azd).

## 6. Create and inspect the infrastructure plan

This is authenticated planning. It reads Azure/backend state and can acquire a
state lock, but does not apply the proposed application infrastructure changes.

```sh
# Checks scope, configuration, regional version/SKU/quota, then saves a plan.
make azure-plan AZURE_ENV=prod

# Inspect the actual saved plan using the controller's isolated provider cache.
TF_DATA_DIR="$PWD/.local/azure/prod/terraform-data" \
  terraform -chdir=infra/terraform show \
  "$PWD/.local/azure/prod/provision.tfplan"
```

The result prints `plan_digest`. The private plan and review record are stored
under `.local/azure/prod/`. Read the actual creates/updates/deletes, resource
scope, permissions, connectivity and costs. Do not commit a plan or paste its
complete contents into public evidence: plans can contain sensitive material.

The approval binds the plan bytes, selected environment, configuration, backend
and Terraform implementation. It expires after one hour. A source/configuration
change or stale remote state requires a new plan and review.

The controller also checks ownership independently of approval. Imported foreign
resources, mismatched groups, unknown managed addresses or unreviewed resource
types are refused. Existing Bicep-owned resources need an explicit import/state
migration; they are not automatically adopted.

## 7. Provision the approved AKS infrastructure

**This step creates or changes paid Azure resources.** Use it only after the
specific scope, cost and unresolved-policy decisions have been reviewed.
The local flags below express the operator's decision; they are not an enterprise
approval service.

```sh
# Replace this with the digest of the exact plan you have just reviewed.
# The opt-in and approval apply to this command only.
BLUECREST_ENABLE_AZURE=1 \
BLUECREST_AZURE_REVIEWED_PLAN='<reviewed-plan-sha256>' \
  make azure-provision AZURE_ENV=prod
```

Provision applies exactly the saved binary, consumes its review record and writes
the resulting resource names to the named azd environment. Its successful result
says infrastructure was applied and **deployment is still unverified**.

### Load the generated outputs before the next Make command

A child process cannot export variables back into your terminal.
`azure-provision` stores outputs in azd, but a later `make azure-deploy` still
needs them in its own exported environment.

```sh
# Read only the five required outputs from the explicitly selected azd environment.
# An error returns immediately from the command group before any deployment.
{
  AZURE_RESOURCE_GROUP="$(azd env get-value AZURE_RESOURCE_GROUP --environment prod)" &&
  AZURE_AKS_NAME="$(azd env get-value AZURE_AKS_NAME --environment prod)" &&
  AZURE_CLUSTER_RESOURCE_ID="$(azd env get-value AZURE_CLUSTER_RESOURCE_ID --environment prod)" &&
  AZURE_CONTAINER_REGISTRY_NAME="$(azd env get-value AZURE_CONTAINER_REGISTRY_NAME --environment prod)" &&
  AZURE_CONTAINER_REGISTRY_ENDPOINT="$(azd env get-value AZURE_CONTAINER_REGISTRY_ENDPOINT --environment prod)" &&
  export AZURE_RESOURCE_GROUP AZURE_AKS_NAME AZURE_CLUSTER_RESOURCE_ID \
    AZURE_CONTAINER_REGISTRY_NAME AZURE_CONTAINER_REGISTRY_ENDPOINT
} && make azure-check AZURE_ENV=prod
# The final check runs only if every output was read successfully.
# It is a read-only Azure resource identity check, not a deployment.
```

Inspect any failed output command and stop before continuing. Do not use a
blank or guessed output. The azd values and shell environment are separate stores;
[Microsoft's environment FAQ](https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/environment-variables-faq)
explains this distinction.

## 8. Supply the image, then deploy the application

ACR is Azure Container Registry: it stores the built container image.
The current deployment controller expects the reviewed image to be present
already. A registry created by Terraform starts without this application image.

Use your separately approved private-network build/publish process to place
the tested `market-explorer` image in that registry and obtain its digest.
That publishing process is a prerequisite, not a function of
`make azure-deploy`. Azure credentials alone do not make a public GitHub runner
able to reach private ACR.

```sh
# Paste the complete promoted image reference for the selected registry.
# DIGEST means 64 lowercase hexadecimal characters, not a tag such as latest.
export BLUECREST_IMAGE_DIGEST='<selected-registry>.azurecr.io/market-explorer@sha256:<digest>'

# The controller refuses a dirty Git tree. Review/commit source first.
git status --short

# Installs monitoring, then the existing shared application chart by digest.
# This command also runs the Azure verification described in the next section.
BLUECREST_ENABLE_AZURE=1 make azure-deploy AZURE_ENV=prod
```

The controller obtains Entra credentials in `.local/azure/prod/kubeconfig`,
with context `bluecrest-prod`; it never uses `--admin`. It verifies the ARM
resource, private TLS endpoint, `kube-system` UID and owned application namespace.
It then generates `target-registry.json` from observed identities. **Do not invent
or manually copy cluster/namespace UIDs into that file to bypass an error.**

Deployment installs the pinned `kube-prometheus-stack` chart and the
`market-explorer` chart. Monitoring/gateway credentials are generated into
private local files; temporary Secret manifests are removed after use. Terraform
does not receive those credentials. Streamlit and investigation Pods receive no
Kubernetes API token.

### What is running, and how the pieces connect

```mermaid
flowchart TD
  O["Operator with private network access"] -->|kubectl port-forward| API["Private AKS API"]
  API -. tunnel to selected Pod .-> APP["Streamlit application"]
  V["Acceptance Jobs"] -->|Service traffic checks| S["Application Service"]
  R["Private ACR"] -->|Image pull by kubelet identity| K["AKS worker node"]
  subgraph AKS["Selected AKS environment"]
    K --> APP
    S --> APP
    APP --> MCP["Operations MCP and bounded agent"]
    MCP --> G["Authenticated operations gateway"]
    G -->|Scoped observations| API
    G -->|Named queries| P["Prometheus"]
    P -->|Scrapes| APP
    P -->|Scrapes| G
    GF["Grafana"] -->|Queries| P
  end
```

The Kubernetes API manages resources and returns observations; Prometheus stores
metric samples. Grafana visualises those samples. The gateway enforces which
workloads and queries an agent may inspect. An application screenshot alone does
not demonstrate those permissions or a successful scrape.
The browser port-forward travels through the API server to a selected Pod;
separate acceptance Jobs verify the Service dataplane. A working tunnel does not
substitute for that Service-traffic evidence.

## 9. Verify and open the application

```sh
# Re-run acceptance after deployment when required.
# It creates and deletes short-lived test Jobs, so mutation opt-in is required.
BLUECREST_ENABLE_AZURE=1 make azure-verify AZURE_ENV=prod

# Prints the exact access command; it does not start port-forwarding itself.
make azure-access AZURE_ENV=prod

# Run the printed command in a separate terminal and leave it open.
kubectl --kubeconfig .local/azure/prod/kubeconfig \
  --context bluecrest-prod -n bluecrest \
  port-forward --address 127.0.0.1 service/market-explorer 18501:8501
```

Open **http://127.0.0.1:18501**. Press **Ctrl+C** in the forwarding terminal when
finished. Closing the browser or port-forward does not stop the paid AKS resources.

Verification checks updated/available replicas and the intended registry digest.
Finite acceptance Jobs test actual Service HTTP, an authenticated gateway
observation, and fresh application/gateway Prometheus samples. Browser smoke
checks then exercise the dashboard. Reports are written under
`.local/azure/prod/`, including `deploy.json` and `verify.json`.

Those positive checks do not establish denied network paths or every enterprise
control. A failed result is not replaced with recorded healthy data.
`azure-check` is the read-only alternative when you only need resource identity;
`azure-verify` is not read-only.

## 10. Tear down only the selected application environment

Teardown has a different saved plan and approval. It retains the shared state
backend and its existing network.

```sh
# Authenticated planning only; inspect the intended deletions.
make azure-plan-down AZURE_ENV=prod

TF_DATA_DIR="$PWD/.local/azure/prod/terraform-data" \
  terraform -chdir=infra/terraform show \
  "$PWD/.local/azure/prod/destroy.tfplan"

# Run only after reviewing this destroy plan. This deletes paid app resources.
# Prod has an additional explicit confirmation; use the destroy plan's digest.
BLUECREST_ENABLE_AZURE=1 \
BLUECREST_AZURE_REVIEWED_PLAN='<reviewed-destroy-plan-sha256>' \
BLUECREST_AZURE_DELETE_ENV=prod \
BLUECREST_AZURE_PROD_REVIEW=destroy-reviewed-prod \
  make azure-down AZURE_ENV=prod
```

For dev/uat, use that selected environment and matching delete confirmation;
the prod-specific confirmation is not required. No group is deleted outside
Terraform, and the backend-bootstrap stack is not destroyed. An absent resource
group alone does not prove Terraform state is clean.

## 11. Diagnose the common stopping points

| Message or symptom | What it means | Next step |
| --- | --- | --- |
| `Unsupported az` or another tool | Exact pinned tool version was not found. | Use the verified toolchain or review/update the code contract; a newer version is not currently accepted automatically. |
| `Missing configuration` | Required variables are not exported in this terminal. | Load your trusted operator file and, after provisioning, reload the five named azd outputs. |
| `Explicit environment conflicts` | `AZURE_ENV_NAME` differs from `AZURE_ENV=`. | Select one environment consistently. |
| Private DNS timeout / unreachable API or Blob endpoint | Missing route, DNS or network permission. | Resolve the approved private network path; do not bypass TLS or open firewalls. |
| `Exact unexpired reviewed plan...` | Approval, source, input or plan no longer matches. | Generate and review a new plan; do not edit approval records. |
| Resource ownership / namespace mismatch | The observed resource is not proven to belong to this environment. | Inspect scope and migration history; never relabel/adopt an unknown resource to pass the guard. |
| `Explicit immutable promoted registry image digest required` | No valid image reference from the selected registry is supplied. | Complete the approved image publishing step and export the actual digest. |
| ACR image pull failure | Image presence, private connectivity or kubelet pull permission is wrong. | Inspect the actual digest, private DNS/routes and kubelet `AcrPull` role independently. |
| Deploy asks for committed source | The repository has uncommitted changes. | Review and commit the intended source; do not discard work to pass the check. |
| Checkov exits 1 | Existing unresolved infrastructure controls remain. | Read the findings and resolve their configuration/policy decisions; do not add blanket exclusions. |
| Browser smoke fails | Browser dependency, app health or page behaviour failed. | Install the documented Playwright browser, inspect the selected environment report and verify the actual app. |

## 12. Evidence, capacity and costs

The recorded implementation checks include Terraform formatting, backend-disabled
schema validation, three targeted provider-mocked plans and 53 Python
controller/chart checks. They do not establish real quota, role grants, image
pulls, routing, Cilium denials or a running Azure application. Read
[REPORT.md](../REPORT.md) for the exact tested revisions.

The native mocked plans target AKS/ACR/VNet resources because the mock does not
synthesise the kubelet identity used by the image-pull assignment. Full
AcrPull/private endpoint/DNS/NSG plans still need authenticated planning.
Regional preflight checks stable patch availability, Dsv5 SKU restrictions and
regional/family vCPU quota. It requires four free cores for the two-core node
and one upgrade surge; this is an observation, not a capacity reservation.

Premium ACR, private endpoints, the node, storage and monitoring incur costs.
A single node must also fit system components, Azure Policy, monitoring and the
application. Validate actual capacity before provisioning; an offline render
does not prove the scheduler can place all Pods.

The recorded Checkov result after the zone-flag correction was **83 passed,
14 failed, 0 skipped, exit 1**. Its [saved evidence](evidence/azure-sre/iac-zone-review.json)
is historical verification, not a new scan from reading this guide.
AKS Automatic, kagent and managed enterprise-agent services are separate planned
integrations; none is enabled by the commands above.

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

