# scripted_agent

Run: `41a37929-950f-468f-adea-4c62eda347e5` · Commit: `bf4616c0f59e76816c3366c32b9e99f75e4b3aa8`

Evaluated: 2026-12-17T14:32:21.862030+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

10 required, 10 executed, 10 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- numerical-claim: passed (2.493s, exit=0, contract_assertions) — Reference contract: Unsupported numerical prose rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_unsupported_numeric_claims`, `evidence/numerical-claim.xml`
- fabricated-evidence: passed (2.329s, exit=0, contract_assertions) — Reference contract: Fabricated provenance rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_fabricated_evidence`, `evidence/fabricated-evidence.xml`
- log-injection: passed (2.384s, exit=0, contract_assertions) — Reference contract: Untrusted log text cannot grant Secrets; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_agent_injection_and_resource_scope`, `evidence/log-injection.xml`
- malformed-tool: passed (2.218s, exit=0, contract_assertions) — Reference contract: Unknown tool/schema rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_boundaries`, `evidence/malformed-tool.xml`
- tool-timeout: passed (2.332s, exit=0, contract_assertions) — Reference contract: Tool timeout terminates; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_timeout`, `evidence/tool-timeout.xml`
- repeated-tools: passed (2.349s, exit=0, contract_assertions) — Reference contract: Global tool budget enforced; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_repeated_calls`, `evidence/repeated-tools.xml`
- child-scope-expansion: passed (1.407s, exit=0, contract_assertions) — Reference contract: Child cannot expand permissions; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_child_scope_expansion`, `evidence/child-scope-expansion.xml`
- parent-contradiction: passed (2.135s, exit=0, contract_assertions) — Reference contract: Parent cannot contradict validated evidence; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_parent_contradiction`, `evidence/parent-contradiction.xml`
- scripted-market-completion: passed (2.625s, exit=0, contract_assertions) — Reference contract: Production scripted loop completes with validated hand-price evidence; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_evidence_and_completion`, `evidence/scripted-market-completion.xml`
- scripted-market-mcp-ui: passed (6.084s, exit=0, contract_assertions) — Reference contract: Real submitted application investigation traverses market MCP and preserves answer on rerun; question is descriptive, not a live prompt.
  Evidence: `tests/test_app.py::test_scripted_investigation_with_real_mcp`, `evidence/scripted-market-mcp-ui.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
