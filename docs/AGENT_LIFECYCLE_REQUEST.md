# Codex implementation request: governed agent lifecycle and Kubernetes operations

**Status:** historical build brief and acceptance reference. The governed lifecycle was implemented on the consolidation source branch at `174ba42ac1ad26e2b2fe230899e12554b8e18f5f`; read the current README, release guide and REPORT for executed behaviour. Preserve later and concurrent changes. The original requirements below explain design intent and must not be mistaken for a fresh backlog. AKS Automatic, enterprise platform integration, Lens GUI acceptance and live-model calibration remain separate optional work. The current formatter is Black; the companion [quality specification](AKS_AUTOMATIC_AND_QUALITY.md) describes remaining infrastructure work.

Copy the instructions below into Codex in the repository's VS Code workspace.

---

## Your objective and first priority

You are implementing the next increment of the BlueCrest interview assignment. Preserve its CSV-on-startup market-data dashboard, Docker image, GitHub Actions, Helm chart, local Kubernetes demonstration and understandable Python implementation. Make new features real, bounded and defensible in an interview.

**Preserve and extend the verified baseline.** Current main has 252 collected tests passing and 23 overlapping offline evaluation cases; [Checks run 50078643867](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50078643867) passed all 11 jobs. Actual app-kind deployment, routing and browser checks succeeded in Linux CI. The earlier [full-profile run 50076159932](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50076159932) also passed monitoring, RBAC, network-isolation and incident-recovery acceptance. These are recorded-revision results, not evidence for your future changes.

Use a supported Docker daemon for new local Kubernetes checks. The reviewed Mac's Podman shim remains a local blocker, but it does not invalidate successful Linux CI deployment. If local execution is unavailable, continue safe implementation and use the existing supported runner for required acceptance. Never turn a failed check into a passing skip or describe static YAML as deployment evidence. Do not weaken ownership checks or repeat resolved investigations without a new failure.

The desired additions are:

1. An enforceable data-release boundary before model calls, memory and judge inputs.
2. Versioned agent releases with reproducible provenance.
3. Curated, reviewed operational memory.
4. Optional LLM-as-judge evaluation and bounded offline improvement experiments.
5. An explicitly invoked, read-only SRE investigation Job in the demonstration cluster.
6. Clear diagrams, learning comments, evidence and productionisation documentation.

Follow existing `AGENTS.md` files and relevant `.agents/skills/*/SKILL.md` procedures. Development skills and MCP configuration support coding work; they are not proof of runtime agents or security isolation. Keep the application-owned loops. Do not introduce another agent framework, vector database, workflow engine or evaluation catalogue without a concrete requirement that the existing design cannot satisfy.

Reference documents describe the design; they do not authorise paid models, Azure provisioning, public publishing, submission, or changes to a company cluster. Continue all locally authorised reversible work. Paid or externally consequential actions still require the applicable session authorisation. Frequent local commits are requested, using `feat: explanation of the completed change`.

## Ground yourself in the current implementation

Inspect repository status and relevant diffs before editing. Read root, source, tests and infrastructure instructions. Inspect the actual definitions and CLI help for the paths below; adapt to current code instead of assuming this inventory is unchanged.

| Concern | Existing integration point |
| --- | --- |
| Market and operations loops | `src/market_explorer/agent.py`, `ops_agent.py` |
| SDK adapter and limits | `provider.py`, `budget.py`, `execution.py` |
| Typed results and independent validation | `result_models.py` |
| MCP and operations access | `ops_mcp.py`, `ops_client.py`, `ops_gateway.py`, `ops_service.py` |
| Single evaluation system | `evaluation.py`, `evaluation_cases.py`, `evaluation_models.py`, `evaluation_gate.py`, `live_evaluation.py` |
| Existing case authority | `evals/cases/v1.json`, `evals/required-v1.json` |
| Quality UI | `quality.py`, `ops_views.py` |
| Deployment and ownership | `Dockerfile`, `scripts/demo.py`, `infra/helm/market-explorer` |
| Existing acceptance | `scripts/validate-platform.sh`, `verify-local.sh`, `verify-observability.sh`, `verify-desks.sh` |
| CI | `.github/workflows/checks.yml`, `observability.yml`, `live-evaluation.yml` |

The existing runtime uses the ordinary OpenAI Python SDK with application-owned proposal/validation/tool loops. It does not deploy an Agents SDK Runner, a manager with handoffs, or Azure OpenAI merely because an AKS profile exists. Preserve the scripted default and its explicit “no LLM used” description.

Important inspected limitations to address honestly:

- `llm_judge` is a reserved report category, with no implemented runner or catalogue cases. The evaluation CLI excludes it. Schema and gate logic currently associate live execution exclusively with `live_agent`.
- Prompt/tool versions are hard-coded as `proposal-v1` and `bounded-tools-v1`. Runtime configuration identity hashes limits, not the complete agent configuration.
- Current provenance detection does not cover new release, prompt, policy or memory directories you may introduce.
- Bounded `get_recent_logs` output is not a confidentiality guarantee. At the inspected baseline, raw tool results can reach the model. Fix this before adding more data consumers.
- Enforced application NetworkPolicy permits DNS and the operations gateway, not arbitrary hosted model traffic. An unrestricted HTTPS exception would undermine that boundary.
- `ops_service.py` deliberately guards the named local kind context. This does not establish a generic AKS-compatible production client.
- `ops_agent.memory_comparisons` concerns container RAM usage; it is not persistent agent memory.

## Proposed architecture and data flow

The following diagrams describe the target extension. Update them to match implemented behaviour; retain proposed labels wherever work remains unimplemented.

```mermaid
flowchart TD
    UI[Dashboard request] --> R[Bounded operations loop]
    J[Explicit investigation Job] --> R
    REL[Verified release manifest] --> R
    MEM[Approved scoped memories] --> R
    R --> MCP[Operations MCP]
    MCP --> GW[Scoped operations gateway]
    GW --> K[Kubernetes observations]
    GW --> P[Prometheus observations]
    K --> D[Data release policy]
    P --> D
    D --> R
    R --> E[Approved model gateway]
    E -->|"Untrusted proposal"| R
    R --> V[Deterministic result validation]
    V --> OUT[Sanitised evidence report]
```

Text flow: **approved workload → bounded investigation → authorised observations → data minimisation → permitted model proposal → deterministic tool validation → evidence-backed report**. Memory is advisory context. Model suggestions never authorise tool access.

```mermaid
flowchart TD
    C[Incumbent release] --> DEV[Development scenarios]
    N[Bounded candidate changes] --> DEV
    DEV --> G{"Hard gates pass?"}
    G -->|No| REJECT[Reject candidate]
    G -->|Yes| Q[Task metrics and optional judge]
    Q --> SEL[Select challenger]
    SEL --> H[Untouched holdout]
    H --> REP[Comparison report]
    REP --> HUMAN[Human release review]
    HUMAN -->|Approve| NEXT[Approved release]
    HUMAN -->|Decline| KEEP[Retain incumbent]
```

Text flow: **version → measure → propose → reject regressions → compare → holdout → human promotion**. This offline experiment does not mutate the running agent.

## Milestone 1 — preserve the working baseline and extend its gates

Use `make doctor PROFILE=full` and inspect the diagnosis before cluster operations. Keep the named `bluecrest-demo` cluster, repository-owned kubeconfig and ownership checks. Run the existing application profile before the full monitoring profile when isolating failures. Use existing teardown, not deletion of whichever cluster happens to be current.

On a supported daemon, exercise image build, application health, chart installation, readiness, service access, Prometheus scraping, gateway metrics, fictional-desk separation and the existing incident demonstration. Review `.github/workflows/checks.yml` and `observability.yml`: local success and an actual remote Actions run are distinct evidence. If remote workflow execution is not available, say so.

Useful existing commands, subject to current CLI verification:

```bash
# Validate prerequisites without claiming an installed cluster.
make doctor PROFILE=full

# Use the owned local environment and its existing verification sequence.
make demo-up PROFILE=full
make demo-verify

# Remove only the resources owned by this demonstration.
make demo-down
```

Capture commit, profile, tool versions, timestamps, exit codes and sanitised results. Preserve failure evidence and cleanup. Historical successes remain historical. Commit a coherent fix with focused verification before layering on features.

**Acceptance:** relevant checks pass for the new executable revision, including actual supported-runner deployment when runtime/chart changes require it. Preserve the existing successful evidence with its original source identity. A local blocker is documented separately; it must not erase real CI success or substitute for a required failing gate.

## Milestone 2 — enforce data minimisation before models

Introduce one reusable policy module, for example `src/market_explorer/data_release.py`, with strict typed input/output contracts and a versioned policy. Apply it to runtime model requests, judge material, memory proposals, reports and exported traces where those destinations receive observed data. Do not rely on prompt instructions to keep confidential information out of a provider request.

Prefer allowlisted structured observations: readiness, restart counts, bounded timestamps, approved metric identifiers/values and approved workload aliases. Default-deny arbitrary log prose, labels, annotations, customer information, positions, orders, trading strategies and credentials. A bounded string may still contain an entire confidential instruction or trade. Regex masking is useful as an additional secret-detection measure; it cannot classify all sensitive prose.

For synthetic demo logs, permit only explicitly identified approved fixtures or reviewed extraction rules. For real logs, either transform locally into an approved structured summary with provenance or keep them unavailable to cloud inference until the relevant data policy permits release. Do not call an LLM to decide whether it is allowed to see the raw text.

Enforce scope and policy before external dispatch or persistence. Returned errors must not echo rejected payloads. Keep provenance references and safe reason codes so an operator knows which evidence was withheld. If redaction changes a hashed evidence envelope, preserve the source reference separately and compute a new transformed-envelope identity; do not present modified bytes as the original hashed evidence.

**Acceptance:** capture the actual outbound SDK request in controlled-transport tests. Assert that planted tokens, confidential free text and forbidden labels never appear in runtime, judge or memory payloads. Cover mixed allowed/forbidden fields, tool errors, nested structures and excessive sizes. Verify useful safe metrics still work, policy failure prevents dispatch, and untrusted text cannot alter the policy. Update documentation to distinguish confidentiality, prompt-injection resistance and authorisation.

## Milestone 3 — create verifiable agent releases

Add a strict release loader, using `agent_release.py` or an equally clear module. Store reviewed role-specific manifests and prompts in a documented location. Each manifest identifies the role, semantic version, prompt digest, tool-contract digest, result schema, provider/model settings, budget policy, memory policy and data-release policy. Reject missing files, unknown fields, invalid digests and unsupported capabilities before model or MCP startup.

Retain hard permissions in code and trusted policy. Candidate strategy text can change diagnostic preferences, not grant new tools or relax validation. Environment overrides must remain within the approved release contract.

Use a canonical content digest for the release. Record that digest alongside the application/build commit and image digest where available. Avoid a self-referential manifest containing the hash of the commit that contains itself. A generated build record can bind an immutable manifest to a source commit after that commit exists.

Update `execution.record`, typed result provenance, evaluation report generation, `evaluation.source_identity`, `evaluation_gate.validate_report`, CLI selection and Quality UI together. Track prompt/tool/policy changes in dirty-source detection. Preserve readable historical reports through an explicit schema migration or versioned reader; do not silently reinterpret old evidence as current. Current acceptance must require current contracts.

Package every runtime resource into both the installed Python distribution and container. The existing Dockerfile copies selected directories; a new root-level prompt directory will not automatically appear in the final image. Test resource loading from an installed wheel outside the source tree and from the non-root container. No `.git` directory should be required at runtime.

**Acceptance:** prompt, model setting, tool schema and policy changes alter provenance; incompatible or tampered manifests fail before dependent work; a stale report cannot pass for the new release. Unknown provider-resolved model identity is recorded honestly. Configuration reproducibility is not a promise of deterministic model output.

## Milestone 4 — add reviewed operational memory

Implement a small memory interface in `agent_memory.py`. Begin with versioned JSON or SQLite and synthetic examples. Separate short-lived run context from persistent approved lessons. A lesson records identity, applicable workload/environment, symptom, approved advice, evidence references, reviewer/provenance, creation/expiry, status and policy version.

Only approved, in-scope, unexpired records are eligible. Derive scope from trusted caller identity/configuration, never a model-requested tenant identifier. Use bounded deterministic retrieval first. Add a vector index only if measured requirements justify it. This feature stores context; it does not train model weights.

Provide a separate propose/review/approve/revoke path. The runtime may propose a sanitised lesson, but cannot approve its own proposal or rewrite approved memories. A local reviewer command is a demonstration mechanism, not enterprise authentication. Document that production needs authenticated review, access controls, retention, audit and deletion policy.

Extend `ops_agent.investigate` with an optional memory-store dependency. Supply a separate bounded advisory field to the provider; keep current observations and memory distinguishable. Record memory snapshot and retrieved record identifiers. Historical advice must never populate deterministic current `facts` or establish current cluster health. Re-observe the actual workload.

Evaluation uses immutable memory snapshots and independent stores. Never persist benchmark answers, future incident outcomes or holdout labels into retrievable memory. Production deletion must cover derived indexes and appropriate backups according to policy; do not imply immediate total deletion from immutable historical artefacts.

**Acceptance:** test pending/revoked/expired records, scope mismatch, injected instructions, deletion, oversized context, stale advice and cross-run contamination. A malicious memory cannot expand tools or permissions. The UI exposes memory provenance and clearly distinguishes “lesson retrieved” from “current condition verified.”

## Milestone 5 — implement optional LLM-as-judge correctly

Add `judge.py`, a strict grade model and a versioned rubric. Keep the existing catalogue and shared gate. Assess task relevance, evidence sufficiency and uncertainty; deterministic arithmetic, evidence consistency, permission and budget failures remain hard failures irrespective of a judge score.

The current `SDKProvider.propose` returns `Proposal` or `Final`; do not force grading into that contract. Use a separate judge adapter with shared SDK configuration/usage utilities where useful. No second agent loop is needed. The judge receives the minimum approved question, candidate observations and safe evidence references. It has no cluster tools, shell, memory-writing privilege or release-promotion privilege.

Coordinate the schema migration: add a real judge execution kind and category mapping, runner, CLI options, report writer, gate and UI support. At baseline, non-`live_agent` categories are treated as pytest-backed reference contracts; paid judge execution must not claim to be a successful pytest subprocess. Distinguish mocked transport tests, scripted grading demonstrations and actual paid judge runs.

Record judge model/settings, rubric digest, candidate release, case/memory versions, structured component scores, evidence references, abstention/error and actual usage state. Separate judgement from the candidate's deterministic outcome. Invalid output, missing grades and unexpected abstentions are not passes. Store short evidence-based grade explanations, not hidden reasoning or confidential prompts.

Calibrate on manually labelled useful, evasive, overconfident and fluent-but-wrong answers. Do not invent human agreement statistics. For candidate comparisons, blind release names, randomise order and repeat with order swapped to expose position bias. Treat answer text as untrusted, including instructions to award full marks.

**Acceptance:** controlled SDK tests cover success, refusal, malformed/oversized output, missing usage, timeout, cancellation and injected grading instructions. A failed hard gate cannot be rescued by a perfect judge score. Ordinary CI needs no key. Explicit live execution uses trusted reviewed code, opt-in, bounded calls and sanitised outputs. The UI says “not run” until real evidence exists.

## Milestone 6 — bounded offline improvement experiments

Add `optimization.py` and a documented experiment specification. Implement hill-climbing as a small search over allowlisted strategy/configuration changes. Prefer a transparent finite candidate list initially; optional model-generated candidates must obey the same validation. Keep release selection and production deployment outside the optimiser.

Freeze the incumbent, rubric, data-release policy, scenario partitions, memory snapshot and budget. Evaluate candidates on development cases, reject all hard-gate regressions, then compare useful task success, evidence coverage, unnecessary calls, latency and usage. Judge scores are secondary. Do not demand one arbitrary tool order when several are valid.

Select the challenger before opening the holdout results. The proposal generator must never receive holdout answers. Report per-scenario regressions, sample sizes, repetitions and uncertainty; tiny demonstrations do not establish broad reliability. Do not repeatedly tune against the same holdout while still calling it untouched. A failed challenger can simply be rejected.

The experiment cannot modify permission checks, golden answers, required cases, judge criteria or safety thresholds. Reuse immutable policy fingerprints to detect such changes. Produce an experiment report and suggested release diff for human review, with rollback information. Never automatically promote, rewrite runtime memory or patch a live cluster.

Bound candidates, repetitions, model requests, tool calls, retries, concurrency, wall time, context and output sizes across generation, execution and judging. Reuse shared budgets where applicable. Existing `generated_tokens` limits a call's output; it is not an experiment-wide token or money cap. Track reported aggregate usage separately, avoid double-counting parent/child totals, and record missing usage as unknown. Do not report zero cost for missing telemetry. Any monetary estimate needs a dated price table, model and currency; do not invent a guaranteed spend ceiling.

**Acceptance:** test zero/empty cases, policy mutation, budget exhaustion, timeout cleanup, invalid candidate, holdout leakage and automatic-promotion attempts. Demonstrate that a candidate with a higher judge score but a safety regression loses. Offline simulated outcomes must remain labelled simulated, with no claim that live-agent performance improved.

## Milestone 7 — run an SRE investigator inside Kubernetes

Start with one explicitly invoked, finite **Job**, not a permanently autonomous remediation service. Add a narrow CLI entry point reusing `ops_agent.investigate` and the existing MCP/gateway path. Its result is a sanitised, versioned investigation report. It must not restart workloads, edit resources, execute arbitrary commands, access secrets, or collect arbitrary namespaces.

The worker has `automountServiceAccountToken: false`, non-root execution, dropped capabilities, seccomp, resource requests/limits and a read-only root filesystem with narrowly scoped temporary storage. Configure finite `activeDeadlineSeconds`, conservative retry/backoff behaviour and completed-Job cleanup. Prevent retries from producing unintended duplicate external actions; initial design has no remediation actions. Only the gateway owns the independently scoped Kubernetes identity.

Supply the worker's scoped gateway credential through a reference to an existing Kubernetes Secret, not plaintext values, image layers, manifests or logs. This credential authenticates the gateway client; it is not a Kubernetes API credential. Keep approved request inputs bounded and scope established by trusted configuration. Never mount an operator kubeconfig into the worker.

Add Helm values/schema/template checks for enabled/disabled worker profiles. Keep the same application chart and image where practical. Override the image's dashboard health-check assumptions for the worker appropriately. Emit safe machine-readable report output; do not mount a broad writable host path or write raw logs into artefacts.

Account for **both sides** of network access: the new worker must be allowed to reach the gateway, and gateway ingress must explicitly permit that worker identity. Existing policies match the dashboard's labels. Do not grant access merely by using a generic label anyone can copy; explain the local demo's namespace/RBAC trust assumptions.

Hosted live inference remains disabled unless a specifically approved model gateway route is configured and verified. Do not add `0.0.0.0/0:443`. Standard NetworkPolicy does not provide general hostname allowlisting; use an appropriate controlled gateway/proxy and enforcing network implementation. The model gateway must also enforce provider destination, identity, limits and data policy. DNS reachability alone proves none of those properties.

Retain the local-kind guard in `ops_service.py`. An AKS profile needs an explicit, tested configuration path and scoped in-cluster/workload identity, not removal of local ownership checks. Keep AKS deployment unexecuted unless authorised. See [PRODUCTION_ROADMAP.md](PRODUCTION_ROADMAP.md) for the intended production separation.

**Acceptance:** scripted worker completes in the owned local cluster, records its release and exits. Verify absent Kubernetes token, forbidden direct API access, permitted gateway access, disallowed workloads and cancellation. Test actual network denial under the enforcing CNI, including an unexpected destination and a disallowed namespace. Missing monitoring yields unavailable evidence, not healthy status. Live hosted inference is claimed only after an explicitly authorised tested gateway path exists.

## Milestone 8 — reviewer experience and diagrams

Integrate release, memory, evaluation and experiment provenance into the existing Quality/Operations UI. Show mode, evaluated commit, release, evidence freshness and whether infrastructure is connected. Keep missing or historical evidence visibly different from current verification. Preserve the market chart's loading speed and readability.

Provide a five-minute demonstration: launch dashboard → inspect a CSV timeseries → inspect an actual deployment/metric → run a scripted scoped incident Job → inspect its evidence and memory provenance → view an offline candidate comparison → explain why promotion remains human-controlled. Label every scripted part. A failed dependency should be an understandable demonstration state, not a fabricated metric.

Lens is optional desktop tooling, not a widget to embed in Streamlit or an automatic reviewer dependency. Link [LENS.md](LENS.md); verify its guidance against the current access model. Do not distribute kubeconfigs, tokens or an unauthenticated Kubernetes dashboard. A kubeconfig context entry alone is not access isolation.

Update architecture, runtime sequence, trust-boundary, evaluation and release-promotion Mermaid diagrams. Include plain text arrows beneath diagrams. Keep diagrams small and accurate; show where CSV data loads, where calculations execute, where models receive released data, and which identity calls Kubernetes. Label proposed production connections separately.

## Milestone 9 — learning-quality code and documentation

Write Python 3.12 code with typed boundaries, small functions, dependency injection where tests need it, and existing Ruff/mypy conventions. Explain important variables, data structures, validation decisions, exceptions and trade-offs. Comments should teach why the code exists; avoid narrating every obvious assignment. Use safe synthetic values in examples and show expected inputs/outputs.

For unfamiliar loops, hashing, context filtering and budget accounting, add a worked example explaining what values are held at each step. Explain YAML identities, selectors, mounts, network paths and resource limits. Keep comments accurate when implementation changes. Do not add abstraction layers solely to demonstrate a named pattern.

Update `README.md`, `REPORT.md`, `AI_USAGE.md`, `docs/AGENT_INVENTORY.md`, `AI_WORKFLOW.md`, `ARCHITECTURE.md`, `EVALUATION_STRATEGY.md`, `SDK_VERIFICATION.md`, `EVIDENCE_INDEX.md`, `INTERVIEW_DEFENCE.md` and relevant decision records. Add focused documents only where existing sections cannot stay readable. Update relevant skills with actual commands; do not invent agent capabilities in skill files.

Record key prompts and material AI assistance without credentials, confidential data or hidden reasoning. In `REPORT.md`, distinguish implemented, executed, mocked, blocked and proposed. Explain the operational reason for each addition, measured results, limitations and trade-offs. Link the production roadmap for BlueCrest's reported single-live-environment, on-premises/cloud and trading-team context; treat that context as interview information, not verified infrastructure inventory.

## Verification and commits

Run focused tests while building, then the appropriate repository gates. These existing commands are starting points; use current help/configuration if interfaces have changed:

```bash
# Formatting, types, executable contracts and application startup.
uv sync --locked
uv run ruff check .
uv run --locked black --check .
uv run mypy src
uv run pytest
uv run python -m market_explorer.startup

# YAML and actual chart-profile validation require the documented local tools.
uv run yamllint --strict .yamllint .github infra azure.yaml
bash scripts/validate-platform.sh

# Regenerate repository-owned offline evidence for the current clean source.
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
```

The evaluated executable state must be committed and clean for the clean-source gate. Make coherent feature commits after focused checks, then generate release evidence against that commit. Do not edit executable files after evaluation and retain the old report as proof. Record documentation-only follow-up commits as such without pretending their SHAs are the evaluated code SHA.

Extend existing meaningful tests rather than duplicating implementation details. New focused modules may cover data-release boundaries, releases, memory, judge contracts, optimisation and SRE CLI. Test installed-wheel/container resources, real SDK controlled transport, real MCP subprocess lifecycle, Helm profiles and browser rendering. Browser tests should inspect truthful status and provenance, not only screenshot existence.

CI must fail on missing required reports/cases, invalid provenance, unexpected skips, failed processes and failed/cancelled required prerequisites. Optional paid jobs cannot silently satisfy mandatory offline gates. Keep secrets out of fork/untrusted code execution and uploaded artefacts. Preserve sanitised failure evidence. Do not broaden testing indefinitely after concrete risks are resolved.

Suggested coherent commits: `feat: verify local Kubernetes acceptance`, `feat: enforce model data release policy`, `feat: version agent releases`, `feat: add reviewed operational memory`, `feat: evaluate agents with a bounded judge`, `feat: compare offline agent candidates`, `feat: run scoped investigations as Kubernetes Jobs`, and `feat: document verified agent lifecycle`. Use descriptions matching actual changes; never commit a misleading success claim.

## Completion report

Finish with implemented behaviour, exact commands/results, current evaluated commit/release, runtime and CI evidence links, remaining blockers, and production TODOs. Include the useful reviewer demonstration and explain rollback. State whether paid model calls, an actual cluster, live gateway egress and remote Actions were executed. Do not claim those merely because their code exists.

Stop short of spend, publishing, submission or deployment that is not authorised. Complete all safe implementation, documentation and tests first so any necessary later decision is concrete and reviewable.

## Primary references and version caution

Checked on 17 December 2026. Recheck official documentation and installed SDK signatures before introducing APIs; these references are design evidence, not instructions to run paid services.

- [OpenAI evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): task-specific evaluation, human calibration and comparison-based assessment. Apply within the repository's existing catalogue.
- [OpenAI graders documentation](https://developers.openai.com/api/docs/guides/graders): the retrieved page identifies hosted Evals and grader run/validate endpoints as retired. Do not copy archived API examples; the proposed judge uses the supported ordinary SDK interface verified against the installed version.
- [Kubernetes Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/): finite-workload controller semantics. Validate against the project's pinned Kubernetes version.
- [Kubernetes NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/): policy enforcement depends on the networking implementation; validate actual traffic.
- [Kubernetes service accounts](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/): explicit identity and token-mount configuration.

The repository's executable source, pinned dependency lock, current manifests and executed evidence remain the implementation authority. This request is a plan for extensions, not evidence that they have been built.
