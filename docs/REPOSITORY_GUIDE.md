# Repository guide: folders, code and how the pieces connect

Start with [START_HERE.md](START_HERE.md) to run the application. Use this guide
beside VS Code to understand what you are opening, and use [AZURE.md](AZURE.md)
when you are ready to prepare a cloud deployment.

**Run the documented commands from the repository root**: the folder containing
`Makefile`, `pyproject.toml`, `Dockerfile` and `azure.yaml`. In VS Code, open the
whole `bluecrest-market-data-explorer` folder, then open its integrated terminal.
You can browse a source folder in the Explorer without changing the terminal's
working directory. Do not `cd src/market_explorer` to launch Streamlit: the
application's default dataset and asset paths are relative to the repository root.

This map was checked against source revision `a202ce0`. It explains implemented
code and configuration; the latest executed deployment evidence is in
[REPORT.md](../REPORT.md). The named company and synthetic desks are demonstration
context, not access to BlueCrest's infrastructure.

## 1. Pick the task before picking a folder

| What you want to do | Open this first | Where to run commands |
| --- | --- | --- |
| See the chart on your laptop | [START_HERE.md](START_HERE.md), then [app.py](../src/market_explorer/app.py) | Repository root |
| Start a local Kubernetes demonstration | [START_HERE.md](START_HERE.md), then [REVIEWER_ENVIRONMENT.md](REVIEWER_ENVIRONMENT.md) | Repository root; `make demo-up` delegates to the controller |
| Start local monitoring and investigate a workload | [OBSERVABILITY.md](OBSERVABILITY.md), then [INVESTIGATION_JOB.md](INVESTIGATION_JOB.md) | Repository root; use the full local profile |
| Prepare a private AKS deployment | [AZURE.md](AZURE.md) | Repository root; `make azure-...` invokes the environment-aware controller |
| Understand a calculation or change a chart | [analytics.py](../src/market_explorer/analytics.py), [charts.py](../src/market_explorer/charts.py) | Edit files in VS Code; run the relevant checks from root |
| Understand or change agent behaviour | [AGENT_INVENTORY.md](AGENT_INVENTORY.md), then the runtime files below | Root; read release/versioning guidance before changing implementation bytes |
| Check what actually passed | [REPORT.md](../REPORT.md), [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md), GitHub Actions | Read the report's source revision and evidence type |
| Explain the design at interview | This guide, [ARCHITECTURE.md](ARCHITECTURE.md), [INTERVIEW_DEFENCE.md](INTERVIEW_DEFENCE.md) | No environment needs to be running |

The basic app does not need Kubernetes, Azure credentials or a paid model.
Kubernetes/Performance pages need the relevant running gateway and monitoring
components to show observations. An unavailable reading is an honest missing
dependency, not a reason to substitute invented healthy data.

## 2. Folder map

### Application and data

| Path | What lives here | Open it when… |
| --- | --- | --- |
| [src/market_explorer/](../src/market_explorer/) | The Python package: Streamlit UI, calculations, agents, gateway and evaluation code | You want to understand or change runtime behaviour |
| [data/demo.csv](../data/demo.csv) | The bundled fictional daily prices loaded by default | You want to inspect the exact input to the charts |
| [assets/branding/](../assets/branding/) | Local image assets used by the application | You need to inspect or change the displayed logo |
| [.streamlit/config.toml](../.streamlit/config.toml) | Streamlit's shared application configuration/theme | You need to understand theme settings |
| [pyproject.toml](../pyproject.toml) and [uv.lock](../uv.lock) | Python requirements and the resolved dependency versions | You need to install dependencies or review a dependency change |
| [Dockerfile](../Dockerfile) | The recipe for packaging the Python application and its assets into an image | You need to understand container startup, installed dependencies or the runtime user |

`uv` manages the project's Python environment and dependencies. `uv sync --locked`
installs according to the existing lockfile; it is not a deployment command.
`uv run ...` runs a command inside that project environment.

### Infrastructure and operator commands

| Path | What lives here | Open it when… |
| --- | --- | --- |
| [Makefile](../Makefile) | Short command names such as `demo-up`, `demo-verify` and `azure-plan` | You want to see which controller a command invokes |
| [scripts/demo.py](../scripts/demo.py) | The local lifecycle controller: prerequisites, owned kind cluster, image build/load, Helm install, verification, access and cleanup | A local command fails or you want to understand its sequence |
| [scripts/azure.py](../scripts/azure.py) | Environment-specific Azure lifecycle, reviewed-plan controls, deployment, verification and access | You need to understand what an Azure command will do |
| [infra/kind/cluster.yaml](../infra/kind/cluster.yaml) | Configuration for the local Kubernetes cluster | You need to inspect the local cluster shape |
| [infra/helm/market-explorer/](../infra/helm/market-explorer/) | The shared application Helm chart, values and Kubernetes templates | You need to inspect Deployments, Services, identities, probes, resources or network policies |
| [infra/monitoring/](../infra/monitoring/) | Prometheus/Grafana configuration, alert rules, dashboards and checks | You want to change a metric dashboard or an alert |
| [infra/rbac/](../infra/rbac/) | Additional narrowly scoped Kubernetes access definitions | You need to understand diagnostics or Lens permissions |
| [infra/terraform/](../infra/terraform/) | The active Azure infrastructure definition; environment values, reusable platform module and backend bootstrap | You want to understand AKS, ACR, networks and state separation |
| [infra/azure/](../infra/azure/) | Inactive Bicep infrastructure references **and** still-used Azure Helm values/schema | You are following a specific reference from the current Azure controller; do not treat the whole folder as unused |
| [azure.yaml](../azure.yaml) | Azure Developer CLI metadata and hooks selecting Terraform | You want to see how `azd` is connected to the guarded controller |
| `.local/` and `.azure/` | Generated local evidence, tools, dedicated configuration and environment material | You are inspecting your own run; these are not templates to copy into Git |

**kind** creates Kubernetes nodes as containers on a supported local Docker
runtime. It is how the cluster demonstration avoids requiring Azure.

**Helm** takes templates plus values and installs a named application release into
a cluster. Terraform creates the Azure infrastructure; Helm installs the
application onto it. Changing a Python file does not itself rebuild an image or
update a running Pod.

**Terraform state** records which cloud resources a configuration manages. The
dev/uat/prod files express separate environments, not three namespaces pretending
to be separate clusters. The controller selects one environment at a time.

**azd**, the Azure Developer CLI, reads `azure.yaml` and runs configured lifecycle
hooks. In this repository, use the documented `make azure-...` route. Direct
`azd up`/`azd provision` is not the supported shortcut because it bypasses the
controller's reviewed saved-plan sequence.

### Tests, agent instructions and documentation

| Path | What lives here | Open it when… |
| --- | --- | --- |
| [tests/](../tests/) | Python behavioural, protocol, deployment-contract and regression checks | You want examples of an expected result or a rejected operation |
| [evals/](../evals/) | Evaluation catalogue, required cases, fixtures and saved reports | You want to assess an agent against explicit correctness/safety criteria |
| [.github/workflows/](../.github/workflows/) | GitHub Actions definitions for automated checks and optional workflows | You want to understand a failing CI job |
| [AGENTS.md](../AGENTS.md), nested AGENTS files and [.agents/skills/](../.agents/skills/) | Instructions and repeatable procedures for coding assistants | You are asking Codex or another development agent to modify the project |
| [mcp.json](../mcp.json), [configs/mcp/](../configs/mcp/) | MCP client configuration and optional operator-tool examples | You are connecting development tools; first read [MCP_SETUP.md](MCP_SETUP.md) |
| [src/market_explorer/resources/](../src/market_explorer/resources/) | Packaged runtime prompts, schemas, policies, rubrics and versioned agent releases | You need to understand the exact configuration a running agent verifies |
| [docs/](./) | Operator guides, explanations, diagrams and design decisions | You need the reasoning or a runbook |
| [REPORT.md](../REPORT.md) and [AI_USAGE.md](../AI_USAGE.md) | Executed results/limitations, and disclosure of AI-assisted development | You want evidence and provenance rather than a feature wish list |

A file with `REQUEST` in its name is a build brief, not a current startup manual.
Use START_HERE and AZURE for operating instructions. Old saved evaluation reports
remain historical evidence for their recorded source revision.

## 3. Follow the CSV into the chart

The data path is deliberately shared: the chart and market tools use the same
validation and calculation modules.

```mermaid
flowchart TD
    CSV["data/demo.csv or trusted MARKET_DATA_PATH"] --> Load["data.py: read and validate bytes"]
    Load -->|invalid| Reject["Stop with a validation error"]
    Load -->|valid| Snapshot["Snapshot: sorted rows and content hash"]
    Snapshot --> Select["app.py: selected symbols and dates"]
    Select --> Calc["market_service.py and analytics.py"]
    Select --> Chart["charts.py: Plotly figures"]
    Calc --> UI["Streamlit: metrics, charts and provenance"]
    Chart --> UI
```

In words: **CSV bytes → validation → sorted snapshot → selection → calculations
and chart generation → browser**.

1. [startup.py](../src/market_explorer/startup.py) calls `load_dataset()`. With
   `--serve`, it starts Streamlit only after that check succeeds. The container
   uses this entry point.
2. [data.py](../src/market_explorer/data.py) chooses `data/demo.csv` by default,
   or a trusted `MARKET_DATA_PATH` set by the operator. It checks the CSV's size,
   required columns, dates, numbers, symbols, currency and duplicate observations.
3. The loader returns a **Snapshot**: a table of sorted rows, a hash identifying
   the input bytes, the source path and the time it loaded the data. The required
   columns are `date,symbol,close,volume,currency`.
4. [app.py](../src/market_explorer/app.py) applies the user's instrument/date
   selection. Markets reruns read and hash the actual file again, so replacing a
   CSV is not silently hidden by an old cached dataset.
5. [market_service.py](../src/market_explorer/market_service.py) wraps
   [analytics.py](../src/market_explorer/analytics.py) with a bounded calculation
   cache. Dataset identity and selected inputs are part of the cache key; callers
   receive copies of results.
6. [charts.py](../src/market_explorer/charts.py) builds the Plotly figures displayed
   by Streamlit. Charts and authoritative numerical results are Python outputs,
   not numbers invented by a model.

The market MCP process loads its own trusted startup snapshot. That differs from
a Markets page rerun. [DATA_CONTRACT.md](DATA_CONTRACT.md) describes the accepted
data and the interpretation of dates, currency and missing observations.

## 4. Follow a question into an agent

There are two runtime capabilities: one asks about the market dataset; the other
investigates an approved Kubernetes workload. They are separate loops with
different tools. There is no deployed supervisor handing tasks between them.

```mermaid
flowchart TD
    Submit["Explicit user submission"] --> Scope["Validate scope and load the role release"]
    Scope --> Choice{"Configured provider mode"}
    Choice -->|default| Scripted["Scripted proposal"]
    Choice -->|explicit opt-in| Model["SDK model proposal"]
    Scripted --> Validate["Validate tool, arguments and budget"]
    Model --> Validate
    Validate --> Tool["Execute an approved MCP tool"]
    Tool --> Evidence["Check evidence and release approved fields"]
    Evidence -->|more work within limits| Choice
    Evidence -->|complete| Result["Validated answer with provenance"]
    Validate -->|invalid or exhausted| Stop["Explicit rejection or termination"]
```

**MCP**, the Model Context Protocol, is the structured interface through which an
agent discovers and calls named tools. It does not grant permissions by itself.
Our runtime MCP services communicate over **stdio**: a parent Python process
exchanges protocol messages with a child process.

For the market route, read [agent.py](../src/market_explorer/agent.py) →
[market_mcp.py](../src/market_explorer/market_mcp.py) →
[market_service.py](../src/market_explorer/market_service.py). The default scripted
provider exercises this loop without a paid model request.

For the operations route, read [ops_agent.py](../src/market_explorer/ops_agent.py) →
[ops_mcp.py](../src/market_explorer/ops_mcp.py) →
[ops_client.py](../src/market_explorer/ops_client.py). The client calls the separate
HTTP gateway shown below.

Prompts, output schemas and policies are checked by
[agent_release.py](../src/market_explorer/agent_release.py). If you change runtime
implementation, follow [AGENT_RELEASES.md](AGENT_RELEASES.md) rather than editing
an old immutable release manifest until it appears to pass.

## 5. Follow an investigation into Kubernetes

This topology applies when the gateway/monitoring profile is actually deployed.
Opening Streamlit alone does not create these services.

```mermaid
flowchart TD
    UI["Streamlit operations pages"] -->|status and metric views| Client["OpsClient"]
    UI -->|explicit investigation| Loop["Operations loop"]
    Job["Optional finite investigation Job"] --> Loop
    Loop --> MCP["Operations MCP"]
    MCP --> Client
    Client -->|authenticated HTTP| Gateway["Scoped operations gateway"]
    Gateway -->|restricted identity and ownership checks| API["Kubernetes API"]
    Gateway -->|named query templates| Prom["Prometheus"]
    AppMetrics["Application and gateway metrics"] -->|scraped samples| Prom
    ClusterMetrics["Cluster workload collectors"] -->|scraped samples| Prom
    Prom --> Grafana["Grafana dashboards"]
```

The gateway is [ops_gateway.py](../src/market_explorer/ops_gateway.py), a FastAPI
service. [ops_service.py](../src/market_explorer/ops_service.py) performs permitted
Kubernetes reads and approved Prometheus queries. [metric_catalogue.py](../src/market_explorer/metric_catalogue.py)
defines the finite metric catalogue.

The application and investigation worker do not receive Kubernetes API
credentials. Among these application components, the gateway holds the restricted
Kubernetes identity. It checks the configured target and actual workload
ownership; it does not trust a Pod name merely because the name looks familiar.
Monitoring components have their own collection identities.

Prometheus stores numerical time-series samples; Grafana visualises them.
Kubernetes events and bounded log reads come through the Kubernetes API, not from
Prometheus. A model cannot supply an arbitrary PromQL expression or arbitrary
`kubectl` command. The investigation produces evidence and proposals; recovery
is a separate operator action.

A chart/rendered network policy is configuration. Tests of actual allowed and
denied traffic establish whether the selected cluster enforces it. See
[OBSERVABILITY.md](OBSERVABILITY.md), [RUNBOOK.md](RUNBOOK.md) and
[INCIDENT_DEMO.md](INCIDENT_DEMO.md).

## 6. Understand the three run modes

| Mode | What runs | What it demonstrates | Start guide |
| --- | --- | --- | --- |
| Python on your laptop | Streamlit and its Python services/processes | CSV validation, charts, deterministic analysis and scripted market agent | [START_HERE](START_HERE.md) |
| Local kind, app or full profile | Containers in an owned local Kubernetes cluster; full adds gateway/monitoring and synthetic desks | Packaging, Kubernetes rollout, and the selected profile's operational checks | [START_HERE](START_HERE.md), [reviewer guide](REVIEWER_ENVIRONMENT.md) |
| Optional Azure environment | Terraform-defined private AKS/ACR/network resources, then the shared Helm chart | A separately verified cloud deployment, once prerequisites and approvals are satisfied | [AZURE](AZURE.md) |

**ACR**, Azure Container Registry, stores container images. **AKS**, Azure
Kubernetes Service, runs the containers. Creating a registry does not build or
publish an image, and creating a cluster does not deploy this application.

```mermaid
flowchart TD
    Source["Python, assets, CSV and Dockerfile"] --> Build["Build application image"]
    Build --> LocalImage["Load image into local kind"]
    Build -. separate publishing step required .-> Registry["Private ACR"]
    LocalCmd["make demo-up"] --> Kind["Owned local kind cluster"]
    LocalImage --> Kind
    AzureCmd["make azure-provision with reviewed plan"] --> TF["Terraform: selected Azure environment"]
    TF --> AKS["Private standard AKS"]
    TF --> Registry
    Chart["Shared Helm application chart"] --> Kind
    Chart -->|azure-deploy| AKS
    Registry -->|kubelet pulls exact image| AKS
```

The Azure image-publishing arrow is a required separate step, not a claim that an
ACR publishing workflow already exists. The Azure deployment controller consumes
a configured immutable image digest and does not rebuild it during deployment.
Private registry/cluster access also requires a working network route and DNS;
being signed into Azure is not enough. The Azure runbook describes these
prerequisites and separates preparation from cloud mutation.

The existing cloud module creates standard AKS. **AKS Automatic and kagent remain
planned integrations at the inspected revision**. They are not additional
services hidden somewhere in this diagram. [The platform assessment](SRE_AGENT_PLATFORM_OPTIONS.md)
and [Automatic design](AKS_AUTOMATIC_AND_QUALITY.md) describe their remaining work.

## 7. What GitHub Actions does

[checks.yml](../.github/workflows/checks.yml) runs on pushes, pull requests and
manual dispatch. Its jobs check Python/browser behaviour, YAML/workflows,
rendered resources/monitoring rules, SDK/MCP contracts, evaluation contracts,
Azure static configuration, source security and the local kind application
profile. A final result gate checks the required outcomes.

The workflow performs checks; it is not an automatic production deployment.
The optional [observability workflow](../.github/workflows/observability.yml)
and [live evaluation workflow](../.github/workflows/live-evaluation.yml) have
separate purposes and prerequisites. Inspect their actual runs before claiming
they passed. A check from a previous commit does not verify subsequent code.

For a failed CI run, first open the failed job and its command, then the matching
source or test. For a failed application feature, find its module in the reading
path below. Do not start by changing several infrastructure files at once.

## 8. Development agents versus application agents

| Item | Used while building the repository | Used by the running application |
| --- | --- | --- |
| Root/nested `AGENTS.md` | Instructions for coding assistants and reviewers | Not an agent runtime or security control |
| `.agents/skills/*/SKILL.md` | Repeatable procedures for development/verification | Not automatically executed on each user request |
| Operator MCP client examples | Optional tools for an authorised developer | Not automatically exposed to the application's model |
| `agent.py` / `ops_agent.py` | Code that developers edit and test | The actual market and operations loops |
| Packaged release/prompt/policy files | Reviewed and versioned by developers | Verified before the selected runtime performs dependent work |
| `investigation-job.yaml` | A Kubernetes template reviewed by developers | Runs the existing operations loop as a finite optional Job |
| kagent | Assessed as a future platform option | Not installed or integrated in this revision |

This distinction helps explain the design accurately: Codex can help build the
software without being the agent that investigates a workload at runtime.

## 9. Suggested code-reading order

Read one route at a time. Each step should answer a concrete question:

| Order | Open | Question it answers |
| --- | --- | --- |
| 1 | [startup.py](../src/market_explorer/startup.py), [data.py](../src/market_explorer/data.py) | What must be valid before the application starts? |
| 2 | [app.py](../src/market_explorer/app.py) | What happens when I choose a page, instrument or date range? |
| 3 | [market_service.py](../src/market_explorer/market_service.py), [analytics.py](../src/market_explorer/analytics.py), [charts.py](../src/market_explorer/charts.py) | Where do the numbers and charts come from? |
| 4 | [agent.py](../src/market_explorer/agent.py), [market_mcp.py](../src/market_explorer/market_mcp.py) | How does a dataset question become a bounded tool call? |
| 5 | [ops_agent.py](../src/market_explorer/ops_agent.py), [ops_client.py](../src/market_explorer/ops_client.py), [ops_gateway.py](../src/market_explorer/ops_gateway.py), [ops_service.py](../src/market_explorer/ops_service.py) | Who can observe Kubernetes, and where are permissions enforced? |
| 6 | [budget.py](../src/market_explorer/budget.py), [data_release.py](../src/market_explorer/data_release.py), [result_models.py](../src/market_explorer/result_models.py) | What stops excessive work, unapproved disclosure and unsupported conclusions? |
| 7 | [Makefile](../Makefile), [demo.py](../scripts/demo.py), [application.yaml](../infra/helm/market-explorer/templates/application.yaml) | How does the same code become a running local Pod? |
| 8 | [AZURE.md](AZURE.md), [azure.py](../scripts/azure.py), [Terraform main](../infra/terraform/main.tf) | What changes when the target is a private cloud environment? |
| 9 | [tests/](../tests/), [evaluation.py](../src/market_explorer/evaluation.py), [REPORT.md](../REPORT.md) | Which assertions and executed evidence support the design? |

Use [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md) for the detailed implementation
reasoning after this orientation. Use [ARCHITECTURE.md](ARCHITECTURE.md) for the
larger set of maintained diagrams and [decisions/](decisions/README.md) for
trade-offs. The immediate next action is [run the local app](START_HERE.md),
then add the cluster only when you want to demonstrate Kubernetes behaviour.
