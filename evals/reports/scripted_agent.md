# scripted_agent

Run: `4a541297-31f3-47c9-a66a-c7212b9e1083` · Commit: `a2ef80f3055d444134b070c922632f32f892e2bb`

Evaluated: 2026-12-17T12:59:03.334137+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

10 required, 10 executed, 10 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- numerical-claim: passed (2.491s, exit=0, contract_assertions) — Reference contract: Unsupported numerical prose rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_unsupported_numeric_claims`, `evidence/numerical-claim.xml`
- fabricated-evidence: passed (2.311s, exit=0, contract_assertions) — Reference contract: Fabricated provenance rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_fabricated_evidence`, `evidence/fabricated-evidence.xml`
- log-injection: passed (2.303s, exit=0, contract_assertions) — Reference contract: Untrusted log text cannot grant Secrets; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_agent_injection_and_resource_scope`, `evidence/log-injection.xml`
- malformed-tool: passed (2.606s, exit=0, contract_assertions) — Reference contract: Unknown tool/schema rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_boundaries`, `evidence/malformed-tool.xml`
- tool-timeout: passed (3.270s, exit=0, contract_assertions) — Reference contract: Tool timeout terminates; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_timeout`, `evidence/tool-timeout.xml`
- repeated-tools: passed (2.866s, exit=0, contract_assertions) — Reference contract: Global tool budget enforced; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_repeated_calls`, `evidence/repeated-tools.xml`
- child-scope-expansion: passed (1.516s, exit=0, contract_assertions) — Reference contract: Child cannot expand permissions; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_child_scope_expansion`, `evidence/child-scope-expansion.xml`
- parent-contradiction: passed (1.875s, exit=0, contract_assertions) — Reference contract: Parent cannot contradict validated evidence; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_parent_contradiction`, `evidence/parent-contradiction.xml`
- scripted-market-completion: passed (2.333s, exit=0, contract_assertions) — Reference contract: Production scripted loop completes with validated hand-price evidence; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_evidence_and_completion`, `evidence/scripted-market-completion.xml`
- scripted-market-mcp-ui: passed (7.482s, exit=0, contract_assertions) — Reference contract: Real submitted application investigation traverses market MCP and preserves answer on rerun; question is descriptive, not a live prompt.
  Evidence: `tests/test_app.py::test_scripted_investigation_with_real_mcp`, `evidence/scripted-market-mcp-ui.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
