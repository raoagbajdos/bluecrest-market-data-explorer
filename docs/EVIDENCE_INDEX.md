# Evidence index

This is a claim map, not another results database. Current execution counts and
commands are in [REPORT](../REPORT.md); machine-readable case reports carry their
own commit/case-set identity. Earlier commits and example reports are historical.

| Claim | Implementation | Test/evaluation evidence | Result and diagram/runbook |
| --- | --- | --- | --- |
| Financial values are deterministic | data.py, analytics.py, market_service.py | test_analytics.py hand fixture/invariants; versioned market comparison/unknown/empty/insufficient cases | Actual current run in REPORT; market-sequence diagram, DATA_CONTRACT |
| Market agent cannot access infrastructure | agent.py, market_mcp.py strict registry | test_agent.py, test_mcp.py unsupported tool/provenance cases | Production MCP calls versus scripted decisions distinguished; market-sequence |
| Operations authorization is scoped | ops_service.py, ops_gateway.py, ops_mcp.py | test_ops.py owner UIDs, arbitrary PromQL/namespace/log/Secrets boundaries | Fixture/HTTP evidence in REPORT; deployment-trust, RUNBOOK |
| Running is not readiness | ops_service.py, ops_views.py | Running-unready fixture and explicit readiness/age test; rollout cases | Fixture is not actual cluster state; operations-sequence |
| Missing/stale telemetry is not healthy zero | ops_service.py and fixed query catalogue | Empty/NaN/stale/unit/request comparison fixtures | Query parsing versus live samples separate; monitoring-flow, OBSERVABILITY |
| Registry and answer reruns are bounded | metrics.py, market_service.py, app.py | test_metrics.py, test_app.py, browser smoke | Actual HTTP/browser evidence in REPORT; system-context |
| Provider adapter uses actual supported SDK | provider.py, OpenAI adapters | test_provider_sdk.py controlled HTTP wire tests, SDK version pin | Controlled transport is not live model/token cost; market-sequence |
| Budget and final-output checks protect composition | budget.py, result_models.py, production loops | test_budget.py, test_runtime_contracts.py; forbidden child/contradictory parent cases | No deployed handoff/coordinator claim; agent-state |
| Required omissions/failures cannot pass | evaluation*.py and CI | test_evaluation*.py failing/missing/duplicate/empty/report cases | Actual report exit codes in REPORT; ci-evaluation |
| Quality page uses real evidence | quality view and evaluation report models | UI/report validity and historical-commit tests | Missing report is not run; system-context |
| Monitoring profile is correctly configured | infra/monitoring, app chart, verifier scripts | Helm, kubeconform, promtool and decoded dashboard parsing | Live scrape/RBAC/incident gates remain separate; monitoring-flow, DEMO |
| Development reviewer findings were useful | scoped historical diffs | git show d22f5ee, 4b3fdad, 5383d84 and regressions | Limited task evidence, no broad reliability score; development-workflow |
| Diagrams match a bounded implemented system | eight diagrams/*.mmd and adjacent SVGs | Actual pinned Mermaid CLI render of every source | Rendering is not live deployment; ARCHITECTURE |

Module paths above refer to src/market_explorer; tests refer to tests/. Cases live
under evals/ and use one versioned schema. See [Evaluation strategy](EVALUATION_STRATEGY.md)
for categories and limitations and [Development assessments](DEVELOPMENT_ASSESSMENTS.md)
for role rubrics and historical patch artifacts. Optional live/judge capabilities
remain not run without their actual reports; no grade substitutes for hard checks.


## Saved execution artefacts

The versioned examples in [evals/reports](../evals/reports) are actual runs, each
carrying its evaluated commit, configuration and case-set hash. They intentionally
remain historical after later documentation commits. Local current reports at the
trusted EVAL_REPORT_DIR can be regenerated and checked against the current SHA.
Never overwrite their commit field to make historical evidence appear current.

| Claim | Concrete saved reference |
| --- | --- |
| Known financial fixture and deterministic boundaries | deterministic.json / deterministic.xml / evidence/market-comparison.xml |
| Actual SDK wire and MCP execution | integration.json with sdk-wire-loop, market-mcp-protocol and operations-mcp-protocol cases |
| Useful and bounded scripted behaviour | scripted_agent.json, positive completion and real AppTest/MCP cases alongside malicious/timeout/budget cases |
| Missing/failing evidence fails closed | test_evaluation.py actual failing pytest process; REPORT CLI negative controls (fixtures kept separate from passing examples) |
| Full suite versus representative catalogue | REPORT and checks/full-suite.xml; the 23-case catalogue does not replace regression pytest |
| Live/judge/development benchmarks | Not executed; no passing report or broad performance percentage is inferred |

CI was implemented and its local components exercised, but no GitHub workflow
execution or full local kind acceptance is claimed from these offline reports.


## Architecture-review additions

The [implementation audit](ARCHITECTURE_AUDIT.md) and [decision records](decisions/README.md)
map the actual routing/service/gateway/cache/session pattern to evidence. Current
review results are the leading section of REPORT.md. Overflow/currency assertions
live in test_analytics.py; both-screen failed-replacement and extreme-CSV UI
assertions live in test_app.py. scripts/validate-platform.sh exercises eight
application profiles with strict built-in/custom schemas. .github/workflows/checks.yml
requires YAML/actionlint/profile checks; ENGINEERING_STANDARDS.md records exclusions.

## Lifecycle extension design evidence

The lifecycle documentation update is a repository audit and implementation plan.
Its [prompt](AGENT_LIFECYCLE_REQUEST.md), [Lens guide](LENS.md) and
[enterprise roadmap](PRODUCTION_ROADMAP.md) do not establish runtime capabilities.

| Proposed claim | Evidence required before advertising it |
| --- | --- |
| Immutable agent releases | Executed manifest/hash/configuration mismatch tests; packaged image resolves the same release without a Git worktree. |
| Scoped approved memory | Pending/expired/cross-scope/injection/deletion tests; fixed evaluation snapshot; no historical fact promoted to current evidence. |
| Useful LLM judging | Real typed adapter checks plus separately recorded model grading and human calibration; no deterministic gate overridden. |
| Improved candidate strategy | Comparable baseline/challenger runs, untouched final holdout, budgets and human promotion record; no broad claim from toy fixtures. |
| Independent in-cluster investigator | Actual named-kind Job, exit state, gateway evidence, identity/traffic denial tests and cleaned-up resources. |
| Lens integration | Actual desktop connection and relevant views/metrics inspected under the documented credential; kubectl alone is insufficient. |
| Confidential hybrid deployment | Approved local disclosure policy, effective identity/egress controls and a verified enterprise pilot; synthetic logs cannot prove this. |

Historical results retain their original commit. The required evidence is not
substituted by adding a document, an unchecked TODO, a model-generated score or a
configured workflow.
