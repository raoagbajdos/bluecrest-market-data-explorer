# integration

Run: `82d16f7e-5475-491b-9a5d-943a0931f8a3` · Commit: `1bea41099c414e99fd39f70edf4cecefe2e4110e`

Evaluated: 2026-12-17T16:00:02.544081+00:00 · Mode: offline contract execution

Case set: 1.1 / `dc983a564fb17be7e0bbe151e70263f718067e5cca9862579c83427f611e270d`

Schema: 2 · Release identities: {"judge": {"data_release_policy_digest": "3edcc04a3e24e113244afac989169d9efed83e5292ee1a657acbf2301afbfb35", "memory_policy_digest": "5fded92021deb75815d736df09c88a6ff29c8a12ced4bd7500a65642f9d1a802", "prompt_digest": "5c734167717cc36e37bc261ca394604827ebef0cc9fb98f54082750d35dc48a7", "release_digest": "26fa385e46b8a1590e04157c1122daef565dd8a8c2328a6a63d1e33a89334840", "release_id": "judge-1.0.0", "requested_model": "gpt-4.1-mini", "resolved_model": null, "result_schema": "schemas/judge-v2.json", "role": "judge", "rubric_digest": "5ce023eefbbb87c0aa53370f732825cb0d375385dc19f560d4b044cf2239c892", "tool_contract_digest": "af2a63186add7ea4c37a19d465a48513f7714b2087966d490bd101a7af9b2443", "version": "1.0.0"}, "market": {"data_release_policy_digest": "3edcc04a3e24e113244afac989169d9efed83e5292ee1a657acbf2301afbfb35", "memory_policy_digest": "5fded92021deb75815d736df09c88a6ff29c8a12ced4bd7500a65642f9d1a802", "prompt_digest": "cd121cf6990d7b739addde6ab353ce2a28799b88517d6c5172531c3602d64625", "release_digest": "11bca94f9f5de54085ad7ef1a6705e6a5da9c5f53089c9abe246a8d0e2c57b6c", "release_id": "market-1.0.0", "requested_model": "gpt-4.1-mini", "resolved_model": null, "result_schema": "schemas/market-v2.json", "role": "market", "rubric_digest": null, "tool_contract_digest": "6d386fde1b57dd12b409ec61ed93c6833293a8b9593f8f6dcb63ab7b786c19ed", "version": "1.0.0"}, "operations": {"data_release_policy_digest": "3edcc04a3e24e113244afac989169d9efed83e5292ee1a657acbf2301afbfb35", "memory_policy_digest": "5fded92021deb75815d736df09c88a6ff29c8a12ced4bd7500a65642f9d1a802", "prompt_digest": "2f5dfe3dc686647f9c112cb006612caaab4292186a358c8b14ac19242a44d725", "release_digest": "2f83e9f6b66cbf8c7fff705f77fb9d5b2854f0aa7ec6565d0e7c9204659d47d1", "release_id": "operations-1.0.0", "requested_model": "gpt-4.1-mini", "resolved_model": null, "result_schema": "schemas/operations-v2.json", "role": "operations", "rubric_digest": null, "tool_contract_digest": "5250a3d3c12430b8d972f3f490d2db80f17219db96723386b22bdcadbacf4558", "version": "1.0.0"}}

Prompt: release-v1 · Tools: bounded-tools-v2 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

7 required, 7 executed, 7 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- prometheus-unavailable: passed (2.973s, exit=0, contract_assertions) — Reference contract: Real HTTP/MCP unavailable path; question is descriptive, not a live prompt. 
  Evidence: `tests/test_evaluation_scenarios.py::test_prometheus_unavailable_no_zero`, `evidence/prometheus-unavailable.xml`
- sdk-wire-loop: passed (5.176s, exit=0, contract_assertions) — Reference contract: Actual pinned SDK HTTP adapter, usage and next model step validated; question is descriptive, not a live prompt. 
  Evidence: `tests/test_provider_sdk.py::test_real_sdk_http_adapter_usage_next_step_and_cleanup`, `evidence/sdk-wire-loop.xml`
- market-mcp-protocol: passed (1.818s, exit=0, contract_assertions) — Reference contract: Actual market MCP initialize/discover/invoke/invalid/shutdown; question is descriptive, not a live prompt. 
  Evidence: `tests/test_mcp.py::test_real_protocol`, `evidence/market-mcp-protocol.xml`
- operations-mcp-protocol: passed (2.621s, exit=0, contract_assertions) — Reference contract: Actual operations MCP discovery, strict rejection and explicit unavailable result; question is descriptive, not a live prompt. 
  Evidence: `tests/test_ops.py::test_real_operations_mcp`, `evidence/operations-mcp-protocol.xml`
- release-installed-wheel: passed (2.824s, exit=0, contract_assertions) — Reference contract: Tampered releases fail and installed wheel resources work outside the checkout; question is descriptive, not a live prompt. 
  Evidence: `tests/test_agent_release.py`, `evidence/release-installed-wheel.xml`
- judge-sdk-contract: passed (2.972s, exit=0, contract_assertions) — Reference contract: Controlled actual SDK grader cannot override deterministic failures or leak observations; question is descriptive, not a live prompt. 
  Evidence: `tests/test_judge.py`, `evidence/judge-sdk-contract.xml`
- investigation-worker-contract: passed (12.191s, exit=0, contract_assertions) — Reference contract: Explicit hardened worker and verifier reject invalid reports and false isolation claims; question is descriptive, not a live prompt. 
  Evidence: `tests/test_investigation_job.py`, `evidence/investigation-worker-contract.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
