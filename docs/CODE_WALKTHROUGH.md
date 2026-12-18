# Code walkthrough

[Start here](START_HERE.md) explains how to run the application. The
[repository guide](REPOSITORY_GUIDE.md) maps folders and code paths first.
Module names below refer to `src/market_explorer/`; keep your terminal at the
repository root while browsing these files in VS Code.

Start with data.py. `source` is a trusted path supplied by the operator, never by the model. `raw` is the CSV byte string; its SHA-256 digest identifies the exact bytes. `frame` is a pandas table. Before conversion, dates are CSV strings such as `2026-01-02`; after `pd.to_datetime`, dates are timestamp values that support ordering. Numeric conversion rejects text; `np.isfinite` rejects infinities and NaN. Duplicate pairs would distort return sequences, so validation rejects them. Sorting by symbol then date changes unordered input into reproducible observation order. A frozen Snapshot groups frame and identity; pandas itself remains mutable, so consumers must treat the frame as read-only.

In analytics.py, `selected` returns a copy restricted by instrument and inclusive dates. `prices` is a one-dimensional Series. For [100,110,99], pct_change produces [missing,0.1,-0.1], and dropna removes the first unavailable return. The expanded loop is: take the current price, divide it by the preceding observed price, subtract one, append to output; begin at index one because the first price has no predecessor. It does not fill missing days.

Rebasing divides each price by 100 (the first example price) then multiplies by 100, producing [100,110,99]. With [50,55,49.5], the same transformation also gives [100,110,99], making different absolute price levels comparable. Moving average with window two produces [missing,105,104.5]; `min_periods=window` prevents a partial window being presented as a complete average.

Drawdown uses `cummax`, producing [100,110,110]. Dividing prices by those peaks and subtracting one yields [0,0,-0.1]. `min()` selects -0.1 and multiplication by 100 returns -10 percent. Sample return variance is ((0.1-0)^2+(-0.1-0)^2)/(2-1)=0.02. Its square root multiplied by sqrt(252) annualises the daily sample standard deviation. This can exceed 100 percent; volatility is not a bounded probability.

A dictionary maps metric names to value/unit dictionaries, for example `{"price_change":{"value":-1.0,"unit":"%"}}`. `None` becomes JSON null and means unavailable. The result also includes dates, count, dataset identity, warnings and a content-derived evidence identifier. The tools and UI call these same functions, avoiding an independent model arithmetic implementation.

In market_mcp.py, typed request models reject extra keys. Validation occurs before dispatch; a key like `path` cannot select another file. The server takes its snapshot from trusted startup configuration. In agent.py, `models` and `tools` count attempted calls and loops stop when limits are reached. `asyncio.wait_for` bounds individual provider/tool waits. The outer timeout includes MCP connection startup. `async with` opens the protocol stream and session and closes them even when exceptions occur; cleanup avoids orphaned subprocesses. A tool error flag is checked before its content is used. Only validated structured evidence is displayed; arbitrary model prose and fabricated numerical claims are rejected.

The scripted provider makes a comparison request then requests completion. It does not understand a question. The live provider proposes JSON using an external SDK, with retries disabled so hidden SDK retries do not exceed budgets. These modes share the dispatcher and evidence renderer. No market tool can run shell, trade, mutate a dataset or contact Kubernetes.

In app.py, a form submit explicitly starts investigation. The result is stored in session state with dataset and selected-filter identity; ordinary reruns do not repeat the paid request. A changed data hash or filter does not inherit a stale answer. Data reload on rerun avoids unkeyed stale caches. Plotly construction lives in charts.py. Framework AppTest inspects outputs and session behaviour; it does not prove chart interactions in a browser.

Startup validates before execing Streamlit. `os.execvp` replaces the preflight process so termination signals reach Streamlit directly. A raised exception is useful evidence: invalid required input must stop startup rather than advertise a healthy dashboard. Probes check server responsiveness, while startup preflight checks dataset validity; neither alone proves the visual interface.

## Following the observability path

`metrics.py` constructs one `Instruments` object at module import, with a dedicated
Prometheus registry. A lock protects listener creation, so eight concurrent calls
still get one HTTP server. Collector updates are thread-safe. A Counter tracks
events, a Gauge describes a current value and a Histogram records durations.
Actual operation tests scrape its real HTTP endpoint, rather than only inspecting
Python objects. [OBSERVABILITY](OBSERVABILITY.md) lists each instrument and query.

`market_service.calculate` builds a hashable input using the CSV content identity
and immutable selection. Its bounded cache stores the pure analytics result;
deep-copying prevents a caller changing another session's cached answer. Only the
cache-miss body times a new calculation. Example: calculating CREST_A for the same
window twice adds one histogram observation; changing the date window adds another.
Raw `analytics.calculate` stays pure for fixtures and deterministic reuse.

`ops_client.py` contains no Kubernetes credential loading. It posts a named operation
and bounded arguments to the authenticated gateway. Missing token, timeout and HTTP
failure produce explicit unavailable evidence, never fictional telemetry.

`ops_gateway.py` validates bearer auth and argument shape, permits one worker,
and enforces a wall-clock deadline by terminating/reaping its spawned process.
This matters because an HTTP library's per-read timeout alone can be extended by
a slow trickle of bytes. Response sizes and operation counts are also bounded.
Each worker uses and closes an `Operations` instance.

In `Operations.workload`, first read the approved Deployment. Collect ReplicaSet
UIDs whose owner references contain that Deployment UID. Then retain only Pods
whose ReplicaSet owner UID belongs to that set. A Pod called
`market-explorer-impostor` does not gain access from its name. The same owned Pod
set constrains PromQL, not just the UI. Container identifiers are checked against
the actual Pod spec before logs are read.

`get_metric_series` expands a catalogue template with trusted namespace and owned
Pod selectors. For a 30-minute range and 240-point budget, `ceil(1800/240)` is eight
seconds, but the minimum step is 15 seconds. CPU counter rate gives cores; multiply
by 1000 for millicores. Memory bytes divide by 1048576 for MiB. Nonfinite values
become missing values and an all-null result does not become connected/healthy.
Separate raw `timestamp(metric)` queries establish current source scrape freshness;
the historical plotted point's evaluation timestamp does not establish it.

`ops_agent.py` first gathers Deployment evidence to establish Pod/container scope.
The scripted demonstration gathers status/events and named memory/request/restart
metrics; it reads logs only for observed unready/restarting containers. The optional
live provider proposes the same finite tool operations. Every proposal is checked
against schemas and the approved timezone-aware time window. Offset-aware instant
comparison prevents an apparently similar ISO string from querying outside scope.
Facts are assembled from structured fields; event/log instructions are never run.
Provider prose and invented numeric claims are rejected. Suggested remediation is
a separate operator decision, not a diagnostic tool.

In `ops_views.py`, only the monitoring fragment refreshes every 15 seconds. Pausing
removes automatic refresh; manual refresh queries telemetry, never a model. An
investigation form submit alone starts an agent. Source observation, fetch time,
state and evidence identity are displayed separately. See the walkthrough command
sequence in [DEMO](DEMO.md) and actual executed evidence in REPORT.


## Evaluation and SDK verification

The application keeps its production proposal/tool loops; tests do not implement a
smaller imitation Runner. A normalized scripted provider supplies proposals to that
same loop, while an SDK wire test substitutes the HTTP transport underneath the
real OpenAI client. These test different boundaries: the former proves orchestration
and step consumption, the latter proves the installed SDK request/response adapter.
Neither proves that a live model will select a useful tool consistently.

Evaluation case loading first validates the case schema, then unique identifiers,
then required catalogue membership. This order matters: duplicate IDs must not
silently overwrite a dictionary entry before required coverage is checked. Expected
arithmetic is hand-authored, not generated by calling the same function as the
answer under test. Missing required cases and empty suites are failures, not an
empty set of passing assertions.

A report is built from individual case outcomes. Required count describes the
contract; executed count describes attempts; passed/failed/skipped/errored counts
must reconcile. For 40 required, 38 passed and two skipped, the required gate fails
unless those two were explicitly optional outside the required set. Writing JSON,
Markdown or JUnit is reporting work: it cannot change a failing process exit into
success. Aggregation validates report identity and missing prerequisites before
claiming a combined pass.

Shared budgets charge requests before activity, rather than inspecting totals only
after a response. If two parallel scopes each see one remaining request without an
atomic reservation, both could start and overspend; the shared accounting primitive
prevents that race. A child scope may narrow context, never expand its parent's
permissions. The gateway still authorizes every operation independently. No runtime
coordinator/handoff is added merely to demonstrate this accounting capability.

Typed MarketAnalysis/IncidentReport outputs check required fields and termination
states. Semantic checks additionally compare dataset/workload, observation window,
evidence identity and numerical statements with actual accepted evidence. JSON
that says a healthy workload is broken can be schema-valid and factually wrong.
Only validated facts are an acceptable final result; a failed child/tool must not
be relabelled overall completion. Usage missing from a response is unavailable,
not zero tokens/cost. Scripted usage remains simulated, never billed telemetry.

Quality & Evals reads report artifacts from a trusted configured directory. Commit
identity is compared with the running checkout: earlier artifacts are useful history,
not evidence for a later commit. A missing report is shown as not run/unavailable.
Execution records list approved operations, times, outcomes and evidence references;
they are not hidden reasoning and must not contain credentials or unrestricted logs.

The overnight classifier uses a fixed catalogue, not a model-generated formula.
For CPU throttling, suppose a five-minute window contains 20 throttled periods
and 100 total periods: the ratio is 0.20. A missing/zero denominator produces no
ratio, rather than a healthy zero. Restart counters use `increase` over the window
so a process counter reset is accounted for; subtracting the first value from the
last would incorrectly report negative work. Histogram quantiles retain the `le`
bucket boundary while aggregating rates. A p95 with fewer than twenty requests is
withheld: a mathematically computable quantile need not be useful evidence.

A workload observation with desired=1, available=1 and updated=0 records an old
replica still serving during a stalled rollout. `sre.classify` produces warning,
cites the observation hash and requests rollout checks. With available=0 it
produces critical and requests endpoint verification. A recent query returning
only an old sample is unknown; the query timestamp cannot refresh source evidence.
These deterministic facts are separate from hypotheses and recovery suggestions.

A recovery proposal stores the verified environment/cluster/target reference,
workload UID, generation, resource version and evidence hashes. For generation=2,
resource_version=14, a subsequent generation=3 invalidates it even within its
ten-minute lifetime. This avoids applying an old suggestion after another operator
changes the Deployment. A proposal is review material: the shipped executor always
raises PermissionError, including when a model supplies `approved=True`.

The scheduler hashes `[target_ref, workload_id, window]` into one incident key.
It acquires a nonblocking directory lock, writes a cooldown claim before collecting,
then invokes the existing bounded investigation callback. Two simultaneous ticks
cannot both collect, and a failed first run still consumes its cooldown. A corrupt
or oversized ledger fails before collection. Reports have a byte limit, private
file mode and count-based retention; cancellation cannot produce a success report.
The local file lock coordinates one shared filesystem, not distributed workers.


The operations UI separates configured scope from observed identity. For example,
loading a prod registry displays “Configured environment: prod” and says live
gateway verification is required; it makes no Kubernetes or model call. A later
incident answer may carry `target.verified=True` only after the gateway's endpoint
and UID checks. `ops_views.incident_assessment` validates this typed identity and
the deterministic assessment before displaying them. Missing identity is shown as
unavailable rather than copied from the badge.

For an assessment `{severity: "unknown", confidence: "low", facts: [],
missing_evidence: ["metric_samples_unavailable"]}`, the UI displays unknown health,
the exact missing-evidence code and next checks. It cannot turn empty facts into a
healthy status. With recovery_status="proposed", wording limits the proposal to
operator review; there is no execution control. Explicit incident submit remains
the only trigger for investigation, so changing a market chart does not consume
model/tool budgets.

The Performance selector derives its executable metric identifiers and metadata
from the same fixed catalogue as the gateway. Selecting gateway_p95 shows seconds,
a five-minute window, the freshness limit, gateway aggregate scope, the sample
prerequisite and runbook path. An unavailable response produces no chart and no
recorded replacement. Separate availability rows explain unsupported Node/storage
collectors and intentional HPA absence. Historical demo CSV prices have a distinct
label because their sample dates do not represent an operational live feed.


Saved incident reports retain `assessment_at` rather than acquiring a new timestamp
when a widget reruns. The UI parses that aware timestamp and compares it with UTC
now without making a gateway/model call. At age greater than 120 seconds it labels
the answer a historical saved report; a future or invalid timestamp also prevents
any current-health interpretation. Refreshing the page therefore cannot refresh
old evidence. Explicit submission is still required to collect a new observation.

