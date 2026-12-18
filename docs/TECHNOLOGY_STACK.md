# Technology stack and verification

[Start here](START_HERE.md) · [Folder map](REPOSITORY_GUIDE.md) · [README](../README.md)

This is a reference page. To start the application, use the Start here guide first.

Version declarations live in the linked configuration; Python ranges resolve to
exact installed versions in [uv.lock](../uv.lock). Verification commands below describe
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
| Azure CLI (`az`) | Authenticated resource inspection and AKS credential commands | `scripts/azure.py`; supported version checked by Azure doctor | Optional Azure | `make azure-check`; image publication is a separate prerequisite, and azd authentication does not by itself establish az login. |
| Azure Developer CLI (`azd`) | Environment/infra lifecycle and explicit deployment hooks | `azure.yaml` requiredVersions and `scripts/azure.py` | Optional Azure | `make azure-doctor`, `make azure-validate`; no native Helm feature flag is silently enabled. |
| Terraform | Sole active Azure infrastructure owner for isolated dev/uat/prod private AKS/ACR resources | `infra/terraform`; 1.17.3 and AzureRM4.78.0 locks | Optional Azure | Offline provider validation and mocked plans; actual cloud acceptance requires configured opt-in. Bicep is an inactive reference. |
| GitHub Actions | Repeatable required checks and ephemeral Linux kind integration | `.github/workflows`; pinned action SHAs/tool installs | CI | actionlint and actual workflow runs; skipped/failed prerequisites and missing reports fail the aggregate gate. |
| Black/Ruff/mypy | Black formats Python; Ruff lints/import-checks; mypy checks selected types | `pyproject.toml`, lock, `.editorconfig`, `.vscode` | Development | Commands are in the engineering standards guide; third-party typing is permissive, no unsafe fixes on save. |
| pytest/Playwright | Behaviour, protocol, SDK transport and rendered-browser tests | `tests`, `scripts/browser-smoke.py`; project/lock | Development/CI | Separate evidence categories; mocks/scripted choices do not measure live model reliability. |
| Gitleaks/pip-audit | Read-only secret-history and known-dependency-advisory scans | `scripts/security-check.sh`, pinned archive hash in CI | Development/CI | `bash scripts/security-check.sh`; advisory lookup needs network, findings fail the gate, no automatic fixes. |
| yamllint/actionlint/kubeconform/promtool | Different checks for YAML, workflows, rendered resources and monitoring expressions | `.yamllint`, workflow/tool pins, schema directory | Development/CI | Commands are in the engineering standards guide; raw Go templates are excluded from generic YAML, external CRD catalogue gaps remain documented. |

See [engineering standards](ENGINEERING_STANDARDS.md) for the exact scope of
these checks. Security boundaries are implemented in services, gateway, RBAC and
network policy. Gitleaks scans Git history with redaction; pip-audit scans applicable
locked dependencies. Those scans do not establish container-OS security or a
penetration test; actual results and container scan limitations are in REPORT.


For paths in the table, begin at the repository root. For example, `app.py` means
`src/market_explorer/app.py`; `infra/monitoring` is a sibling of `src`, not inside it.

Read [REPORT.md](../REPORT.md) for the revision and outcome of executed checks.
A command listed here describes how to verify a component; it is not a claim that
it ran in this documentation update.

