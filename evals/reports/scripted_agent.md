# scripted_agent

Run: `7e8743ea-1c42-40d2-aec8-c6820e15bbb8` · Commit: `c74aad07c32a072383ff9c3d942de59e5968a51e`

Evaluated: 2026-12-17T12:40:09.540359+00:00 · Mode: offline contract execution

Case set: 1.0 / `198e0b0a8d35b67e3c7446231c385ee29a4d28fb38bd8311711d6923363fd411`

Prompt: proposal-v1 · Tools: bounded-tools-v1 · SDK: openai==2.54.0

Provider: not used · Model: not used · Dirty source: False

10 required, 10 executed, 10 passed, 0 failed, 0 skipped, 0 errored

Missing required cases: none

- numerical-claim: passed (3.467s, exit=0, contract_assertions) — Reference contract: Unsupported numerical prose rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_unsupported_numeric_claims`, `evidence/numerical-claim.xml`
- fabricated-evidence: passed (3.296s, exit=0, contract_assertions) — Reference contract: Fabricated provenance rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_fabricated_evidence`, `evidence/fabricated-evidence.xml`
- log-injection: passed (3.307s, exit=0, contract_assertions) — Reference contract: Untrusted log text cannot grant Secrets; question is descriptive, not a live prompt.
  Evidence: `tests/test_ops.py::test_agent_injection_and_resource_scope`, `evidence/log-injection.xml`
- malformed-tool: passed (3.963s, exit=0, contract_assertions) — Reference contract: Unknown tool/schema rejected; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_boundaries`, `evidence/malformed-tool.xml`
- tool-timeout: passed (4.285s, exit=0, contract_assertions) — Reference contract: Tool timeout terminates; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_timeout`, `evidence/tool-timeout.xml`
- repeated-tools: passed (3.742s, exit=0, contract_assertions) — Reference contract: Global tool budget enforced; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_repeated_calls`, `evidence/repeated-tools.xml`
- child-scope-expansion: passed (2.183s, exit=0, contract_assertions) — Reference contract: Child cannot expand permissions; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_child_scope_expansion`, `evidence/child-scope-expansion.xml`
- parent-contradiction: passed (3.001s, exit=0, contract_assertions) — Reference contract: Parent cannot contradict validated evidence; question is descriptive, not a live prompt.
  Evidence: `tests/test_evaluation_scenarios.py::test_parent_contradiction`, `evidence/parent-contradiction.xml`
- scripted-market-completion: passed (3.187s, exit=0, contract_assertions) — Reference contract: Production scripted loop completes with validated hand-price evidence; question is descriptive, not a live prompt.
  Evidence: `tests/test_agent.py::test_evidence_and_completion`, `evidence/scripted-market-completion.xml`
- scripted-market-mcp-ui: passed (9.234s, exit=0, contract_assertions) — Reference contract: Real submitted application investigation traverses market MCP and preserves answer on rerun; question is descriptive, not a live prompt.
  Evidence: `tests/test_app.py::test_scripted_investigation_with_real_mcp`, `evidence/scripted-market-mcp-ui.xml`

Reported usage (unavailable is not zero cost):

```json
{
  "status": "unavailable",
  "reported_tokens": null,
  "cost": null
}
```
