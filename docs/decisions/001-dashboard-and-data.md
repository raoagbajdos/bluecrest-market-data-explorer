# 001: Streamlit, CSV snapshots and shared analytics

Status: accepted and implemented; Python/browser behaviour verified locally.

Context: a small Python assignment must display a CSV time series without model
credentials or infrastructure. Reviewers need repeatable financial values.

Alternatives: a separate API/frontend adds packaging and state coordination;
computations inside UI/MCP separately risk drift; a database introduces unnecessary
operational state for a bounded supplied file.

Decision: Streamlit/Plotly with session-local answers; trusted CSV ingestion and
shared market_service adapters around pure analytics. Hash source bytes, validate
and sort observations, calculate selected-window price returns and sample volatility.

Benefits: offline startup, one arithmetic contract, independent hand-fixture tests,
cache identity tracks changed bytes and copied results avoid shared-result mutation.

Costs/failures: every Markets rerun revalidates bytes; CSV remains bounded to 5 MB
and 50,000 rows. Frozen Snapshot does not freeze its DataFrame. In-process sessions
and cached results are lost on replacement, and multiple replicas need explicit
session routing/state design. Missing samples are not filled; currencies are not
converted. Cached evidence is not a new business calculation on every rerender.

Evidence: src/market_explorer/{app,data,analytics,market_service}.py;
tests/test_python_contracts.py, tests/test_analytics.py, tests/test_metrics.py, tests/test_app.py;
scripts/browser-smoke.py. Actual runs: ../../REPORT.md. See the CSV flow diagram.

Revisit when files exceed limits, feeds require entitlements/streaming, or deployment
needs durable sessions, multiple replicas or user-specific datasets/access policies.
