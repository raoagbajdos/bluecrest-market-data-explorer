# integration

Run: `70996097-5cc2-443e-9227-dc3be69dc6b6` · Commit: `a2ef80f3055d444134b070c922632f32f892e2bb`

Evaluated: 2026-12-17T12:58:48.039041+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

4 required, 4 executed, 4 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- prometheus-unavailable: passed (1.231s, exit=0, contract_assertions) — Reference contract: Real HTTP/MCP unavailable path; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_prometheus_unavailable_no_zero`, `evidence/prometheus-unavailable.xml`
- sdk-wire-loop: passed (4.234s, exit=0, contract_assertions) — Reference contract: Actual pinned SDK HTTP adapter, usage and next model step validated; question is descriptive, not a live prompt.
  Evidence: `tests/test_provider_sdk.py::test_real_sdk_http_adapter_usage_next_step_and_cleanup`, `evidence/sdk-wire-loop.xml`
- market-mcp-protocol: passed (3.410s, exit=0, contract_assertions) — Reference contract: Actual market MCP initialize/discover/invoke/invalid/shutdown; question is descriptive, not a live prompt.
  Evidence: `tests/test_mcp.py::test_real_protocol`, `evidence/market-mcp-protocol.xml`
- operations-mcp-protocol: passed (4.922s, exit=0, contract_assertions) — Reference contract: Actual operations MCP discovery, strict rejection and explicit unavailable result; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_real_operations_mcp`, `evidence/operations-mcp-protocol.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
