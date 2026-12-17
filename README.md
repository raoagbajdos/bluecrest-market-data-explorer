# BlueCrest Market Explorer
An educational technical assignment using fictional daily prices. It does not represent BlueCrest architecture. Streamlit and Plotly expose validated CSV data and deterministic analytics; a bounded market agent uses real MCP tools. Offline mode is labelled **Scripted demonstration — no LLM used.**

## Reviewer Kubernetes quick start

```sh
uv sync --locked
bash scripts/install-demo-tools.sh # optional pinned CLI bootstrap under .local/bin
make doctor
make demo-up                       # app profile; verifies after installation
make demo-up PROFILE=full          # alternatively add monitoring and fictional desks
make demo-verify                   # uses the recorded installed profile
make demo-access                   # print loopback forward command
make demo-access START=true        # start foreground app access at localhost:18501
make demo-down                     # delete only the proven-owned demo cluster
```

A working Docker Engine24+ daemon is required. A CLI alone is insufficient;
this machine currently has an unavailable Podman-backed Docker shim. All actual
local attempts and blockers are in REPORT.md; no live installation is claimed.
See [reviewer environment](docs/REVIEWER_ENVIRONMENT.md), [desk boundaries](docs/TRADING_TEAMS.md),
[controlled incident](docs/INCIDENT_DEMO.md) and [optional Azure](docs/AZURE.md).
The six commands are independent of Azure credentials and paid model calls.

## Branded dashboard and local observability

The extension adds a locally sourced logo, observed company colours, six pages,
process metrics, a restricted operations gateway and a separate incident agent.
Synthetic market data, live local telemetry and scripted/live providers are labelled
separately. An unavailable source never becomes fictional healthy telemetry.

Basic local start requires no cluster:

```sh
uv sync --locked
MARKET_AGENT_MODE=scripted OPS_AGENT_MODE=scripted uv run python -m market_explorer.startup --serve
```

For the full profile, install a working Docker-compatible daemon, kind, kubectl,
Helm and openssl. Only cluster `bluecrest-demo`/context `kind-bluecrest-demo` is used:

```sh
bash scripts/deploy-observability.sh
# Separate terminals, loopback access only:
bash scripts/port-forward.sh app          # http://localhost:8501
bash scripts/port-forward.sh gateway      # http://localhost:8080
bash scripts/port-forward.sh prometheus   # http://localhost:9090
bash scripts/port-forward.sh grafana      # http://localhost:3000
bash scripts/port-forward.sh alertmanager # http://localhost:9093
```

Pinned chart: community `kube-prometheus-stack` **96.5.0**. App namespace: `bluecrest`;
monitoring: `monitoring`. Deployment generates ignored local credentials; Grafana
uses `admin` and `.local/grafana-password`. History is ephemeral; notifications
stay local. The app gets no Kubernetes credentials. Metrics Server/HPA are disabled.

```sh
bash scripts/verify-observability.sh
bash scripts/incident-demo.sh image
# Alternatives: readiness, gateway-errors, startup-delay
```

The verifier requires target discovery and real sample changes. The incident CLI
observes/restores disposable resources; agents have no mutation tools. Live stack
success is unverified here: the Podman VM stops immediately and kind is missing.
The bare chart defaults NetworkPolicy off; the full reviewer profile enables it
and installs Calico. Actual enforcement requires the traffic verifier to pass. See [REPORT](REPORT.md), [Observability](docs/OBSERVABILITY.md),
[Demo](docs/DEMO.md), [Branding](docs/BRANDING.md) and [Runbook](docs/RUNBOOK.md).

Important extension files: `metrics.py`/`market_service.py` own real instruments and
bounded caches; `ops_service.py`/`ops_gateway.py`/`ops_client.py` own scoped reads and
the authenticated boundary; `ops_mcp.py`/`ops_agent.py` own incident tools/decisions;
`design.py`/`ops_views.py` own brand tokens/screens. `.agents/skills` contains focused
UI/monitoring/incident skills. [mcp.playwright.json](mcp.playwright.json) is optional
isolated development-browser tooling, separate from runtime agent capabilities.

## Evaluation and quality evidence

**Quality & Evals** reads actual reports from trusted `EVAL_REPORT_DIR` configuration
(default `.local/evals/reports`). It never starts evaluations or model requests.
Missing, invalid, dirty-source and historical evidence stays visible. Categories
remain separate; no combined agent-accuracy percentage is fabricated.

```sh
uv run pytest
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
```

There are 23 required offline reference contracts and one separately selected live
entry point. Each run writes JSON, Markdown, JUnit and sanitized per-case evidence.
Commit reviewed executable changes first: dirty source fails the clean commit gate.
Reference questions describe contracts; they are not secretly sent to a model.

OpenAI Python SDK **2.54.0** is pinned; the existing application-owned loops remain.
No Agents SDK Runner or handoff framework was introduced. Actual SDK wire/SSE tests,
real MCP subprocesses and normalized scripted-loop tests establish different properties.
See [Evaluation strategy](docs/EVALUATION_STRATEGY.md), [Agent inventory](docs/AGENT_INVENTORY.md),
[Function contracts](docs/FUNCTION_CONTRACTS.md), [Evidence index](docs/EVIDENCE_INDEX.md)
and [Architecture](docs/ARCHITECTURE.md).

Live evaluation is not run by ordinary CI or this page. The optional manual workflow
uses trusted default-branch code and the protected `live-evaluations` environment.
After separately approving credentials/model/budget, its CLI equivalent is:

```sh
BLUECREST_ENABLE_LIVE_EVAL=1 uv run python -m market_explorer.evaluation \
  --category live_agent --allow-live --model APPROVED_MODEL \
  --repetitions 2 --max-requests 6 --output .local/live-reports
```

`OPENAI_API_KEY` must already be configured securely. The runner requires clean
source, official endpoint and explicit opt-ins, and uses the fixed `hand-prices-v1`
CSV through the same application/MCP path. Missing usage is unavailable; cost stays
null. Live quality, billed tokens and judge scores are not inferred from tests.
Controlled development benchmarks are unexecuted; actual task-specific patch/review
evidence and rubrics are documented separately.

On this macOS machine Python skipped an editable `.pth` marked hidden. The local
repair after sync was `chflags -R nohidden .venv`, with no `PYTHONPATH` or global
configuration change. See the [upstream issue](https://github.com/astral-sh/uv/issues/16977).

## Architecture and engineering review

[Implementation audit](docs/ARCHITECTURE_AUDIT.md) maps significant claims to their
actual status and evidence. [Decision records](docs/decisions/README.md) explain
the trade-offs; [engineering standards](docs/ENGINEERING_STANDARDS.md) document
Python/editor, YAML, actionlint and all eight Helm-profile checks and their limits.
The runtime uses deterministic mode routing into two bounded specialists, with no
deployed manager or handoff. See [speaker notes](docs/INTERVIEW_DEFENCE.md).

## Basic application startup
```sh
uv sync --locked
uv run python scripts/generate_data.py
uv run python -m market_explorer.startup --serve
```
Open http://localhost:8501. No model key or external market API required. The committed CSV is sufficient; regeneration is optional.

```sh
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

Optional browser smoke test, with the app running locally in scripted mode:

```sh
# Terminal 1
MARKET_AGENT_MODE=scripted uv run streamlit run src/market_explorer/app.py --server.address=127.0.0.1 --server.port=18501 --server.headless=true --browser.gatherUsageStats=false
# Terminal 2 (Playwright is pinned in the locked development dependencies)
uv run python -m playwright install chromium
uv run python scripts/browser-smoke.py --expect-unavailable --screenshots .local/ui-branded
```

An existing Chrome/Chromium installation can be selected with
`--browser-executable /absolute/path/to/browser` instead of installing Chromium.

## Container and kind
```sh
docker build -t bluecrest-market-explorer:demo .
docker run --rm -p 8501:8501 --read-only --tmpfs /tmp bluecrest-market-explorer:demo
PATH="$PWD/.local/bin:$PATH" scripts/deploy-local.sh
PATH="$PWD/.local/bin:$PATH" scripts/verify-local.sh
```
See infra and RUNBOOK for explicit cluster selection, diagnostics and cleanup. Deploy script uses a unique built tag. One replica is deliberate: WebSocket connections, uploaded state and agent answers live in process/session memory. Rollouts can discard sessions; adding replicas requires affinity and an external state design.

## Demo
Select both instruments and a date interval. Compare price and rebased charts, change the moving-average window, inspect metric units and effective dates. Open provenance and download the selected rows. Submit “Compare these instruments” in Ask about this dataset; inspect evidence and execution trace. Repeat a normal widget interaction and confirm no additional submitted agent call occurs. Try an unknown symbol through MCP tests to see bounded rejection.

## Agents and MCP
Start with [mcp.json](mcp.json) for bounded Python checks, market analytics,
gateway-backed operations and official OpenAI documentation. See [MCP setup](docs/MCP_SETUP.md)
for client imports, working-directory requirements and local token handling.
`uv run pytest tests/test_mcp.py tests/test_ops.py tests/test_python_tools.py`
establishes actual local protocol calls; registration and live cluster permissions
are separate verification gates. The market agent only receives its analytics allowlist.

To recreate the project, give a coding agent [instructions.md](instructions.md).
[AI workflow](docs/AI_WORKFLOW.md) distinguishes the original workflow from the
extension's actual delegated responsibilities and project skills.

Live mode is opt-in with environment credentials; see agent.py for mode/model settings. Runtime API billing is separate from assistant subscriptions. Scripted tests establish arithmetic, protocol and boundaries, not live answer quality.

## Review map
- `src/market_explorer/data.py`, `analytics.py`: one validation path and pure calculations.
- `app.py`, `charts.py`, `startup.py`: UI, charts and preflight.
- `market_mcp.py`, `agent.py`, `diagnostics.py`: narrow tools and bounded orchestration.
- `infra/`, `Dockerfile`, `.github/workflows/`: local deployment and CI.
- `tests/`, `evals/`: deterministic evidence.
- [REPORT](REPORT.md): actual verified/unverified status; [AI_USAGE](AI_USAGE.md): actual AI record.
- [Architecture](docs/ARCHITECTURE.md), [Data contract](docs/DATA_CONTRACT.md), [Runbook](docs/RUNBOOK.md), [Walkthrough](docs/CODE_WALKTHROUGH.md), [Interview notes](docs/INTERVIEW_DEFENCE.md).

No enterprise integration mock is needed for the core. HPA, production monitoring, enterprise auth and sensitive live market feeds remain planned extensions. Read REPORT before treating a feature as verified.


## Real UI captures

[Desktop Markets](docs/screenshots/markets-desktop.png),
[narrow Markets](docs/screenshots/markets-narrow.png),
[narrow chart](docs/screenshots/markets-narrow-chart.png),
[Kubernetes unavailable](docs/screenshots/kubernetes.png), and
[Performance unavailable](docs/screenshots/performance.png), and
[Quality & Evals](docs/screenshots/quality-evals.png) were captured from the
running local app. They demonstrate UI behaviour, not a connected cluster.


## Actual saved evaluation examples

[Deterministic report](evals/reports/deterministic.md),
[SDK/MCP integration report](evals/reports/integration.md),
[Scripted-agent report](evals/reports/scripted_agent.md), and
[structured JSON](evals/reports/scripted_agent.json) are actual historical runs
at their recorded commit. The current local report directory is regenerated
separately; neither the files nor the Quality page relabel old evidence as current.
[Evidence index](docs/EVIDENCE_INDEX.md) maps claims to code, tests and diagrams.
