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
Launch `codex` from this trusted repository. Use `/skills` or `$verify-data-and-analytics`; ask the coordinator to delegate disjoint tasks to application-engineer, platform-engineer and quality-reviewer. Role TOML files inherit the model. See [AI workflow](docs/AI_WORKFLOW.md) and [MCP setup](docs/MCP_SETUP.md). `codex mcp list` checks registration; `uv run pytest tests/test_mcp.py` establishes actual calls.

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
