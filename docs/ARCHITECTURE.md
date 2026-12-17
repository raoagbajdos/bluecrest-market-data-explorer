# Architecture
```mermaid
flowchart TD
 CSV[Trusted synthetic CSV] --> Validate[Bounded shared validation]
 Validate -->|invalid| Exit[Fail before serving]
 Validate --> Snapshot[Content hash and sorted frame]
 Snapshot --> Analytics[Pure selected-window analytics]
 Analytics --> UI[Streamlit and Plotly]
 UI --> Submit[Explicit agent submit]
 Submit --> Provider[Scripted or live provider]
 Provider --> Gate[Tool allowlist and argument validation]
 Gate --> MCP[Real stdio MCP subprocess]
 MCP --> Analytics
 MCP --> Evidence[Bounded structured evidence]
 Evidence --> Provider
 Provider --> Final[Validated evidence references]
 Final --> UI
```
CSV → validation → content identity → calculations → visualisation. Question → proposal → validation → tool → evidence → bounded continuation → rendered evidence.

```mermaid
flowchart LR
 Coordinator --> Application[Application engineer: src and focused tests]
 Coordinator --> Platform[Platform engineer: infra and deployment]
 Coordinator --> Tools[Tool engineer: MCP and orchestration]
 Application --> Review[Independent cross-review]
 Tools --> Review
 Review --> Coordinator
```
Roles guide editing and ownership; they do not enforce sandbox boundaries. The coordinator owns packaging, shared interfaces, integration and commits.

```mermaid
flowchart TD
 Build[Build exact tagged image] --> Load[Load into kind bluecrest-demo]
 Load --> Helm[Helm release]
 Helm --> Service[ClusterIP Service]
 Service --> Pod[Non-root Streamlit Pod]
 Pod --> CSV[Baked synthetic CSV]
 Dev[Development diagnostic MCP] --> RBAC[Restricted diagnostic identity]
 RBAC --> Read[Namespace deployment status, events and logs]
 Pod -. no token mounted .-> API[Kubernetes API]
```
The diagnostic kubeconfig belongs only to development. Application and diagnostic identities are separate. The chart does not promise preservation of in-memory sessions.

```mermaid
flowchart TD
 Commit --> Locked[Locked uv installation]
 Locked --> Checks[Lint, format, type and pytest]
 Checks --> Chart[Helm and schema validation]
 Chart --> Image[Build image once]
 Image --> Kind[Load same image and deploy]
 Kind --> Smoke[Readiness and Service tests]
 Checks -->|failure| Stop[Fail gate and inspect evidence]
 Kind -->|failure| Diagnostics[Collect bounded diagnostics]
```
No optional model outage should alter application liveness. Streamlit health establishes server responsiveness; CSV preflight and AppTest establish different properties.

## Observability extension

One application retains Markets and adds Kubernetes, Performance, Investigate,
and Architecture/Runbooks navigation. Its public logo/observed colours are sourced
in [BRANDING](BRANDING.md). Monitoring failure does not replace market data or stop
the market charts. Recorded telemetry is not used as a live fallback.

```mermaid
flowchart TB
  UI[Streamlit operational screens] --> C[HTTP operations client]
  OA[Separate incident agent] --> OM[Operations MCP only]
  OM --> C
  C --> G[Authenticated read-only gateway]
  G --> K[Namespaced Kubernetes API]
  G --> P[Approved Prometheus templates]
  R[Actual application operation] --> S[Process metrics registry / port 9100]
  S --> SM[ServiceMonitor discovery]
  SM --> PR[Prometheus scrape / stored samples]
  PR --> P
  PR --> GF[Provisioned Grafana]
```

`data.py` reads, validates, sorts and hashes trusted bytes. `analytics.py` remains
pure. `market_service.py` adds a bounded cache and instruments actual cache misses
without changing numeric evidence. `metrics.py` owns one process registry and
listener lifecycle. `app.py`, `charts.py`, `design.py` and `ops_views.py` own UI/state.

`agent.py` retains only market tools. `ops_agent.py` has a separate allowlist and
approved workload/time context. Live providers propose structured tool selections;
facts come from validated evidence, not model arithmetic or unconstrained prose.
Scripted providers are labelled and make real local MCP calls. Runtime agents do
not receive development Python/browser tools, shell, mutations or raw PromQL.

Question → diagnostic agent → approved MCP tool → authenticated gateway →
Kubernetes/Prometheus → timestamped evidence → facts, hypotheses and next checks.
Pod authorization follows Deployment/ReplicaSet/Pod owner UIDs. Logs, event
messages and metric labels remain untrusted data, never instructions.

The gateway uses one killable spawned worker at a time, with an eight-second
service-operation deadline and bounded cleanup, rather than leaving blocking
API threads alive indefinitely. Request body size/time are bounded. Each worker
closes its Kubernetes client. This trades throughput for a simple local resource
boundary; client, MCP and agent add their own budgets.

Streamlit has no Kubernetes credentials or mounted API token. It gets only the
gateway's local shared bearer token. The gateway has namespaced read permissions;
Prometheus queries are separately constrained by server templates. This token is
not enterprise identity or tenant isolation. The original direct diagnostic module
above remains a legacy development entry point; the configured operations MCP
uses the gateway. Optional NetworkPolicy is not claimed enforced: see
[OBSERVABILITY](OBSERVABILITY.md) for the default raw-Prometheus bypass limitation.

One replica is deliberate: Streamlit session state/WebSockets are process local.
Rollouts can discard answers; multiple replicas need affinity and external state.
Prometheus history is ephemeral. These are prototype choices, not company-internal
or production trading-platform claims.
