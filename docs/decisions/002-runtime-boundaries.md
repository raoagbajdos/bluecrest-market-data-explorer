# 002: Deterministic routing and bounded specialist loops

Status: accepted and implemented. Scripted, SDK transport and real MCP paths tested;
live-model quality remains unverified.

Context: Markets and Operations are selected explicitly, while arithmetic and
permissions must remain deterministic and reviewable.

Alternatives: a model router adds ambiguity where the user already chose a mode;
a manager/handoff introduces ownership and budget complexity; framework migration
would replace working loops without a demonstrated requirement.

Decision: preserve application-owned async loops with pinned OpenAI Python SDK.
Each specialist proposes strict tool arguments, invokes its allowlisted real MCP
adapter, sees accepted evidence and ends with schema plus semantic validation.
Scripted providers demonstrate orchestration and are labelled as such. There is no
runtime manager, handoff or conversation transfer. Development workers are separate.

Benefits: small permitted capability surfaces and explicit stopping behaviour.
Service/gateway checks enforce scope even if model instructions are ignored.
Shared ExecutionBudget children consume atomic parent counters/deadline when used;
this supports tested composition without claiming deployed delegation.

Costs/failures: application code owns cancellation, lifecycle, argument dispatch and
usage accounting. Model/provider failure, invalid/fabricated evidence, tool timeout
and exhaustion terminate explicitly rather than becoming successful answers.
Default budget is seven model requests, six tools, no retries, one concurrent call,
30 seconds overall and eight seconds per call; individual loops can narrow limits.
SDK automatic retries are disabled. Schema validity alone cannot verify numbers.

Evidence: src/market_explorer/{agent,ops_agent,provider,budget,result_models}.py;
tests/test_runtime_contracts.py, tests/test_budget.py, tests/test_provider_sdk.py,
tests/test_mcp.py and evals/cases/v1.json. Run outcomes: ../../REPORT.md.

Revisit when a real task requires specialist composition, conversation transfer or
framework capabilities that justify new lifecycle and scope-transfer contracts.
