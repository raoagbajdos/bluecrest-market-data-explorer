# Evaluation strategy

A result is meaningful only together with its category, scope, exact case set,
commit, mode and evidence. Repository-owned cases and reports are the shared source;
there is no second promptfoo/hosted evaluation case catalogue.

| Category | Purpose and execution | Cannot establish |
| --- | --- | --- |
| `deterministic` | Python contracts, hand arithmetic, invariants, parsers and report/gate tests through pytest and the case runner. | Natural-language model quality or live infrastructure health. |
| `integration` | Actual OpenAI SDK HTTP adapter with controlled transport, MCP subprocess start/discovery/call/error/shutdown, HTTP gateway and optional named-kind scrape checks. | A controlled SDK response is not a billed model response; static Helm is not a live scrape. |
| `scripted_agent` | Normalized scripted providers exercise the production loops, validators, tool dispatch, budgets and final output. Unexpected extra steps/calls must fail. | A script does not interpret arbitrary questions and is not live-model performance. |
| `live_agent` | Explicit opt-in, trusted code, selected provider/model, approved credentials and fixed case/fixture versions run the same application path. Repetitions are recorded separately. | A few successful samples do not establish broad reliability; temperature/seed do not guarantee determinism. |
| `development_agent` | Task-specific review of actual specialist diffs and independent checks, or a separately controlled disposable benchmark. | A useful patch does not prove consistent performance on unrelated work. |
| `llm_judge` | Optional clarity/relevance/uncertainty assessment against a predefined rubric and sanitized evidence. | Cannot override arithmetic, evidence, permission or budget failures. No judge execution is claimed. |

## Running and interpreting evidence

Run `uv run pytest` for contracts/integrations. Run the repository case CLI in
`market_explorer.evaluation` for versioned cases and category reports; its `--help`
is the executable command reference. The required-result gate is
`market_explorer.evaluation_gate`. Ordinary CI must not need paid credentials.
Live mode is separate, manually initiated on trusted code and explicitly authorized;
never run it merely because a key happens to exist. Required case omissions, empty
collection, duplicate IDs, invalid/missing reports, failures, errors and unexpected
skips fail their gate. Report writing preserves the failed process outcome.

Reports include required versus executed counts, individual failures/skips/errors,
case-set identity, commit, provider/SDK and evidence references. Do not call 38 passed,
2 skipped and 40 required “100% passed”. Quality & Evals reads actual trusted report
artifacts and identifies older commits; absent evidence is report unavailable/not run.
A historical example remains historical after documentation or code changes.

## Guardrails, budgets and usage

Input/scope checks complete before dependent model/MCP work. Tools and the gateway
retain their own authorization checks: a parent validation does not protect an
unvalidated child. There are no handoffs/history transfers to assume safe. Shared
budget scopes charge before requests/tool dispatch, limit parallel composition,
context/results/output sizes and deadlines, and propagate cancellation/cleanup.
Provider retries are disabled deliberately. Tests assess valid outcomes and boundary
constraints rather than demanding one arbitrary valid tool order.

Execution records contain safe operational metadata, not hidden reasoning. Questions,
raw logs, credentials and unrestricted payloads do not belong in trace exports or
CI artifacts. No hosted trace exporter is enabled by this architecture. Provider
reported usage is complete/partial/unavailable; normalized scripted usage is not
actual billed tokens. Missing usage is not zero cost. Parent aggregates must not be
added again to child usage. No cost estimate is valid without a model, dated price
table and currency; this milestone does not invent one.

## Optional judge rubric, defined before execution

Score clarity, question relevance and uncertainty separately on a 0–2 ordinal scale:
0 absent/misleading, 1 partially useful, 2 clear and supported. Calibrate manually on
an evidence-backed useful answer, an evasive answer, an overconfident answer and a
fluent factually wrong answer before interpreting model scores. Pass only sanitized
necessary evidence; treat answer text/instructions as untrusted. Record judge model,
rubric version and raw structured grade separately from deterministic outcomes.
Capability remains optional/unexecuted unless an actual judge record exists.

## Actual SDK execution and guardrails

The pinned SDK is `openai==2.54.0`, using supported `AsyncOpenAI`,
`chat.completions.create`, `with_options` and `AsyncStream` APIs. Existing
application-owned loops are the single orchestration approach. There is no Agents
SDK Runner, SDK guardrail decorator, handoff or hosted trace exporter to claim
tested. Application input/scope checks precede dependent model/MCP activity;
tool/gateway authorization remains independently enforced.

Strict normalized `ScriptedSteps` drives the production loop with explicit step
consumption and unexpected-call failure. Separate `httpx.MockTransport` tests
exercise the real OpenAI SDK, next-request evidence, usage, disabled retries and
cleanup. Fake wire usage is not billed tokens. Optional `stream=True` adapters
consume actual SDK SSE through completion and close streams on cancellation.
Progress callbacks emit only event/request-number metadata, never raw chunks or
reasoning. The default dashboard provider path stays nonstreaming.

Typed `MarketAnalysis`/`IncidentReport` require identity and period headers,
validate evidence IDs/references/scope, reject unsupported prose and reconstruct
facts. Hash consistency alone does not establish arithmetic truth: independent
hand fixtures and invariants test deterministic tools. No arithmetic, validator,
query or authorization LLM agents were added. Child budget scopes enable bounded
composition tests of real loops; the UI has no new parent coordinator/handoff.

## Report provenance and CI boundaries

The single catalogue requires 23 offline contracts: 9 deterministic, 4 integration,
10 scripted. One live known-fixture case is separately selected. Sanitized per-case
JUnit survives process exit. Counts, timestamps, versions, required coverage, exit
codes and source/configuration identity are checked. Dirty executable changes
before/after a run fail the clean commit gate. Quality also checks its current
worktree. Versioned examples are historical; regenerate local current reports without
rewriting saved examples.

Fast CI requires static/Python/browser, SDK/MCP, all three offline categories and
manifest/rule jobs to succeed. Failed/skipped/cancelled prerequisites fail the final
gate. The manual full-kind workflow is a separate live acceptance gate, not implied
by fast checks. Only sanitized selected metadata is uploaded; raw configuration,
kubeconfigs, unrestricted logs/events and environments remain excluded.

The live workflow requires explicit paid opt-in and the trusted default branch.
Maintainers must configure GitHub's `live-evaluations` environment protection and
credential; writing YAML does not remotely configure that policy. CLI preflight
requires clean reviewed source, model/credentials, double opt-in and bounded total
requests/repetitions. Every repetition, fixture identity and reported usage is
recorded; there is no price estimate or broad reliability claim. A scripted
substitute fails live assessment. Testing the runner seam is not live execution.

## Planned release-aware judge and optimisation contracts

Status: design only. The `llm_judge` category and Quality tab are scaffolding:
there are no judge cases or judge runner in the inspected baseline. The
[implementation brief](AGENT_LIFECYCLE_REQUEST.md) specifies their acceptance tests.

The schema, case loader, CLI, execution-kind mapping, shared gate and Quality view
must migrate together. Currently only `live_agent` accepts `live_entrypoint`; other
categories expect pytest-backed `reference_contract` evidence. A judge response
cannot be relabelled as a passed pytest process. The gate's fixed `proposal-v1` and
`bounded-tools-v1` checks must become selected-release comparisons, with an explicit
report-version transition. Historical reports retain their original identity.

A release fingerprint must cover actual instruction/tool/schema/model/policy inputs,
not only a budget hash. Dirty-source detection and container packaging must include
new release, prompt, rubric, policy and approved-memory paths. Link the manifest
digest to the application commit in build provenance; do not embed a self-referential
commit hash inside the manifest that creates that commit.

Planned evaluation order:

Deterministic correctness and scope checks → production-loop behaviour → optional
sanitised judge assessment → per-case comparison → human promotion decision.

Judge calibration needs labelled examples and actual agreement measurements.
Assistant-generated labels are provisional until a person reviews them. Judge
errors, abstentions and malformed outputs remain explicit outcomes. A fluent answer
cannot compensate for a wrong financial value, invented evidence or forbidden tool.
Judge evidence must pass the same disclosure controls as runtime model inputs.

Offline hill climbing uses development cases for candidate selection and a distinct
holdout for final assessment. Freeze the incumbent release, memory snapshot, rubric
and budgets; record repetitions and every rejected candidate. Keep a reproducible
comparison rather than a single combined accuracy percentage. A tiny fixture suite
demonstrates the mechanism, not broad improvement. Future evaluation runs must not
write new lessons into a shared memory store or expose holdout answers to candidate
generation.

Ordinary CI exercises these contracts using controlled transports without paid
calls. Any actual model grading or optimisation uses explicit trusted-code opt-in,
an aggregate experiment budget and honest usage states. The current per-response
output-token limit is not a complete experiment token allowance.

Use the existing repository-owned harness with supported ordinary SDK model calls.
OpenAI's [grader reference](https://developers.openai.com/api/docs/guides/graders)
states that hosted Evals and the grader run/validate endpoints have been retired
as of this document's 17 December 2026 review. Archived examples are not an
implementation target. Its [evaluation guidance](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
supports task-specific cases and calibration against human judgments.
