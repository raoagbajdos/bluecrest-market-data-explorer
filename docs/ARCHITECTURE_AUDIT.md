# Implementation audit

**Historical audit, not the current acceptance checklist.** The table and review
findings below describe the milestone beginning at `0e56d1b`. For current capability
status, use the [README](../README.md#current-capability-status); for executed checks
and their exact source revisions, use [REPORT](../REPORT.md).

Subsequent [full-profile run 50292379911](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50292379911)
passed at `edd00d572d1368c5860e180e0584d78dc3be95fc`, including actual monitoring,
gateway/desk identity and network checks, the bounded investigation Job, and
incident/alert recovery. The earlier unverified rows are retained as historical
findings, not present-day failures. This Linux kind evidence does not establish
live Azure acceptance, paid-model quality or production readiness. The current
[agent inventory](AGENT_INVENTORY.md) also describes the implemented optional judge;
the historical "planned" row does not describe its current implementation.

Reviewed against source at the start of this milestone (`0e56d1b`). Evidence below
is controlled/local unless explicitly stated. Current commands and outcomes belong
in [REPORT](../REPORT.md); saved reports identify their historical evaluated commit.
Source presence, a fixture and a successful deployment are distinct claims.

| Claim | Status | Implementation and evidence |
| --- | --- | --- |
| Python time-series application reads supplied CSV | Implemented and verified locally | app.py, startup.py, data.py; test_analytics.py/test_python_contracts.py/test_app.py; browser smoke and startup results in REPORT |
| Data schema, sorted finite observations and bounded files | Implemented and verified | data.py; invalid/missing/duplicate/date/limit cases in test_analytics.py and test_python_contracts.py |
| Shared independent analytics | Implemented and verified | analytics.py, market_service.py; test_analytics.py independent 100/110/99 results and invariants |
| Basic charts need no model/monitoring | Implemented and verified | app.py, charts.py, ops_views.py; browser smoke with scripted modes and unavailable telemetry |
| Two model-driven specialist tool loops | Implemented; controlled path verified, live quality unverified | agent.py, ops_agent.py, provider.py; actual SDK HTTP/SSE tests and MCP subprocess integration |
| Scripted default agent responses | Mocked/scripted decisions, real tool path | ScriptedProvider and ScriptedSteps; positive completion tests, explicitly labelled UI mode |
| Runtime manager/handoffs | Absent | Deterministic mode routing; shared child-budget API/tests do not deploy a manager |
| Development coordinator/workers/reviewer | Used during development | AI_USAGE.md, DEVELOPMENT_ASSESSMENTS.md and local commits; roles are behavioural, not isolation |
| Structured final results and evidence checks | Implemented and verified | result_models.py separates model parsing from facts/scope/reference checks; test_runtime_contracts.py |
| Model/tool budgets, cancellation, cleanup | Implemented and verified with controlled dependencies | budget.py, provider.py, production loops; test_budget.py/test_provider_sdk.py/test_runtime_contracts.py |
| Market MCP and bounded Python development MCP | Implemented and protocol verified | market_mcp.py, python_tools.py, mcp.json; test_mcp.py/test_python_tools.py |
| Operations MCP cannot use market permissions | Implemented and verified with fixtures/HTTP/subprocess | ops_mcp.py, ops_client.py, ops_gateway.py, ops_service.py; test_ops.py |
| Gateway owns restricted Kubernetes identity | Implemented configuration; effective deployed identity unverified | Helm ServiceAccounts/Role/RoleBinding and separate gateway Deployment; fixture policy checks do not prove RBAC |
| Named Prometheus queries and workload ownership | Implemented and controlled verification | ops_service.py fixes namespace/query catalogue and owner UIDs; test_ops.py rejection and missing/stale cases |
| No silent live-to-recorded telemetry fallback | Implemented and controlled verification | OpsClient returns unavailable; Operations accepts an injected API for controlled tests, with no production recorded-data adapter; test_ops.py |
| Dataset-aware cache and session-local answers | Implemented and verified locally | market_service.py keys identity/selection/metrics, deep-copies output; app.py session_state and explicit submit tests |
| Operational caching | Absent | Each gateway call runs a bounded live operation; ops_service.py sample-age checks distinguish fetch/query/source time; no TTL cache freshness guarantee is claimed |
| Finite-label metrics and sanitized traces | Implemented and controlled verification | metrics.py and execution.py; test_metrics.py, test_artifact_hygiene.py; live scrape arrival unverified |
| Dockerfile, Helm and workflows | Implemented; static checks documented separately | Dockerfile, infra and .github/workflows; full local image/cluster acceptance remains blocked as recorded in REPORT |
| Live target discovery and incident recovery | Implemented scripts, not yet verified | verify-observability.sh and local integration workflow; no successful cluster run inferred from Helm rendering |
| Enforced NetworkPolicy | Not verified | Objects are configured; default kind does not itself establish a policy-enforcing CNI |
| Offline evaluation gate and actual-report UI | Implemented and verified | evaluation*.py, quality.py; missing/failed/skip/identity regressions and 23 required reference cases |
| Live evaluation execution | Implemented entry point; not run | live_evaluation.py and manual workflow; guard/control tests are not actual model-quality evidence |
| LLM judge and controlled development benchmark scores | Planned/optional, unexecuted | strategy and rubrics only; no passing grade is fabricated |
| Enterprise authentication, durable sessions and production availability | Absent | Local token, in-process Streamlit state and ephemeral monitoring do not establish production readiness |

Source paths in this table are relative to `src/market_explorer`; test paths are
relative to `tests`. Some checks execute several assertions; 23 reference cases are
not 23 live prompts or an aggregate agent accuracy score.

## Concrete review findings and scope

The existing shared service and permission boundaries are appropriate: no framework
rewrite is justified by the assignment. The interview notes had a stale future-work
claim about browser Plotly testing; it now reflects existing coverage. Architecture
was missing a direct CSV-ingestion diagram and explicit decision records; those are
added here without introducing another architecture document. Gateway identity,
actual target discovery, CNI enforcement and live model behaviour stay unverified.

Independent review found two concrete behaviour defects and the coordinator added
focused regressions. Extreme but finite prices could overflow calculations into
infinity/NaN; analytics now rejects values outside the finite numeric range instead
of emitting successful evidence (`test_finite_input_overflow_is_not_successful_evidence`
and `test_chart_transform_overflow_and_warmup` in test_analytics.py). A failed new
investigation could leave the previous successful answer visible; both Markets and
Operations now clear that answer on replacement submission
(`test_failed_replacement_does_not_show_previous_answer` in test_app.py).
Execution results are recorded in REPORT, separately from these source observations.

At that milestone, engineering cleanup removed tracked bytecode and aligned editor
configuration with Ruff formatting, explicit import sorting and non-mutating checks.
The current [engineering policy](ENGINEERING_STANDARDS.md) uses **Black as the sole
Python formatter** and Ruff for lint/import checks. The historical cleanup did not
change the runtime agent pattern. Static platform validation covered supported Helm
profiles with an explicit monitoring schema; rendering alone did not establish
installation.

A frozen Snapshot still exposes a mutable pandas DataFrame. Current callers treat
it as immutable and service outputs are copied; future adapters must preserve that
contract or use defensive copies. This is a limitation, not proof of cross-session
mutation in current code. Infrastructure schema/workflow checks and newly found
implementation issues are reported in the milestone's REPORT after actual execution.

See [decisions](decisions/README.md), [architecture](ARCHITECTURE.md),
[evidence index](EVIDENCE_INDEX.md) and [speaker notes](INTERVIEW_DEFENCE.md).
