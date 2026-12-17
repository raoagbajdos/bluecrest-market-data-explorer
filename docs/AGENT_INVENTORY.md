# Actual agent inventory

Live and scripted providers are modes of the same runtime capability, not additional
agents. No arithmetic/CSV/query/authorization LLM specialists are introduced.

| Agent/role | Configuration, inputs → outputs | Tools and scope | Delegation/budgets | Checks |
| --- | --- | --- | --- | --- |
| Market runtime | `agent.py`, verified market release and approved dataset/symbol/date context → `MarketAnalysis` with release/build provenance | Market MCP describe/calculate/compare only; trusted CSV snapshot, approved symbols/window | No runtime delegation or handoff; default three proposals/four tools, 8-second calls, 30-second outer bound; shared budget applies when supplied | Market cases; `test_agent.py`, `test_mcp.py`, budget/result/SDK tests |
| Operations runtime | `ops_agent.py`, verified operations release, approved workload/window and optional advisory memory → `IncidentReport` with current facts and provenance | Operations MCP → authenticated gateway; owner-scoped status, events, named metrics, alerts, justified bounded logs | No runtime delegation/handoff; six tools/seven proposal opportunities, 8-second calls, 30-second outer bound; gateway separately bounded | Operations cases; `test_ops.py`, output/budget/SDK tests |
| Development coordinator | User request, root AGENTS and source → integrated checked commits and actual report | Workspace/tools under user authorization; owns packaging and integration | Delegates disjoint ownership; session/task limits, no invented persistent runtime budget | Integration results, git diffs, independent review and REPORT |
| Application engineer | Delegated task/owned UI or runtime files → patch/tests | Application-owned paths and focused checks, no company cluster or publishing | Can delegate only within authorized scope and available session slots | Existing application patch examples and rubric in DEVELOPMENT_ASSESSMENTS |
| Platform engineer | Delegated infra task → chart/scripts/CI diff | Named demo cluster only; scoped infra files | Same development task boundary; no implicit Kubernetes context | Helm/rules/schema checks and live scrape gate when available |
| Reviewer | Read-only assigned artifacts → material findings, impact, concrete correction and uncertainty | Relevant code/diff/test evidence; independently reports findings | Review is not sandbox isolation or an infallible grader | Findings checked against executable regressions; misses/false positives recorded when reference truth exists |
| Evaluation engineer (current development assignment) | Case/report/CI contracts → versioned harness and gates | Assigned eval/report/CI files; no paid calls in ordinary tests | Disjoint task ownership, not an additional runtime agent | Harness failure/missing-case/gate tests |
| Architecture/evidence engineer (current assignment) | Actual code/interfaces/history → consolidated diagrams/contracts/evidence links | Assigned documentation and diagram files | No runtime tools or handoffs; independently reviews after writing | Actual Mermaid renders and evidence-link/source review |

Development roles are native delegated session tasks guided by AGENTS.md and user
instructions. No `.codex/agents/*.toml` configuration is installed or inferred.
Project skills under `.agents/skills` package repeatable procedures; they are not
extra agents or permission isolation. The historical evaluation assignment began at commit `2861224`; the lifecycle
implementation starts from the newer verified baseline recorded in REPORT.
Inputs/outputs/budgets are executable contracts, not model-identity or subscription
claims. Live model output quality remains unverified without a live report.

## Lifecycle components and authority

| Component | Implemented responsibility | Authority and evidence boundary |
| --- | --- | --- |
| Role release loader | Verifies packaged prompt, schema, provider/budget and policy configuration plus canonical release identity. | Deterministic Python; cannot widen code allowlists or gateway RBAC. Installed-wheel and image resources require distinct checks. |
| Structured data release | Projects approved numeric/status fields before SDK dispatch, persistence and trace output. | No LLM decides whether it may see raw logs. Transformed observations retain source references and new hashes. |
| Reviewed memory | Bounded retrieval of approved, scoped, unexpired finite lessons. | Advisory historical context only; local review CLI is not enterprise authentication. Snapshot/record IDs accompany runtime provenance. |
| Optional LLM judge | Tool-free SDK assessment under a versioned rubric and separate report execution kind. | Hard failures remain authoritative. Offline transport tests do not establish actual model grades, calibration or human agreement. |
| Offline optimiser | Finite strategy comparison with frozen controls, lineage and holdout discipline. | CLI results are explicitly simulated; no live improvement or automatic promotion. Human review remains required. |
| Explicit investigator Job | Additional entry point to the existing operations loop/MCP/gateway. | No Kubernetes API token or remediation permission; hosted model calls disabled. Static/rendered tests are separate from actual Job/CNI acceptance. |

These components do not increase the number of reasoning frameworks or create a
manager/handoff topology. The judge is an optional assessor, memory is a store and
retriever, and release/policy checks are deterministic Python. `AGENTS.md`, project
skills and MCP client configuration guide development, not runtime authorization.
`ops_agent.memory_comparisons()` still concerns container RAM, distinct from the
persistent lesson store. See [the lifecycle decision](decisions/agent-lifecycle.md),
[request](AGENT_LIFECYCLE_REQUEST.md) and [production roadmap](PRODUCTION_ROADMAP.md).
