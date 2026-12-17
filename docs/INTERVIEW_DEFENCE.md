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

Preserve the verified baseline, complete new worker acceptance on a supported runtime, and calibrate optional live-model evaluation only with approved credentials. Browser Plotly interaction coverage already exists. Add production auth and operational controls only against concrete requirements.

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

## Implemented lifecycle, with explicit evidence limits

**What prevents confidential data reaching a model?** The local release policy
projects allowed structured observations before SDK requests, judge inputs, memory
context and trace exports. It is not a prompt asking the provider to be careful.
Unknown prose/labels are withheld. Authorization still happens independently at
the runtime dispatcher and gateway; disclosure and permission checks solve different
problems. The demo policy needs enterprise data-owner review before real logs.

**Worked example: what is stored and sent?** A synthetic source envelope contains
`ready=0`, a memory series with value `32 MiB`, a customer-message field and a planted
credential. Step1 validates the original evidence reference. Step2 keeps approved
readiness/metric fields and drops customer prose, credentials and unknown labels.
Step3 retains the old reference as `source_evidence_id` and hashes the transformed
bytes into a new `evidence_id`. The SDK receives finite task intent and this safe
projection. Tests captured the actual request. A raw secret cannot survive merely
because it was shorter than a log-size limit.

**What is an agent release?** It binds reviewed prompt, MCP schema, result schema,
provider/model/output policy, budgets, memory/data policies and implementation
fingerprints. Tampering fails before dependent work. Assets live inside the Python
package; installed-wheel checks ran outside the repository without Git. A separate
build record binds release content to a source commit after that commit exists.
Missing image identity remains unknown until actually observed. A configuration
fingerprint does not promise deterministic model output.

**Does memory train model weights?** No. Approved, scoped and unexpired lessons
provide advisory check codes. A lesson saying to inspect rollout generation cannot
establish today's health. In a real MCP controlled test, the lesson was retrieved,
but the current gateway's zero-ready observation still produced the unhealthy
fact. Snapshot IDs and retrieved record IDs are separate provenance. A different
store did not inherit that lesson. Local reviewer strings are not enterprise login.

**What does the judge prove?** Its typed ordinary-SDK adapter and deterministic
prechecks are implemented and tested with controlled transports. Paid model grading
and human calibration remain unexecuted. The judge has no tools or promotion rights.
A fluent answer scoring highly cannot override a failed permission, arithmetic,
reference or budget check. Synthetic calibration labels are unreviewed; mocked
matches must not be presented as human agreement.

**What is hill climbing here?** The implemented finite search freezes policies,
budgets, incumbent, rubric, memory and case partitions. Development cases choose a
challenger before a one-use holdout opens. The default CLI requires `--simulate`:
its outcome is simulated, not evidence of improved live-agent performance. A human
promotion record does not rewrite a running release or grant new permissions.

**Why a Kubernetes Job?** The implemented opt-in worker has a start, deadline and
terminal report, and reuses the operations loop/MCP/gateway. It has no API token,
operator kubeconfig or remediation privilege. Its policy allows gateway/DNS only;
gateway ingress explicitly admits it. A separate token-free positive-control probe
must establish destination availability before worker timeouts count as denial.
Rendered configuration is verified separately from actual Job/CNI acceptance, which
remains blocked on this Mac. Read the latest REPORT for remote execution outcomes.

**Why not Lens for application access?** Lens remains optional operator desktop
software, not an embedded widget or runtime dependency. The dedicated kind
kubeconfig is an administrator credential, not read-only isolation. Reuse the
existing Prometheus stack and the documented service. No Lens GUI session or Lens
MCP registration is claimed from source tests.

**What changes for BlueCrest?** First confirm the reported hybrid environment,
data classifications, desk entitlements and actual identity/network boundaries.
The enterprise roadmap remains proposed. Start with an approved read-only shadow
use case; authenticated review, retention, private model routing, audit and rollback
need operational proof. A custom Job is not Microsoft's Azure SRE Agent, and an AKS
profile does not establish a Foundry integration.

Useful local inspection (no model spend):

```sh
uv run python -m market_explorer.agent_release inspect --role operations
uv run python -m market_explorer.optimization --simulate
```

The simulation's holdout ledger is intentionally one-use; deleting it to tune again
would be a new operator decision, not untouched holdout evidence. Exact executed
commands/counts remain in [REPORT](../REPORT.md); see also [JUDGE](JUDGE.md),
[OPTIMIZATION](OPTIMIZATION.md), [the enterprise roadmap](PRODUCTION_ROADMAP.md)
and [Lens guidance](LENS.md).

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

**Why three environments and a trusted registry?**

A context name is a convenience, not cluster identity. Dev, UAT and prod have
separate private infrastructure/state. Before observations, the gateway compares
approved TLS endpoint plus live cluster/namespace UIDs. Models receive hashed
references and cannot select another target. A recreated Deployment gets another
memory partition even when its display name stays the same.

**Why a major agent release?**

Target scope, memory policy and result/tool meanings changed together. Release
2.0.0 binds schema-v3 and policy-v2 assets plus executable bytes; historical1.0.x
resources remain immutable for their matching images. Evaluation schema3 records
configured identity separately from verified runtime observations.

**What can the overnight worker repair?**

It cannot execute repairs. Five fixed reads reuse the existing loop, classify
current evidence and prepare a scoped expiring proposal. A CronJob is optional,
suspended initially, tokenless and bounded by deadlines, budgets and a persistent
retention/dedup ledger. A real executor needs authenticated external approval,
fresh resource/version checks, risk review and rollback acceptance.

**What has Azure validation established?**

Provider schema validation and mocked resource plans establish offline contracts.
They do not establish Azure authentication, private connectivity, CNI enforcement,
image pulls or live metrics. Retained security lint findings keep that check failed.
The working local UI, real MCP protocol, SDK fixtures and Linux kind acceptance
must each be reported with their own executed evidence; Lens GUI is separate.
