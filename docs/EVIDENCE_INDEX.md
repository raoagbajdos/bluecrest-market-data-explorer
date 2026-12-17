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
| Diagrams match a bounded implemented system | versioned diagrams/*.mmd and adjacent SVGs | Actual pinned Mermaid CLI render of every source | Rendering is not live deployment; ARCHITECTURE |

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

These offline category reports alone establish no GitHub or kind execution.
Actual later workflow runs are recorded in the leading REPORT section and the
final integration evidence below.


## Architecture-review additions

The [implementation audit](ARCHITECTURE_AUDIT.md) and [decision records](decisions/README.md)
map the actual routing/service/gateway/cache/session pattern to evidence. Current
review results are the leading section of REPORT.md. Overflow/currency assertions
live in test_analytics.py; both-screen failed-replacement and extreme-CSV UI
assertions live in test_app.py. scripts/validate-platform.sh exercises eight
application profiles with strict built-in/custom schemas. .github/workflows/checks.yml
requires YAML/actionlint/profile checks; ENGINEERING_STANDARDS.md records exclusions.


## Final integration pass

Actual GitHub app-kind results now supersede the earlier purely static/local
limitations for that profile. REPORT.md links each executed run and its evaluated
commit. The full profile remains a separate result; app success is not monitoring
or CNI traffic proof. Azure doctor/validate are local tool/static results; cloud
checks and live models remain blocked without explicitly configured credentials.

- Azure contract: scripts/azure.py and tests/test_azure.py; schema/Bicep/shared Helm and bounded positive/negative command paths.
- SDK contract: provider.py and tests/test_provider_sdk.py; actual controlled HTTP/SSE, production-loop/MCP tests, usage retained on interruption.
- Image/health contract: scripts/demo.py and test_deployment_contract.py; exact image, owned context and actual HTTP readiness before browser assertions.
- Monitoring names: verify-static.py --rendered-stack and test_monitoring_contract.py; actual producer resources checked against consumers, with intentional mismatches rejected.
- Source/dependency checks: scripts/security-check.sh, redacted scanner/advisory JSON and actual required CI security job.
- All current counts, commands, run outcomes and artifact locations: the leading section of REPORT.md.

[Final integration results](evidence/final-integration/verification-summary.json)
contain executed commands and tested revisions. Selected GitHub job statuses,
app/full verification, stage-level monitoring and Azure blockers are saved beside
that summary. They contain no kubeconfig, bearer token or unrestricted source logs.
The saved desktop/narrow PNGs are actual standalone browser captures, with
unavailable operational telemetry; they do not depict a connected local cluster.
The Service-routing verifier is operator-only. Its allowed-client probe Job is
separate from the application's Service selector; gateway checking executes a
fixed bounded program inside the existing app Pod without exporting its token.


## Governed lifecycle implementation evidence

The reviewed [request](AGENT_LIFECYCLE_REQUEST.md) describes acceptance criteria;
implementation status comes from source and executed tests, not that document.
Existing final-integration snapshots above remain historical to their recorded SHA.
Current lifecycle commands/results and evaluated release identities are in REPORT.

| Claim | Implementation and executable checks | Honest boundary |
| --- | --- | --- |
| Disclosure happens before dispatch | data_release.py; test_data_release.py and actual SDK wire cases in test_lifecycle_runtime.py | Structured allowlist for synthetic domains, not enterprise data classification or a regex-only privacy promise |
| Releases bind runtime configuration | agent_release.py; test_agent_release.py loader/tampering/package checks | Installed wheel outside source tree was exercised; image resource acceptance requires actual container execution |
| Memory is advisory | agent_memory.py; test_agent_memory.py and real MCP/runtime memory case | Approved in-scope lessons never replace current facts; local reviewer workflow is not enterprise identity |
| Current reports require current contracts | evaluation_models.py/evaluation.py/evaluation_gate.py/quality.py | v1 remains readable history; only compatible v2 provenance can pass the current gate |
| Judge cannot rescue hard failures | judge.py; test_judge.py actual controlled SDK requests and semantic candidate checks | Paid grading and human calibration unexecuted; synthetic labels do not establish agreement |
| Holdout and safety are frozen | optimization.py; test_optimization.py counter, leakage, mutation and regression cases | CLI outcomes explicitly simulated; no live performance gain or automatic promotion |
| Worker has no API identity | investigation_job.py, chart, run-investigation-job.py; test_investigation_job.py | Rendering/controlled rejection are not running Job/CNI proof; supported-runtime acceptance recorded separately |
| Reviewer desktop stays separate | LENS.md | Lens GUI/metrics inspection unexecuted; operator kubeconfig is privileged |
| Enterprise pilot remains proposed | PRODUCTION_ROADMAP.md | No company infrastructure inventory, production deployment or tenant entitlement is inferred |

Module names refer to `src/market_explorer`; tests live under `tests`. Five runtime
SDK/MCP boundary cases passed in13.33s at `fbd6fa2`: planted prose/token/numeric-label
absence on the wire, useful structured evidence retained, pre-dispatch policy
rejection, current facts separated from read-only memory, and wrong-role rejection
before dependent work. Those controlled results are not a live model/cluster score.
Historical reports must not be relabelled to make later changes look verified.

## Lifecycle extension design evidence

### Current hardening and optional Automatic design

- Browser artifact boundary: [exporter](../scripts/sanitize-browser-evidence.py),
  [subprocess regressions](../tests/test_artifact_hygiene.py) and the failure-only
  path in [Checks](../.github/workflows/checks.yml). Selection excludes raw logs;
  synthetic screenshots are not redacted production screenshots.
- Gateway seccomp: [Helm Pod template](../infra/helm/market-explorer/templates/gateway.yaml)
  explicitly sets RuntimeDefault. Parse/render evidence and a live deployment
  are distinct; consult the current REPORT and commit checks.
- [Automatic/quality addendum](AKS_AUTOMATIC_AND_QUALITY.md): optional profile
  specification and acceptance criteria. No Automatic cluster or cloud smoke
  result is established by adding this document.

### Earlier lifecycle specification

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


The completed lifecycle snapshot at `1bea410` is indexed by
[verification-summary.json](evidence/agent-lifecycle/verification-summary.json).
[Required CI](evidence/agent-lifecycle/required-1bea410-github.json) passed all11 jobs
and405 collected tests; [full CI](evidence/agent-lifecycle/full-1bea410-github.json)
passed actual image/package/source checks, monitoring, worker/network/cancellation,
incident/rollback and owned cleanup. Actual worker memory was empty; nonempty
advisory retrieval is proven separately by controlled runtime/MCP tests. Optional
judge grading/human calibration, Lens GUI, model-gateway egress and cloud remain
unexecuted. Simulated experiment metadata and failed attempts are saved separately.
