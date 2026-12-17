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
