# One-shot repository creation instructions

Copy the prompt below into a coding assistant working in an empty, trusted local directory. It is self-contained: the assistant should create the files, resolve dependencies, implement the system, run the checks and report actual results in one session. This is a functional recreation specification; dependency resolution and generated metadata need not be byte-identical to another checkout. Running this prompt against an existing checkout means preserving unrelated work and bringing that checkout into compliance.

---

Build **BlueCrest Market Explorer**, an educational synthetic market dashboard with shared deterministic Python analytics, a bounded MCP investigation agent and optional local Kubernetes deployment. Deliver a complete working repository rather than scaffolding, placeholders or a plan. State prominently that it has no affiliation with BlueCrest and makes no claims about confidential architecture. No real market feed, enterprise integration or trading recommendation is required.

## Working rules

- Use Python 3.12 and `uv`, a `src` layout, a real resolved `uv.lock`, and conventional commits for coherent increments when local git commits are appropriate. Never push, publish, submit, create paid infrastructure or make paid model requests.
- Read existing `AGENTS.md` files before editing. Create root and nested instructions for application, tests and infrastructure ownership. Delegate disjoint application, platform and review work when agent support exists; agree shared interfaces first. The coordinator owns packaging and integration. An independent reviewer reports findings separately. Role instructions are not sandbox isolation.
- Never commit secrets, kubeconfigs, caches or local virtual environments. Ignore `.venv/`, `.local/`, credentials and generated caches. Do not overwrite unrelated user files.
- Do not expose arbitrary filesystem paths, shell execution, general Python execution, Kubernetes exec or secret access as model tools. Only trusted process configuration chooses data and credentials.
- Only deploy locally to explicitly named kind cluster `bluecrest-demo`, using explicit context `kind-bluecrest-demo` on every kubectl/Helm operation. Never use an implicit or unrelated context. Missing tools or a stopped container daemon are reportable limits, not passing gates.

## Repository and dependencies

Create the following layout with functioning contents:

```text
pyproject.toml, uv.lock, README.md, AGENTS.md, REPORT.md, AI_USAGE.md
instructions.md, mcp.json, .gitignore, Dockerfile
src/AGENTS.md
src/market_explorer/{__init__,data,analytics,charts,app,startup,market_mcp,agent,diagnostics,python_tools}.py
tests/AGENTS.md
tests/test_{analytics,app,mcp,agent,diagnostics,python_tools}.py
data/demo.csv
scripts/{generate_data.py,browser-smoke.py,deploy-local.sh,verify-local.sh,diagnostic-identity.sh,failure-exercises.sh}
infra/AGENTS.md
infra/kind/cluster.yaml
infra/helm/market-explorer/{Chart.yaml,values.yaml,templates/application.yaml,templates/networkpolicy.yaml}
infra/rbac/diagnostics.yaml
docs/{ARCHITECTURE,DATA_CONTRACT,MCP_SETUP,AI_WORKFLOW,RUNBOOK,CODE_WALKTHROUGH,INTERVIEW_DEFENCE}.md
evals/README.md
```

Use Hatchling with explicit wheel package `src/market_explorer`. Require `>=3.12,<3.13`; use Streamlit `>=1.45,<2`, Plotly `>=6,<7`, pandas `>=2.2,<3`, NumPy `>=2,<3`, MCP Python SDK `==1.30.0`, OpenAI SDK `>=2,<3`, and Kubernetes Python client `>=35,<36`. Dev dependencies include pytest, pytest-asyncio, Ruff, mypy and pandas-stubs. Configure Ruff line length 100 and source typing with checked untyped function bodies. Explain any third-party typing exclusions. Resolve rather than fabricate a lockfile; thereafter use `uv sync --locked`.

## Dataset and validation

Generate and commit fictional prices with `random.Random(20261217)`, processing `CREST_A` starting at 100 and `CREST_B` starting at 125 in that order. For each symbol iterate pandas business days from `2025-01-02` through `2025-12-31` inclusive. On each date multiply price by `1 + rng.gauss(0.0003, 0.011)`, round close to four decimals and draw volume with `rng.randint(10000, 100000)`. Write exactly `date,symbol,close,volume,currency` columns, with ISO dates and `GBP`. This produces 520 rows. Prices are GBP pounds, not pence; volume is instrument units.

Implement one shared loader for UI, startup and MCP. Default to `data/demo.csv` from repository root, with any alternate path restricted to trusted configuration. Limit input to 5 MB and 50,000 rows. Reject empty input, extra/missing columns, missing values, invalid dates/symbols, duplicate symbol/date pairs, nonfinite or nonpositive prices, nonfinite/noninteger/negative volumes and inconsistent currencies. Sort by symbol then date. Return a snapshot containing the validated frame and SHA-256 of raw bytes. Read current bytes on UI reruns so file changes cannot silently reuse stale data.

## Pure analytics and charts

Keep calculations pure and shared by UI and MCP. Inputs include snapshot, symbol(s), inclusive start/end and approved metric names. Reject unsupported symbols, reversed/invalid dates, unknown metrics and empty selections. Preserve per-symbol effective dates and counts; do not silently align, forward-fill, infer missing dates or convert currencies.

- Consecutive simple return: `p[t] / p[t-1] - 1`.
- Period price change: `p[last] / p[first] - 1`, returned in percent.
- Rebasing: `p[t] / p[first] * 100` within the selected window.
- Moving average: full requested observation count, calculated within the selection.
- Drawdown: `p[t] / max(p[0:t]) - 1`; maximum drawdown is its minimum, in percent.
- Volatility: sample standard deviation of simple returns (`ddof=1`) times `sqrt(252)`, in percent. Explain the annualisation assumption.
- One observation cannot establish period change or maximum drawdown. Fewer than two returns cannot establish sample volatility. Return null and explicit warnings when unavailable, never misleading zero or NaN/Infinity.

Attach units, effective dates, observation counts, dataset identity and evidence identity to results. A hand fixture `100,110,99` must yield returns `+10%,-10%`, period change `-1%`, drawdown `[0,0,-10%]`, and volatility `sqrt(0.02)*sqrt(252)*100` percent. Distinguish price change from dividend-inclusive total return.

## Streamlit behaviour

Implement a wide dashboard titled BlueCrest Market Explorer, labelled synthetic/educational/unaffiliated. Sidebar: instrument multiselect defaulting to both symbols, bounded inclusive date range, moving-average slider 1–60 default 20. Handle incomplete/empty selections without exceptions. Invalid data produces a clear error and stops rendering.

Provide tabs **Market dashboard**, **Data quality & provenance**, and **Ask about this dataset**. Show three metrics per symbol, effective dates/counts, Plotly price and rebased comparison charts with moving averages, selected rows and CSV download. Explain unavailable metrics and missing-observation handling. Provenance shows validation status, SHA-256 identity, source, seed, currency and date coverage.

Investigation must use an explicit form submit; ordinary widget reruns never trigger a provider call. Default label: **Scripted demonstration — no LLM used.** Store answer with dataset identity, symbol selection and date range; changing these invalidates displayed evidence until another submit. A moving-average change may retain the answer because it does not change analytic scope. Show validated evidence and execution trace, not hidden model reasoning. Optional provider errors must not crash the dashboard.

`python -m market_explorer.startup` validates required data before any server opens and exits nonzero on failure. `--serve` validates then launches Streamlit on port 8501, headless. The app must also work via `streamlit run src/market_explorer/app.py`.

## MCP and bounded agent

Use the pinned SDK's real FastMCP stdio API. Reserve stdout for protocol and send logs to stderr. Market MCP binds a validated startup snapshot and exposes only `describe_dataset`, `calculate_metrics` and `compare_symbols`. Strictly reject extra fields and malformed requests, including generated top-level SDK wrappers. Calculation request allows symbol, ISO start/end and 1–3 metrics from `price_change`, `max_drawdown`, `volatility`; comparison accepts 1–8 symbols. Describe takes no arguments.

The agent validates question length 1–1000, proposal shape, allowlisted tool names, argument schemas, approved instruments and date bounds. It may narrow context but cannot expand it. Numerical evidence comes only from analytics tools. Reject model prose/numeric claims in proposals and reject mismatched dataset identity or missing evidence identity. Use a real MCP subprocess and initialize/discover/call/cleanly close it.

Provide a deterministic scripted provider: propose one comparison using approved context, then finish after evidence exists. It demonstrates orchestration without interpreting arbitrary language. An optional OpenAI provider is enabled only by trusted `MARKET_AGENT_MODE=live` and environment credentials. Do not issue a live call during build/testing. Use bounded SDK timeout, disabled automatic retry multiplication, bounded completion size and explicit client cleanup. Default loop limits: three provider requests, four tool calls, 8 seconds per call, 30 seconds overall including connection startup and cleanup, 32 KB tool results and 8 KB provider content. Finalization without evidence is rejected. Report status, counts, trace, provenance and mode explicitly.

Add a project `mcp.json` and document its client schema, working-directory requirements and trust/setup steps. Use locked local Python commands for the market server and useful bounded Python/Kubernetes project tools. Prefer the repository's diagnostic MCP over broad administrator Kubernetes servers. Do not add arbitrary execution tools merely because they are called Python tools. Pin any additional external server and verify its documented invocation/schema. Client registration is distinct from successful protocol invocation; do not claim one proves the other. Keep client-specific adapters explicit and avoid duplicate active registrations.

The development-only Python MCP exposes `python_environment()` for interpreter and selected package versions, and `run_python_check(check)` accepting only `lint`, `format`, `types`, `tests`, `startup`. Map these to fixed current-interpreter `-m` commands for Ruff lint, Black format check, mypy source checks, pytest and startup validation. Fix the working directory to the trusted repository, disable shell and stdin, impose a 60-second timeout with POSIX process-group cleanup of descendants, return at most 12 KB per output stream with truncation flags, and report nonzero/timeout results as failures. Reject extra arguments and execution on platforms without the required cleanup support. Temporary capture files need not have a disk quota; distinguish that from the returned-output cap. It executes trusted repository code with the process's privileges, so it is not a sandbox. Keep it outside the application container and the market agent allowlist.

Diagnostic MCP is development-only and opt-in. Require `DIAGNOSTIC_KUBECONFIG` for a dedicated restricted identity; no admin/default-kubeconfig fallback. Fix context to `kind-bluecrest-demo`, namespace `bluecrest`, deployment `market-explorer`. Expose deployment status, at most 20 relevant recent events (bounded best-effort sampling), and application pod logs only. Validate pod identifier and application label; bound logs to 1–200 lines and 16 KB, API requests to 5 seconds. Mark logs as untrusted content. Never expose secrets, exec, arbitrary namespaces, shell, paths or mutation.

## Local infrastructure

Create a multistage locked-dependency Docker image running non-root with baked synthetic data, read-only filesystem compatibility and writable `/tmp`. The app Pod must not mount a service-account API token. Provide CPU/memory requests and limits, bounded startup/readiness/liveness probes and a ClusterIP Service. Use one replica and explain in-process Streamlit/WebSocket/session state; replica scaling needs a separate state and affinity design.

Deployment script checks tools, explicitly creates/selects only kind `bluecrest-demo`, builds a unique image tag, loads that exact image into the named cluster and uses Helm with explicit context/namespace and bounded rollout waits. Verification includes actual Service reachability from a bounded test Pod, beyond checking YAML or rollout status.

Provide namespace-scoped read-only diagnostic RBAC, a script to generate its ignored local kubeconfig, and executable allowed/denied permission checks. Keep its identity out of app containers. Provide deliberate Pod replacement, broken rollout, rollback and invalid-data startup exercises. Optional NetworkPolicy defaults off; never claim enforcement until actual allowed/denied connectivity tests pass with an enforcing network provider. Include cleanup commands with explicit cluster/context names.

If CI is included, run locked Python checks and Helm validation with least permissions and reviewed action version pins. Keep local/container integration evidence distinct from remotely executed CI. No fabricated enterprise gate or successful placeholder.

## Required branded observability extension

The completed recreation must also include this milestone in the same application:
**BlueCrest-branded market dashboard with live local Kubernetes observability and
bounded agent-assisted incident investigation.** Preserve all preceding market
contracts. These requirements extend the original architecture, not a second app.

Fetch the original public GIF from
`https://www.bluecrestcapital.com/images/logo_whitetext%20bluebackground.gif` into
`assets/branding/bluecrest-logo.gif`, recheck the public stylesheet
`https://www.bluecrestcapital.com/css/redress-secure.css`, preserve raster proportions
and record URL/date/provenance in `docs/BRANDING.md`. Observed navy `#023B6A`, blue
`#243F74`, white `#FFFFFF` are website observations, not a brand manual. Use supported
Streamlit theme/sidebar configuration and `st.logo`, a light readable main surface,
central Plotly tokens, and the subtitle “Technical assessment prototype”. No runtime
hotlink or exaggerated raster upscaling. Verify real selected-chip contrast; white
sidebar accents can create invisible white-on-white instrument labels.

Five navigation pages: Markets, Kubernetes, Performance, Investigate, Architecture
and Runbooks. Markets retains all original controls/tabs/evidence. Clearly identify
configured cluster/namespace, synthetic market source, monitoring source and
connection state, model/scripted mode and observation/fetch times. Current API
status is distinct from historical samples. Monitoring outage never stops market
charts or silently switches to recorded telemetry. Show deployment desired/updated/
ready/available/images/conditions, actual owned Pods, readiness/restarts/waiting/
termination/node/age fields, events and bounded logs. “Running” is not ready.

Add `metrics.py` using official prometheus-client, a process registry, locked
rerun-idempotent listener on named port 9100 and finite controlled labels. Add
`market_service.py` with bounded content-hash/selection caches and copied outputs;
only newly executed calculations enter latency histograms. Count real CSV attempts,
rows/latest success, submitted agent runs, tools and gateway requests/durations.
No question/request ID/exception/path labels. Keep analytics pure. Repeated UI/answer
rendering is not a new agent run. Failed preflight before endpoint availability
is evidenced by logs/state, not a successful scrape. Test actual endpoint/lifecycle
and one real operation's exactly-once metric increment.

Add `ops_service.py`, `ops_gateway.py`, `ops_client.py`, `ops_mcp.py`, `ops_agent.py`
and `ops_views.py`, with tests. Streamlit/MCP call authenticated HTTP gateway only;
the app has no Kubernetes credentials. Gateway uses a dedicated namespace-read SA
with no Secrets, exec, attach, proxy, mutation, impersonation or Node reads. Default
context remains `kind-bluecrest-demo`, namespace `bluecrest`, approved workloads
`market-explorer` and disposable `incident-demo`, selected through trusted settings.
Local access requires a restricted explicit kubeconfig; in-cluster uses the gateway
SA only. Resolve Deployment UID → ReplicaSet owner UID → Pod owner UID, never Pod
prefixes. A local shared bearer token is not enterprise identity/tenant isolation.

Use `/healthz` and authenticated `POST /v1/{operation}` with argument dictionaries.
Named operations: workload health, Deployment/Pod details, metric series, events,
logs and active alerts. Bound request body/response bytes, list counts, log lines
and bytes, time windows, result series/points and concurrent work. Use killable
spawned workers with a real eight-second service deadline, one concurrent worker,
bounded cleanup and client closure; a per-read HTTP timeout alone is insufficient.
Return explicit unavailable/warming/stale/connected states with evidence IDs,
source observation and API fetch times. Unauthorized/oversized requests count once.

The executable metric catalogue selects only fixed server-side PromQL: CPU cores
converted to millicores, memory working set to MiB, requests/limits, cumulative
restarts, observed mean calculation/agent duration, agent errors and tool counts/
failures. Scope every selector to trusted namespace and actually owned Pods;
exclude cAdvisor empty/POD sandbox containers. At most one hour, 32 series and
241 points/series; increase step as needed. No arbitrary PromQL/URL/namespace/context
arguments. Unset limits, empty/NaN/all-null results and failures are never healthy
zeroes. Query evaluation/fetch timestamps do not prove fresh source samples;
separately query raw source `timestamp` and label current source freshness versus
the selected historical range. Compare timezone-aware instants, not ISO strings.

Use an optional full profile installing pinned community `kube-prometheus-stack`
chart 96.5.0 with inspected versioned values. One Prometheus/Grafana/Alertmanager/
Operator/kube-state-metrics instance plus appropriate kubelet/node metrics. Six-hour
ephemeral retention, explicit resources, no external notifications, authenticated
Grafana with versioned dashboards `bluecrest-health` and `bluecrest-performance`.
Disable/explain genuinely unavailable kind control-plane targets and related rules,
not broken application scrapes. No Metrics Server or HPA claim without a separate
verified demonstration. Node values describe kind's VM/container environment.

Expose metrics Service port by name and create ServiceMonitor only with CRDs.
Explicitly align release labels and namespace selectors for monitors and rules;
inspect generated Prometheus configuration and healthy discovered targets. Acceptance
requires observing an actual app action change its collected Counter, plus actual
samples—not merely an existing monitor, HTML shell or Gateway-only metric. Preserve
one non-root app replica, probes, resources, writable tmp, ClusterIP and disabled
app token mount. Optional NetworkPolicy needs a tested enforcing CNI; default-off
does not establish app-to-raw-Prometheus isolation and must be documented honestly.

Performance uses a refreshable fragment with pause/manual controls; no telemetry
refresh submits a model. Separate incident agent allowlist supports approved status,
events, memory/request/restart metrics, alerts and justified logs with six-tool/
30-second budgets, strict schemas and evidence validation. Scripted decisions are
labelled but gather real source evidence; optional live decisions use an opt-in
bounded provider and are never called during verification. Produce facts, uncertainty,
hypotheses, next checks, evidence IDs/times, trace and termination. Log/event/label
instructions cannot expand permissions. No shell/mutation/raw query tools.

Provision five alert rules: absent/down app scrape, stalled rollout, repeated
restarts, sustained readiness loss and sufficient-traffic error ratio, with runbook
URLs and local thresholds. Test expressions/timing with promtool and actual decoded
Grafana PromQL, not escaped source representations. Supply guarded CLI exercises
for bad image, readiness failure, bounded gateway errors and clearly labelled
process startup delay; restore/verify only disposable demo resources. Never call
the startup delay proof of instrumented calculation latency.

Update README/REPORT/AI_USAGE, architecture, walkthrough, runbook and demo/observability
docs with actual evidence. Add focused project skills for UI, monitoring and incident
review. Optional pinned isolated Microsoft Playwright MCP is development-only, never
a runtime agent tool; CI retains deterministic browser tests. Do not add overlapping
raw-query Grafana/Kubernetes MCPs unnecessarily. Keep global configs unchanged.

Extend CI with locked Python checks, asset/theme/browser/metrics/gateway/MCP/agent
tests, Helm and standard-manifest validation, promtool tests/dashboard parsing and
a full-observability kind job for relevant PR/main changes and manual review. Use reviewed action SHA pins and useful failure
artifacts. Run real desktop/narrow browser checks with screenshots. Attempt actual
deployment only to the named demo, record daemon/resources/tool failures, and leave
scraping/RBAC/incident recovery unverified if blocked. No fake success gates.

## Execute acceptance and record evidence

Write meaningful tests rather than mirroring implementation. Run at least:

```sh
uv sync --locked
bash scripts/install-demo-tools.sh  # checksum-verified Helm/promtool prerequisites, no cluster
uv run pytest
uv run ruff check .
uv run black --check .
uv run mypy src
uv run python -m market_explorer.startup
```

Cover hand arithmetic, missing observations/short samples, invalid datasets, boundary rejection, hashes and stable sorting. Use actual subprocess MCP initialization, tool discovery, valid calls, invalid arguments, clean shutdown and diagnostic missing-credential rejection. Agent tests use deterministic scripted providers and test budgets, timeouts, scope, provenance and malicious/unsupported proposals without any paid calls.

Use Streamlit AppTest for initial rendering, six default metrics, filter and moving-average reruns, empty/incomplete selections, invalid-data handling, explicit-submit-only provider calls and stale-answer scoping. Include an actual scripted investigation through the real MCP path. Start a local headless server, verify `/_stcore/health` and the HTML root, and stop any server created only for testing. Distinguish HTTP shell responses from a fully rendered browser session. Where a local browser is available, verify chart rendering, controls and download; otherwise explicitly mark browser-only checks unverified.

If local container tooling works, lint/render Helm, build/run the image, deploy only to the named kind cluster and execute the Service/RBAC/failure checks. If tooling fails, record the exact failure and retain implemented-but-unverified status. Do not weaken or replace a failed gate with a no-op.

Document architecture/data contracts, actual tools used, bounded MCP setup, run/debug/cleanup commands, design tradeoffs and interview explanations. `REPORT.md` must identify implemented-and-verified, implemented-but-unverified, mocked and planned features, commands executed, real results and material limits. Do not invent timing, test counts, active MCP registrations, successful CI, browser evidence, cluster enforcement or live-model quality. `AI_USAGE.md` records actual assistance without implying unobserved tools/subscriptions were used.

Finish by fixing discovered defects, rerunning affected checks and giving a concise delivery summary with executed results and remaining limitations. Leave the repository reviewable and runnable with the committed data and no credentials.

## Required evaluation and architecture extension

Preserve the same application and add Quality & Evals, without another analytics
or orchestration framework. Keep six evidence categories distinct: deterministic,
integration, scripted_agent, live_agent, development_agent, llm_judge. Inventory
actual runtime/development roles, configurations, tools, scopes, budgets and checks;
providers are modes, not extra agents. No arithmetic/permission/query LLMs.

Pin OpenAI Python SDK2.54.0 and verify its supported AsyncOpenAI/with_options/chat
completion/AsyncStream APIs. Retain application-owned loops. Add strict typed final
MarketAnalysis/IncidentReport envelopes and semantic identity/period/evidence/hash/
numeric-fact/prose validation. Schemas alone do not prove truth. Scope checks precede
dependent model/MCP activity, and tools/gateway retain their own enforcement.

One application-owned concurrency-safe ExecutionBudget charges provider/tool/retry
activity before it runs, bounds contexts/results/generated tokens/output bytes,
limits parallel activity and propagates deadlines/cancellation. Child scopes may
narrow permissions and share global counters; do not invent a deployed LLM parent
or handoff when the UI deterministically selects Market or Operations. Test real
production-loop composition, forbidden/oversized child context, joint exhaustion,
contradicted facts, repeated calls, timeout, cancellation and failed-child success.

Use actual SDK HTTP MockTransport tests separately from strict consumed normalized
ScriptedSteps driving the production loop. Verify next-step evidence, unknown tools,
typed arguments/finals, retries disabled, errors, cleanup and optional SSE completion/
cancellation. Expose only safe lifecycle progress, never raw chunks/reasoning.
Record complete/partial/unavailable provider usage and sanitized execution events,
with run/parent IDs, role/case/commit/configuration, approved arguments, evidence,
start/end/outcome, budget and termination. No hosted exporter is enabled or inferred.
Simulated usage is not billed tokens and no missing cost becomes zero.

Extend deterministic tests with independent prices100,110,99, percentage invariants,
CSV bounds and denied-no-downstream-call checks. Test deployment decisions using
controlled CLI fixtures separately from actual cluster integration. Add one versioned
evals/cases catalogue and required-ID manifest with representative positive and
adversarial cases: market math/unknown/empty/short samples, unsupported claims/fake
IDs, Running-unready/old healthy rollout, unavailable/stale Prometheus, log injection,
namespace/PromQL/tool denial, timeouts/repetition/child scope/parent contradiction.
Reference contract questions must be labelled descriptive rather than passed off
as actual live prompts. Include a required useful scripted production completion.

Emit validated category JSON/Markdown/JUnit plus persistent sanitized per-case
evidence. Preserve real process exit codes. Missing/duplicate/empty/failed/skipped/
errored/invalid required coverage fails the shared gate; validate source/commit,
case/fixture/configuration and prompt/tool versions. Dirty executable source cannot
claim clean commit evidence. Prove deliberate failure and missing-report exit1 with
separate negative controls. Never mix category outcomes into an agent accuracy score.

Quality & Evals reads only trusted configured report locations, never launches a
model/evaluation, displays counts/details/evidence and distinguishes missing, dirty,
invalid and historical reports. Use the same required-report validator as CLI.
Commit actual historical examples and regenerate ignored local reports for current
code; do not rewrite old commit fields. Keep secret/log/environment data out of CI
artifacts, including full-kind diagnostics; export only selected metadata.

Provide explicit optional live evaluation on clean trusted code with credentials,
model, fixed fixture, repetitions/shared run budget and double opt-in. It must use
the same production entry points and reject scripted substitutes. Ordinary CI never
makes paid calls. Separate manual default-branch live workflow, protected environment
configuration instructions, no PR secret exposure. Optional judge rubric precedes
calibration/execution and cannot override hard failures; mark unexecuted. Development
rubrics use actual diffs/commands/review evidence, with no invented benchmark scores;
controlled fixtures/worktrees, if used, protect graders from evaluated agents.

Consolidate docs/ARCHITECTURE.md around eight maintained Mermaid sources and actually
rendered offline diagrams: system context, deployment/trust, market sequence,
operations sequence, development workflow, CI/evals, agent states, monitoring.
Link actual files and explain arrows in plain English; planned/optional components
must be labelled. Add evaluation strategy, agent inventory, function contracts,
evidence index and grounded interview answers. Update usage/report/walkthrough and
run all relevant gates, preserving original infrastructure verification limitations.


## Architecture-review standards

Retain a concise claim/status audit, ADRs with context, alternatives, trade-offs,
evidence and revisit conditions, and the actual CSV ingestion diagram. Use Ruff
formatting and E4/E7/E9/F/I lint rules, mypy, workspace-only editor settings and
EditorConfig. Never track bytecode or automatically apply unsafe fixes. Add pinned
yamllint/actionlint checks as required CI prerequisites. Exclude raw Helm templates
from YAML parsing, render all eight application feature profiles, validate chart
values with JSON schema and rendered Kubernetes1.35 resources strictly including
the vendored ServiceMonitor schema. Document external monitoring chart validation
gaps. Reject derived float overflow before evidence and chart rendering, retain
missing-observation semantics, use dataset currency labels, and clear prior answers
on new submit so provider failure cannot display an old success as a new answer.


## Reviewer environment and optional platform extension

Provide Make doctor/demo-up/demo-verify/demo-access/demo-down through the single
owned local controller. A same-name kind cluster is not ownership: require exact
node IDs, clusterUID, repository marker and creation proof; retain recoverable
checkpoints and refuse unknown/deadAPI deletion. Dedicated kubeconfig and context,
bounded processes, loopback forwards, app/full profiles, actual browser/traffic
verification and honest pending/failed status are required. Reuse Helm for app/full
and optional azd/AKS. Default CI must deploy app on kind without cloud/model keys;
full remains separately explicit. Use separate fictional desk namespaces, quotas,
identities, Calico and actual permitted/rejected traffic tests. Keep incident
injection/recovery operator-only, with production read-only agent evidence,
independent ServiceHTTP proof and current-generation recovery checks. Distinguish
UTC loadtime from historical date-only observations; never mark old CSV unhealthy
without an updatepolicy. No replay/batch is required. Azure tooling must support static validation and
bounded optional deployment through explicit environment configuration and opt-in;
ignore Azure environment state from Git and Docker.


## Final integration contracts

Expose azure-doctor/validate/check/plan/provision/deploy/verify/access/plan-down/down through one bounded Python
controller and existing azd hooks. Terraform is the sole active infrastructure owner,
with pinned provider locks and exactly dev/uat/prod environment state keys. Keep
Bicep inactive and refuse implicit resource adoption. Validate tool versions,
azure.yaml and the shared chart overlay.
Authenticate only an explicitly configured sandbox; bind subscription, group tags,
resource IDs, registry and dedicated Kubernetes endpoint before deployment. Build
one commit-identified image, pass that exact reference to Helm and independently
check the observed image plus bounded rendered-browser behaviour. Cleanup needs
explicit environment confirmation and must handle a proven-owned group whose
children are missing. No cloud mutation in ordinary CI.

Use actual AsyncOpenAI transport tests for configured endpoint/auth/model, bounded
errors/retries, streaming/cancellation and interrupted usage. Keep received usage
on callback/stream failure and unknown cost null. Keep the existing JSON decision
loop, real MCP and semantic evidence validators; native function calls/Agents SDK
Runner are not claimed. Add redacted Gitleaks history and pip-audit locked-dependency
checks as required CI jobs. Validate monitoring consumers against actual pinned
Helm output so Service/CR/secret names cannot drift. Deployed browser checks wait
for application HTTP health and use Playwright's explicit assertion timeout, with
sanitized failure artefacts. Preserve failed/blocked outcomes and exact source IDs.

Require actual application Service DNS/HTTP routing before browser verification.
Use a bounded owned-image allowed-client Job whose labels do not join the app
Service selector. For the full profile, a fixed operator-only exec from the actual
app Pod must reach the authenticated gateway Service and receive connected,
ready-workload evidence; keep tokens inside the Pod and export only booleans.
Preserve aggregate command deadlines, failed checkpoints and foreign-Job rejection.
This operator check never expands model tools or gateway RBAC. Permission checks
must use kubectl's explicit --subresource flag: TYPE/NAME denotes a named resource.
Record exact yes/no plus exit status so transport errors cannot count as denials.

For the controlled rollback, wait for the current Deployment generation and strict
readiness/revision predicate before checking rollout status; previous failure
conditions may remain briefly after undo. Reject concurrent identity/revision
changes, API errors and deadline exhaustion. The rollout demonstration can use a
small deployment/events scripted policy through the existing production MCP runner;
require agent completion separately from verified infrastructure observations.
A timed-out answer with partial facts must fail the incident gate, even when
independent Service connectivity succeeds. Keep original runtime deadlines and
explicitly identify omitted metric/log collection rather than expanding budgets.

## Governed agent lifecycle

Apply the complete reviewed request in `docs/AGENT_LIFECYCLE_REQUEST.md`, adapting
to the current executable baseline. Package role-specific release manifests,
prompts, actual MCP discovery schemas, result schemas and data/memory policies
under `src/market_explorer/resources`. Verify their hashes and implementation pins
before starting providers or MCP. Environment overrides must remain within the
reviewed model, endpoint, budget and capability contract. Generate a separate build
record binding releases to the immutable source commit; verify resources in an
installed wheel outside Git and inside the non-root image. Do not hash a commit
into the manifest which that commit itself contains.

Release structured allowlisted observations before any SDK dispatch, judge input,
memory persistence or trace export. Withhold arbitrary logs, labels and free prose;
recompute transformed evidence hashes with a separate source reference. Use a
separate tool-free SDK judge adapter and strict grade contract, preserving hard
correctness/permission gates. Keep schema-v1 reports readable as history; current
schema-v2 acceptance binds the whole configuration, three role releases, memory,
SDK, catalogue and clean source commit through the existing shared gate.

Implement reviewed, scoped, expiring local operational lessons. Runtime retrieval
is read-only advisory context, independent of current facts; reviewer names are a
local demonstration rather than enterprise identity. Use a finite offline strategy
search with frozen safety policies and a one-use holdout ledger. Keep simulated
CLI results explicit, account for shared real budgets when an evaluator is injected,
and emit a suggested release diff for human review. Never automatically deploy or
rewrite running releases/memory.

Add the opt-in investigation Job to the existing chart/operator workflow, reusing
the operations loop and scoped gateway. Give it no Kubernetes API token or Role;
allow only DNS and the gateway, with explicit reciprocal gateway ingress. Leave
hosted model egress disabled until an enforcing approved proxy is tested. Prove
actual CNI denial with reachable controls, report binding, cancellation and safe
owned cleanup. Keep Lens optional, using the existing cluster and Prometheus.

Extend Quality and investigation views with release/memory/evaluation provenance
and honest simulated, missing, historical and current status. Include worked
examples for hashing, projections, retrieval and candidate selection. Update the
architecture, sequence, trust-boundary and promotion diagrams and the evidence
report. Preserve failure evidence; ordinary CI must remain free of paid keys.


Treat Prometheus target discovery and first rule evaluation as asynchronous. Use
bounded waits that require both expected services healthy and all five unique
rules healthy with recent evaluations. Record only finite reason/count diagnostics;
missing, malformed, unhealthy and late responses must remain failures, including
a response that arrives after the overall deadline. Preserve the outer CLI budget.
CSV download should use prepared bytes without a Streamlit rerun that can race
navigation. Test the real CSV → provenance → scripted-MCP browser journey.


## Azure and overnight SRE milestone

Recreate the reviewed scope in docs/AZURE_SRE_REQUEST.md with the existing Python
SDK loop and shared contracts. Use official pinned Azure guidance MCP separately
from the runtime, and local operator-only narrowed AKS MCP with underlying identity
restrictions. Native client registration is opt-in. Python MCP format invokes
Black; test actual MCP initialization, discovery, failure, timeout and cancellation.

Use a trusted target registry for environment, approved API endpoint, tenant and
subscription, cluster UID and namespace UID. Verify TLS and both live UIDs before
workload or metric reads. Models never choose environment, namespace or endpoint.
Carry safe hashed target references through gateway, runtime, result schema v3,
evaluation schema v3, release 2.0.0, Quality UI and Helm. Preserve historical1.0.x
resource bytes. Structured-v2 projection precedes model/judge/memory/export; bounded
logs are not minimisation. Reviewed memory keys include environment, cluster and
observed workload lifetime; retrieve only after fresh verified deployment evidence.

Build a fixed metadata-rich metric catalogue and deterministic classification.
Use reset-aware counter rates, correct histogram buckets, sufficient samples and
explicit freshness/source scope; missing is unknown. Cancellations, timeouts and
permission denials are separate from execution outages. Reuse the operations loop
for explicit Jobs and optional suspended CronJobs with persistent bounded dedup,
cooldown, retention, concurrency and deadlines. Proposals never execute without an
external authenticated approval service. Notifications and paid calls stay off.

Make Terraform the single active Azure owner, with isolated dev/uat/prod private
AKS and ACR, Entra identity, identity-based remote state and separate protected
backend bootstrap. Apply only an exact reviewed expiring saved plan bound to
source, backend, environment and configuration; cleanup uses its own destroy plan.
Promote an existing image digest, never rebuild during deployment. Reuse the same
Helm/Prometheus/Grafana stack and prove Service/gateway/scrape behavior when a
configured private sandbox is available. Ordinary CI creates no cloud resources.
Record live Linux kind acceptance separately from offline Terraform validation,
provider mocks, real protocol calls, blocked Lens GUI and unexecuted Azure work.


Require a real Prometheus alert transition in the existing full kind workflow:
prepare/break/collect the owned synthetic incident, wait for its exact
DeploymentRolloutStalled instance to fire under the unchanged two-minute rule,
perform the separately authorized operator recovery, and require fresh positive
Progressing=true source telemetry plus no pending/firing matching instance before
cleanup. A healthy rule or offline promtool fixture does not prove live firing.
Use only the owned cluster/Deployment UID and existing Prometheus via an owned
ephemeral loopback port-forward, with cleanup and finite failure artifacts. Test
stale/missing/future samples, wrong scope/rule/UID, pending vs firing, resolution,
partial forward output and process cleanup. Export no raw server logs or credentials.
Keep agent remediation and external notification delivery disabled.

Precompile locked installed-package bytecode in the image for fresh read-only
workers. Preserve the original eight-second call and thirty-second loop limits;
measure actual completion on a supported Docker runtime rather than relaxing them.
Record the observed image and immutable release identities. Keep Checkov failures
non-zero; specify remaining key/region/identity/retention/scan design dependencies
and testable closure criteria rather than enabling unsafe retention or paid features
just to clear a scanner. ACR zone-flag changes can replace an existing registry
under the pinned provider; require saved-plan and digest-preserving migration review.
