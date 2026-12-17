# Bounded offline strategy comparison

Run `uv run python -m market_explorer.optimization --simulate` for the explicitly
**simulated** finite demonstration. It references IDs from the existing evaluation
catalogue; it does not establish improved live model or Kubernetes performance.
The generated JSON lives under `.local/optimization`, identifies simulated mode,
records development regressions, lineage, selected challenger, holdout outcomes,
shared counts and proposed strategy diff. Promotion always requires human review;
no runtime release, memory or cluster resource is edited.

The incumbent release, data policy, rubric, immutable memory snapshot, partitions
and bounds form a canonical experiment fingerprint. The CLI persistently records
consumed fingerprints before evaluation; rerunning the same holdout is rejected.
Deleting this local ledger is an explicit operator action, not authenticated
enterprise governance. Production needs durable access-controlled experiment and
promotion records.

The async evaluator interface supports controlled real measurements, but its owner
must actually apply candidate strategy and use independent hard graders. The CLI's
simple call-count model is simulated, never disguised as live evaluation. Candidate
names are restricted to baseline, deployment_events and metrics_first; they cannot
change tools, policies, golden answers, deadlines or permissions. The shared budget
bounds callbacks and cleanup on timeout. This is a finite hill climb, not an online
self-editing loop.

Worked example: baseline needs four calls; deployment_events needs two with equal
usefulness and evidence coverage. It can be selected before holdout opens. A
metrics_first candidate scoring higher with the judge but failing a hard check is
rejected. Only the frozen challenger and incumbent are evaluated on holdout, once.
A holdout regression rejects the challenger. Reports retain tiny sample sizes and
repetitions rather than inventing reliability percentages. Unknown token usage and
cost stay unavailable; per-request output caps are not a guaranteed monetary cap.

The combined controlled suite passed16 tests, including hard-failure dominance,
empty/unknown candidates, exhausted shared budget, partition overlap, one-use
holdout and cancellation/SDK errors. The CLI's measured outcome remains simulated;
its incumbent/policy checks and packaged partitions require the coordinated release
and evaluation integration. No candidate has been promoted and no paid call ran.

Trial orchestration does not reserve a synthetic tool slot. Its independent
`trial_evaluations` count bounds finite experiment work, while actual nested model
and tool calls reserve shared counters exactly once, including concurrency1.
Each trial has a frozen timeout capped by the remaining global deadline; individual
SDK/tool deadlines still apply. Reported token totals count each returned trial
once, retain a known subtotal when incomplete and never invent a zero total.

The protected holdout key is separate from the complete experiment digest: it binds
case-set identity, sorted holdout partition and immutable memory snapshot. Changing
a candidate, incumbent, rubric, budget or repetition count does not reopen those
answers. Local ledger claims use a process lock and reject legacy/invalid records
rather than silently accepting them. The report also fingerprints the effective
shared budget and rejects mutation of that policy during callbacks.

Controlled evaluators must report tool counts matching the actual shared counter
delta. Simulated estimates are labelled and checked against an aggregate cap, never
silently treated as real calls. Callback calls already reserved by the shared
budget are checked rather than charged twice.

Review verification passed32 combined judge/optimisation tests, including tuning a
rubric/strategy without reopening holdout, aggregate-tool overflow, actual counter
mismatch rejection and nested concurrency1 execution. These are controlled contracts,
not measured live-agent improvement.

Final combined verification with current packaged release contracts:35 tests passed
in6.55s, with Ruff and mypy clean. Reports include effective shared-budget policy,
case/holdout identity, source commit and run timestamp so a saved simulation cannot
silently become proof for another configuration.

Reports expose the complete frozen experiment configuration (partitions, policy,
memory, rubric, incumbent release, case-set digest and search/repetition bounds),
not only an opaque hash. The CLI captures the existing source-identity snapshot
before and after execution and marks dirty or changing code explicitly; a commit
string alone is not proof of clean evaluated code. Dirty offline work may still
produce a labelled simulation, but never a current required-gate result.

Before and after each trial, the CLI recomputes the catalogue, rubric, reviewed
release and data-policy identities. Mutating independent golden-case authority
therefore fails even when the cached experiment fields remain unchanged. Eight
focused optimisation checks passed after this metadata integration; mypy and Ruff
passed. This did not modify the pinned runtime/judge implementation resources.
