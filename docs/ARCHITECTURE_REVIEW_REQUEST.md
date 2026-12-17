You are continuing the BlueCrest AI DevOps technical challenge in the
existing repository.

Perform an architecture, agent-pattern and engineering-quality review.
Inspect the actual implementation, improve concrete weaknesses, and
produce documentation that accurately describes the finished system.

Preserve the original assignment:
- A Python application displays a time series or surface.
- It reads the supplied CSV on startup.
- The repository contains a Dockerfile, GitHub Actions and Kubernetes
  deployment configuration.
- Local Kubernetes work must not require a paid cloud cluster.
- AI usage and key prompts are documented.
- Implemented features, mocks and placeholders are clearly distinguished.

The basic application must remain usable without model-provider
credentials or a running monitoring stack.

Do not assume that earlier planning documents describe working code.

1. Establish the current implementation

Read the repository instructions, source, tests, workflows, chart,
dependency configuration, README, REPORT.md and AI_USAGE.md.

Identify:
- The application entry points.
- Data loading and validation.
- Analytical calculations.
- Agent runners and orchestration.
- MCP servers and clients.
- Kubernetes and Prometheus access.
- Configuration, identities and secrets.
- Tests, evaluations and their reports.
- Local startup and deployment commands.

Create a concise audit showing each significant claim as:
- Implemented and verified.
- Implemented but not yet verified.
- Mocked or scripted.
- Planned.
- Absent.

Include the relevant implementation paths and available evidence.

Prioritise broken assignment requirements, incorrect calculations,
permission-boundary weaknesses, misleading output and reproducibility
problems. Avoid broad refactoring without a concrete benefit.

2. Identify and justify the actual agentic pattern

Distinguish development-time coding agents from runtime application agents.

For development, document the coordinator, implementation workers and
reviewer where these were actually used.

For runtime, prefer explicit mode routing into bounded market-data and
operations specialists where that matches the implemented features.

A runtime specialist must have a genuine model-driven tool loop if it is
described as an agent. Label scripted demonstrations accurately.

If there is a manager invoking specialist agents, document the call
relationship and responsibility for the final answer.

If the system uses handoffs, document which agent owns the conversation
after each handoff.

Do not describe ordinary deterministic functions as subagents.

Explain:
- Why each agent exists.
- Its permitted tools and scope.
- Its stopping conditions.
- Its limits on turns, tool calls, retries and elapsed time.
- How child-agent work consumes the parent budget, where applicable.
- What happens when a limit or dependency failure occurs.

Enforce tool permissions and scope in executable service code.
Treat model instructions and tool descriptions as guidance, not as the
sole access-control mechanism.

Keep structured-output validation separate from evidence validation.
Verify that evidence references exist and numerical claims agree with
the relevant deterministic results.

3. Review software engineering boundaries

Keep analytical calculations and validation rules independent of
Streamlit, model SDKs and network clients where practical.

Use shared application services so the UI, CLI and MCP adapters do not
implement conflicting versions of the same calculation or policy.

Use small interfaces at real integration boundaries:
- Live versus recorded operational data.
- Live versus scripted model execution.
- Dataset loading.
- Operations gateway access.

Prefer straightforward dependency injection through function arguments
or constructors. Introduce abstractions only where they make an actual
dependency replaceable or clarify a meaningful contract.

Check that:
- External clients have explicit lifecycle and timeout handling.
- Mutable state is not accidentally shared between user sessions.
- Cache keys include the relevant dataset identity or access scope.
- Operational caches have documented freshness behaviour.
- Errors are not converted into misleading zero values or empty success.
- Model calls are not accidentally repeated by ordinary UI reruns.
- Shared modules have clear responsibilities and avoid circular imports.

Where a separate operations gateway exists, verify that it holds the
restricted infrastructure identity and that the UI does not inherit
equivalent cluster access.

4. Establish consistent Python standards

Inspect and retain a coherent existing toolchain where possible.

Use one Python formatter. Prefer Ruff formatting if there is no
established alternative. Configure Ruff linting separately, including
import sorting where appropriate.

Use one selected type checker. Apply useful typing to core models,
service interfaces and external boundaries.

Centralise configuration in pyproject.toml where supported.

Provide documented local format and check commands. CI must use
non-mutating checks.

Configure VS Code and .editorconfig consistently with repository rules.

Keep comments comprehensive and useful for learning:
- Define important variables and the data they contain.
- Explain units and assumptions.
- Explain why validation and permission checks exist.
- Document failure behaviour.
- Provide small input/output examples for non-obvious calculations.
- Break complicated control flow into understandable steps.

Avoid silently enabling unsafe automated fixes.
Review formatting and lint changes before committing them.

5. Validate YAML, Helm and workflows appropriately

Treat plain YAML, Helm templates and GitHub Actions as different
validation targets.

For ordinary YAML:
- Apply a consistent formatting convention.
- Check syntax, duplicate keys and relevant style rules.
- Document justified exclusions.

For GitHub Actions:
- Run workflow-aware validation such as actionlint.
- Check job dependencies, expressions and required command exit codes.

For Helm:
- Verify and document the supported Helm version.
- Check chart values and add a useful values schema where appropriate.
- Exclude raw Go templates from incompatible generic YAML formatters.
- Run Helm linting and render every supported application values profile.
- Validate rendered resources against the intended Kubernetes version.
- Include schemas or appropriate server-side validation for the custom
  resources used by monitoring.
- Report any validation gaps explicitly.

Do not hide missing schemas and then claim complete validation.

Check operational relationships as well as syntax:
- Deployment labels and Service selectors.
- Service ports and container ports.
- Probe paths and timing.
- Resource requests and limits.
- Security contexts and service-account settings.
- Configuration and secret references.
- Monitoring selectors and actual scrape targets.
- Namespace and access boundaries.

Use the explicitly named local demo cluster for deployment validation.
Never apply changes to an unrelated Kubernetes context.

6. Review reliability and observability

Verify and document behaviour when:
- The model provider is unavailable.
- Telemetry is unavailable or stale.
- The CSV is invalid.
- A tool times out.
- A request is out of scope.
- An agent reaches its execution budget.
- A rollout fails while an older version remains available.

Keep observation time, retrieval time and report-generation time distinct
where they affect interpretation.

Ensure metrics describe actual operations rather than UI rerenders.
Keep metric labels bounded and exclude sensitive request content.

Document where metrics, logs and agent traces are recorded, what each
contains and any export or retention limitations.

Do not claim production availability or security from local smoke tests.

7. Document architecture decisions and trade-offs

Create or update a concise architecture document and a small collection
of meaningful decision records.

Cover decisions that actually matter to this implementation, such as:
- Streamlit and its session model.
- CSV snapshots and analytical conventions.
- Agent routing and delegation.
- Shared services and integration adapters.
- The operations gateway identity boundary.
- MCP tool interfaces.
- Local kind and Helm.
- Read-only investigation.
- Offline and live evaluation.

Each decision should record:
- Context and constraints.
- Alternatives considered.
- The chosen approach.
- Benefits.
- Costs, limitations and failure modes.
- Decision status.
- Implementation and verification status.
- Relevant files and evidence.
- Conditions that would justify revisiting it.

Do not claim patterns such as CQRS, event sourcing or microservices
unless the implementation supports that description.

8. Update diagrams to match the implementation

Provide concise Mermaid diagrams for:
- System components and trust boundaries.
- CSV ingestion and analytical data flow.
- Runtime agent tool execution.
- Kubernetes and monitoring deployment.
- The CI and evaluation process.

Show mocked, optional and external components clearly.
Distinguish development agents from runtime agents.
Keep labels consistent with the actual repository.

Accompany diagrams with short explanations of responsibilities,
data movement and the important trade-offs.

9. Connect architecture claims to meaningful verification

Reuse existing checks and add focused tests where a concrete behaviour
or boundary needs verification.

Cover relevant cases such as:
- Known financial calculation results.
- Invalid dataset handling.
- Scope and permission rejection.
- Stale or missing telemetry.
- Budget exhaustion and tool failure.
- Evidence-reference validation.
- Basic chart operation without a model provider.
- Correct rendering and installation of supported chart profiles.

Keep deterministic tests, scripted agent tests, integration tests and
live-model evaluations separately identified.

Default CI must not require paid model calls.
Keep live-model evaluation opt-in, bounded and clearly reported.

Record actual commands, results, skipped checks and blockers.
Never report an unexecuted check as passing.
Required checks must preserve failure exit codes.

10. Finish with a reviewable handover

Update README.md, REPORT.md and AI_USAGE.md incrementally.
Record key prompts, significant AI-assisted decisions and how generated
work was reviewed.

Use coherent, frequent commits in the requested format:
feat: [clear description]

Use independent review for significant boundary or orchestration changes.
Give parallel workers clear file ownership where that helps avoid
conflicting edits.

Finish with:
- The actual architecture and agentic pattern.
- Important changes made.
- A pattern-to-code-and-evidence mapping.
- Commands run and their outcomes.
- Remaining limitations.
- Short interview speaker notes explaining the principal decisions.

Continue through the necessary implementation and verification.
Keep the final documentation aligned with the repository as it exists.