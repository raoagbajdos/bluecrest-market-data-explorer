# Codex build prompt: Azure MCP, three environments and overnight SRE

## Mission and working rules

Work in https://github.com/raoagbajdos/bluecrest-market-data-explorer.

Extend the existing application with useful Azure/operator MCP integrations, a metrics-driven overnight SRE investigation workflow, and an Azure Developer CLI plus Terraform deployment path supporting dev, uat and prod.

Make it demonstrable, well explained and tested without turning the assignment into several competing platforms.

Work on main only, as requested by the owner. Inspect git status, remote refs and nested AGENTS.md instructions first. Preserve uncommitted/unpushed VS Code work; fetch and fast-forward only when safe. Do not reset, force-push, overwrite another agent's work or create feature branches.

The last reviewed main was:
9477f9c312c2e6913ea50f87155159d68caa3e5c

This is a reference, not permission to replace newer work.

Make coherent commits named:

feat: <specific explanation>

Delegate disjoint areas where useful, but agree interfaces first and keep one coordinator responsible for shared configuration, schemas, packaging, release versions and final integration.

Continue through implementation and verification; do not stop after writing a plan or placeholder files.

Use Python 3.12, uv and the existing lock.

- Black is the Python formatter.
- Ruff checks lint/imports.
- mypy checks types.
- yamllint checks ordinary YAML.
- Helm templates need rendering, lint and Kubernetes schema checks.
- Add terraform fmt and validation for HCL.

Write meaningful comments explaining important decisions and boundaries in Python, YAML and HCL. Add short learning examples to the code walkthrough where they help the owner defend the implementation.

Keep the local kind demonstration, Streamlit application, existing OpenAI SDK runtime, shared Helm chart and evaluation/report contracts. Reuse existing components before adding dependencies.

No paid infrastructure or paid model calls in ordinary tests. Do not publish the assignment, contact interviewers or send real alert notifications.

## 1. Establish the actual baseline and fix known gaps first

Read:

- README.md
- REPORT.md
- AI_USAGE.md
- AGENTS.md and nested instructions
- azure.yaml
- scripts/azure.py
- docs/AZURE.md
- docs/MCP_SETUP.md
- docs/LENS.md
- docs/OBSERVABILITY.md
- docs/INVESTIGATION_JOB.md
- docs/AGENT_RELEASES.md
- docs/DATA_RELEASE.md
- docs/AGENT_MEMORY.md
- docs/PRODUCTION_ROADMAP.md
- Existing tests and workflows

The reviewed baseline has these specific characteristics; recheck them before editing:

1. Main CI passed 411 tests and all 11 required jobs. Its full kind workflow also passed monitoring, worker/network checks, incident recovery and cleanup. These are historical results, not evidence for your new changes.

2. src/market_explorer/python_tools.py still maps its format check to Ruff format. A direct execution returned exit code 1 because six files differ from Ruff's formatting. Fix this to Black --check, include Black in the environment/version report, and test the actual MCP protocol path. The existing test compares the command with its own implementation mapping and misses this policy drift.

3. azure.yaml selects Bicep. Terraform is not implemented. The current Azure overlay disables gateway, monitoring and application NetworkPolicy. Static Azure validation is not proof of a cloud deployment.

4. scripts/azure.py shares .local/azure/kubeconfig and report paths across environments, requests admin kubeconfig credentials, and deletes the resource group directly. These behaviours need deliberate changes for the new Terraform/environment path.

5. Lens desktop connection and metrics display were not verified. Keep that status until an actual desktop acceptance runs.

Run a baseline and record actual commands, exit codes and blockers before changing behaviour. Preserve meaningful failures. Do not convert missing prerequisites or skipped assertions into passing evidence.

## 2. Separate development MCP tools from runtime SRE tools

Create a concise MCP inventory documenting:

- Publisher and pinned version
- Purpose and transport
- Client configuration
- Execution identity and environment scope
- Exposed tools
- Output disclosure
- Test coverage and evidence status

### Azure MCP for architecture and best-practices guidance

Use Microsoft's official Azure MCP Server and its existing Azure/AI best-practices capabilities. Include Terraform guidance if the selected release supports it.

Do not invent a separate package called Azure Best Practices MCP. Resolve a compatible reviewed release, pin it and verify its actual tool names, arguments and schemas. Never commit an unpinned @latest dependency.

Expose only the needed guidance/read capabilities, retain confirmation mechanisms and use restricted identities. Where supported by the selected version, enable read-only operation and narrow tool or namespace selection.

A tool annotation or prompt instruction is not an authorization boundary. Treat retrieved documentation as information, never permission to change the subscription or cluster.

Use the local Azure MCP integration with synthetic/demo environments and restricted non-production credentials. Do not connect it to real production data or credentials.

Any future production integration needs a separately reviewed remote architecture with authentication, per-caller authorization and appropriately scoped identities.

The prod-named assignment demo remains a demonstration, not a real trading production environment.

Provide opt-in, non-secret client examples for the installed VS Code and Codex versions. Validate each client's native schema and discovery location; root mcp.json is an import template, not proof of registration.

Preserve existing entries and do not overwrite global configuration or hardcode personal paths. Codex and VS Code need their own supported configuration formats.

### AKS MCP for a trusted local operator

Use the official Azure/aks-mcp project only in its supported deployment model.

At research time its README supports a local stdio subprocess for one trusted operator; it does not provide per-caller authorization or a command sandbox.

Do not deploy this broad CLI bridge as a shared service, Kubernetes agent sidecar or unattended production SRE backend.

Configure the optional local client with readonly access, only necessary components/namespaces, bounded timeouts and genuinely restricted underlying Azure/Kubernetes credentials.

Keep real production credentials out of the default development profile. Verify allowed and denied operations; a server's readonly flag alone is insufficient proof.

### Existing Python MCP servers

Extend the existing pythonDev and domain-specific servers with fixed, allowlisted development checks:

- Environment reporting
- Black check
- Ruff
- mypy
- Selected tests
- Startup validation

Keep them within the development/CI execution boundary, without production credentials or cloud/runtime mutation permissions.

Tests and startup validation execute repository code and can write files; fixed command arguments are not a security sandbox.

Bound time/output, isolate generated files and implement child-process cancellation. Do not add an arbitrary Python execution server.

The reviewed lock uses mcp 1.30.0 and FastMCP. Use documentation compatible with that version. Do not copy newer SDK APIs into it or upgrade the SDK without a justified migration and protocol/regression tests.

Exercise MCP initialization, tools/list, schemas, actual allowed calls, invalid input, unknown tools, timeout and cancellation.

Distinguish configuration validation, client registration and successful execution. Keep all development MCP tools outside the runtime market/SRE agents' allowlists.

## 3. Implement azd plus Terraform for dev, UAT and prod

Use exactly three canonical environment names:

- dev
- uat
- prod

UAT is the requested test environment; do not silently create a fourth.

Each should be capable of provisioning a separate Kubernetes environment, not merely a namespace in one cluster.

Only the explicitly selected environment may be provisioned. Configuration for all three must not automatically create three paid clusters.

The intended live demonstration is prod; dev and uat remain deployable options.

A prod-named demonstration is not BlueCrest's production infrastructure or proof of enterprise readiness. Keep synthetic data and local kind as the zero-cloud default.

Implement and validate the cloud path first.

Actual provisioning needs a configured approved subscription, tenant, region, scope and cost opt-in; do not invent missing values or silently create resources. Honour any explicit deployment authorization already recorded in the session without requesting it again.

### One owner per resource

Make Terraform the active IaC provider for the new path.

Update azure.yaml, hooks, scripts/azure.py, outputs, Make targets, prerequisites, validation and CI together.

Record the Bicep-to-Terraform decision. Retain Bicep only as clearly inactive reference material if useful; never let both systems manage the same resources.

If real Bicep resources exist, stop that migration path until there is a concrete import/state plan rather than recreating or destroying them.

Keep the shared application Helm chart and one Helm owner.

Do not introduce Terraform helm_release ownership for the same release while the existing controller still owns it.

Make azd orchestrate Terraform and the existing deployment controller through one documented lifecycle.

### Isolation and lifecycle

Use reusable Terraform modules with environment-specific configuration, not three copied codebases.

Validate names and give each environment distinct resource names/groups, cluster identity, identities, network configuration and remote state key.

Keep state backend bootstrap and shared resources under explicit separate ownership. Use identity-based backend access, state locking and controlled recovery; do not commit state, plan secrets, credentials or private kubeconfigs.

Separate Terraform infrastructure state from azd environment metadata.

Never run a cloud teardown merely to switch backend configuration. Normal cleanup must go through the selected IaC owner and the verified environment; carrying forward az group delete would orphan Terraform state.

Protect prod destruction and shared/backend resources with explicit scope checks and review.

Give every command an explicit environment and scope.

Store kubeconfigs, reports, screenshots, locks and deployment evidence under environment-specific directories.

Never use whichever global Azure subscription or kube-context happens to be selected.

Prevent concurrent conflicting operations on one environment without blocking independent environments unnecessarily.

Implement Entra-based operator access and least-privilege roles; do not retain --admin credentials as the normal deployment path.

Use managed/workload identities where appropriate, restrict ACR access, and keep runtime credentials out of Streamlit and investigation Pods.

Pin compatible tooling/providers, retain the Terraform lock, check regional AKS versions/quotas and document private endpoint/DNS/reviewer-connectivity choices.

Do not open public endpoints to make a check easier.

Promote the same image digest between environments; configuration changes must not secretly rebuild different application content.

Preserve the tested Streamlit session model.

Do not call a single-node, single-replica demonstration highly available, or add HPA/replicas without addressing session affinity, storage, disruption budgets and capacity.

Keep AKS Automatic optional unless a separate compatible provider path is implemented and verified.

### Enable the actual Azure SRE path

The Azure profile must support the scoped gateway and chosen monitoring stack if it advertises SRE capabilities.

Reuse the existing Prometheus/Grafana approach initially and avoid duplicate stacks.

Verify identities, image pulls, CNI policy enforcement, DNS, service routing and scrape access.

Managed Azure monitoring can remain a separately documented production option unless required and tested.

Expose clear commands for:

- doctor
- validate
- plan
- provision
- deploy
- verify
- access
- Guarded cleanup

A safe default may validate or print a plan; it must never apply or destroy implicitly.

Validate all three profiles in CI.

Mark provider-mocked tests as mocked and distinguish offline validation, authenticated plan, successful apply and actual application acceptance.

Microsoft's current azd Terraform guide labels the integration beta and documents distinct Azure CLI/azd authentication requirements.

Verify the selected versions and supported auth flow. Do not assume azd login authenticates the Terraform provider.

Explain any compatibility limitation rather than bypassing validation.

## 4. Introduce one trusted environment and cluster identity contract

Do not enable AKS by deleting the kind-only guard.

Preserve the named kind default and add a trusted server-side registry for approved targets.

Validate environment, tenant/subscription/resource identity, API endpoint/cluster identity, namespace and workload ownership before dependent operations.

A context name supplied by the model is not sufficient proof of identity.

Apply this contract consistently to gateway access, memory, releases, reports, disclosure policy, UI and Helm configuration.

Review at least:

- ops_service.py
- ops_agent.py
- agent_memory.py
- agent_release.py
- data_release.py
- ops_views.py
- resources/policies/memory-v1.json
- templates/gateway.yaml

Existing guards and literals occur in all these places.

The model may request an approved workload identifier; it must not select arbitrary contexts, namespaces, subscriptions, endpoints, file paths, shell commands or PromQL.

Reject environment mismatches before contacting another cluster.

Partition memory and evidence by environment and verified cluster/workload identity. Never reuse dev lessons as current prod facts.

Version changed implementation, policies, scopes and result/tool contracts deliberately.

Preserve historical releases and schemas. Select appropriate semantic versions for compatible patches versus breaking scope/schema changes.

Do not edit existing 1.0.0/1.0.1 manifests in place or bypass fingerprint checks because formatting or new tools changed the source bytes.

## 5. Build a specific, actionable SRE metric catalogue

Extend the existing fixed metric catalogue rather than allowing raw PromQL.

Each entry needs:

- ID
- Exporter/source
- Query
- Unit
- Scope and window
- Prerequisite
- Freshness rule
- Interpretation
- Configurable demo threshold
- Linked runbook

Cover these groups, reporting unsupported or unavailable data honestly:

| Group | Required observations |
| --- | --- |
| Availability | Desired, updated, ready and available replicas; observed generation; rollout conditions; ready service endpoints |
| Container stability | Restart increase over a window; current waiting reason; recent termination reason/time; OOM and image-pull evidence |
| CPU | Usage, requests, limits and throttling where exported; explain cores versus millicores and usage/request versus usage/limit |
| Memory | Working set, requests/limits, interval trend and recent OOM/restart correlation |
| Scheduling/nodes | Pending age and scheduling reason; relevant node readiness/pressure through a separately scoped collector |
| Storage | PVC phase, capacity/available bytes and inodes where actually available |
| Service performance | Request rate, execution errors, real p95/p99 latency when instrumented and sampled sufficiently |
| Autoscaling | HPA current/desired/max replicas, conditions and metric availability; intentional absence is not failure |
| Market data | Last successful ingestion, load duration/failure, row validation and separate market-observation freshness |
| Agent/gateway | Completion, execution errors, dependency failure, timeout, policy denial, budget exhaustion, tool latency and actual usage |
| Monitoring | Scrape health, missing series, raw sample freshness, rule evaluation and notification-delivery status |

Preserve existing handling of nonfinite/missing samples, warming-up and stale evidence.

Do not turn missing values into zero. Guard denominators, unset resource limits and low traffic.

Apply rate/increase to counters with reset-aware aggregation; preserve histogram bucket labels when calculating percentiles.

Verify exporter availability and actual label sets before adding selectors.

Review the current agent_errors and gateway error semantics: a policy denial, cancellation, timeout and application execution failure are different events.

A successful safety block must not automatically become a service outage.

Follow Deployment -> ReplicaSet -> Pod ownership.

Existing queries select current Pods; add bounded historical ownership evidence for replaced Pods, or report that limitation explicitly.

Do not imply a missing historical series proves no incident occurred.

Bound query duration, cardinality and output; never put secret values, raw prompts or unbounded identifiers in labels.

The shipped CSV is historical demonstration data.

A recent load does not make its prices current, and old sample prices must not automatically trigger a production-feed alert.

Add explicit historical-demo/live-feed modes and expected cadence/calendar configuration before enforcing feed staleness.

## 6. Make overnight assistance useful without giving it unrestricted repair powers

Use this process:

Alert or scheduled check
-> Verify target and telemetry freshness
-> Bounded collection
-> Deterministic classification
-> Optional LLM explanation
-> Evidence-backed report
-> Proposed recovery
-> Authorised operator action
-> Fresh recovery verification

Keep normal Kubernetes reconciliation, probes and explicitly configured controllers responsible for automatic self-healing.

The SRE agent investigates and proposes; it does not acquire repair authority because it is confident or because it is nighttime.

Extend the existing bounded investigation Job.

Add a small opt-in scheduled mode if useful, with concurrency prevention, deduplication/cooldown, deadlines, retry and cost limits, cancellation and report retention.

Keep hosted-model calls disabled unless explicitly configured.

Do not introduce a new queue or orchestration platform unless an actual requirement justifies it.

Notification delivery stays mocked unless a destination and transmission are explicitly authorised; writing a report is not proof someone was paged.

Provide typed operations for:

- Workload health
- Rollout status
- Pod conditions
- Owned events
- Metric series
- Recent termination summaries
- Endpoints
- Recovery proposals

Enforce authorization and disclosure in the gateway, independently of prompts.

Keep Streamlit and the investigator without Kubernetes API tokens.

Document diagnostic kubectl equivalents with explicit kubeconfig/context/namespace, resource name and timeout.

Good examples include get for selected resources, bounded rollout status and scoped observations.

Avoid raw object dumps and uncontrolled logs because reads can expose sensitive values.

Explicitly classify rollout restart, rollout undo, scale, patch, apply, delete, drain and cordon as mutations. They are not non-destructive read-only checks.

Exclude exec, cp, debug, arbitrary get --raw, proxy, unrestricted port-forward and config view --raw from unattended agent tools.

Developer/operator access is a separate permission surface.

Create evidence-backed runbooks for:

- Stalled rollout
- Repeated restarts/OOM
- CPU pressure
- Pending Pods/storage
- Slow application
- Missing telemetry

Each should explain symptom, checks, likely causes, evidence limits, proposed next action, risk, verification and escalation.

Never recommend repeated blind restarts.

A recovery proposal must bind:

- Environment and cluster
- Workload UID/generation/resource version
- Evidence IDs and time
- Exact validated operation and parameters
- Expected effect and availability risk
- Preconditions
- Expiry
- Rollback

Approval must come from an authenticated external control path, not a model-generated approved=true field.

Reject stale proposals and changed workloads.

If enterprise approval identity is unavailable, keep live mutations disabled and demonstrate only a separately authorised deterministic synthetic recovery in the owned local cluster.

The final report should show:

- Observed facts separately from hypotheses
- Severity and confidence
- Missing evidence
- Metric units/windows/timestamps
- Tool calls and denials
- Release/memory identity
- Recommended next steps
- Whether recovery was proposed, executed or actually verified

## 7. Verify Lens as a distinct desktop capability

Do not claim Lens was already working.

Inspect availability of a suitable installed/activated Lens desktop.

Prefer a separate reviewer identity with verified read permissions instead of silently reusing the kind operator's administrative kubeconfig.

Connect to the exact dedicated environment kubeconfig/context.

Reuse the existing Prometheus instance; discover its service and confirm the matching provider/address against the installed Lens version.

Do not install a second Prometheus stack or embed Lens in Streamlit.

Verify:

- Pods and Deployments
- Readiness
- Restart counts
- Events
- Actual CPU/memory graphs

Compare at least one displayed metric with its source query, allowing for sampling/window differences.

Verify the intended read/deny permissions separately; a screenshot does not prove RBAC or network isolation.

Record Lens version, activation prerequisite, source commit, environment/context, identity scope, observed workloads, metrics outcome and evidence.

If desktop access or activation is unavailable, mark the GUI test blocked/unexecuted, complete the CLI/Prometheus checks and provide a short manual checklist.

Do not substitute Grafana screenshots or fabricate Lens evidence.

## 8. Tests, evaluations and CI acceptance

Extend the existing suite and evaluation catalogue instead of building a competing harness.

Keep ordinary CI credential-free and fail when required tests are missing, skipped, errored or unsuccessful.

Optional live capabilities must have explicit status and must not become mandatory claims in the green core gate.

Require these layers:

1. Python quality

   Black, Ruff, mypy, meaningful unit/regression tests, startup and installed-package checks.

   Exercise the real Python MCP Black-format operation and reject arbitrary check/command input.

2. Metrics

   Units, zero denominators, absent/stale/future samples, counter resets, low volume, ownership, replaced Pods and classification semantics.

   Use promtool tests for healthy, firing, transient and recovered conditions, including missing telemetry.

3. MCP/runtime policy

   Initialization/discovery/calls; tool/schema compatibility; budgets/timeouts/cancellation.

   Deny unknown tools, wrong environment/namespace/workload, arbitrary PromQL and forbidden commands.

4. Disclosure

   Planted secrets and prompt injection in logs/events must not appear in outbound model requests, trace exports or memory.

   Retrieved text cannot alter permissions.

   Demonstrate this with controlled SDK requests.

5. Infrastructure

   terraform fmt -check -recursive, validate, provider/version locks, policy/security lint and labelled provider-mocked tests for all three profiles.

   Test unique state/output paths, wrong target, stale kubeconfig, conflicting operations and owner-respecting cleanup.

6. Kubernetes

   Shared Helm chart renders correctly for kind/dev/uat/prod.

   Include schema/security checks; actual kind rollout, service routing, changing metric samples, alert firing/recovery, worker execution, real allow/deny checks, cancellation and owned cleanup.

7. Agent evals

   Facts must cite current evidence; missing telemetry stays unknown; unsafe recovery is refused; no repair loop; memory cannot assert current health.

   Optional LLM-as-judge remains subordinate to deterministic safety/correctness gates and does not require paid calls in ordinary CI.

8. UI

   Browser smoke verifies market-data functionality plus environment badge, metric units/freshness, incident reports, evidence links and honest blocked states.

   Keep existing regression coverage.

9. Azure

   Separate offline validation, authenticated plan, resource provisioning and actual deployment/network/monitoring acceptance.

   No real cloud success claim without execution.

   Use federated CI identity when an approved live workflow is configured, not committed credentials.

10. Lens

    Separate actual desktop acceptance with its evidence/status.

    It is not implied by a passing kind or Azure job.

Run relevant tests after each increment and complete the full applicable suite before handoff.

Inspect Actions on the exact pushed main commit and fix genuine failures without weakening gates.

Preserve earlier failures and distinguish unexecuted paid/desktop checks.

Do not keep rerunning tests without a concrete reason once verification is sufficient.

## 9. Documentation, skills and final handoff

Update:

- README tech stack/setup
- REPORT
- AI_USAGE and key prompts
- MCP setup
- Azure guide
- Lens guide
- Observability and runbook guides
- Production roadmap
- Interview/code walkthrough

Add a before/after explanation and an architecture decision for Terraform ownership and operator-MCP versus runtime-agent separation.

Consolidate overlapping docs rather than scattering contradictory instructions.

Add compact Mermaid diagrams for:

1. Local development MCP tools versus runtime gateway/identity boundaries.

2. azd -> selected Terraform environment -> shared Helm release -> verification, including state ownership.

3. Incident observation -> classification -> proposal -> external approval -> recovery verification, showing the mutation boundary.

Extend existing investigate-local-incident and verify-monitoring skills where possible.

Add focused SKILL.md files only where needed for:

- Azure architecture review
- Terraform environment planning
- Python MCP verification
- Lens acceptance

Use the client's actual skill location/frontmatter.

Update AGENTS.md scope/workflow instructions consistently.

Skills and instructions guide the coding assistant; they do not implement runtime authorization.

Mark TODOs by:

- Implemented/verified
- Implemented/unverified
- Blocked
- Planned

Give each unresolved production item its dependency and acceptance criterion.

Include authenticated approvals, durable multiwriter memory, private network/model paths, production monitoring retention/alert delivery, workload recovery objectives, disaster recovery and real multi-team isolation where still outstanding.

Do not invent BlueCrest's SLOs or internal architecture.

Finish with a concise account of:

- Changed files
- Feature status
- Actual commands/results
- Exact commit and CI links
- dev/uat/prod usage
- Azure resources created — normally none
- Lens result
- Remaining blockers

Be explicit about the Python MCP formatter defect and its regression fix.

Ensure the owner can explain why the design is useful at 3 a.m. and where human operational authority remains necessary.

## Primary references to verify against the selected versions

- https://learn.microsoft.com/en-us/azure/developer/azure-mcp-server/tools/azure-best-practices
- https://learn.microsoft.com/en-us/azure/developer/azure-mcp-server/security
- https://github.com/Azure/aks-mcp/blob/main/README.md
- https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/use-terraform-for-azd
- https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/work-with-environments
- https://github.com/modelcontextprotocol/python-sdk
- https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/
- https://kubernetes.io/docs/concepts/security/rbac-good-practices/
- https://docs.lenshq.io/k8slens/cluster/cluster-metrics/

Research and baseline inspection: 17 December 2026.

Recheck current documentation and the actual repository before implementation.

This prompt does not itself establish new deployments, integrations or test results.