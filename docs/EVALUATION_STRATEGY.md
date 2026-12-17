# Evaluation strategy

One versioned case catalogue (`evals/cases/v1.json`) and required-case authority
(`evals/required-v1.json`) feed the existing runner and shared gate. Results need
their category, exact case set, source commit, release/configuration identity,
mode and evidence. Read [REPORT](../REPORT.md) for executed counts and revisions;
a catalogue is representative coverage, not a replacement for full pytest.

| Category | Actual execution | What success does not establish |
| --- | --- | --- |
| `deterministic` | Python reference contracts, arithmetic fixtures, invariants and validation through pytest | Natural-language model quality or live cluster health |
| `integration` | Real SDK controlled HTTP/SSE, MCP subprocess and scoped service contracts | MockTransport is not a billed model response; rendered YAML is not a running deployment |
| `scripted_agent` | Normalized decisions drive the production loops, real MCP and deterministic validators | Scripted choices do not interpret arbitrary language or measure live-model quality |
| `live_agent` | Explicitly opted-in existing production entry point with bounded requests | A few fixtures do not demonstrate general reliability |
| `llm_judge` | Separate typed SDK grading through `judge_entrypoint` | A grade cannot rescue failed arithmetic, scope, permissions or budgets |
| `development_agent` | Independent review of concrete changes or separately controlled benchmarks | A useful review is not a general coding-agent performance score |

## Current report and gate contract

Current execution writes schema version 2. The versioned reader still accepts
explicit v1 historical artifacts, but the current gate rejects them. It does not
silently upgrade their prompt versions or attach a newly invented release identity.
Quality & Evals distinguishes missing, historical, invalid and current evidence.

A v2 report binds all three reviewed roles (market, operations, judge), their
canonical release identities, SDK version, case-set digest, memory snapshot and
complete source-configuration snapshot. `configuration_id` hashes that canonical
snapshot; it is not merely a budget hash. The gate checks the selected current
release contracts and required coverage, plus the exact expected commit when
supplied. Source checks include packaged resources, policies, prompts, rubrics,
release definitions and relevant executable files before and after execution.

Execution kinds remain distinct: offline pytest contracts use
`reference_contract`; optional candidate live runs use `live_entrypoint`; actual
judge grading uses `judge_entrypoint`. A grade is not a successful pytest process.
Missing cases/reports, duplicate IDs, empty collection, unexpected skips, failed
processes, invalid provenance and failed/cancelled required prerequisites fail.
A historically green report cannot pass merely because its counts look plausible.

```sh
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
```

Commit reviewed executable state before generating clean-source evidence. Saved
versioned examples intentionally become historical after later commits. Local
current reports may be regenerated without rewriting those historical examples.

## Disclosure and current-evidence boundaries

`data_release.py` projects approved structured fields before SDK dispatch,
judging, advisory memory and trace export. Raw questions become finite intent;
raw log/event prose and unknown labels are withheld. Regex secret detection is
supplementary, not the policy itself. Source evidence references are retained and
transformed envelopes receive new identities. This confidentiality boundary is
separate from prompt-injection handling and deterministic authorization.

Runtime memory comes from approved, in-scope, unexpired lessons only. It is a
separate advisory field, with snapshot digest and retrieved IDs. Facts still come
from current observations. Evaluation snapshots are independent/read-only; neither
benchmark answers nor later incident outcomes enter shared runtime memory.

Typed results validate scope, periods, hashes, references, status and deterministic
facts. Hand calculations remain authoritative: prices 100,110,99 give returns
+10%,-10%, overall -1%, and maximum drawdown -10%. A judge score never overrides
those checks. Tool/gateway permissions remain enforced independently of the model.

## Optional judge and calibration

The implemented adapter uses ordinary AsyncOpenAI with a packaged reviewed judge
release and rubric. It has no cluster tools, memory write or promotion privileges.
The rubric assesses relevance, evidence and uncertainty on a 0–4 component scale.
Refusal, invalid/oversized output, missing grades, unknown references and unexpected
abstention remain nonpassing outcomes. Independent candidate validation and required
hard reports run before optional spending. See [JUDGE](JUDGE.md) for the complete
CLI contract, including `--candidate-input`, `--allow-live` and the separate
`BLUECREST_ENABLE_LIVE_JUDGE=1` opt-in. Ordinary CI needs no paid key.

Controlled SDK tests exercise real request serialization and response parsing.
They are mocked transport evidence, not actual model grading. Packaged calibration
examples are synthetic and unreviewed. Calibration requires reviewed labels before
calls; mocked label matches are not human agreement. Blinded A/B and swapped-order
comparison can expose variation but do not prove absence of position bias. No paid
judge run, live comparison or human agreement statistic is claimed here.

## Offline comparison and human promotion

`optimization.py --simulate` executes the bounded finite demonstration, explicitly
labelled simulated. It records candidate lineage, hard regressions, repetitions,
source/configuration identity, frozen policies, memory/rubric snapshots and budgets.
A perfect secondary judge score cannot rescue a hard regression. The CLI does not
establish improved live-agent latency, tool choice or task success.

Development cases select the challenger before holdout opens. A separately locked
holdout ledger prevents tuning strategy, rubric or budgets to reopen the same
answers. Candidates cannot modify permissions, golden cases or safety thresholds.
Trial callbacks share actual call budgets; simulated call estimates remain labelled.
Token usage is aggregated once and missing usage remains unknown. Per-response
output caps are not a money ceiling. See [OPTIMIZATION](OPTIMIZATION.md).

Promotion requires a human review record. An experiment cannot rewrite a running
release, runtime memory or cluster resources. A complete reviewed release is the
rollback unit; source/image binding is recorded separately after a commit exists.

## Verification scope

Full pytest and category gates remain mandatory. Actual browser, image, named-kind
routing, scraping, identity and network denial are separate evidence. New worker
configuration/controlled tests do not establish a running investigation Job; current
local Docker blockers and actual remote outcomes belong in REPORT. Paid judge/live
runs, Lens desktop sessions and enterprise identity remain unexecuted unless a
specific dated execution artifact proves them.
