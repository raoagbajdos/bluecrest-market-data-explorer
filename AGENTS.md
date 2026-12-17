# BlueCrest Market Explorer
Synthetic educational market dashboard, shared deterministic Python analytics, bounded MCP agent, local kind deployment. No affiliation or confidential architecture claims.
Use Python 3.12 and uv. `uv sync --locked`; `uv run pytest`; `uv run ruff check .`; `uv run ruff format --check .`; `uv run mypy src`; `uv run python -m market_explorer.startup`; `uv run streamlit run src/market_explorer/app.py`.
src owns application; tests owns behaviour; infra owns Helm, kind and RBAC; docs explains decisions and actual evidence.
Read nested AGENTS.md before editing. Keep calculations pure, sorted, finite and explicit about missing observations. Only trusted configuration selects datasets. Never expose shell or arbitrary paths to model tools.
Delegate disjoint ownership; agree interfaces first; coordinator owns shared packaging and integration. Reviewer reports findings independently. Behavioural role restrictions are not sandbox isolation.
Only deploy to explicitly named kind bluecrest-demo; never use implicit Kubernetes context. No paid infrastructure, committed secrets, public publishing or submission. Generate local demonstration credentials only outside source control.
Use conventional commits for coherent increments. Add meaningful checks and update REPORT.md with executed results. Distinguish implemented/verified, unverified, mocked and planned; never turn a placeholder into a passing gate.
Brand assets are local, proportion-preserving public originals; observed website colours are not a brand-manual claim. Keep theme/Plotly tokens central and UI readable on narrow screens.
Instrument actual operations with finite labels, never redraws or cached hits as new business work. Source scrape time differs from API fetch/query evaluation time; missing, stale and unavailable samples are never healthy zero values.
Streamlit has no Kubernetes credentials. Operations MCP calls the authenticated gateway; only trusted server configuration chooses scope and named PromQL templates. Resolve Pod ownership with actual owner references. Preserve the market agent's separate tool allowlist.
The full observability profile is opt-in and local. Never silently replace failed live telemetry with recorded data. NetworkPolicy objects do not establish enforcement; report actual connectivity and scrape evidence separately.
