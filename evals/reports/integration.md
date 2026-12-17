# integration

Run: `3a1c475a-582d-458f-820d-ce5a8cc17c5d` · Commit: `43df66238d017165f4537a6cd761581115a0c7ac`

Evaluated: 2026-12-17T12:30:53.298066+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

4 required, 4 executed, 4 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- prometheus-unavailable: passed (1.837s, exit=0, contract_assertions) — Reference contract: Real HTTP/MCP unavailable path; question is descriptive, not a live prompt. 
  Evidence: `tests/test_evaluation_scenarios.py::test_prometheus_unavailable_no_zero`, `evidence/prometheus-unavailable.xml`
- sdk-wire-loop: passed (5.549s, exit=0, contract_assertions) — Reference contract: Actual pinned SDK HTTP adapter, usage and next model step validated; question is descriptive, not a live prompt. 
  Evidence: `tests/test_provider_sdk.py::test_real_sdk_http_adapter_usage_next_step_and_cleanup`, `evidence/sdk-wire-loop.xml`
- market-mcp-protocol: passed (3.659s, exit=0, contract_assertions) — Reference contract: Actual market MCP initialize/discover/invoke/invalid/shutdown; question is descriptive, not a live prompt. 
  Evidence: `tests/test_mcp.py::test_real_protocol`, `evidence/market-mcp-protocol.xml`
- operations-mcp-protocol: passed (4.471s, exit=0, contract_assertions) — Reference contract: Actual operations MCP discovery, strict rejection and explicit unavailable result; question is descriptive, not a live prompt. 
  Evidence: `tests/test_ops.py::test_real_operations_mcp`, `evidence/operations-mcp-protocol.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
