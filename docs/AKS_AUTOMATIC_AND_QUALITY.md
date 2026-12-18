# AKS Automatic, quality gates and a bounded feature plan

**Status: Codex implementation addendum. AKS Automatic is optional proposed work,
not an implemented or provisioned profile.** Infrastructure guidance refreshed
on 18 December 2026 against source `a202ce0` after the Terraform migration.
For current operating commands use [Start here](START_HERE.md) and [AZURE.md](AZURE.md).
This is an implementation proposal, not a working Automatic startup guide.
The older verification baseline below remains historical. Read the current worktree and
[REPORT.md](../REPORT.md) before editing; preserve later and concurrent changes.
This extends [AGENT_LIFECYCLE_REQUEST.md](AGENT_LIFECYCLE_REQUEST.md) and the
[production roadmap](PRODUCTION_ROADMAP.md), without replacing their contracts.

## 1. Start from the actual verified baseline

The project has progressed beyond the earlier deployment blocker and initial
252-test baseline. Before consolidation, the inspected lifecycle implementation
recorded **405 collected pytest tests** and 29 overlapping catalogue cases at
`1bea410`. Required [Checks at final source174ba42](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50098662516)
also passed all 11 jobs, while the [full profile at1bea410](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50095179621)
passed monitoring, RBAC/network, worker/cancellation and incident recovery. Current
consolidation checks and release1.0.1 are recorded in REPORT and their exact-commit
Actions runs. The catalogue and full suite overlap; do not add their counts.

The Mac's unsupported Podman shim remains a **local** blocker; it does not negate
successful execution on the supported hosted runner. Conversely, those local-kind
results do not prove an Azure deployment. Cloud operations remain explicitly gated
and unexecuted in the inspected report. Re-run relevant gates for new executable
changes; do not reuse an older success as evidence for an untested feature.

## 2. Decision: one optional cloud profile, one deployment owner

Use this ownership chain:

**Azure CLI authentication/preflight → guarded controller and azd hooks →
Terraform infrastructure → existing Helm application release → verification.**

| Target | Intended use | Boundary |
| --- | --- | --- |
| Local kind | Default reviewer and ordinary CI path | No Azure subscription or paid model required |
| Existing standard AKS profile | Optional explicit sandbox | Keep existing contracts; hardening remains necessary |
| Proposed AKS Automatic profile | Optional managed-cluster comparison | Same application chart; separate explicit cloud selection and spend authorisation |

Do not add a competing imperative cluster creator beside Terraform. Keep one set of
application manifests with small environment values. Do not provision both Azure
profiles merely to demonstrate choice. Use a new owned sandbox for Automatic;
do not convert a company environment or depend on preview migration functionality.

Microsoft documents Automatic's managed node operations, Azure RBAC, workload
identity/OIDC, Cilium networking and automatic upgrade defaults. These can reduce
platform work for a small team, but some preconfigured settings are not adjustable.
The application still owns correctness, identity scopes, dependency behaviour and
availability. Infrastructure SLAs are not the dashboard's SLOs. See the
[official comparison](https://learn.microsoft.com/en-us/azure/aks/intro-aks-automatic).

## 3. Required Automatic adaptation

### Tooling, resource contract and access

- [ ] Add a strict profile selection that preserves local defaults and rejects
  unknown values. Keep missing cloud opt-in a failure before cloud mutation.
- [ ] Update the Automatic preflight: the current repository checks Azure CLI
  2.74.0, while the current
  [Automatic quickstart](https://learn.microsoft.com/en-us/azure/aks/automatic/quick-automatic-managed-network)
  requires **2.86.0 or later**. Test parsed versions, unsupported versions and
  absent binaries. Choose and record a tested toolchain; do not silently upgrade
  the reviewer's global installation.
- [ ] Implement Automatic through a supported Terraform resource and validate
  its actual schema. The [private-network Terraform quickstart](https://learn.microsoft.com/en-us/azure/aks/automatic/quick-automatic-private-custom-network)
  specifies `azurerm_kubernetes_automatic_cluster` with AzureRM 4.81 or later,
  while the current repository pins 4.78.0. Select and test a compatible provider,
  update locks and check existing standard plans for unintended changes. Automatic
  is not a `sku_tier = "Automatic"` switch on the existing ordinary cluster.
  Preserve the controller's outputs and implement the required identity, subnet
  and network contracts; do not retain incompatible manual pool settings.
- [ ] Preserve the current controller's Entra/RBAC authentication, dedicated
  kubeconfig and explicit resource identity for the new profile. Separate Azure
  provisioning rights, Kubernetes access, workload identity and application
  authorisation. Never add local-admin fallback when the intended identity fails.

Automatic is GA in documented regions including UK South and UK West. Check the
selected subscription, region, quota and Kubernetes version at deployment time.
Windows nodes and some extensions are unsupported; this does not prohibit ordinary
Python AI workloads. Follow current routing defaults rather than assuming managed
NGINX: new AKS 1.36 Automatic clusters use Gateway API application routing.

### Networking, policy and workloads

- [ ] Retain Cilium for Automatic; the local Calico installer belongs to kind.
  Verify actual allowed and denied traffic for the Azure profile. A rendered
  NetworkPolicy is insufficient evidence of effective isolation.
- [ ] Make the chart conform to Automatic admission policy. Its
  [Deployment Safeguards](https://learn.microsoft.com/en-us/azure/aks/deployment-safeguards)
  enforce baseline Pod Security and may mutate requests/limits. Current documented
  minimums include **100m CPU and 100Mi memory**. The existing 50m gateway request
  needs an intentional cloud value if the gateway is enabled. Inspect admitted
  Pod resources as well as rendered YAML; do not bypass policy to preserve a number.
- [ ] Keep the tested single Streamlit replica. Node auto-provisioning supplies
  capacity for pending Pods; it does not make in-process sessions safe to scale.
  Autoscaling availability is not a reason to add an HPA without application work.
- [ ] Preserve restricted service accounts, token-mount decisions, non-root
  execution, seccomp, dropped capabilities, probes and writable-path limits.
  Gateway seccomp and selected browser artifacts are implemented; preserve their
  regression checks and verify any further change against its actual commit.
- [ ] Keep hosted-model egress separately designed and opt-in. Neither Automatic
  nor workload identity decides which incident fields may leave the network.

### Monitoring and cost

- [ ] Choose one cloud monitoring path. Do not blindly install a duplicate full
  Prometheus stack or exempt privileged exporters from admission checks. Reuse
  local Prometheus for kind; evaluate managed Azure monitoring for the cloud.
- [ ] If managed Prometheus is selected, implement its authentication/query
  adapter and tests. A different URL alone does not make the existing local HTTP
  client compatible. Preserve named queries, scope and unavailable-data semantics.
- [ ] Record an estimate for the chosen region and resources before provisioning.
  The [current pricing page](https://azure.microsoft.com/en-us/pricing/details/kubernetes-service/)
  lists an Automatic hosted component, compute and additional charges. Automatic
  is not free. Include networking, storage and telemetry; budget alerts do not
  enforce a hard spending ceiling. Preserve owned-resource cleanup.

## 4. Test coverage: retain evidence and fill specific gaps

| Layer | Existing evidence at the inspected baseline | Required addition |
| --- | --- | --- |
| Unit and contract tests | Pure analytics, validation, budgets, parsers and controller contracts within pytest | Profile parsing, resource compatibility, identity selection and failure-before-dispatch cases |
| Regression suite | 405 tests at the pre-consolidation lifecycle revision; current results in REPORT | Run the suite after executable changes; add a reproducer for each fixed defect |
| SDK/MCP integration | Real SDK with controlled HTTP transport; actual MCP subprocess lifecycle | New adapter/manifest/memory/judge contracts as lifecycle features are implemented |
| UI smoke | Standalone and deployed application/browser checks | Preserve charts, CSV, navigation and truthful unavailable states; verify approved artifact fields |
| Kubernetes acceptance | Required app-kind checks and earlier full-profile success | New profile renders; approved cloud smoke and denials remain separate future evidence |
| Static/security gates | Formatting, types, YAML/actions, schemas, secret history scan and locked dependency audit | Exact-image OS/package scan, SBOM and downloaded-tool integrity |
| Agent evaluations | 29 overlapping offline catalogue cases including lifecycle contracts | Preserve executed adapter/release/memory/optimiser cases; live-model calibration stays separate and opt-in |

Do not create a second independent evaluation catalogue or relabel mocked Azure
responses as cloud acceptance. Use the existing required-result gate. Missing
reports, invalid provenance, unexpected skips and failed prerequisites must fail.
Branch/ruleset enforcement was not established: an access-denied API response is
not evidence that protections are configured. Confirm repository rules separately.

### Offline acceptance for the new profile

1. Selecting local performs no Azure command; missing mutation opt-in prevents
   provision/deploy/delete even when credentials exist.
2. Unknown profile, unsupported CLI, wrong subscription/resource ownership and
   malformed outputs fail with bounded errors before dependent work.
3. Command tests capture argument lists and prove dedicated kubeconfig/context,
   intended authentication, no admin fallback and no secret-bearing diagnostics.
4. Both Terraform profiles validate and produce checked resource/plan contracts
   with required outputs. Provider-mocked checks remain separate from an
   authenticated Azure plan and live deployment. Rendered Helm profile
   tests assert probes, token mounts, security contexts, resource requests and
   profile-specific observability/network settings.
5. Source/version mismatches cannot pass artifact verification. Interrupted
   commands retain nonzero outcomes and clean up only owned subprocesses/resources.
6. Tests require no Azure account, external cluster or paid model. Actual cloud
   provisioning and smoke remain an explicitly authorised, separate stage.

Approved live acceptance must inspect actual SKU/hosted configuration, admitted
workloads, identity grants, image identity, rollout and real Service traffic. Run
browser smoke and denial checks from the intended identities/network. Record
cleanup. API-server port forwarding alone does not establish Service dataplane
connectivity or private-network isolation.

## 5. Supply-chain improvements with limited scope

- [ ] Scan the **exact image already built and tested**, identified by digest or
  immutable image identity. Add OS/package vulnerability scanning and an SBOM;
  do not build a second potentially different image just to scan it.
- [ ] Pin scanner versions, preserve scan failures and document the severity/
  exception policy. A scanner outage is not a clean scan. Attach sanitised reports
  to that image/commit, alongside existing source and dependency checks.
- [ ] Verify downloaded CLI archives against reviewed checksums or signed release
  metadata. HTTPS transport alone does not establish the intended binary identity.
- [ ] Pin base-image digests and define a reviewed update process. A permanent
  digest without maintenance retains known vulnerabilities; blindly tracking a
  mutable tag loses reproducibility.
- [ ] For eventual Azure CI, prefer tested federated Entra/OIDC credentials with
  narrowly scoped roles over committed secrets or long-lived client secrets.
  Do not expose deployment credentials to untrusted pull-request code.

## 6. Feature richness: at most three visible increments

Existing data-quality/provenance views, comparisons, monitoring and incident
demonstrations already provide depth. Consolidate them before adding another page.
For this increment, choose **no more than three application-visible additions**:

| Addition | Why it helps | Keep it small |
| --- | --- | --- |
| Reviewer evidence panel/download | Shows what actually ran, against which source/image, with current/historical/unavailable states | Reuse report models; export an allowlisted summary, never the whole local directory or raw DOM/logs |
| Image security/SBOM summary | Connects delivery evidence to the deployed artifact | Display scanner outcome and artifact identity; avoid inventing a broad security score |
| Drawdown or rolling-volatility chart | Demonstrates useful market analysis with understandable mathematics | Reuse pure analytics and hand fixtures; explain window/annualisation conventions and insufficient samples |

Add one worked input/output example and meaningful tests per new behaviour. Do not
introduce Kafka, a vector database, a service mesh, another agent framework or a
workflow engine without a requirement the current components cannot satisfy.
An export button or clearer evidence panel is often more valuable than another
service requiring deployment, authentication and maintenance.

Use coherent `feat: description` commits, update the existing documents in place,
and preserve comprehensive learning comments where the logic is unfamiliar.
Finish with implemented behaviour, exact checks and source identities, remaining
blockers and the next justified increment. “Best practice” must map to an actual
control and its evidence; it is not a blanket production-readiness claim.

