# BlueCrest Market Explorer

A Python dashboard for fictional daily market prices, with shared deterministic
analytics and bounded market/operations investigations. It is an educational
technical assignment, with no BlueCrest affiliation or confidential architecture
claim. The public original logo and observed website colours are documented in
[branding provenance](docs/BRANDING.md).

The basic application works without a cluster, monitoring stack or model-provider
credentials. Scripted decisions are labelled **no LLM used**. Actual evidence and
remaining blockers are recorded in [REPORT.md](REPORT.md); source presence and
static validation do not establish a successful deployment.

Read the [illustrated solution explainer](docs/solution-overview.html) for an offline,
branded guide to the architecture, agent roles, evaluations and automation value.
Download/open the HTML in a browser; GitHub's source viewer does not render it.

## Working on main

`main` is the ongoing development branch after this consolidation. Before editing
on another machine, inspect `git status`, fetch/prune the remote, switch to `main`
and use a fast-forward-only pull. Preserve any uncommitted or unpushed VS Code work;
remote branch cleanup does not transfer files that only exist on your laptop.
Never reset or force-push to hide a divergence. Use coherent `feat: ...` commits
and run the relevant checks before pushing. The final integration PR is temporary;
future work follows this main-only preference until the owner changes it.

## Start from a clean checkout

Use Python 3.12 and uv; dependency versions resolve from the committed lockfile.

```sh
uv sync --locked
MARKET_AGENT_MODE=scripted OPS_AGENT_MODE=scripted uv run python -m market_explorer.startup --serve
```

Open http://localhost:8501. The committed `data/demo.csv` is sufficient; regeneration
is optional. Startup validates it before opening the dashboard port. Markets shows
price/rebased charts, a moving-average slider, instrument/date filters, CSV download
and provenance. Kubernetes, Performance and Investigate show unavailable sources
explicitly; Quality & Evals reads actual report files. The sixth page links
architecture and runbooks.

Prices are raw currency units, without dividend/FX adjustment or missing-price
filling. Dates are session calendar days, distinct from UTC load time; an old
historical snapshot is not unhealthy without an expected-update policy. For prices
100, 110, 99, simple returns are +10%, −10%, overall change −1% and maximum drawdown
−10%. Volatility uses sample return standard deviation and √252 annualisation.
See the [data contract](docs/DATA_CONTRACT.md).

## Assignment requirements and implementation

| Requirement | Implementation | Verification and limits |
| --- | --- | --- |
| Python time series and startup CSV | `startup.py`, `app.py`, `data.py`, `charts.py` | Startup, AppTest and real browser checks; invalid CSV stops startup. |
| Reproducible financial values | `analytics.py`, `market_service.py` | Independent hand fixture/invariants; UI and MCP share services. |
| Container | `Dockerfile` | Locked non-root build and writable `/tmp`; actual build/run status belongs in REPORT. |
| Kubernetes without paid cloud | Existing Helm chart and owned kind controller | All profiles render/schema-check; actual install requires a working Docker daemon. |
| GitHub Actions | `.github/workflows` | Required static/offline/app-kind gates; full SRE integration runs on relevant PR/main changes and manually. Paid-model workflow stays separate. |
| Document AI use and key prompts | `AI_USAGE.md`, preserved requests, `instructions.md` | Actual roles, review findings and limitations; no invented benchmark scores. |
| Optional cloud | `azure.yaml`, `infra/azure`, Azure controller | Same application chart; static checks do not establish AKS deployment. |

Module names above refer to `src/market_explorer`.

## Implemented technology stack

Version declarations live in the linked configuration; Python ranges resolve to
exact installed versions in [uv.lock](uv.lock). Verification commands below describe
how to exercise each integration, not a claim that every optional check has run.

| Technology: what it is | Responsibility and reason selected | Repository and version authority | Required or optional | Verify; material limitation |
| --- | --- | --- | --- | --- |
| Python: application language | Keeps UI, analytics and tools in one understandable stack | `src/market_explorer`; Python3.12 constraint in `pyproject.toml`, image in `Dockerfile` | Required | `uv run pytest`; Python support is intentionally bounded. |
| uv/Hatchling: environment and packaging tools | Locked installs and explicit src-layout wheel packaging | `pyproject.toml`, `uv.lock`; uv pin in Docker/CI | Required development/build | `uv sync --locked`; a lockfile does not provide a container runtime. |
| Streamlit: Python web UI | Rapid interactive exploration with session-local answers | `app.py`, `ops_views.py`; `pyproject.toml`/lock | Required | AppTest/browser smoke; process memory and WebSockets require one tested replica, and rollout can lose sessions. |
| Plotly: interactive chart library | Price/rebased charts with zoom and legends | `charts.py`; `pyproject.toml`/lock | Required | Browser smoke; HTML health alone does not prove chart rendering. |
| pandas/NumPy: tabular/numerical libraries | Bounded CSV parsing, sorted observations and deterministic percentage calculations | `data.py`, `analytics.py`; `pyproject.toml`/lock | Required | Hand fixture/invariants; float overflow is rejected and missing observations are explicit. |
| Pydantic/jsonschema: validation libraries | Strict proposal/results and MCP argument contracts | `provider.py`, `result_models.py`, `market_mcp.py`; resolved dependencies in lock | Required through locked dependency graph | Runtime-contract/SDK/MCP tests; schema validity alone is not factual correctness. |
| OpenAI Python SDK: provider client | Supported async HTTP/SSE integration without replacing working application loops | `provider.py`; exact SDK pin in `pyproject.toml`/lock | Optional live execution | Controlled real-SDK transport tests; simulated usage is not billing and live quality requires separate evidence. |
| Application-owned orchestration | Deterministic mode routing and bounded specialist tool loops | `agent.py`, `ops_agent.py`, `budget.py` | Scripted default; live opt-in | Scope/budget/timeout/semantic tests; no Agents SDK Runner, manager or conversation handoff is deployed. |
| MCP: typed tool protocol | Real subprocess tools for shared market calculations and gateway-backed operations | `market_mcp.py`, `ops_mcp.py`, `python_tools.py`, `mcp.json`; SDK pin in project/lock | Required for investigations; development tooling optional | Real initialize/discover/invoke/error/shutdown tests; registration alone proves no invocation or cluster access. |
| FastAPI/Uvicorn/HTTP client | Authenticated restricted operations gateway separates infrastructure identity from UI | `ops_gateway.py`, `ops_client.py`, `ops_service.py`; project/lock | Optional operations profile | Gateway/HTTP tests; local bearer auth is not enterprise tenant identity. |
| Kubernetes Python client | Reads approved ownership, rollout and Pod information | `ops_service.py`; project/lock | Optional gateway | Controlled clients plus full-profile RBAC checks; API success is not end-to-end connectivity. |
| Docker: image/runtime interface | Reproducible application image, kind node host | `Dockerfile`, `scripts/demo.py`; supported daemon contract in reviewer guide | Optional local container/cluster | `make doctor`, then `make demo-up`; installed CLI alone is insufficient and Podman shim is unsupported here. |
| Kubernetes/kind/Helm | Disposable named local cluster and a single application deployment definition | `infra/helm`, `scripts/install-demo-tools.sh`, `scripts/demo.py`; pinned node/tool versions there | Optional local deployment | `scripts/validate-platform.sh`, `make demo-verify`; schema renders are not installations. |
| Calico: network-policy CNI | Enables real allowed/denied traffic checks for fictional desks | Pinned manifest URL/hash in `scripts/demo.py` | Local reviewer profiles | `scripts/verify-desks.sh` in full profile; namespaces/policy objects alone do not prove hostile tenant isolation. |
| Prometheus client/server | Instruments actual operations and stores scraped samples | `metrics.py`, `infra/monitoring`; Python pin and `chart-version` | Optional full profile | Verifier requires targets and changing Counters; empty/stale data is not healthy zero. |
| Grafana/Alertmanager | Local dashboards and evaluated alert rules | `infra/monitoring`; pinned monitoring chart | Optional full profile | Full verifier/dashboard query/rule tests; storage is ephemeral and no production alert delivery is claimed. |
| Azure CLI (`az`) | Authenticated resource/build/AKS commands | `scripts/azure.py`; supported version checked by Azure doctor | Optional Azure | `make azure-check`; azd authentication does not by itself establish az login or selected subscription. |
| Azure Developer CLI (`azd`) | Environment/infra lifecycle and explicit deployment hooks | `azure.yaml` requiredVersions and `scripts/azure.py` | Optional Azure | `make azure-doctor`, `make azure-validate`; no native Helm feature flag is silently enabled. |
| Terraform | Sole active Azure infrastructure owner for isolated dev/uat/prod private AKS/ACR resources | `infra/terraform`; 1.17.3 and AzureRM4.78.0 locks | Optional Azure | Offline provider validation and mocked plans; actual cloud acceptance requires configured opt-in. Bicep is an inactive reference. |
| GitHub Actions | Repeatable required checks and ephemeral Linux kind integration | `.github/workflows`; pinned action SHAs/tool installs | CI | actionlint and actual workflow runs; skipped/failed prerequisites and missing reports fail the aggregate gate. |
| Black/Ruff/mypy | Black formats Python; Ruff lints/import-checks; mypy checks selected types | `pyproject.toml`, lock, `.editorconfig`, `.vscode` | Development | Non-mutating commands below; third-party typing is permissive, no unsafe fixes on save. |
| pytest/Playwright | Behaviour, protocol, SDK transport and rendered-browser tests | `tests`, `scripts/browser-smoke.py`; project/lock | Development/CI | Separate evidence categories; mocks/scripted choices do not measure live model reliability. |
| Gitleaks/pip-audit | Read-only secret-history and known-dependency-advisory scans | `scripts/security-check.sh`, pinned archive hash in CI | Development/CI | `bash scripts/security-check.sh`; advisory lookup needs network, findings fail the gate, no automatic fixes. |
| yamllint/actionlint/kubeconform/promtool | Different checks for YAML, workflows, rendered resources and monitoring expressions | `.yamllint`, workflow/tool pins, schema directory | Development/CI | Validation commands below; raw Go templates excluded from generic YAML, external CRD catalogue gaps remain documented. |

See [engineering standards](docs/ENGINEERING_STANDARDS.md) for the exact scope of
these checks. Security boundaries are implemented in services, gateway, RBAC and
network policy. Gitleaks scans Git history with redaction; pip-audit scans applicable
locked dependencies. Those scans do not establish container-OS security or a
penetration test; actual results and container scan limitations are in REPORT.

## Architecture, agents and MCP

```mermaid
flowchart LR
  User --> Streamlit
  Streamlit --> Services[Shared deterministic analytics]
  Streamlit --> Market[Bounded market loop]
  Market --> MarketMCP[Market MCP]
  MarketMCP --> Services
  Streamlit --> Ops[Bounded operations loop]
  Ops --> OpsMCP[Operations MCP]
  OpsMCP --> Gateway[Authenticated scoped gateway]
  Gateway --> K8s[Kubernetes and named Prometheus queries]
  Provider[Optional OpenAI provider] -. proposals .-> Market
  Provider -. proposals .-> Ops
```

Development coordinator/workers/reviewer helped build the repository; they are not
runtime services or security sandboxes. Runtime specialists exist for market-data
and operations decisions. Scripted providers exercise the same production loop
without an LLM. Deterministic analytics, permission checks and report validators
are ordinary Python functions, not additional agents. OpenAI SDK supplies model
transport; MCP supplies tool interfaces. No model receives arbitrary shell, az,
azd, Kubernetes context, namespace, filesystem path or PromQL access.

Models propose tools; application code validates arguments, scope, budgets and
outputs. Shared child budgets are tested composition support, not a deployed
manager. Evidence hashes/references and numerical facts are checked separately
from result schema. Cancellation/deadlines close resources. Failed replacement
investigations clear previous answers; ordinary widget reruns do not submit models.

The gateway owns the restricted Kubernetes identity; Streamlit has no Kubernetes
API token. It uses the configured gateway bearer token for scoped HTTP calls.
Market-service cache keys include dataset identity and selection, and results are
copied to avoid cross-session mutation. Missing telemetry stays unavailable, with
observation, retrieval and report times distinguished. See [architecture](docs/ARCHITECTURE.md),
[agent inventory](docs/AGENT_INVENTORY.md), [contracts](docs/FUNCTION_CONTRACTS.md)
and [decision records](docs/decisions/README.md).

Use [mcp.json](mcp.json) and [MCP setup](docs/MCP_SETUP.md) for working-directory,
client-schema and token requirements. Development Playwright MCP is a separate,
optional [configuration](mcp.playwright.json). Runtime allowlists remain narrow.

## Governed lifecycle reviewer path

Three current packaged releases (`market-2.0.3`, `operations-2.0.3`, `judge-2.0.3`)
bind prompts, discovered tools, schemas, provider settings, budgets and policies to
content digests. Runtime verifies them before dependent work. Current reports bind
the complete configuration and immutable memory snapshot; old schema-v1/v2 evidence
remains readable history. The image carries a separate source/build record and the
acceptance controller checks resources again as its non-root runtime user.

The data-release boundary withholds free-form logs, events and labels before model,
judge, memory and trace destinations. Structured observations retain separate
source/transformed evidence hashes. Curated memory can suggest checks; it cannot
establish current health or change permissions. Local reviewer commands are a
demonstration workflow, without enterprise authentication.

```sh
uv run python -m market_explorer.agent_release inspect --role operations
uv run python -m market_explorer.agent_memory --help
uv run python -m market_explorer.optimization --simulate
```

The last command is an explicitly **simulated** finite search, with a one-use
holdout ledger. It measures no live-agent improvement and cannot promote a release.
See [agent releases](docs/AGENT_RELEASES.md), [data release](docs/DATA_RELEASE.md), [memory](docs/AGENT_MEMORY.md),
[judge](docs/JUDGE.md) and [optimisation](docs/OPTIMIZATION.md) for review contracts,
worked examples, budgets and CLI options. Judge SDK tests use controlled transport;
actual grading requires separate opt-in and credentials, and cannot rescue a failed
hard gate. No paid call is needed for ordinary tests or the core demonstration.

For the five-minute review: launch the scripted dashboard, inspect a CSV chart,
then open **Quality & Evals** for release/configuration and report provenance.
With a supported Docker daemon, run the full profile below, inspect Kubernetes and
Performance, then explicitly invoke:

```sh
uv run python scripts/run-investigation-job.py --workload market-explorer
```

Inspect its sanitised report and advisory-memory provenance, then the simulated
candidate comparison in Quality. Missing monitoring stays unavailable. The Job
reuses the operations loop and scoped gateway, has no Kubernetes API token and
cannot remediate. Only DNS/gateway egress is allowed; hosted model inference is
disabled. [Worker instructions](docs/INVESTIGATION_JOB.md) describe its network and
cancellation checks. [Lens](docs/LENS.md) is an optional operator workflow using the
existing cluster/Prometheus. Human review must precede any new manifest/image;
rollback selects the previously reviewed release and image, never optimizer output.

## Local Kubernetes profiles

Install a working supported Docker daemon first, then:

```sh
bash scripts/install-demo-tools.sh  # optional checksum-verified .local/bin tools
uv run python -m playwright install chromium
make doctor
make demo-up                       # app; builds, loads, installs and verifies
# Alternative/upgrade:
make demo-up PROFILE=full          # monitoring, gateway, two synthetic desks
make demo-verify                   # recorded installed profile
make demo-access                   # print exact loopback forward command
make demo-access START=true        # foreground app forward, localhost:18501
make demo-down                     # only proven-owned demo cluster
```

App profile has one Streamlit replica. Full uses the same chart, enables network
policies/Calico and requires actual traffic, scoped RBAC, scrape-target and sample
checks. Desktop Chrome can be selected using `DEMO_BROWSER_EXECUTABLE`; on Linux
install browser dependencies with `playwright install --with-deps chromium`.

The controller uses dedicated `.local/demo/kubeconfig`, explicit
`kind-bluecrest-demo` context, ownership marker, exact node IDs and API cluster UID.
It refuses same-name adoption or deletion. Interrupted unproven/dead-API ownership
requires manual inspection, never fabricated marker fields. Down retains local
reports, binaries, images, generated credentials and diagnostic files; cluster
monitoring/workload storage is ephemeral. See [reviewer environment](docs/REVIEWER_ENVIRONMENT.md).

Monitoring access uses separate terminals and loopback forwards:

```sh
make demo-access SERVICE=grafana START=true     # localhost:13000
make demo-access SERVICE=prometheus START=true  # localhost:19090
make demo-access SERVICE=gateway START=true     # localhost:18080
```

Grafana uses `admin` and ignored `.local/grafana-password`. Never commit generated
`.local` secrets or kubeconfigs. A ServiceMonitor render does not prove a scrape;
full verification requires collected operation-counter changes. Desk access is
namespace-scoped, not granted by a UI selection. See [observability](docs/OBSERVABILITY.md)
and [fictional desks](docs/TRADING_TEAMS.md).

## Controlled incident and human recovery

On a verified full profile, stop conflicting forwards and run separate actions:

```sh
bash scripts/incident-demo.sh prepare
bash scripts/incident-demo.sh break
bash scripts/incident-demo.sh collect
# Inspect UI/evidence before a human chooses recovery:
bash scripts/incident-demo.sh recover
bash scripts/incident-demo.sh cleanup
```

The disposable new revision fails while remaining availability, endpoints,
port-forward HTTP and actual Service HTTP are checked independently. Read-only
agent conclusions are evaluated against collected evidence. Recovery must observe
the current generation/newest revision; old healthy replicas cannot masquerade as
successful recovery. Reports remain in `.local/evidence/incidents`.
See [incident guide](docs/INCIDENT_DEMO.md) and [interview demo](docs/DEMO.md).

## Optional Azure path

Terraform owns infrastructure for exactly `dev`, `uat` and `prod`; the selected
environment has its own private cluster, state key, kubeconfig, reports and lock.
The azd hooks delegate to the guarded controller; Helm owns the shared application
chart. Bicep is an inactive reference. Existing Bicep resources require an explicit
import/state migration before Terraform may manage them.

```sh
make azure-doctor AZURE_ENV=prod
make azure-validate AZURE_ENV=prod
make azure-plan AZURE_ENV=prod
# Review the exact saved plan and follow docs/AZURE.md before any mutation.
make azure-provision AZURE_ENV=prod
make azure-deploy AZURE_ENV=prod
make azure-verify AZURE_ENV=prod
make azure-access AZURE_ENV=prod
# Teardown has its own reviewed destroy plan and ownership confirmation.
make azure-plan-down AZURE_ENV=prod
make azure-down AZURE_ENV=prod
```

No cloud resources have been provisioned by this work. Actual Azure acceptance
requires explicit tenant/subscription/region, supported regional version and quota,
private network access, Entra permissions, backend ownership and paid-resource
approval. The controller applies only the reviewed saved plan and deploys an
existing immutable image digest; it never rebuilds during promotion. Backend
bootstrap has a separate owner and is excluded from application teardown.

The same pinned Prometheus/Grafana installation supports scoped gateway and
Service checks. A trusted registry binds endpoint and observed cluster/namespace
UIDs; the gateway verifies these before observations. App and workers have no
Kubernetes API credentials. Optional overnight collection is suspended by default,
requires persistent state, and produces evidence and proposals without executing
repairs or sending notifications. Hosted-model egress stays disabled.

See [Azure commands and remaining acceptance](docs/AZURE.md),
[metric catalogue](docs/OBSERVABILITY.md), [runbook](docs/RUNBOOK.md) and
[executed evidence](REPORT.md). Static/provider-mocked checks do not establish
private routing, image pulls, CNI enforcement or successful live deployment.

## Model configuration and bounded live checks

Default execution is scripted. For an approved optional live run, configure keys
securely outside Git and select the intended model, for example:

```sh
export OPENAI_API_KEY='<approved key supplied securely>'
export OPENAI_MODEL='<approved model identifier>'
export MARKET_AGENT_MODE=live  # OPS_AGENT_MODE=live separately enables operations
```

The default model is `gpt-4.1-mini`; `OPENAI_MODEL` selects an explicit model.
The SDK accepts trusted `OPENAI_BASE_URL` configuration, with the official OpenAI
API as default; changing an endpoint is a deliberate server-side trust decision.
The actual provider is OpenAI, not an Azure OpenAI deployment. Do not invent an
Azure model resource/deployment name from the AKS profile. See provider code and
[SDK verification](docs/SDK_VERIFICATION.md) for endpoint/authentication rules.
API billing is separate from coding-assistant subscriptions. Never paste keys into
reports, command output or committed files.

Offline checks:

```sh
uv run ruff check .
uv run --locked black --check .
uv run mypy src
uv run pytest
uv run python -m market_explorer.startup
uv run yamllint --strict .yamllint .github infra azure.yaml
.local/bin/actionlint -shellcheck= -pyflakes=
bash scripts/validate-platform.sh
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
```

Tool prerequisites/exclusions are in the standards guide. Commit reviewed source
before commit-identity evaluation gates. Reports emit JSON/Markdown/JUnit and
sanitized case evidence; [saved examples](evals/reports) retain their evaluated SHA
and become historical after later changes. Missing cases/reports, empty collection,
unexpected skips, process errors and failures cannot become passes.

With the app running in scripted mode, exercise rendered charts and interactions:

```sh
uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --expect-unavailable --screenshots .local/ui
```

Use `--browser-executable /absolute/path/to/browser` if using an existing browser.
After independently approving live credentials/model and a request budget, the
same production/MCP entry point can be evaluated explicitly:

```sh
BLUECREST_ENABLE_LIVE_EVAL=1 uv run python -m market_explorer.evaluation \
  --category live_agent --allow-live --model APPROVED_MODEL \
  --repetitions 1 --max-requests 3 --output .local/live-reports
```

Ordinary CI makes no paid model calls. Live outcomes, provider usage, normalized
scripted decisions, real SDK wire tests, real MCP calls, development assessments
and optional LLM judging are separate categories. Missing usage/cost is unavailable,
not zero. No live judge calibration or broad development-agent benchmark is implied by offline tests.

## Optional platform integrations and remaining work

The governed releases, scoped memory, judge adapter, simulated strategy search and
finite investigation Job are implemented in the reviewer path above. Their tests
and actual execution evidence are linked from [REPORT](REPORT.md). The original
[lifecycle build brief](docs/AGENT_LIFECYCLE_REQUEST.md) is an acceptance reference,
not an instruction to rebuild those features or claim live-model improvement.

| Optional capability | Current status | Next evidence required |
| --- | --- | --- |
| AKS Automatic | Specified, not implemented or provisioned. | Compatible Terraform/identity/network profile and explicitly approved cloud acceptance; [design](docs/AKS_AUTOMATIC_AND_QUALITY.md). |
| Lens | Operator setup documented; no GUI acceptance claimed. | Actual desktop connection and relevant views under the intended credentials; [guide](docs/LENS.md). |
| kagent | Researched external platform; not installed. | Resolve pinned-release prerequisites, implement a scoped remote MCP adapter and prove permission/traffic boundaries; [assessment](docs/SRE_AGENT_PLATFORM_OPTIONS.md). |
| Komodor | Researched enterprise option; no account or integration. | Confirm managed mode, identity, data handling, costs and a bounded pilot; [assessment](docs/SRE_AGENT_PLATFORM_OPTIONS.md). |
| Foundry / Azure SRE Agent | Production options, not part of the demonstrated runtime. | Approved enterprise identity, model routing, governance and end-to-end acceptance; [roadmap](docs/PRODUCTION_ROADMAP.md). |

Structured disclosure withholds free-form operational text before optional model
calls. Hosted-model egress remains disabled in the enforcing local network
profile. A future integration must preserve both the data boundary and effective
permissions; a configured tool or agent instruction does not establish either.

[AKS_AUTOMATIC_AND_QUALITY.md](docs/AKS_AUTOMATIC_AND_QUALITY.md) also records the
bounded feature backlog: consolidated evidence export, exact-image security/SBOM
and an additional chart. These remain distinct from the already implemented
lifecycle capabilities. The reported BlueCrest hybrid/on-premises infrastructure
is interview context, not a verified inventory of their production systems.

## Troubleshooting, evidence and limits

- `make doctor` failing on Docker: start a supported daemon; a Podman-backed shim
  is not supported. Do not bypass ownership checks or change an unrelated context.
- Port in use: stop your own forward; the controller never kills an unknown listener.
  Standalone Streamlit8501 is separate from cluster forward18501.
- Missing browser: install Playwright Chromium or select an executable explicitly.
- macOS editable import failure after sync: the editable `.pth` file was repeatedly
  marked hidden on this machine. `chflags -R nohidden .venv` repairs workspace flags. For the
  review UI, `uv run --locked --no-editable streamlit run src/market_explorer/app.py`
  uses an installed package instead; this mode was browser-tested and changes only
  the workspace environment. Rerun it after editing application Python files.
- Provider/telemetry unavailable: core Markets still works; no synthetic healthy
  fallback is substituted. Do not infer availability from Pod phase alone.
- Historical/invalid/absent reports: Quality & Evals displays that state; rerunning
  the page does not execute a model/evaluation or reassign old evidence to HEAD.

[REPORT](REPORT.md) is the executed verification ledger. [Evidence index](docs/EVIDENCE_INDEX.md)
maps claims to tests and diagrams; [final integration evidence](docs/evidence/final-integration/verification-summary.json)
records tested revisions, commands and explicit limits; [implementation audit](docs/ARCHITECTURE_AUDIT.md)
and [walkthrough](docs/CODE_WALKTHROUGH.md) explain boundaries. [UI captures](docs/screenshots)
show real local rendering, not a connected cluster. [AI_USAGE](AI_USAGE.md) records
prompts, actual delegation and independent findings. [instructions.md](instructions.md)
is the one-shot recreation brief.

Live kind/full monitoring/RBAC/CNI/recovery, container runtime and Azure status
must be read from the latest report; earlier static or scripted success is not live
acceptance. Sessions are ephemeral; multi-replica state, enterprise authentication,
sensitive feeds, production availability and hostile multitenant security remain
outside the demonstrated prototype. No replay/batch or exactly-once scheduling is
claimed.
