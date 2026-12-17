# BlueCrest Market Explorer
An educational technical assignment using fictional daily prices. It does not represent BlueCrest architecture. Streamlit and Plotly expose validated CSV data and deterministic analytics; a bounded market agent uses real MCP tools. Offline mode is labelled **Scripted demonstration — no LLM used.**

## Run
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
# Terminal 2 (Playwright is temporary tooling; it does not change uv.lock)
uv run --with playwright python -m playwright install chromium
uv run --with playwright python scripts/browser-smoke.py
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
Start with [mcp.json](mcp.json) for bounded Python development checks, market analytics, restricted local Kubernetes diagnostics and official OpenAI documentation. See [MCP setup](docs/MCP_SETUP.md) for client-specific import, working-directory requirements and the optional diagnostic identity. `uv run pytest tests/test_mcp.py tests/test_diagnostics.py tests/test_python_tools.py` establishes actual local protocol calls; client registration and live cluster permissions require separate verification. The market agent only receives its analytics allowlist.

To recreate the project from a single build request, give a coding agent [instructions.md](instructions.md). It specifies the architecture, data contracts, UI behaviour, deployment boundaries and acceptance checks. See also [AI workflow](docs/AI_WORKFLOW.md) for the original design workflow; its described project roles/skills are not present in this checkout.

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
