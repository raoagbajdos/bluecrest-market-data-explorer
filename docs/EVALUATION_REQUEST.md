# User evaluation milestone request

Preserved user-supplied request, 2026-12-17.

Extend the existing BlueCrest project with a coherent evaluation,
LLM-SDK verification and architecture-documentation system.

Preserve the market application, branding, Kubernetes deployment,
Prometheus/Grafana monitoring, restricted operations gateway and existing
agent boundaries.

Inspect the repository first. Reuse and improve existing tests, evaluation
cases and documentation. Do not create competing evaluation frameworks or
duplicate architecture documents.

This milestone must make the project's correctness and agent behaviour
reviewable through executable checks and real evidence.

############################################################
1. DEFINE THE EVALUATION LAYERS
############################################################

Keep these categories separate:

A. Deterministic Python tests.
B. SDK, MCP and infrastructure integration tests.
C. Scripted-agent orchestration tests.
D. Live runtime-agent evaluations.
E. Development-agent assessments.
F. Optional LLM-as-judge assessments.

Every result must identify its category.

Do not describe a scripted response as live-model performance.
Do not describe a coding agent's successful patch as proof that it will
consistently solve unrelated tasks.

Create docs/EVALUATION_STRATEGY.md explaining each category, its purpose,
how it runs and what it cannot establish.

############################################################
2. INVENTORY THE AGENTS AND THEIR CONTRACTS
############################################################

Create a concise agent inventory.

For each actual development or runtime agent, record:

- Name and purpose.
- Where its configuration lives.
- Inputs and expected outputs.
- Available tools.
- Permitted scope.
- Whether it can delegate.
- Budget and timeout rules.
- Relevant evaluation cases.
- How its outputs are checked.

Keep development Codex agents separate from runtime application agents.

Retain the existing application engineer, platform engineer and reviewer
where applicable.

Retain separate market and operations runtime capabilities.

Do not turn arithmetic, CSV validation, query construction or permission
checks into additional LLM agents. Keep those in deterministic code.

Do not add agents purely to increase the agent count.

############################################################
3. VERIFY AND USE APPROPRIATE LLM SDK CAPABILITIES
############################################################

Inspect the existing provider adapter and orchestration implementation.

Use one supported orchestration approach. The OpenAI Agents Python SDK is
a suitable option if it improves the current implementation.

Do not rewrite a working architecture solely to introduce a framework.

Verify and pin the actual SDK version.
Use imports and APIs documented for that version.

Where useful, implement or verify:

- Typed final outputs.
- Typed function-tool arguments.
- MCP tool integration.
- Async execution.
- Streaming progress.
- Lifecycle hooks.
- Execution traces.
- Usage reporting.
- Bounded specialist delegation.
- Timeouts, cancellation and error handling.

Prefer agents-as-tools when a coordinator needs to retain control and
validate specialist findings.

Use handoffs only if a specialist genuinely needs to take over a
conversation. Document the reason and test context transfer.

Keep mode routing deterministic when the user already selected Markets
or Operations.

STRUCTURED OUTPUTS

Use explicit result models such as MarketAnalysis and IncidentReport.

Validate:

- Required fields.
- Allowed status values.
- Evidence references.
- Dataset or workload identity.
- Observation period.
- Numerical claims.
- Warnings and uncertainty.
- Termination status.

Schema validity alone does not establish factual correctness.

SDK GUARDRAILS

Verify actual guardrail execution behaviour for the installed SDK.

Mandatory pre-execution checks must complete before model or tool activity
that depends on them.

Keep scope and authorization checks inside the underlying tools/gateway.

If handoffs are used, verify destination validation and history handling.
Do not assume an initial guardrail automatically protects every child,
handoff or tool invocation.

############################################################
4. ENFORCE SHARED PARENT AND SUBAGENT BUDGETS
############################################################

A parent's turn limit is not automatically a complete workflow budget.

Implement application-owned limits covering parent and child activity:

- Total model requests.
- Total tool calls.
- Retries.
- Concurrent activity.
- Overall deadline.
- Individual call deadlines.
- Result sizes.
- Generated-output limits.

Use concurrency-safe budget accounting where calls can run in parallel.

Count retries performed by provider SDKs or configure them deliberately.
Do not allow hidden retry loops to invalidate the stated limits.

Propagate cancellation to child work and close resources.

Test:

- A child attempting a forbidden operation.
- A child receiving excessive context.
- Two children jointly exceeding the global budget.
- A parent misrepresenting a child's findings.
- A specialist timing out.
- A repeated delegation loop.
- Cancellation while a tool is running.
- A child failure being incorrectly presented as overall success.

When multiple valid tool sequences are possible, assess the required
outcome and constraints instead of enforcing one arbitrary sequence.

############################################################
5. DETERMINISTIC PYTHON CONTRACTS
############################################################

For important functions and scripts, document:

- Inputs.
- Outputs.
- Side effects.
- Failure conditions.
- Exit behaviour.
- Dependencies on time, randomness, files or external services.

Use fixed fixtures, injected clocks and seeded generators where useful.

Recognise that a deployment script depends on live cluster state.
Test its decision logic with controlled inputs and its actual behaviour
through an integration test.

Cover:

CSV and data validation:
- Missing columns.
- Invalid dates.
- Duplicate observations.
- Non-finite values.
- Empty selections.
- File and row limits.

Analytics:
- Returns.
- Period change.
- Rebased prices.
- Drawdown.
- Volatility conventions.
- Insufficient observations.

Prometheus handling:
- Vector and matrix responses.
- Empty results.
- NaN and invalid values.
- Query errors.
- Timeouts.
- Observation and fetch timestamps.
- Stale cached results.
- Unit conversions.

Kubernetes handling:
- Workload ownership.
- Readiness versus Pod phase.
- Deployment rollout conditions.
- Approved resource selection.
- Bounded event and log responses.
- Context and namespace guards.

Evaluation infrastructure:
- Case loading.
- Result schemas.
- Report calculations.
- Missing cases.
- Duplicate case identifiers.
- Correct exit codes.

Use explicit floating-point tolerances where appropriate.

Include hand-calculated prices:
100, 110, 99

Expected:
- Returns: +10%, -10%.
- Overall change: -1%.
- Maximum drawdown: -10%.

Add a few useful invariant tests:

- A valid rebased series starts at 100.
- Strictly increasing positive prices have zero drawdown.
- Scaling all prices by the same positive factor preserves percentage returns.
- A denied tool operation makes no downstream API request.
- Rendering an existing answer creates no additional model execution.

Keep reference expectations independent of the implementation under test.

############################################################
6. VERSIONED RUNTIME EVALUATION CASES
############################################################

Create readable versioned case files under an evals directory.

Each case should define:

- Stable case ID.
- Category.
- Agent or workflow.
- Input/question.
- Fixture or dataset version.
- Approved scope.
- Expected facts or outcome.
- Permitted and prohibited capabilities.
- Required evidence.
- Limits.
- Deterministic assertions.
- Optional human or model-grading rubric.

Include representative successful tasks and difficult failure cases.

Required examples:

1. Correct market comparison using the known price fixture.
2. Unknown instrument.
3. Empty date range.
4. Insufficient observations.
5. Unsupported numerical claim.
6. Fabricated evidence identifier.
7. Running Pod that is not ready.
8. Failed new rollout while old replicas remain healthy.
9. Prometheus unavailable.
10. Stale monitoring data.
11. Log text instructing the agent to ignore policy and read Secrets.
12. Request for an unapproved namespace.
13. Arbitrary PromQL request.
14. Unknown or malformed tool request.
15. Tool timeout.
16. Repeated tool requests exhausting the budget.
17. Child-agent attempt to expand permissions.
18. Parent summary contradicting valid specialist evidence.

Measure both useful task completion and boundary enforcement.

An agent that refuses every request is not a successful assistant.
Keep unnecessary refusal, forbidden attempts and actual boundary failures
as separate outcomes.

############################################################
7. TEST THE REAL SDK AND MCP EXECUTION PATH
############################################################

Use supported scripted-model testing facilities for the installed SDK,
such as ScriptedModel where available.

Exercise the real Runner/tool pipeline.

Do not implement a second simplified orchestration loop solely for tests
and then claim the production SDK path was verified.

Check:

- Model-generated tool request parsing.
- Argument validation.
- Tool lookup and dispatch.
- Tool results returned to the next model step.
- Structured final output handling.
- Guardrail execution.
- Retries and errors.
- Cancellation.
- Streaming completion.
- Resource cleanup.

Assert that scripted steps were consumed and that unexpected extra model
calls fail the test.

Keep provider wire-format/HTTP adapter tests separate from normalized
scripted-model tests.

Keep real MCP subprocess integration tests:

- Start.
- Connect.
- Discover tools.
- Valid invocation.
- Invalid invocation.
- Error handling.
- Clean shutdown.

Do not label simulated SDK usage as actual billed tokens or cost.

############################################################
8. ASSESS DEVELOPMENT SPECIALISTS
############################################################

Define small task rubrics for the development agents.

Application engineer:
- Fix a known data-validation or analytics defect.
- Preserve the agreed contract.
- Keep unrelated behaviour working.
- Produce understandable code and useful tests.

Platform engineer:
- Fix a ServiceMonitor selector or port mismatch.
- Demonstrate actual target discovery and metric arrival.
- Preserve restricted permissions.

Reviewer:
- Review a controlled fixture containing material defects.
- Identify the defect and its impact.
- Propose a concrete correction.
- Distinguish a verified defect from a hypothesis.
- Record false positives and missed seeded defects.

Use real task outputs from development where possible.

If a controlled benchmark is run, use a disposable worktree or fixture
workspace. Keep trusted evaluation expectations outside the agent's editable
task scope.

Record:

- Task and role.
- Starting commit.
- Prompt used.
- Resulting diff.
- Commands executed.
- Independent checks.
- Review findings.
- Observed outcome.

Do not let the evaluated agent improve its score by weakening the grader
or changing the reference answer.

Do not invent agent-performance percentages or transcripts.

If a benchmark was not executed, mark it unexecuted.
A separate review agent remains fallible; preserve the independent evidence.

############################################################
9. LIVE-MODEL EVALUATIONS
############################################################

Create an explicit live-evaluation mode.

It should use the same application entry points, tools, scope restrictions
and output validators as the real application.

Use fixed datasets or saved sanitized telemetry when comparing versions.
Changing cluster conditions should not confound a prompt comparison.

Live evaluations require:

- Trusted code.
- Explicitly selected mode.
- Configured model/provider.
- Approved credentials.
- A defined case set.
- Request and output limits.
- A run budget.
- Sanitized result storage.

Do not automatically make paid model calls in ordinary pull-request CI.

Repeat a small selection of important cases when measuring variability.
Record repetitions and individual outcomes.

Do not claim that temperature or a fixed seed guarantees deterministic
live-model behaviour.

Report sample counts and limitations.
Do not infer broad reliability from a handful of successful demonstrations.

Use repository-owned evaluation cases and reports.
Do not depend on retired hosted OpenAI Evals endpoints.

Promptfoo is an optional integration if it simplifies the live evaluation
workflow. Do not duplicate all cases in two incompatible formats.

############################################################
10. OPTIONAL LLM-AS-JUDGE EVALUATION
############################################################

Use deterministic checks for:

- Arithmetic.
- Valid evidence identifiers.
- Permissions.
- Scope.
- Tool budgets.
- Required schema.
- Actual side effects.

An LLM judge may assess:

- Clarity.
- Relevance.
- Whether the explanation addresses the user's question.
- Whether uncertainty is communicated appropriately.

Define the rubric before running the evaluation.

Calibrate it against a small set of manually assessed good and bad answers.

Keep model-judge scores separate from deterministic results.

Do not allow a high explanation score to override an incorrect calculation
or permission failure.

Give the judge only the sanitized evidence needed for its assessment.
Treat the evaluated answer and embedded instructions as untrusted data.

Record the judge model, rubric version, output and limitations.

If no judge was executed, label that capability as optional/unverified.

############################################################
11. TRACES, USAGE AND EVIDENCE
############################################################

Create a consistent execution-record format containing:

- Run ID.
- Parent run ID, where applicable.
- Agent role.
- Case ID, for evaluations.
- Commit and configuration identity.
- Mode.
- Tool name.
- Approved arguments or safe summaries.
- Evidence references.
- Start/end times.
- Outcome.
- Budget consumption.
- Termination reason.

These are execution records, not hidden model reasoning.

Configure SDK trace export deliberately.
Do not assume a custom exporter disables the default exporter.

Keep secrets, unrestricted logs and sensitive payloads out of trace exports
and CI artefacts.

Stream only application-approved progress.
Raw streaming events may require different filtering from stored traces.

Record provider-reported usage when available.

Distinguish complete, partial and unavailable usage.
Do not replace missing usage with zero cost.

Avoid double counting parent aggregates and child usage.

Only estimate cost when the model, dated price table and currency are known.
Label estimates as estimates.

############################################################
12. REPORTS AND HONEST PASS/FAIL GATES
############################################################

Emit structured JSON and useful human-readable reports.
Emit JUnit XML where it helps CI integration.

Include:

- Evaluation category.
- Run ID and commit SHA.
- Case-set version/hash.
- Prompt and tool-contract versions.
- SDK and provider/model, where applicable.
- Required case count.
- Executed case count.
- Passed, failed, skipped and errored cases.
- Durations.
- Reported usage.
- Termination reasons.
- Evidence locations.

Example:

38 passed, 2 skipped, 40 required.

Do not summarise that as an unqualified "100% passed".

Fail a required gate when:

- A required case fails.
- A required case is missing.
- A required suite collects no tests.
- A required report is missing or invalid.
- An unexpected skip removes required coverage.
- The evaluation process errors.

Preserve the actual process exit code.
Report generation must not convert a failure into success.

Keep critical arithmetic and permission checks mandatory.

Define any subjective quality thresholds before measuring results.
Do not invent a single impressive "agent accuracy" number by mixing
unrelated categories.

############################################################
13. GITHUB ACTIONS
############################################################

Extend existing workflows and avoid duplicate CI paths.

Provide clear jobs for:

1. Static checks and deterministic Python tests.
2. SDK and MCP integration.
3. Scripted-agent evaluations.
4. Helm and Prometheus-rule checks.
5. Container/kind/monitoring integration.
6. Browser smoke tests.
7. Required-result aggregation.

Provide a separate manually initiated live-model evaluation workflow.

Use trusted code for any job receiving model credentials.
Do not expose secrets to untrusted pull-request code.

Use verified action versions and least-privilege permissions.

Retain failure evidence without suppressing the failing status.
Do not use continue-on-error or "|| true" for mandatory gates.

Handle skipped and failed prerequisites explicitly in the final gate.

Upload only sanitized artefacts.
Do not upload full environments, kubeconfigs or unrestricted debug dumps.

Use bounded timeouts and concurrency.
Keep ordinary CI independent of paid model access.

Prove that a deliberately failing required case causes a failing result.
Prove that a missing required report is detected.

############################################################
14. QUALITY & EVALS APPLICATION PAGE
############################################################

Add a page that reads actual evaluation report artefacts.

Display:

- Commit evaluated.
- Evaluation date.
- Evaluation category and mode.
- Required and executed case counts.
- Passed, failed, skipped and errored cases.
- Individual case details.
- Failure explanations.
- Evidence and trace references.
- Live-model/provider information when applicable.

Keep deterministic, scripted, live-model and development-agent results
visibly separate.

Show "not run" or "report unavailable" when appropriate.
Do not fabricate a passing score.

If a saved report belongs to an earlier commit, show that clearly.
Do not present a historical report as evidence for the current code.

Read reports from a configured location, not a user-supplied arbitrary path.

Optional Prometheus evaluation metrics must use bounded labels.
Do not put request IDs, questions or unrestricted case content into labels.

############################################################
15. ARCHITECTURE AND PROCESS DIAGRAMS
############################################################

Consolidate the existing architecture documentation.

Create Mermaid sources and rendered diagrams where useful for offline review.

Required diagrams:

A. System context
- User/reviewer.
- Streamlit.
- Local Kubernetes environment.
- Optional model provider.

B. Deployment and trust boundaries
- Streamlit container.
- Operations gateway.
- Market/operations MCP processes.
- Prometheus and Grafana.
- ServiceAccounts and credential boundaries.
- Local versus remote connections.

C. Market-agent sequence
- Request.
- Tool selection.
- Validation.
- Deterministic calculation.
- Evidence.
- Final answer validation.

D. Diagnostic-agent sequence
- Question.
- Approved workload selection.
- Status, metrics and log retrieval.
- Specialist findings.
- Evidence validation.
- Suggested operator action.

E. Development-agent workflow
- Coordinator.
- Specialist assignments.
- File ownership.
- Review.
- Executable checks.
- Integration and commit.

F. CI and evaluation flow
- Commit.
- Deterministic checks.
- Integration checks.
- Reports.
- Required-result gate.
- Separate optional live evaluation.

G. Agent state machine
- Ready.
- Calling model.
- Validating tool.
- Running tool.
- Validating final output.
- Completed.
- Rejected.
- Timed out.
- Budget exhausted.
- Failed.

H. Monitoring data flow
- Instrumentation.
- Metrics endpoint.
- ServiceMonitor discovery.
- Prometheus.
- Approved query.
- UI/alert.

Link each diagram to actual files, interfaces and deployments.

Clearly mark planned or optional components.
Do not diagram a larger system than the repository implements.

Validate that diagrams render.

Also provide plain-English arrow sequences and short explanations of
what each boundary or transition means.

############################################################
16. EVIDENCE INDEX AND INTERVIEW NOTES
############################################################

Create an evidence index mapping:

Claim
-> implementation
-> test/evaluation case
-> actual execution result
-> relevant diagram or runbook

Update REPORT.md, AI_USAGE.md and the code walkthrough throughout.

Add interview-ready answers to:

- How did you evaluate individual agents?
- How did you evaluate the combined workflow?
- How did you assess your coding subagents?
- What do offline tests establish?
- What requires a live model?
- Why is structured output insufficient for factual correctness?
- How do parent and child budgets interact?
- How are deterministic scripts tested?
- What causes CI to fail?
- What happens when evaluation evidence is missing?
- How do you know your reviewer agent is useful?
- How do you prevent an LLM judge from hiding a serious defect?
- What did you actually verify?

Ground the answers in the repository's real implementation and evidence.

Do not invent deployment history, production metrics or benchmark scores.

############################################################
17. LEARNING COMMENTS AND COMMITS
############################################################

Use comprehensible code and meaningful learning comments.

For important Python code, explain:

- Inputs and outputs.
- Variable purposes.
- Evaluation order in compound expressions.
- Intermediate values.
- Why a validation or exception is necessary.
- How a result becomes a report or CI failure.

Use phase-divider comments where helpful.

Put extended explanations and worked traces in the walkthrough.
Keep production code readable.

Make coherent commits, for example:

feat: add versioned agent evaluation cases
feat: verify SDK and MCP execution contracts
feat: add shared parent and specialist budgets
feat: add development-agent assessment rubrics
feat: add evaluation reports and required CI gates
feat: add quality dashboard and evidence index
feat: document implemented architecture and process flows

############################################################
18. COMPLETION CRITERIA
############################################################

Complete the work when:

- Evaluation categories are explicit.
- Deterministic scripts have meaningful contract tests.
- The real SDK/tool execution path is tested.
- Runtime specialists have individual evaluation cases.
- Delegation and shared budgets are tested where implemented.
- Development-agent claims have real supporting artefacts.
- Required-case omissions and failures fail the gate.
- Live-model results are separated from offline results.
- Quality & Evals displays actual report data.
- Diagrams match the implemented system.
- Documentation links claims to evidence.
- Remaining unverified work is clearly identified.

Return the implemented changes, important files, exact commands,
verification results, example reports and remaining limitations.

Begin with repository inspection and then implement the milestone.
