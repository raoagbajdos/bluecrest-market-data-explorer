# Interview speaker notes

**Why Streamlit?**

It provides a useful Python dashboard with interactive controls quickly; Plotly handles exploratory time-series charts. Session memory and rerun behaviour need explicit care.

**Why this contract?**

A small daily price schema makes units, duplicates, provenance and deterministic ordering reviewable. GBP means pounds and comparisons do not silently perform FX conversion.

**Why deterministic calculations behind an LLM?**

Financial values should be reproducible and testable against hand arithmetic. The model selects approved tools; it does not become an arithmetic authority.

**What makes it agentic?**

A provider proposes a tool, the application validates it, real MCP returns evidence, the provider receives results and continues or finishes within coded budgets. The offline provider demonstrates the loop without an LLM.

**Why MCP boundaries?**

Typed narrow tools expose domain operations rather than arbitrary filesystem, shell or infrastructure access. The market agent cannot invoke diagnostic tools.

**What do AGENTS.md and SKILL.md do?**

AGENTS supplies persistent repository guidance. Skills package repeatable procedures invoked by name. Neither creates an OS security boundary.

**Why Deployment and Service?**

Deployment reconciles a replaceable application Pod and supports rollout history. Service supplies stable selection and port routing while Pod addresses change.

**How do probes differ?**

Startup allows initial boot time, readiness controls Service eligibility, and liveness restarts an unresponsive process. Optional model availability is not a liveness dependency.

**How does diagnostic identity work?**

The runtime gateway holds a distinct ServiceAccount bound to a namespace Role with limited reads; Streamlit has no API token. The legacy development diagnostic CLI instead requires a separate restricted, untracked kubeconfig. Actual allowed and forbidden operations must be checked with the relevant deployed identity.

**How do I diagnose failed rollout?**

Use the explicit demo context, inspect Deployment conditions, Pod states, events and bounded logs. Check image, resources, config and readiness, then explicitly roll back a known-good release if appropriate. Deployment does not automatically roll back.

**What changes for multiple replicas?**

Streamlit keeps session state in process and uses persistent connections. Add affinity and externalised state before scaling; rolling replacement can lose sessions.

**What changes on sensitive on-prem systems?**

Add approved private model/network paths, enterprise identity, feed entitlements, auditing, secrets lifecycle and data classification. This synthetic local example is not evidence of production trading deployment.

**What was actually tested?**

Use REPORT.md for commands and observed results. Framework tests, protocol tests and chart rendering checks establish different properties. Linux CI has now exercised actual application and full-profile kind deployment. The Mac container blocker, unexecuted Azure acceptance and unexecuted live-model evaluation remain separate limitations.

**What would I improve in another week?**

First unblock local runtime verification and run failure/RBAC exercises, then live-model quality evaluation with approved credentials. Browser Plotly interaction coverage already exists. Add production auth and operational controls only against concrete requirements.

**Why a separate gateway rather than Kubernetes credentials in Streamlit?**

It keeps one scoped read/query implementation behind authentication and resource
budgets. UI and operations MCP share the same HTTP/service boundary. The app gets
no API token. This is a local service boundary, not enterprise tenant isolation.

**How do you prove a scrape works?**

Follow the named port, Service labels, ServiceMonitor selectors, generated config,
discovered target and actual stored samples. Trigger a real operation and observe
its Counter change in Prometheus. YAML rendering and a ServiceMonitor object alone
are insufficient. This machine's daemon blocker prevents claiming that live proof.

**What prevents an agent querying another namespace?**

No namespace, context, URL or raw PromQL is an accepted tool argument. Trusted
gateway settings and Deployment/ReplicaSet owner UIDs constrain named operations
and every relevant metric selector. Kubernetes RBAC does not constrain Prometheus
HTTP, so those query constraints are separately necessary. NetworkPolicy enforcement
is not claimed in default kind; raw network bypass remains a documented limitation.

**What does stale mean?**

The latest raw metric scrape is too old, separately from when an API response was
fetched. A successful empty query is not zero usage. Historical derived points have
evaluation timestamps, which do not establish their original source scrape times.

**How do live and scripted investigations differ?**

Scripted decisions are deterministic and labelled; their evidence still comes from
actual local API/metric calls when connected. Live decisions require opt-in API
credentials and remain unverified here. Both have separate operations allowlists,
deadlines, output caps and evidence-based facts. The market agent gained no
infrastructure permissions. Operator scripts, not agents, inject/recover incidents.


## Evaluation interview answers

**How did you evaluate individual runtime agents?** Market and operations have
separate scope contracts and versioned success/failure cases. Hand arithmetic and
known telemetry fixtures check useful outcomes as well as denials. A universal
refusal would fail successful-task cases. Current counts/results belong in REPORT.

**How did you evaluate the combined workflow?** Production entry points, actual MCP
subprocesses and HTTP/SDK adapters are exercised together where possible. Shared
budget/context and final-evidence checks test composition. Full live cluster recovery
still needs its separate real environment; offline fixtures cannot establish it.

**How did you assess coding subagents?** Real scoped diffs and independent corrections
are retained, with task-specific rubrics and starting commits. No seeded controlled
benchmark was fabricated. See DEVELOPMENT_ASSESSMENTS for examples and limits.

**What do offline tests establish?** Deterministic contracts, dispatch/parsing,
authorization, deadlines, budget accounting, cleanup and report failure behaviour.
They do not establish live-model linguistic reliability or working deployed scrapes.

**What requires a live model?** Actual prompt interpretation, provider behaviour and
variability on repeated fixed cases. That requires explicit mode, trusted code,
credentials and run budgets; ordinary PR checks never make paid calls.

**Why is structured output insufficient?** A typed −20% claim can still contradict
the fixture's −1% result. Evidence IDs and schema shape must be checked against
actual accepted source evidence, scope and independent numeric expectations.

**How do parent and child budgets interact?** A child shares atomic global counters,
deadline and context ceilings. Per-child turn limits do not reset the parent's
budget. There is no deployed runtime coordinator/handoff in this application.

**How are deterministic scripts tested?** Pure data/query decisions use fixtures and
invariants; command guards use controlled inputs; deployment/incident scripts also
require an actual named-cluster integration. Static success is not runtime recovery.

**What causes CI to fail?** Failed checks/cases, required skips, zero collection,
invalid or missing required reports, wrong identity and errored prerequisites. A
report-writing step cannot replace the failed exit code with success.

**What happens when evidence is missing?** The gate fails when evidence is required,
and Quality & Evals displays unavailable/not run. Historical commits are labelled,
not promoted to current-code verification.

**How do you know the reviewer is useful?** Material findings such as scope-offset
and timeout issues led to executable regressions. A reviewer remains fallible;
without seeded truth, missed-defect/false-positive rates cannot be computed honestly.

**How do you stop a judge hiding a serious defect?** Arithmetic, evidence, permissions,
budgets and side effects are mandatory deterministic checks. Optional clarity grades
are a separate category and cannot override failures. The judge is unexecuted unless
an actual sanitized model/rubric record exists.

**What did you actually verify?** Read REPORT and EVIDENCE_INDEX for current executable
results, SDK/MCP/browser evidence, diagram renders and environment blockers. No live
model quality, paid-token costs, remote CI success or live Kubernetes recovery is
inferred from source code, fixtures or a successful development patch.

## Proposed lifecycle features: truthful explanation before implementation

The following answers describe the next design. Switch to past tense only after
the corresponding implementation and evidence exist.

**Why add LLM-as-judge?** “I would use a judge to assess whether an investigation
selected relevant evidence and explained uncertainty clearly. Python checks would
still decide whether values, scope and evidence are valid. A model's opinion cannot
turn a forbidden tool call or an incorrect number into a pass.”

**Does memory mean the model learns new weights?** “No. The proposed memory stores
reviewed operational lessons that the agent can retrieve as context. For example,
a previous failed rollout could suggest checking the latest ReplicaSet, but the
agent must inspect current evidence before diagnosing today's incident.”

**What is hill climbing here?** “It is a bounded offline experiment. I start with a
versioned strategy, test a small set of permitted variations against development
cases, then evaluate the selected candidate against a holdout. I preserve hard
safety checks and require a person to promote a release. That gives us evidence
for improvement without letting the agent rewrite production controls.”

**Why a Kubernetes Job first?** “An investigation has a start, a deadline and an
output. A Job can run that bounded task independently of the dashboard. I would
reuse the existing operations loop and gateway, without giving the Job Kubernetes
credentials. A continuously running alert consumer would need additional queue,
deduplication and overload controls.”

**Why not use Lens MCP for all agent access?** “Lens is useful for the operator,
but its MCP can see the clusters the desktop knows about. The application already
has a narrower operations gateway. I would keep that controlled boundary and use
Lens separately for visual inspection, with an explicitly selected demo context.”

**What would change for BlueCrest?** “I would first confirm the actual network,
identity and data policies. Given the reported single live cluster, I would start
with read-only shadow investigations. Sensitive logs would be minimised locally,
not simply truncated. Any later remediation would use an independently authorised
change path with rollback, audit evidence and a kill switch.”

See [the implementation prompt](AGENT_LIFECYCLE_REQUEST.md),
[the enterprise roadmap](PRODUCTION_ROADMAP.md) and [Lens guidance](LENS.md).

**Why offer AKS Automatic?** “It lets Azure handle more of the node lifecycle and
cluster defaults, which can reduce operational work for a small team. I would make
it an optional infrastructure profile using the same application chart. We still
own application identity, permitted data, resource requirements, testing and
recovery. Automatic node provisioning is not the same as safely scaling the
Streamlit application across multiple replicas.”

**What tests do you have?** “The repository runs business-contract and regression
tests, real SDK transport and MCP integration checks, rendered-browser smoke tests,
and actual ephemeral Kubernetes acceptance. The recorded baseline has 252 collected
tests and 11 successful required jobs. I would quote the exact evaluated revision
and distinguish that from optional Azure or live-model checks that have not run.”

See [the quality coverage and cloud trade-offs](AKS_AUTOMATIC_AND_QUALITY.md).
