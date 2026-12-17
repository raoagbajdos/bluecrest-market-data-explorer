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
