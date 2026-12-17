# Enterprise production roadmap

**Status: proposed enterprise work; all enterprise TODOs below are open.** Initially
scoped against `0da7a47`, with the implemented local bridge reviewed at `174ba42`
during the 17 December 2026 consolidation. This document neither describes verified BlueCrest architecture
nor claims a deployed enterprise agent. The current implementation and evidence
remain in [ARCHITECTURE.md](ARCHITECTURE.md), [REPORT.md](../REPORT.md),
[EVALUATION_STRATEGY.md](EVALUATION_STRATEGY.md) and [AZURE.md](AZURE.md).

## Current local demonstration bridge

The lifecycle request has now produced local code for structured disclosure,
packaged reviewed releases, scoped lesson review/retrieval, an optional judge
adapter, bounded simulated strategy comparison and an opt-in investigation Job.
See [the evaluation strategy](EVALUATION_STRATEGY.md), [data policy](DATA_RELEASE.md),
[memory](AGENT_MEMORY.md), [judge](JUDGE.md), [optimisation](OPTIMIZATION.md) and
[worker](INVESTIGATION_JOB.md). Installed-wheel and controlled SDK/MCP checks are
recorded in REPORT; image/CNI/worker execution needs separate actual acceptance.

The [kagent / Komodor assessment](SRE_AGENT_PLATFORM_OPTIONS.md) records optional
external platform choices, current compatibility/security requirements and a
bounded pilot. Neither platform is installed in the demonstration. Komodo at
`komo.do` is a different Docker/server-management product.

These demonstration mechanisms do **not** close the enterprise TODOs below.
The finite local reviewer names are not authenticated company identities; a local
holdout ledger is not a durable enterprise approval system; synthetic structured
fields do not classify trading information. No private model route, real-data
pilot, tenant entitlement, paid grading or production deployment is established.
Product-availability entries below remain dated research snapshots, not newly
verified claims. Refresh official sources and tenant evidence before a decision.

## Context and decisions still required

The candidate reports a team growing from three engineers to five, a future
Forward Deployed Engineer, one always-live Kubernetes environment, trading teams
with increasing developer ownership, substantial on-premises infrastructure, and
interest in Azure SRE Agent and controlled cloud AI adoption. These are interview
notes, not an independently verified infrastructure inventory. A business trading
"pod" is a team; a Kubernetes Pod is a workload scheduling unit.

Unknowns include the Kubernetes distribution/version, cluster topology, cloud
providers in this team's scope, identity provider, data classifications, approved
models, observability systems, recovery objectives, network routes, and change
process. Do not assume this environment is AKS or already has Microsoft Foundry.
The demonstration's fictional CSV, synthetic desks and local credentials must
never be mistaken for real trading data, desk entitlements or enterprise identity.

## Proposed trust boundaries

The first investigator deployment should be a **bounded Kubernetes Job**, calling
the existing application-owned `ops_agent` through the approved operations
gateway. The local Job implementation exists, but a verified enterprise deployment and an Azure SRE Agent instance do not follow from it.
An event-driven long-running service is a later decision after workload and
operating evidence justify it.

```mermaid
flowchart TD
    subgraph Local["Controlled operational boundary"]
        O["Authorized incident request"] --> J["Bounded investigator Job"]
        J --> G["Authenticated scoped gateway"]
        G --> T["Approved telemetry sources"]
        T --> S["Local sanitization and evidence policy"]
        S --> J
        J --> R["Evidence and proposed action"]
        R --> H["Human change approval"]
        H --> C["Separate change executor"]
    end
    subgraph Approved["Approved model boundary"]
        M["Approved model endpoint"]
    end
    J -->|"Approved structured fields only"| M
    M -->|"Untrusted proposal"| J
```

Text flow: authenticated incident → trusted scope → bounded Job → approved
telemetry queries → local sanitization → optional model reasoning → deterministic
evidence checks → proposed response → independently authorized change.

**Existing gaps matter:** bounding log length does not redact credentials or
sensitive trading information. When the current NetworkPolicy is enforced, it
permits no hosted-model egress. Adding a Job or a model URL solves neither
problem. Authentication must establish scope from a verified identity rather than
a UI selection; the demo bearer token does not do that. Local structured disclosure is implemented for the synthetic demo. Enterprise
classification, approved model connection and a separate change executor still
require owner review, implementation where absent and actual verification.

## Delivery gates and accountable owners

Owners below are proposed responsibilities to agree with the actual team. Each
gate needs a named human, reviewed evidence and an explicit exit decision.

### Gate 1: discover boundaries and choose the first use case

- [ ] **Platform lead + future FDE:** inventory clusters, workloads, owners,
  dependencies, telemetry and incident entry points. **Evidence:** reviewed service
  map and access matrix. **Exit:** one consenting service owner and a bounded
  investigation scope; no assumed rights across trading teams.
- [ ] **Security/data owner:** classify logs, events, positions, orders, identifiers
  and source code. **Evidence:** field-level allow/deny rules and approved model
  destinations/retention. **Exit:** a reviewed synthetic incident dataset and a
  defensible policy for every field allowed to leave the local boundary.
- [ ] **SRE lead:** choose a diagnostic use case such as failed rollout or resource
  pressure. **Evidence:** existing manual runbook and baseline investigation time.
  **Exit:** measurable success criteria and a nonproduction validation path before
  touching the sole reported live environment.

### Gate 2: identity, tools and networking

- [ ] **Identity/platform engineers:** give the investigator and gateway distinct
  identities; establish desk/service entitlements server-side. **Evidence:** tests
  for permitted requests, wrong audience/issuer, expired identity, cross-scope
  requests and revoked access. **Exit:** denied access cannot be restored by model
  arguments, memory or a different UI selection. AKS workload identity, where
  applicable, authenticates Azure access; Kubernetes RBAC remains a separate grant.
- [ ] **Gateway owner + security:** implement local data minimization before model
  calls, traces and persistent memory. Prefer approved structured status fields;
  reject unsafe free text when sanitization cannot establish an allowed result.
  **Evidence:** seeded secrets/identifiers, encoding and truncation-boundary cases.
  **Exit:** reviewed field-level exports, fail-closed handling and no raw log or
  hidden-reasoning capture. Pattern matching alone is insufficient assurance.
- [ ] **Network team:** prove private routing, DNS resolution, certificate trust,
  destination restrictions and proxy behavior for the selected model/tool path.
  **Evidence:** allowed and denied connection tests from the actual workload
  identity/network. **Exit:** required endpoints work and unrelated destinations
  remain denied. Do not replace the current egress restriction with unrestricted
  internet access to make a demo succeed.
- [ ] **Tool owners:** retain explicit tool names, schema validation, semantic
  scope checks, deadlines and result limits. **Evidence:** adversarial MCP/tool
  descriptions and malicious telemetry fixtures. **Exit:** no generic shell,
  arbitrary SQL/PromQL, arbitrary path, secret retrieval, or implicit mutation tool.

### Gate 3: deliver and observe the bounded investigator

- [ ] **AI/platform engineers:** implement a Job entry point reusing `ops_agent`
  and the gateway. Set an execution deadline, bounded retry policy, resource
  requests/limits, non-root execution, restricted filesystem and cleanup policy;
  remove the Kubernetes token unless demonstrably required. **Evidence:** local
  Job success, timeout, cancellation, dependency loss and replay tests. **Exit:**
  deterministic terminal status, incident correlation and duplicate suppression.
  A Kubernetes Job is not an exactly-once execution guarantee.
- [ ] **Observability owner:** measure investigation count, outcome, tool failures,
  queue delay, duration, budget exhaustion and unavailable evidence using bounded
  labels. **Evidence:** real scrape/counter changes and alert-delivery tests.
  **Exit:** failed or stale telemetry never becomes a healthy zero. Add persistent
  monitoring storage and approved retention; the demo's ephemeral stack and
  local-only alert receiver are insufficient.
- [ ] **AI observability owner + security:** instrument OpenTelemetry spans for
  run, model and tool boundaries with correlation IDs and sanitized evidence
  references. **Evidence:** reviewed exported spans and access/retention tests.
  **Exit:** no raw prompts, logs, credentials or private reasoning exported by
  default; incident responders can reconstruct decisions without that material.
- [ ] **Service owner:** agree availability and latency SLOs, maximum concurrent
  investigations, request/token/tool budgets and outage behavior. **Evidence:**
  load tests and provider/gateway failure drills. **Exit:** the original application
  remains usable when AI fails; unknown usage remains unknown rather than zero.

### Gate 4: judge, memory and improvement controls

- [ ] **Evaluation owner:** version agent definition, prompts, tool schemas, model
  configuration, code/image identity, policy and dataset together. **Evidence:**
  reproducible manifest and historical reports tied to exact inputs. **Exit:** a
  rollback selects a complete compatible release, not only a prompt filename.
- [ ] **Evaluation owner + independent reviewer:** calibrate any LLM judge against
  human-labelled examples and deterministic evidence. **Evidence:** agreement,
  false-positive/negative analysis, repeated-run variation and adversarial cases.
  **Exit:** judge scores cannot override failed permission, arithmetic, scope or
  safety gates. Record judge model/rubric/version and cost separately.
- [ ] **Knowledge owner:** admit only reviewed, scoped incident lessons with
  provenance, expiry, deletion and supersession. **Evidence:** cross-desk isolation,
  poisoning, stale-lesson and deletion tests. **Exit:** memory retrieval supplies
  fallible context, never new permissions. Stored lessons do not train model weights.
- [ ] **AI engineering lead:** run bounded hill climbing offline on development
  cases, with a separate holdout and frozen safety tests. **Evidence:** candidate
  lineage, cost/latency trade-offs and confidence limits. **Exit:** a human promotes
  a candidate after required gates; no online self-editing, test leakage or
  automatic production promotion. See [the lifecycle request](AGENT_LIFECYCLE_REQUEST.md).

### Gate 5: shadow operation, change approval and rollback

- [ ] **SRE lead + trading-service owner:** shadow real incidents with approved
  read-only scope and compare suggestions against actual outcomes. **Evidence:**
  grounded-diagnosis rate, investigation time and harm/false-escalation review.
  **Exit:** owner-approved pilot thresholds; a small sample is not a reliability claim.
- [ ] **Change owner:** keep diagnosis separate from a future executor. Bind
  approval to exact action, target, version, expiry and evidence; recheck current
  state before execution. **Evidence:** stale/replayed approval and changed-target
  tests. **Exit:** no agent can approve itself or reuse approval for a broader action.
- [ ] **Platform lead:** exercise kill switch, rollback and dependency recovery
  away from live trading. **Evidence:** restored release, compatible memory/schema
  handling and measured recovery. **Exit:** agreed support/on-call ownership,
  escalation and maintenance windows; no chaos experiments on the sole live cluster.

## Runtime options: an explicit architecture decision

The optional [AKS Automatic profile](AKS_AUTOMATIC_AND_QUALITY.md) is an
infrastructure choice underneath these runtime options. It does not replace
application identity, data-release policy, controlled tools or release evaluations.
Keep the same application chart and one infrastructure owner; validate Automatic
admission and networking before claiming compatibility with a real environment.

| Option | Responsibility and benefit | Trade-off / decision evidence |
| --- | --- | --- |
| Existing self-hosted loops plus approved model endpoint | Preserve application-owned orchestration, gateway contracts and deployment control | Team operates identity, state, scheduling, upgrades and telemetry; prove model-boundary controls |
| Foundry hosted agent | Package custom agent code for a managed runtime with endpoint and identity | Requires hosting adaptation, network/tool compatibility and cost validation; does not run automatically in this AKS chart |
| Azure SRE Agent | Evaluate Microsoft's managed incident investigation and governed automation product | Requires integration, scope and operating-policy review; compare against actual runbooks and existing tooling |

Foundry [hosted agents](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents)
run developer code on Microsoft-managed infrastructure. Their endpoint and agent
identity do not establish the application's desk entitlements or confer permission
to read arbitrary downstream systems. A client identity and a service identity
are different authorization decisions.

[Azure SRE Agent](https://learn.microsoft.com/en-us/azure/sre-agent/overview)
supports managed identity, governed tool policies and VNet integration. Microsoft
announced [general availability on 10 March 2026](https://techcommunity.microsoft.com/blog/AppsonAzureBlog/announcing-general-availability-for-the-azure-sre-agent/4500682).
Evaluate its allowed/approval-required/denied actions independently of the demo's
own investigation loop. Do not describe a custom Kubernetes Job as that product.

## Foundry and hybrid integration TODOs

- [ ] **Architecture owner:** select an explicit runtime/provider option through
  an ADR, with total cost, support, residency and exit criteria. Preserve the
  selected Terraform/azd infrastructure owner and shared Helm chart. **Evidence:**
  integration spike and reviewed ADR. **Exit:** one deployment owner per resource;
  no competing Bicep owner or paid provisioning in ordinary CI.
- [ ] **Network/platform teams:** design Foundry inbound and outbound paths
  separately. The official [networking guide](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/networking-options)
  identifies BYO VNet plus VPN/ExpressRoute for on-premises access; a private
  endpoint alone does not isolate public egress. **Evidence:** actual DNS, routing,
  firewall and endpoint tests. **Exit:** chosen tool/network topology is supported
  and proved, including the private MCP path; VPN presence alone is insufficient.
- [ ] **MCP owner:** validate approved tools through a compatible authenticated
  endpoint. Foundry's [MCP guide](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol)
  states that `allowed_tools=[]` permits all tools and that Toolboxes do not enforce
  `require_approval`. **Evidence:** explicit nonempty allowlist, identity checks and
  runtime approval tests. **Exit:** the application enforces authorization and
  approval regardless of model selection or toolbox configuration.
- [ ] **Microsoft 365/identity owner:** if publishing to Teams/Copilot, validate
  the channel's tenant, user consent, delegated permissions and autonomous-agent
  identity separately. **Evidence:** cross-user access tests and approved audit
  records. **Exit:** publishing an endpoint does not grant blanket data access;
  absence of a user token never silently becomes broader service privileges.

## Product availability register

These are documentation snapshots, not verified entitlements in a BlueCrest tenant.
The [Foundry readiness matrix](https://learn.microsoft.com/en-us/azure/foundry/concepts/general-availability)
distinguishes core agent, evaluation and tracing capabilities from preview features.
Check each component, SDK, target region and model before adopting it.

| Capability | Status checked 17 December 2026 | Roadmap treatment |
| --- | --- | --- |
| Foundry core agents, Toolboxes | GA named portal experiences | Validate exact APIs and chosen runtime |
| Foundry publishing to Teams/Copilot | GA | Still requires channel/tenant authorization |
| Foundry tracing for prompt, hosted and external agents | GA | Export only approved telemetry |
| Foundry evaluations | Core GA; some evaluators/features preview | Pin and record exact evaluator versions |
| Foundry Memory | Preview | Optional experiment; no required production dependency |
| Foundry Agent optimizer | Limited preview | Local offline evaluation remains sufficient |
| Foundry model guardrails | GA | Do not substitute for tool permissions |
| Foundry agent guardrails/intervention controls | Preview | Keep independent application policy gates |
| Azure SRE Agent | GA | Separate managed-product assessment |
| SRE Agent Teams / Entra Agent ID integration | Preview | Validate status and tenant support before adoption |

SRE integration references: [Teams announcement](https://azure.microsoft.com/en-us/updates?id=580753)
and [Entra Agent ID setup](https://learn.microsoft.com/en-us/azure/sre-agent/set-up-entra-agent-id).
Its agent identity and Azure-resource managed identity have different purposes.

- [ ] **Release owner:** refresh this register before each enterprise decision.
  **Evidence:** dated primary links, exact SDK/API versions and tenant checks.
  **Exit:** no feature marked implemented or production-ready solely because a
  product page lists it. Update the [evidence index](EVIDENCE_INDEX.md),
  [agent inventory](AGENT_INVENTORY.md) and report only after executable proof.

For optional operator visualization use [Lens](LENS.md), with separate desktop
licensing and permissions. It adds a reviewer interface, not an enterprise
security boundary, agent deployment platform or substitute for the above gates.


## Azure and overnight SRE implementation acceptance

The reviewed Azure/SRE request explicitly selects Terraform as the active owner.
The implementation adds isolated dev/uat/prod configuration, trusted observed
UIDs, v3 result/evaluation contracts, scoped reviewed memory and proposal-only
bounded overnight collection. This does not establish Azure production acceptance.

- Platform: execute reviewed private sandbox plan/apply, verify Entra authorization,
  DNS, Cilium allowed/denied paths, immutable image pull and Service dataplane.
- Security: resolve every retained IaC lint finding or review a documented specific
  false positive; no blanket suppression and no passing label for a failed scan.
- Operations: test scheduled retention/dedup/recovery under real failures and add an
  authenticated external approval service before enabling any repair executor.
- Observability: prove live scrape freshness and actual alert transitions; missing
  exporters, nodes/storage/autoscaling coverage remain explicitly unavailable.
- Reviewer: complete Lens desktop activation, restricted credentials and Prometheus
  views separately from CLI, browser or Grafana acceptance.
- Governance: paid grading, notifications and cloud provisioning each require
  explicitly configured authorization, budgets and actual evidence.

The current gateway policy permits API ports443/6443 broadly to accommodate Service
VIP and kind DNAT; TLS/UID checks enforce its approved API identity in Python.
Before production, pin effective gateway API destinations for the selected private
cluster and prove allowed/denied egress. App/investigator model HTTPS egress remains
disabled; a gateway port allowance is not proof of a complete network perimeter.


The remaining IaC controls are **blocked**, with their precise dependencies and
acceptance criteria consolidated in [the Azure finding register](AZURE.md#retained-iac-findings-and-closure-requirements).
Owners: platform supplies the approved region/key/identity/network/retention/cost
design; security verifies each implementation and scanner compatibility. Ordinary
kind acceptance remains credential-free and does not establish these controls.
