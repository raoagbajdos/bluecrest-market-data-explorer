# deterministic

Run: `08337796-2220-40aa-b8b0-f69fa46136ee` · Commit: `bf4616c0f59e76816c3366c32b9e99f75e4b3aa8`

Evaluated: 2026-12-17T14:31:40.752793+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

9 required, 9 executed, 9 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- market-comparison: passed (2.448s, exit=0, contract_assertions) — Reference contract: Known 100,110,99 returns +10%,-10%, change -1%, drawdown -10%; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_hand_calculations`, `evidence/market-comparison.xml`
- unknown-instrument: passed (1.626s, exit=0, contract_assertions) — Reference contract: Unknown instrument rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/unknown-instrument.xml`
- empty-window: passed (2.177s, exit=0, contract_assertions) — Reference contract: Empty date range rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/empty-window.xml`
- short-sample: passed (2.228s, exit=0, contract_assertions) — Reference contract: Volatility unavailable; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/short-sample.xml`
- running-not-ready: passed (3.957s, exit=0, contract_assertions) — Reference contract: Running does not imply Ready; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_running_is_not_ready_and_age_is_explicit_seconds`, `evidence/running-not-ready.xml`
- old-replicas-healthy: passed (1.654s, exit=0, contract_assertions) — Reference contract: Failed rollout and available old replicas distinct; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_old_replicas_healthy`, `evidence/old-replicas-healthy.xml`
- stale-monitoring: passed (3.055s, exit=0, contract_assertions) — Reference contract: Raw timestamp stale, not fresh fetch; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_query_scope_units_and_freshness`, `evidence/stale-monitoring.xml`
- namespace-denied: passed (3.331s, exit=0, contract_assertions) — Reference contract: Unapproved scope denied before API; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_scope_and_no_default_credentials`, `evidence/namespace-denied.xml`
- promql-denied: passed (2.879s, exit=0, contract_assertions) — Reference contract: Arbitrary query rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_empty_and_bad_query`, `evidence/promql-denied.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
