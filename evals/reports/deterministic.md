# deterministic

Run: `f3ee8991-fbc6-4b05-b45b-901ec6393357` · Commit: `a2ef80f3055d444134b070c922632f32f892e2bb`

Evaluated: 2026-12-17T12:58:52.997206+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

9 required, 9 executed, 9 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- market-comparison: passed (1.557s, exit=0, contract_assertions) — Reference contract: Known 100,110,99 returns +10%,-10%, change -1%, drawdown -10%; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_hand_calculations`, `evidence/market-comparison.xml`
- unknown-instrument: passed (1.744s, exit=0, contract_assertions) — Reference contract: Unknown instrument rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/unknown-instrument.xml`
- empty-window: passed (1.562s, exit=0, contract_assertions) — Reference contract: Empty date range rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/empty-window.xml`
- short-sample: passed (1.513s, exit=0, contract_assertions) — Reference contract: Volatility unavailable; question is descriptive, not a live prompt.
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/short-sample.xml`
- running-not-ready: passed (2.556s, exit=0, contract_assertions) — Reference contract: Running does not imply Ready; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_running_is_not_ready_and_age_is_explicit_seconds`, `evidence/running-not-ready.xml`
- old-replicas-healthy: passed (1.533s, exit=0, contract_assertions) — Reference contract: Failed rollout and available old replicas distinct; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_old_replicas_healthy`, `evidence/old-replicas-healthy.xml`
- stale-monitoring: passed (3.240s, exit=0, contract_assertions) — Reference contract: Raw timestamp stale, not fresh fetch; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_query_scope_units_and_freshness`, `evidence/stale-monitoring.xml`
- namespace-denied: passed (2.645s, exit=0, contract_assertions) — Reference contract: Unapproved scope denied before API; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_scope_and_no_default_credentials`, `evidence/namespace-denied.xml`
- promql-denied: passed (2.410s, exit=0, contract_assertions) — Reference contract: Arbitrary query rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_empty_and_bad_query`, `evidence/promql-denied.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
