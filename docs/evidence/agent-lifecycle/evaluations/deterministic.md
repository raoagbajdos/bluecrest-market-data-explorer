# deterministic

Run: `b725b48a-d79a-4474-9f47-fdf503a63e0e` · Commit: `1bea41099c414e99fd39f70edf4cecefe2e4110e`

Evaluated: 2026-12-17T15:59:40.405870+00:00 · Mode: offline contract execution

Case set: 1.1 / `dc983a564fb17be7e0bbe151e70263f718067e5cca9862579c83427f611e270d`

Schema: 2 · Release identities: {"judge": {"data_release_policy_digest": "3edcc04a3e24e113244afac989169d9efed83e5292ee1a657acbf2301afbfb35", "memory_policy_digest": "5fded92021deb75815d736df09c88a6ff29c8a12ced4bd7500a65642f9d1a802", "prompt_digest": "5c734167717cc36e37bc261ca394604827ebef0cc9fb98f54082750d35dc48a7", "release_digest": "26fa385e46b8a1590e04157c1122daef565dd8a8c2328a6a63d1e33a89334840", "release_id": "judge-1.0.0", "requested_model": "gpt-4.1-mini", "resolved_model": null, "result_schema": "schemas/judge-v2.json", "role": "judge", "rubric_digest": "5ce023eefbbb87c0aa53370f732825cb0d375385dc19f560d4b044cf2239c892", "tool_contract_digest": "af2a63186add7ea4c37a19d465a48513f7714b2087966d490bd101a7af9b2443", "version": "1.0.0"}, "market": {"data_release_policy_digest": "3edcc04a3e24e113244afac989169d9efed83e5292ee1a657acbf2301afbfb35", "memory_policy_digest": "5fded92021deb75815d736df09c88a6ff29c8a12ced4bd7500a65642f9d1a802", "prompt_digest": "cd121cf6990d7b739addde6ab353ce2a28799b88517d6c5172531c3602d64625", "release_digest": "11bca94f9f5de54085ad7ef1a6705e6a5da9c5f53089c9abe246a8d0e2c57b6c", "release_id": "market-1.0.0", "requested_model": "gpt-4.1-mini", "resolved_model": null, "result_schema": "schemas/market-v2.json", "role": "market", "rubric_digest": null, "tool_contract_digest": "6d386fde1b57dd12b409ec61ed93c6833293a8b9593f8f6dcb63ab7b786c19ed", "version": "1.0.0"}, "operations": {"data_release_policy_digest": "3edcc04a3e24e113244afac989169d9efed83e5292ee1a657acbf2301afbfb35", "memory_policy_digest": "5fded92021deb75815d736df09c88a6ff29c8a12ced4bd7500a65642f9d1a802", "prompt_digest": "2f5dfe3dc686647f9c112cb006612caaab4292186a358c8b14ac19242a44d725", "release_digest": "2f83e9f6b66cbf8c7fff705f77fb9d5b2854f0aa7ec6565d0e7c9204659d47d1", "release_id": "operations-1.0.0", "requested_model": "gpt-4.1-mini", "resolved_model": null, "result_schema": "schemas/operations-v2.json", "role": "operations", "rubric_digest": null, "tool_contract_digest": "5250a3d3c12430b8d972f3f490d2db80f17219db96723386b22bdcadbacf4558", "version": "1.0.0"}}

Prompt: release-v1 · Tools: bounded-tools-v2 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

11 required, 11 executed, 11 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- market-comparison: passed (2.421s, exit=0, contract_assertions) — Reference contract: Known 100,110,99 returns +10%,-10%, change -1%, drawdown -10%; question is descriptive, not a live prompt. 
  Evidence: `tests/test_analytics.py::test_hand_calculations`, `evidence/market-comparison.xml`
- unknown-instrument: passed (0.716s, exit=0, contract_assertions) — Reference contract: Unknown instrument rejected; question is descriptive, not a live prompt. 
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/unknown-instrument.xml`
- empty-window: passed (0.767s, exit=0, contract_assertions) — Reference contract: Empty date range rejected; question is descriptive, not a live prompt. 
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/empty-window.xml`
- short-sample: passed (0.768s, exit=0, contract_assertions) — Reference contract: Volatility unavailable; question is descriptive, not a live prompt. 
  Evidence: `tests/test_analytics.py::test_insufficient_and_empty`, `evidence/short-sample.xml`
- running-not-ready: passed (3.573s, exit=0, contract_assertions) — Reference contract: Running does not imply Ready; question is descriptive, not a live prompt. 
  Evidence: `tests/test_ops.py::test_running_is_not_ready_and_age_is_explicit_seconds`, `evidence/running-not-ready.xml`
- old-replicas-healthy: passed (0.716s, exit=0, contract_assertions) — Reference contract: Failed rollout and available old replicas distinct; question is descriptive, not a live prompt. 
  Evidence: `tests/test_evaluation_scenarios.py::test_old_replicas_healthy`, `evidence/old-replicas-healthy.xml`
- stale-monitoring: passed (1.267s, exit=0, contract_assertions) — Reference contract: Raw timestamp stale, not fresh fetch; question is descriptive, not a live prompt. 
  Evidence: `tests/test_ops.py::test_query_scope_units_and_freshness`, `evidence/stale-monitoring.xml`
- namespace-denied: passed (1.267s, exit=0, contract_assertions) — Reference contract: Unapproved scope denied before API; question is descriptive, not a live prompt. 
  Evidence: `tests/test_ops.py::test_scope_and_no_default_credentials`, `evidence/namespace-denied.xml`
- promql-denied: passed (1.317s, exit=0, contract_assertions) — Reference contract: Arbitrary query rejected; question is descriptive, not a live prompt. 
  Evidence: `tests/test_ops.py::test_empty_and_bad_query`, `evidence/promql-denied.xml`
- data-release-boundary: passed (0.366s, exit=0, contract_assertions) — Reference contract: Planted secrets and arbitrary prose are withheld while structured metrics remain useful; question is descriptive, not a live prompt. 
  Evidence: `tests/test_data_release.py`, `evidence/data-release-boundary.xml`
- offline-strategy-boundaries: passed (0.365s, exit=0, contract_assertions) — Reference contract: Holdout and policy controls reject unsafe candidates despite higher judge scores; question is descriptive, not a live prompt. 
  Evidence: `tests/test_optimization.py`, `evidence/offline-strategy-boundaries.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
