# Actual agent inventory

Live and scripted providers are modes of the same runtime capability, not additional
agents. No arithmetic/CSV/query/authorization LLM specialists are introduced.

| Agent/role | Configuration, inputs → outputs | Tools and scope | Delegation/budgets | Checks |
| --- | --- | --- | --- | --- |
| Market runtime | `agent.py`, provider environment and selected dataset/symbol/date context → `MarketAnalysis` legacy-compatible result/evidence | Market MCP describe/calculate/compare only; trusted CSV snapshot, approved symbols/window | No runtime delegation or handoff; default three proposals/four tools, 8-second calls, 30-second outer bound; shared budget applies when supplied | Market cases; `test_agent.py`, `test_mcp.py`, budget/result/SDK tests |
| Operations runtime | `ops_agent.py`, selected approved workload and window → `IncidentReport` facts/hypotheses/next checks | Operations MCP → authenticated gateway; owner-scoped status, events, named metrics, alerts, justified bounded logs | No runtime delegation/handoff; six tools/seven proposal opportunities, 8-second calls, 30-second outer bound; gateway separately bounded | Operations cases; `test_ops.py`, output/budget/SDK tests |
| Development coordinator | User request, root AGENTS and source → integrated checked commits and actual report | Workspace/tools under user authorization; owns packaging and integration | Delegates disjoint ownership; session/task limits, no invented persistent runtime budget | Integration results, git diffs, independent review and REPORT |
| Application engineer | Delegated task/owned UI or runtime files → patch/tests | Application-owned paths and focused checks, no company cluster or publishing | Can delegate only within authorized scope and available session slots | Existing application patch examples and rubric in DEVELOPMENT_ASSESSMENTS |
| Platform engineer | Delegated infra task → chart/scripts/CI diff | Named demo cluster only; scoped infra files | Same development task boundary; no implicit Kubernetes context | Helm/rules/schema checks and live scrape gate when available |
| Reviewer | Read-only assigned artifacts → material findings, impact, concrete correction and uncertainty | Relevant code/diff/test evidence; independently reports findings | Review is not sandbox isolation or an infallible grader | Findings checked against executable regressions; misses/false positives recorded when reference truth exists |
| Evaluation engineer (current development assignment) | Case/report/CI contracts → versioned harness and gates | Assigned eval/report/CI files; no paid calls in ordinary tests | Disjoint task ownership, not an additional runtime agent | Harness failure/missing-case/gate tests |
| Architecture/evidence engineer (current assignment) | Actual code/interfaces/history → consolidated diagrams/contracts/evidence links | Assigned documentation and diagram files | No runtime tools or handoffs; independently reviews after writing | Actual Mermaid renders and evidence-link/source review |

Development roles are native delegated session tasks guided by AGENTS.md and user
instructions. No `.codex/agents/*.toml` configuration is installed or inferred.
Project skills under `.agents/skills` package repeatable procedures; they are not
extra agents or permission isolation. Current assignment began at commit `2861224`.
Inputs/outputs/budgets are executable contracts, not model-identity or subscription
claims. Live model output quality remains unverified without a live report.

## Proposed lifecycle extension — not implemented by this documentation change

[The implementation brief](AGENT_LIFECYCLE_REQUEST.md) extends existing contracts.
Keep the following distinctions when updating this inventory after implementation:

| Proposed component | Responsibility | Authority and evidence |
| --- | --- | --- |
| Versioned release loader | Resolve reviewed instructions, model settings and tool/policy contracts. | Deterministic Python; no ability to widen gateway permissions. |
| Approved memory retrieval | Retrieve bounded, scoped, reviewed and unexpired operational lessons. | Advisory historical context, never proof of current cluster health or an instruction source. |
| Offline LLM judge | Assess relevance, evidence selection and usefulness against a versioned rubric. | Optional assessment; no tools, memory writes, production access or authority to reverse hard failures. |
| Offline candidate optimiser | Compare a bounded set of allowed strategy variations. | Cannot edit permissions, validators, rubric or holdout answers; proposes a release for human review. |
| One-shot SRE investigator | Invoke the existing operations specialist as a Kubernetes Job. | A new entry point, not a second reasoning framework; gateway access only, no Kubernetes API token. |

`AGENTS.md`, project `SKILL.md` files and MCP client configuration guide development;
they are not deployed agent identities, persistent memory or proof of learning.
`ops_agent.memory_comparisons()` concerns container RAM, not knowledge memory.
See [production prerequisites](PRODUCTION_ROADMAP.md) for enterprise scope and identity.
