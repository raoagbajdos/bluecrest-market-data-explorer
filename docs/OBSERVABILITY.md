# Local observability and evidence

The market dashboard remains usable with only Python and the committed fictional
CSV. The full profile adds live local infrastructure telemetry. No recorded
telemetry is substituted when Kubernetes or Prometheus fails. A scripted agent
can query real telemetry; “scripted” describes the decision provider, not the data.
This prototype does not describe BlueCrest's internal systems.

```mermaid
flowchart LR
  A[Actual application operation] --> B[Process registry on metrics port 9100]
  B --> C[Service named metrics port]
  C --> D[ServiceMonitor discovery]
  D --> E[Prometheus scrape and stored samples]
  E --> F[Approved gateway query]
  F --> G[Streamlit]
  E --> H[Grafana]
```

## Profiles and versions

Basic: `uv sync --locked` then `uv run python -m market_explorer.startup --serve`.
Full: `bash scripts/deploy-observability.sh`, targeting only kind cluster
`bluecrest-demo`, application namespace `bluecrest`, monitoring namespace `monitoring`.
The application chart takes its release namespace; changing it requires aligning
the explicit namespace selectors, alert labels, dashboards and guarded scripts.
This is deliberately not a general arbitrary-cluster deployment framework.

The application uses Streamlit 1.68.0 (`st.logo`, sidebar theme and `st.fragment`),
the maintained MCP 1.30.0 FastMCP API, Kubernetes client 35.0.0, prometheus-client
0.27.0, FastAPI 0.168.1 and Uvicorn 0.58.0. Versions are resolved in `uv.lock`.
MCP 2.x and Kubernetes client 37.x exist; upgrading is not required for this
extension and would change established interfaces. Metadata was checked against
PyPI and the MCP release documentation during implementation.

Monitoring uses community `kube-prometheus-stack` chart **96.5.0**, Operator
v0.95.2, Helm 3.19.0 and promtool 3.17.0. The actual chart was downloaded and
rendered with `infra/monitoring/values.yaml`; this is static compatibility evidence,
not a successful local deployment. See REPORT for actual runtime status.

## What the stack runs

One Prometheus, Grafana, Alertmanager, Operator and kube-state-metrics instance,
plus node-exporter and kubelet/cAdvisor collection for the single kind node.
Prometheus keeps six hours of ephemeral history with a 1 GB retention-size cap.
Grafana and Alertmanager storage is also ephemeral. Replacement/deletion can lose
history, dashboard edits and alert state. Persistent operation requires deliberately
provisioned PVCs, backups and a storage class; it is not claimed here.

The configured local VM has four CPUs, 4 GiB RAM and a 50 GiB disk on an eight-CPU,
16 GiB host. The daemon is unavailable, so these are inspected configuration,
not measured stack consumption or a tested minimum. Requests/limits are explicit
in the checked-in Helm values. Measure actual usage before changing those bounds.

kind's scheduler, controller-manager, etcd and kube-proxy scrape targets are disabled
because their normal loopback/control-plane listeners are not routable through
this profile. Corresponding default rules are disabled. Application scraping,
kubelet and kube-state-metrics remain enabled. Node measurements describe the
kind container/VM, not a production fleet or necessarily the laptop host.
Metrics Server is not installed: Prometheus does not need it. No `kubectl top` or
HPA demonstration is claimed, and HPA remains disabled.

Grafana authentication stays enabled with an ignored locally generated password.
Its Prometheus data source and two dashboards are provisioned from versioned
configuration. Stable UIDs are `bluecrest-health` and `bluecrest-performance`.
Alertmanager has a local-only receiver with no email, Slack or external destination.

## Instruments and actual boundaries

`metrics.py` owns one custom CollectorRegistry and one locked HTTP-server lifecycle
per process. Rerunning Streamlit imports the existing module; it does not register
collectors or bind another port. The metrics endpoint on **9100** differs from
Streamlit's **8501** `/_stcore/health` endpoint. A runtime listener conflict is a
visible error; it is never reported as a successful scrape.

| Instrument | Type | Meaning and finite labels |
| --- | --- | --- |
| `market_csv_load_total{status}` | Counter | Real file read/validation attempts, success or error. |
| `market_csv_load_duration_seconds` | Histogram | Actual read plus validation seconds. |
| `market_dataset_rows` | Gauge | Rows in latest successfully validated snapshot. A later failure does not replace this with zero. |
| `market_dataset_loaded_timestamp_seconds` | Gauge | Unix time of that successful load. |
| `market_calculation_duration_seconds{operation}` | Histogram | New calculation/compare executions; bounded cache hits do not add observations. |
| `market_agent_runs_total{mode,status}` | Counter | Submitted market or operations runs and coded termination status. |
| `market_agent_run_duration_seconds{mode}` | Histogram | Submitted run elapsed seconds, including failure. |
| `market_agent_tool_calls_total{tool,status}` | Counter | Attempted allowlisted calls, validated success or error. |
| `ops_gateway_requests_total{operation,status}` | Counter | Gateway operation responses with finite operation/status categories. |
| `ops_gateway_request_duration_seconds{operation}` | Histogram | Actual gateway operation duration. |

A Counter counts cumulative events and resets on process replacement. A Gauge
describes a current value and can rise or fall. A Histogram counts observations
into duration buckets and also exposes `_sum` and `_count`. Cardinality means the
number of distinct label combinations: a question or request ID as a label could
create a new series per interaction, so labels use small allowlists only.

The shared `analytics.py` functions remain pure. `market_service.py` instruments
cache misses and returns copies of cached results, keyed by dataset hash and
analytic selection; its caches are bounded to 128 entries each. A repeated UI
render is not another calculation. CSV reads really execute on rerun and are
counted as reads. Rendering a saved answer never starts/counts another agent run.
Each MCP subprocess has its own registry; its ephemeral calculation histogram
is not silently merged into the dashboard process. Parent-side tool/run counters
measure the corresponding investigation. Failed preflight exits before a metrics
server is scrapeable; startup logs and Kubernetes state are the evidence then.

## Query catalogue and scope

`ops_service.METRICS` is the executable catalogue. A metric ID chooses a fixed
template; users/models cannot supply PromQL, URLs, namespaces or contexts.
Every relevant selector includes the trusted namespace and an exact regex of
currently owned Pods, resolved through Deployment UID → ReplicaSet owner UID →
Pod owner UID. Name prefixes do not authorize resources. This intentionally means
deleted Pods and earlier rollout revisions may be absent from a historical query.

| Metric ID | Source/template | Display unit and limits |
| --- | --- | --- |
| `cpu` | cAdvisor `rate(container_cpu_usage_seconds_total[2m]) * 1000` | Millicores. A value of 250 means 0.25 CPU cores; it is not an unspecified CPU percentage. Empty/POD sandbox containers excluded. |
| `memory` | cAdvisor `container_memory_working_set_bytes / 1048576` | MiB working set; not heap size or configured limit. Empty/POD containers excluded. |
| `cpu_requests`, `cpu_limits` | kube-state-metrics resource requests/limits with `resource="cpu"` | Cores of configured resources, not consumption. |
| `memory_requests`, `memory_limits` | Resource requests/limits with `resource="memory"` divided by 1048576 | MiB configuration. Absent/unset limits are unavailable, not zero. |
| `restarts` | `kube_pod_container_status_restarts_total` | Current cumulative container restarts, not the number of incidents in an arbitrary window. |
| `calculation_duration`, `agent_duration` | Five-minute rates of actual histogram sum divided by count | Mean seconds; no observation/zero count yields missing, not a healthy zero. No unsupported p95 claim. |
| `agent_errors` | `market_agent_runs_total` with non-completed statuses | Cumulative unsuccessful runs by controlled mode/status. |
| `tool_calls`, `tool_failures` | Actual tool counter, optionally excluding success | Cumulative calls, not an unlabelled rate. |

PromQL is Prometheus's query language; for example a Counter's `rate(...[2m])`
estimates its per-second increase over two minutes. Results are limited to a
one-hour timezone-aware range, 32 series, 241 points per series and bounded bytes.
Step increases with range length, with at least 15 seconds. Current API status is
not reconstructed from these historical samples. The service does not cache or
relabel returned timestamps. Streamlit's monitoring fragment refreshes every
15 seconds when unpaused; manual refresh and pause never launch model requests.

## Freshness and failure states

Connected means a source request returned usable evidence, not a guarantee of
workload health. Warming up means no usable series/source timestamp yet. Stale
means the latest raw source scrape is over 120 seconds old. Unavailable means
configuration, authentication, source or transport failed. Recorded demonstration
would require an explicitly identified separate source; this implementation has
no automatic recorded-data fallback.

Range-query points carry **query evaluation timestamps**. The gateway separately
queries `timestamp(raw_metric{same_scope})` for its latest source scrape timestamp.
That reports current raw-source freshness at fetch time, not the original scrape
time of every historical derived point. The API fetch time is separate again.
Kubernetes fields are current API reads, with object/condition/event timestamps
where supplied; a missing observation time remains unavailable. No cached result,
query timestamp, missing/NaN series or empty HTTP success becomes a fresh healthy
zero. Labels, events and logs remain untrusted data.

## Scrape verification and network boundary

The app chart creates a ServiceMonitor only when monitoring is enabled and the
Operator API is available. Prometheus explicitly selects namespaces `bluecrest`
and `monitoring` and release label `bluecrest-monitoring`, for both ServiceMonitors
and PrometheusRules. The ServiceMonitor selects the intended Service labels and
uses its named `metrics` port targeting container 9100. A scrape is collection of
that endpoint; the scrape interval determines how quickly a change can appear.

`scripts/verify-observability.sh` inspects the Prometheus resource, ServiceMonitor,
Services, EndpointSlices, generated Prometheus configuration, discovered target
health and rule discovery. It submits real gateway requests, waits for Prometheus
to collect a changed Counter, renders the live app and waits for its real 520-row
Gauge. It also verifies allowed and denied calls with an actual short-lived token
for the gateway ServiceAccount. The original Mac host could not run the supported
Docker/kind environment. These checks subsequently passed on the ephemeral Linux
kind runner in [full-profile run 50292379911](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50292379911)
at `edd00d572d1368c5860e180e0584d78dc3be95fc`; [REPORT](../REPORT.md) records the
revision-specific outcome. A later checkout still needs its own acceptance evidence.

The app has `automountServiceAccountToken: false`; only the gateway gets restricted
namespaced API reads. RBAC means role-based access control; it excludes Secrets,
exec, attach, proxy, mutation, impersonation and Node inventory. RBAC does **not**
authorize Prometheus HTTP queries, so gateway templates separately enforce scope.
The shared bearer token is local service authentication, not enterprise user or
tenant isolation. It is generated under ignored `.local`, injected using Secrets
and never put in URLs.

NetworkPolicy permits monitoring scrapes and app → gateway/DNS traffic, with
gateway → monitoring/API traffic. The standalone chart defaults this policy off;
the application-only profile therefore does not claim this network boundary.
The supported full local controller installs checksum-pinned Calico and explicitly
sets `networkPolicy.enabled=true`. Its acceptance checks exercise actual allowed
and denied traffic, separately from rendering policy objects. The successful Linux
run linked above records those checks for its source revision; it does not prove
the policy is active in another cluster or provide enterprise tenant isolation.

## Alerts and validation

Five rules cover absent/down application scraping, stalled rollout, repeated
restarts, sustained readiness loss and gateway error ratios with sufficient
traffic. Local durations and thresholds are teaching choices, not production SLOs.
Runbook URLs map to [RUNBOOK](RUNBOOK.md) sections. A failed rolling update can
leave old replicas available, so rollout signals and availability alerts differ.

`promtool check rules infra/monitoring/alerts.json` validates syntax;
`promtool test rules infra/monitoring/rules.test.yaml` checks firing timing,
healthy/absent cases and insufficient traffic. Static success does not establish
deployed discovery or firing. No external notification is configured.

## Environment-scoped overnight metric catalogue

`metric_catalogue.CATALOGUE` is the reviewed definition authority. Each immutable
entry records group, exporter, query or explicit unavailability, unit, window,
freshness, scope, prerequisite, interpretation, demo threshold and runbook.
`ops_service.METRICS` derives its executable subset. No caller supplies PromQL.

Container queries resolve actual Deployment → ReplicaSet → Pod ownership. They
cover CPU usage/requests/limits/throttling, working-set requests/limits/trend and
reset-aware five-minute restart increase. Current Pod selection cannot recover
metrics for deleted Pods: absence is an evidence gap, never proof no incident
occurred. A separately scoped historical collector remains production work.

Application/gateway queries select trusted namespace and fixed Service labels.
Gateway rates/errors/p95/p99 are aggregate service observations, not attributed to
a selected workload. A request for application-only metrics against incident-demo
is unavailable. Error queries exclude policy denials and cancellations. Raw
execution errors, unavailable dependencies, timeout and budget exhaustion remain
separate outcomes; a successful safety block is not automatically an outage.

Quantiles sum bucket rates while retaining `le`; p95 requires twenty requests and
p99 one hundred in five minutes. These are demonstration sampling thresholds,
not company SLOs. Empty windows and zero denominators remain missing. Raw source
scrape timestamps beyond the allowed future tolerance are stale/unusable as well
as old timestamps. Query evaluation timestamps do not establish source freshness.

Node readiness/pressure, PVC capacity/inodes and HPA observations have catalogue
entries with explicit unavailable prerequisites. No Node inventory permission or
volume collector was silently added. HPA is intentionally absent. The monitoring
entry distinguishes target/rule verification from notification delivery, which is
not configured. Historical-demo market data never becomes a stale live feed just
because its sample dates are old; live-feed cadence/calendar enforcement requires
a separately configured ingestion policy.

The deterministic `sre.classify` consumes fresh structured cited observations.
It distinguishes a stalled update with an old available replica from total
unavailability. `propose_recovery` requires a verified target and binds environment,
cluster/target reference, UID, generation, resource version, evidence, timestamps,
expiry, finite operation, risk, preconditions and rollback. There is no live
executor: even `approved=True` cannot authorise a change.

`overnight.run_scheduled` wraps the existing operations callback, not another
agent framework. It uses a nonblocking per-directory lock, content-derived
incident key, cooldown, hard deadline, bounded output and count-based retention.
Cancellation propagates without producing a passing report. Stored reports must
come from the existing disclosure-enforced loop. A callback failure retains the
cooldown claim to avoid an immediate retry storm. Local state is not durable
multi-host deduplication or an authenticated notification/approval service.


## Live rollout alert transition acceptance

The full integration workflow uses the owned synthetic `incident-demo` deployment
to check the deployed `DeploymentRolloutStalled` alert separately from promtool's
offline fixtures. After breaking and collecting the rollout, it invokes
`uv run python scripts/wait-incident-alert.py --state firing`; the two-minute rule
is unchanged. Only after observing firing does the human-authorized operator
recovery run. `--state resolved` requires fresh healthy rollout source telemetry
and no remaining pending/firing instance for that workload before cleanup.

The helper targets only the owned named kind cluster and controlled incident,
forwards the existing Prometheus to loopback, and retains bounded finite evidence
under `.local/evidence/incidents/alert-{firing,resolved}.json`. Missing telemetry,
wrong scope, unhealthy/missing rules, stale samples or an expired wait are failures.
This checks Prometheus alert state; no external notification delivery is performed.
An implementation or fixture test alone is not a live transition result; consult
the exact workflow outcome and retained transition evidence.
