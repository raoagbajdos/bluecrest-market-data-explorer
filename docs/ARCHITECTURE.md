# Architecture and process flows

Start with the [folder map and introductory diagrams](REPOSITORY_GUIDE.md), or
[Start here](START_HERE.md) to launch the application. This page is the detailed
architecture reference for the synthetic educational prototype.
It makes no claim about BlueCrest internal systems. The original market contracts
and the separate operations trust boundary remain central. Sources below are
versioned Mermaid; adjacent SVGs support offline review. Planned/optional activities
are marked explicitly. Render validation establishes diagram syntax, not deployment.

The application keeps its existing OpenAI Python SDK adapters and application-owned
async loops. It does not use the OpenAI Agents SDK, Runner, ScriptedModel, handoffs,
or a runtime coordinator. Market and operations mode routing is deterministic.
Shared child budget scopes support bounded composition/tests without creating an
additional LLM agent or deployed delegation hierarchy. Deterministic arithmetic,
CSV validation, queries and permission checks remain Python functions.

## System context

![System context](diagrams/system-context.svg)

[Mermaid source](diagrams/system-context.mmd). User/reviewer → Streamlit → deterministic market analytics or local gateway; live provider calls are optional.

Implementation: `app.py, agent.py, ops_agent.py` (source modules are under `src/market_explorer`).

## Deployment and trust boundaries

![Deployment and trust boundaries](diagrams/deployment-trust.svg)

[Mermaid source](diagrams/deployment-trust.mmd). Streamlit → authenticated gateway → restricted API/query scope. Remote model calls do not carry Kubernetes credentials. NetworkPolicy objects require an enforcing CNI; actual full-profile traffic checks are recorded separately in REPORT.md.

Implementation: `ops_client.py, ops_gateway.py; infra/helm/market-explorer` (source modules are under `src/market_explorer`).

## CSV ingestion and analytical flow

![CSV data flow](diagrams/csv-data-flow.svg)

[Mermaid source](diagrams/csv-data-flow.mmd). Trusted CSV → bounded validation →
sorted snapshot/content hash → selected window → shared service → pure analytics
→ effective dates, warnings and evidence → chart or validated answer.
`data.load_dataset` reads actual bytes on every Markets rerun; MCP gets a trusted
source path and binds its own startup snapshot. `market_service` caches calculations
by byte identity, selection and metrics, returning deep copies. The frozen Snapshot
contains a mutable DataFrame: immutability is a caller contract, not deep enforcement.
No interpolation, FX conversion or dividend adjustment occurs. Volatility uses
sample standard deviation of available returns and 252 observations/year; insufficient
samples produce null with warnings. This choice favours explicit missing data over
plausible-looking invented values.

## Market sequence

![Market sequence](diagrams/market-sequence.svg)

[Mermaid source](diagrams/market-sequence.mmd).

Explicit submit → input/scope check → verified packaged release → local scripted
choice or minimised SDK input → validated tool proposal → market MCP → pure
calculation over the startup-validated CSV → verified source hash → approved
structured observation with source reference and new transformed hash → next
bounded proposal or independently validated output with release/build provenance.
The live SDK receives an allowlisted task intent rather than arbitrary question
prose. The default scripted path performs no model request. Neither path permits a
model to calculate authoritative values or broaden instrument/date scope.

Implementation: `agent.py, market_mcp.py, result_models.py` (source modules are under `src/market_explorer`).

## Diagnostic sequence

![Diagnostic sequence](diagrams/operations-sequence.svg)

[Mermaid source](diagrams/operations-sequence.mmd). Question → approved workload → status/metrics/events/logs → validated findings → separate operator action. No runtime specialist handoff exists.

Implementation: `ops_agent.py, ops_mcp.py, ops_service.py` (source modules are under `src/market_explorer`).

## Development workflow

![Development workflow](diagrams/development-workflow.svg)

[Mermaid source](diagrams/development-workflow.mmd). Coordinator → disjoint file ownership → specialist diff → independent review → executable checks → integration commit.

Implementation: `AGENTS.md; AI_USAGE.md` (source modules are under `src/market_explorer`).

## CI and evaluation

![CI and evaluation](diagrams/ci-evaluation.svg)

[Mermaid source](diagrams/ci-evaluation.mmd). Commit → category checks → reports → required-result gate. Manual live/kind workflows produce separate evidence, never substitute for missing ordinary gates.

Implementation: `.github/workflows; evaluation.py, evaluation_gate.py` (source modules are under `src/market_explorer`).

## Agent state machine

![Agent state machine](diagrams/agent-state.svg)

[Mermaid source](diagrams/agent-state.mmd). Ready → calling model → validating tool → running tool → validating final output → completed, or explicit rejected/timeout/budget/failure termination.

Implementation: `agent.py, ops_agent.py, budget.py` (source modules are under `src/market_explorer`).

## Monitoring flow

![Monitoring flow](diagrams/monitoring-flow.svg)

[Mermaid source](diagrams/monitoring-flow.mmd). Actual operation → metrics endpoint → ServiceMonitor discovery → scrape/storage → approved query → UI or local alert.

Implementation: `metrics.py; infra/monitoring; scripts/verify-observability.sh` (source modules are under `src/market_explorer`).

## Operational limits

One non-root Streamlit replica keeps session/WebSocket state in process; rollouts
can discard answers. Credentials remain outside source control. Streamlit has no
Kubernetes API token; only the gateway receives its restricted namespaced identity.
The local bearer token is not enterprise identity or tenant isolation. Kubernetes
RBAC does not authorize Prometheus HTTP queries, so server-side query templates
separately enforce scope and owner-UID selection.

Monitoring storage is ephemeral. Basic Markets works without monitoring, and
unavailable telemetry never switches to fake healthy data. The full kind profile,
live scraping/RBAC/incident recovery and NetworkPolicy enforcement require actual
runtime evidence; see [REPORT](../REPORT.md) and [OBSERVABILITY](OBSERVABILITY.md).
Health HTTP, browser rendering, SDK wire tests and live model quality establish
different things. See [Evaluation strategy](EVALUATION_STRATEGY.md),
[Agent inventory](AGENT_INVENTORY.md), [Function contracts](FUNCTION_CONTRACTS.md)
and [Evidence index](EVIDENCE_INDEX.md).


## Render validation

Run `bash docs/diagrams/render.sh` to regenerate all maintained SVGs with pinned Mermaid
CLI 12.2.0. If using an installed browser, supply `MERMAID_PUPPETEER_CONFIG` pointing
to a local Puppeteer JSON file with its executablePath; machine-specific paths stay
outside source control. This milestone actually rendered every maintained source
with installed local Chrome. SVGs are diagram artifacts, not runtime screenshots.

## Review and decisions

[Architecture audit](ARCHITECTURE_AUDIT.md) separates source implementation,
controlled verification, scripted behaviour and absent production capabilities.
[Decision records](decisions/README.md) explain the alternatives, failure modes
and revisit conditions for this implemented design. This is a modular Python
application with a separate diagnostic gateway, not event sourcing or CQRS.


## Reviewer deployment extension

The [owned local controller](../scripts/demo.py) is the single setup lifecycle;
Make and legacy scripts call it. Dedicated kubeconfig, containerIDs, clusterUID and
creation markers prevent same-name adoption/deletion. Calico enables enforceable
policies; the [desk verifier](../scripts/verify-desks.sh) must demonstrate actual
allowed/denied traffic. Two synthetic namespaces are business desks, not agents.
The optional azd lifecycle delegates to the environment-scoped controller and
Terraform infrastructure owner, then reuses the same Helm chart.
This Mac cannot run the supported local container runtime. Actual Linux app/full-profile outcomes are recorded in REPORT.md; Azure provisioning remains unexecuted.

- [Deployment paths](diagrams/deployment-paths.svg), [source](diagrams/deployment-paths.mmd): Make→owned kind/image→shared Helm; optional azd→AKS/ACR→hook→same Helm.
- [Team boundaries](diagrams/team-access.svg), [source](diagrams/team-access.mmd): distinct identities→namespaceRoles/quotas; DNS allowed and cross-desk HTTP must be denied.
- [Incident flow](diagrams/incident-recovery.svg), [source](diagrams/incident-recovery.mmd): humanbreak→failedrevision→read-only evidence→independent connectivityproof→humanrecovery.

[Reviewer guide](REVIEWER_ENVIRONMENT.md) describes failure/retry/retention;
[data contract](DATA_CONTRACT.md) distinguishes session dates from UTC load time.
No replay clock, operational freshness policy or exactly-once batch claim is added.


## Final integration evidence

The [Azure controller](../scripts/azure.py) now supplies doctor/validate/check/deploy/verify/down
through Make and the same azd hooks. Terraform owns provisioning for separate dev/uat/prod state; Helm owns one
application release per environment. Read-only checks bind subscription/environment/resource IDs and the dedicated
AKS endpoint. Explicit mutation/deletion opt-ins remain separate from static validation;
no AKS deployment ran in this pass. Rendered-app verification uses a bounded loopback
forward and does not establish AKS ClusterIP dataplane isolation.

The actual OpenAI SDK tests and usage fixes are documented in
[SDK verification](SDK_VERIFICATION.md). No native function-call API, Agents SDK
Runner or handoff was introduced. Production loops use validated JSON decisions,
real MCP services and existing semantic evidence checks.

Actual GitHub app-kind/container/browser/teardown evidence now exists in REPORT.md.
The [CI flow](diagrams/ci-evaluation.svg) includes required security and Azure static
checks alongside category gates. Monitoring consumer names are checked against actual
pinned chart output, not a manually copied resource list. Full-profile outcomes
remain separately recorded; a successful app profile does not establish desks or
monitoring. Static validation, scripted choices and real deployment evidence stay distinct.
The required lifecycle now verifies application Service routing with an allowed-client
Job, then browser behaviour. The full profile also requires an authenticated gateway
Service request from the actual app Pod; this is a fixed operator check, outside
the model tool registry. Permission verification uses explicit subresource flags.


## Governed lifecycle implementation

The implementation retains the existing application-owned market and operations
loops. Release loading, disclosure controls, memory retrieval and grading are
separate deterministic services or adapters, not additional orchestration frameworks.
See [the lifecycle decision](decisions/agent-lifecycle.md) and
[the implementation request](AGENT_LIFECYCLE_REQUEST.md).

- [Operations sequence](diagrams/operations-sequence.svg), [source](diagrams/operations-sequence.mmd).
  Trusted scope → verified release → advisory memory → existing MCP/gateway → current
  observation → structured data release → optional model proposal → deterministic
  validation → released report. Calculations remain Python functions over the
  startup-validated CSV; models never calculate authoritative financial evidence.
- [Deployment boundary](diagrams/deployment-trust.svg), [source](diagrams/deployment-trust.mmd).
  Dashboard or explicitly invoked Job → operations MCP → gateway → scoped Kubernetes
  and Prometheus reads. Only the gateway has Kubernetes read credentials. Worker
  ingress and egress selectors are explicit; its only allowed egress is gateway/DNS.
  Hosted model egress remains disabled for the worker without a reviewed route.
- [Required CI flow](diagrams/ci-evaluation.svg), [source](diagrams/ci-evaluation.mmd).
  Committed source → unit/SDK/MCP/package/profile checks → schema-v2 category reports
  → shared required gate. Missing, stale, failed, skipped or invalid evidence fails.
  Optional live grading cannot substitute for mandatory deterministic checks.
- [Release promotion](diagrams/release-promotion.svg), [source](diagrams/release-promotion.mmd).
  Frozen incumbent → finite candidates → development hard gates → selected challenger
  → holdout → comparison → human review → separately reviewed release. The optimiser
  does not edit running releases, memory, permissions or Kubernetes workloads.

### Data and provenance

`agent_release.py` verifies packaged role manifests, prompts, contracts and policies
before dependent runtime work. Asset and implementation fingerprints bind the
configuration; a separate build/source identity avoids a self-referential commit
hash. Resources resolve through the installed distribution without `.git`.
Unknown resolved model/image identity stays unknown rather than copying a requested
name or tag and calling it observed identity. Wheel and container checks establish
separate properties; actual current results belong in [REPORT](../REPORT.md).

`data_release.py` projects approved structured fields before model dispatch, memory
persistence and trace export. Unknown free text, logs and labels are not made safe
by truncation. Source references remain separate from transformed-envelope hashes.
Typed dates, finite numeric samples, reviewed aliases and context-specific metric
labels preserve useful evidence while withholding unapproved material. This is a
confidentiality boundary in addition to permission checks, not a claim that prompt
injection or enterprise data classification is solved.

`agent_memory.py` stores reviewed, scoped, expiring lessons as finite advice codes.
Retrieval records snapshot/record identity in a separate advisory field. It cannot
populate current facts or authorize tools. Local reviewer labels demonstrate the
workflow and do not authenticate enterprise users; the principal audit label is not
per-tenant isolation. Production retention, deletion, backups and authenticated
review remain [roadmap work](PRODUCTION_ROADMAP.md).

### Evidence scope

The tool-free judge uses the existing ordinary SDK and the single evaluation
framework with a distinct execution kind. Controlled transport tests are not paid
model grading or human calibration. Invalid, missing or abstained grades cannot
replace hard correctness and permission gates. Optional comparison/order helpers
are not evidence of measured position bias or human agreement.

The optimisation CLI explicitly demonstrates simulated outcomes. The bounded
comparison algorithm records lineage, consumed holdout identity, regressions and
usage availability, but no measured live-agent improvement is claimed. Promotion
requires a human decision outside the optimiser. See the release-promotion diagram.

The investigation Job implementation reuses the operations loop with no API token,
read-only filesystem, bounded resources/deadline, gateway credential Secret reference
and no remediation tools. Rendered manifests and controlled tests establish neither
live Job execution nor CNI enforcement. This Mac's unsupported runtime remains a
blocker; current cluster/remote CI results must be read from REPORT rather than
inferred from configuration. Existing historical cluster passes predate this worker.
[Lens](LENS.md) remains an optional operator desktop using the existing cluster and
Prometheus; no Lens GUI verification or enterprise model gateway is implied.


### Optional production alternatives

[Lens](LENS.md) remains separate operator desktop tooling. Foundry hosting and
Azure SRE Agent are optional enterprise alternatives, not capabilities supplied
by AKS. An alert-driven investigator Deployment would additionally require
deduplication, backpressure, cooldown and a kill switch. The independently invoked
Job and local structured minimisation are implemented as described above; neither
establishes approved enterprise model-egress routing.

See the concurrently reviewed [Automatic/quality addendum](AKS_AUTOMATIC_AND_QUALITY.md)
for optional infrastructure work. Automatic remains proposed and must retain the
same data, identity and application-owned orchestration boundaries.


## Environment identity, overnight collection and reviewer UI

The following maintained Mermaid diagrams describe the current extension. The
three Azure environments are configuration/deployment boundaries; their cloud
resources remain unprovisioned until an operator explicitly authorises deployment.
The UI reads the trusted target registry and displays its configured environment.
It cannot select a Kubernetes context or namespace. A configured registry never
becomes evidence that an API connection succeeded.

```mermaid
flowchart TD
    Operator["Operator chooses trusted environment registry"] --> Dev["dev: separate Terraform state and cluster identity"]
    Operator --> Uat["uat: separate Terraform state and cluster identity"]
    Operator --> Prod["prod: separate Terraform state and cluster identity"]
    Dev --> Helm["Shared Helm chart; promote immutable image digest"]
    Uat --> Helm
    Prod --> Helm
    Helm --> UI["Streamlit: configured environment badge; no API token"]
    UI --> Client["Operations MCP and HTTP client: fixed tools and target headers"]
    Client --> Gateway["Authenticated scoped gateway"]
    Gateway --> Identity["Require approved TLS endpoint and live kube-system / namespace UIDs"]
    Identity --> Ownership["Resolve Deployment → ReplicaSet → Pod owner UIDs"]
    Ownership --> API["Read-only workload / endpoint API observations"]
    Ownership --> Prom["Fixed PromQL catalogue; explicit service or owned-Pod scope"]
    API --> Release["Structured minimisation and target-bound evidence hashes"]
    Prom --> Release
    Release --> Triage["Deterministic severity, confidence and missing evidence"]
    Triage --> Display["UI: observed identity, facts, gaps and next checks"]
```

Identity probes add only get access to the two named Namespace objects. They grant
no Namespace list, Node inventory, Secret or mutation capability. Service-wide
metrics keep their aggregate scope; they do not become evidence of an individual
workload's request behaviour. Missing source samples, unsupported collectors and
historical ownership gaps remain explicit. The synthetic historical CSV has no
live-feed freshness policy; live infrastructure scraping uses separate timestamps.

```mermaid
flowchart TD
    Config["Explicit opt-in; CronJob initially suspended"] --> Schedule["Bounded schedule; concurrency Forbid; zero retries"]
    Schedule --> Job["Existing investigator worker; no Kubernetes API token"]
    Job --> Guard["Private PVC state: lock, dedup key, cooldown, retention"]
    Guard --> Loop["Existing operations loop: 6 scripted decisions / 5 tools"]
    Loop --> Evidence["Fresh verified target-bound observations"]
    Evidence --> Memory["Reviewed lessons partitioned by environment + cluster_ref + workload_ref"]
    Memory --> Advice["Advisory historical check codes only"]
    Evidence --> Assess["Deterministic assessment; missing evidence stays unknown"]
    Advice --> Assess
    Assess --> Report["Minimised report: target, release, memory snapshot and evidence"]
    Assess --> Proposal["Check-only recovery proposal: exact identity/version, expiry and risk"]
    Proposal --> Block["Live executor disabled; model approval has no authority"]
    Block -. "production work" .-> External["Authenticated external human approval and scoped executor"]
```

The worker's five fixed reads are deployment details, Service endpoints,
termination summaries, reset-aware restart increase and a review-only recovery
proposal. Proposals contribute no current workload-health facts. Gateway/DNS routing is
explicit in the network profile, and hosted model egress is disabled. PVC and
rendered NetworkPolicy objects do not establish storage availability or network
enforcement. Static tests, actual Job execution, scrape evidence and connectivity
proof are different acceptance results; current results belong in REPORT.md.
Notification delivery and an authenticated external recovery executor are absent.

Historical lessons require review and expiry and match exact environment,
cluster reference and hashed observed Deployment UID. Recreating the same workload
name creates a different memory partition. The UI shows the advisory snapshot
separately from current facts. A proposed recovery remains review material, with
no execution button or UI approval path.

