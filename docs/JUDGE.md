# Optional bounded grading

`judge.py` uses ordinary AsyncOpenAI, separately from the runtime proposal adapter.
It sends only `data_release.release_payload('judge', ...)` output. Raw questions,
log prose and candidate instructions are withheld. The packaged `quality-v1` rubric
has a SHA256 digest; relevance, evidence and uncertainty are integers0–4. References
must belong to the supplied evidence set. Abstention, refusal, malformed output,
timeout and unknown evidence cannot establish success. A perfect grade never
changes a failed deterministic outcome.

The evaluation CLI's `llm_judge` entry point requires `--allow-live`, the separate
`BLUECREST_ENABLE_LIVE_JUDGE=1` opt-in, credentials and reviewed model configuration.
`--candidate-input` selects an operator-controlled JSON file containing
`required_reports`, `candidate_release_digest`, approved context, structured
observations and evidence references. The runner independently validates the exact
current-commit deterministic/integration/scripted reports before spending; a
candidate-supplied Boolean is not authority. Keep input files outside Git if they
contain private operator context. Release policy is applied before dispatch.

The actual result is `judge_entrypoint`, not pytest evidence. Usage is reported
only when supplied; missing usage and cost remain unavailable. The adapter has
no tools, memory writes or promotion privilege. Callers close its SDK client in
`finally`, including cancellation. Ordinary CI uses real SDK MockTransport tests
without model credentials; no paid grading or human calibration agreement has
been measured. Blind A/B labels and swapped seeded orders support comparison,
but are not themselves proof of calibrated agreement or absence of position bias.

Worked example: hard correctness=false and component scores4/4/4 still produces
failed. A correct candidate with no usable evidence may cause abstention, which
also cannot pass required grading.

Focused verification: the combined judge/optimisation suite passed16 tests using
controlled SDK transports and local algorithm fixtures; Ruff passed and mypy
passed both modules. Paid grading, human calibration and live model comparison
were not executed. The packaged calibration examples are explicitly synthetic and
unreviewed; they do not establish human agreement. Shared evaluation CLI/schema
integration is coordinated separately and must pass its own gates.

Follow-up controlled checks passed19 tests. The CLI records per-case execution
errors and missing grades as errored results using sanitized exception classes;
provider error text never enters reports. A cancellation stops further grading
and closes the SDK. Grade references require hash-shaped approved evidence IDs.

Candidate binding is stricter than report-directory validation: `candidate` must
be a complete production `IncidentReport`, not a status-only object. The deterministic
validator reconstructs facts from hashed evidence and checks scope/period. Candidate
status, termination and execution outcome must all be completed; execution commit
and both runtime release identities must match the current reviewed release. The
supplied evidence IDs must exactly match the validated envelopes. Those validated
observations replace any separately submitted evidence before grading. A green
report directory cannot legitimise unrelated or fluent-but-wrong candidate content.
This remains semantic validation of an operator-selected artifact, not enterprise
signature authentication of its telemetry origin. Follow-up focused checks passed
24 tests, including unsupported facts, stale commit/release, unrelated references
and partial-timeout rejection.

## Reviewed calibration and blinded comparison API

`calibrate(adapter, cases, mode='mocked')` accepts bounded typed `CalibrationCase`
records. Every label needs `human_reviewed=True` and a reviewer declaration before
any call; otherwise it returns not_calibrated and no agreement metric. Reviewer
references are hashed in the report and never sent to a model. Mocked execution
reports mock_label_matches only, with human_agreement unavailable. Live execution
requires the actual SDK adapter and explicit live-judge opt-in. It retains sample
size, rubric/source identity and usage; this repository has not run paid human
calibration. The synthetic packaged examples remain independently unreviewed.

Agreement compares the judge's raw disposition to the reviewed label, separately
from the final hard-gated decision. For example, a judge saying 'passed' on a wrong
answer is a disagreement even though a deterministic check forces final failure.
This avoids inflating judge agreement with the application's safety veto.

`compare_pair` makes four calls: shuffled blinded A/B, then the swapped order.
Release names and arbitrary candidate prose are removed before even an injected
adapter receives material. The SDK adapter independently re-applies the disclosure
boundary. Returned orders and component assessments expose variation; they do not
prove that position bias is absent or justify automatic promotion.

The judge now loads its own packaged reviewed release before client construction.
It checks the actual SDK endpoint (including injected clients), executes the pinned
prompt, caps output at the release limit and filters provider-resolved model metadata.
Rubric identity uses canonical JSON hashing, not incidental whitespace. Received SDK
usage is retained even if refusal, oversized content or schema validation fails;
failed-case reports retain the adapter's aggregate usage without summing cumulative
per-call snapshots. Negative reason codes cannot pass merely because scores are high.

Controlled review checks passed32 tests before the endpoint-specific addition; no
paid calibration, live comparison or human agreement statistic was produced.

Final focused verification with the reviewed judge release loaded:35 combined tests
passed in6.55s; Ruff lint/format passed and mypy passed both modules. Candidate
memory provenance must agree between result and execution: a64-character snapshot
digest and bounded unique32-character lesson references. The v2 judge report binds
that memory snapshot and the canonical source-configuration snapshot. These checks
remain controlled/offline; paid grading and human calibration are still unexecuted.

The public judge CLI catches validation and filesystem failures at a fixed-code
boundary. Pydantic diagnostics can contain rejected input_value bytes, so candidate
and required-report validation errors must never reach stdout/stderr as raw errors
or tracebacks. Provider grade parsing similarly raises a fixed output-contract
error after retaining received usage. Controlled planted-candidate and malformed
required-report subprocess checks verify that private markers are not echoed;
no SDK dispatch is permitted for those rejected inputs.

## Current incident target and assessment clock

Current grading requires the target-aware `incident-v3` contract. The candidate's
release and execution release must match the reviewed current operations release;
legacy `incident-v2` artifacts remain historical material and cannot become current
judge acceptance. The candidate must contain its deterministic assessment and
`assessment_at`, plus completed execution `start`/`end` timestamps.

Only trusted process configuration (`OPS_TARGET` / `OPS_TARGET_REGISTRY`) selects
the target. A configured registry with observed cluster/namespace identities is
required. Both `candidate.target` and `candidate.execution.target` must match that
registry's typed identity with `verified=true`; connected evidence must carry the
same identity. The workload must also belong to the trusted target's configured
workload subset; a matching target hash cannot expand it. This is an artifact consistency check, not a new live Kubernetes
probe or cryptographic proof of the artifact's origin.

The operator's approved context supplies workload and observation `start`/`end`.
The validator builds the remaining context itself from the trusted target and the
candidate's bounded assessment time. Candidate-supplied context cannot choose
another environment or override the clock. All execution/assessment timestamps
must be timezone-aware, with `execution.start <= assessment_at <= execution.end`
and execution end no later than the grading wall clock. The deterministic output
validator recomputes classification from the original hashed evidence at that
assessment time. Missing timestamps, future dates and changed assessments fail
before SDK dispatch; adding a green report directory cannot repair them.

For example, an observation recorded at 10:00:00 and assessed at 10:00:02 was two
seconds old at assessment. Grading that completed artifact tomorrow preserves the
two-second assessment and labels it historical; it supplies no observation of
tomorrow's cluster health. Conversely, moving a 119-second-old observation's
assessment clock forward two seconds crosses the fixed 120-second freshness
boundary. Retaining the original healthy assessment then contradicts recomputation
and is rejected. No fresh facts or timestamps are invented to make grading pass.

Focused tests include an actual operations loop and stdio MCP session against
synthetic loopback HTTP observations, followed by candidate validation using only
the approved workload/period. That establishes current runtime-output compatibility;
it does not establish live cluster access or paid model grading. Other fixtures
exercise target mismatch, missing verification, execution-target disagreement,
legacy contracts, malformed/future/out-of-interval assessment times and altered
classification. Immutable published release manifests remain unchanged; source
changes require a newly reviewed patch release before release-bound tests can pass.
