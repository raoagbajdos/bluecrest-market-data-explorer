# BlueCrest Market Explorer
Synthetic educational market dashboard, shared deterministic Python analytics, bounded MCP agent, local kind deployment. No affiliation or confidential architecture claims.
Use Python 3.12 and uv. `uv sync --locked`; `uv run pytest`; `uv run ruff check .`; `uv run ruff format --check .`; `uv run mypy src`; `uv run python -m market_explorer.startup`; `uv run streamlit run src/market_explorer/app.py`.
src owns application; tests owns behaviour; infra owns Helm, kind and RBAC; docs explains decisions and actual evidence.
Read nested AGENTS.md before editing. Keep calculations pure, sorted, finite and explicit about missing observations. Only trusted configuration selects datasets. Never expose shell or arbitrary paths to model tools.
Delegate disjoint ownership; agree interfaces first; coordinator owns shared packaging and integration. Reviewer reports findings independently. Behavioural role restrictions are not sandbox isolation.
Only deploy to explicitly named kind bluecrest-demo; never use implicit Kubernetes context. No paid infrastructure, secrets, public publishing or submission.
Use conventional commits for coherent increments. Add meaningful checks and update REPORT.md with executed results. Distinguish implemented/verified, unverified, mocked and planned; never turn a placeholder into a passing gate.
