# AI workflow and version decisions
Observed: Codex CLI 0.178.0-alpha.5, VS Code 1.150.0, uv 0.13.13, system Python 3.10.8; project uses installed Python 3.12.10. Git 2.37.0 and gh 2.89.0. Extensions include openai.chatgpt and anthropic.claude-code; presence does not mean they were used. No current native Copilot coding harness was confirmed, so no duplicate Copilot MCP registration is activated.

Official references checked during implementation:
- https://learn.chatgpt.com/docs/agent-configuration/subagents : standalone definitions require name, description, developer_instructions. Project roles inherit models. Four total threads permits coordinator plus three workers.
- https://developers.openai.com/codex/config-reference : project mcp_servers use command/args, startup_timeout_sec and tool_timeout_sec. Project settings require trust; global configuration was not edited.
- https://developers.openai.com/codex/skills : .agents/skills discovery, YAML name and description, invoke through /skills or $skill-name. Restart if changes do not appear.
- https://raw.githubusercontent.com/modelcontextprotocol/python-sdk/v1.30.0/README.md : deliberately choose supported v1 maintenance SDK, pin mcp==1.30.0 and lock dependencies; do not mix the v2 MCPServer API into FastMCP code.
- https://github.com/openai/openai-python : supported AsyncOpenAI client, bounded timeouts and disabled SDK retry multiplication.
- https://docs.streamlit.io/develop/api-reference/app-testing : AppTest verifies framework behaviour, not browser Plotly interactions.

Start Codex from the repository root after reviewing and trusting it. Ask the coordinator to delegate to application-engineer, platform-engineer and quality-reviewer, explicitly assigning disjoint paths. Custom roles are instructions, not permission isolation. The implementation session used native task agents with those responsibilities; it did not launch the committed TOML roles themselves.

Type checking targets all project source modules with check_untyped_defs enabled and follow_imports=skip, avoiding analysis of third-party implementation trees. This still checks supplied source bodies but imported library internals are Any; it is deliberately weaker than full dependency typing. Concurrent initial mypy runs encountered cache/internal-error behaviour; the final source check uses --no-incremental. No typing failure was suppressed as a passing check.

## Observability milestone workflow

The original role/config discussion above is historical; no role TOML/global editor
configuration was installed by this extension. Actual native tasks had disjoint
ownership: UI/branding, platform/monitoring, and operations service/agent. The
coordinator owned packaging, instruments, integration, skills and evidence/docs.
Typed operation names, HTTP envelope, token handling, metric names and ports were
agreed before editing. Workers committed only their assigned paths.

Independent cross-review inspected query scope/time semantics, killable gateway
deadlines, process cleanup, visual accessibility and actual decoded dashboard
expressions. Review findings were treated as defects to fix/test rather than
papered over with configuration. REPORT records the resulting changes and limits.

Three discoverable project skills now exist under `.agents/skills`: `review-streamlit`,
`verify-monitoring`, `investigate-local-incident`. They passed skill frontmatter
validation; the monitoring skill also received an independent bounded forward-read
against this unavailable-container environment. That establishes procedure clarity,
not a live monitoring success. `mcp.playwright.json` is optional isolated development
tooling; active native client registration remains a separate check.


## Evaluation milestone

The evaluation extension keeps OpenAI Python SDK orchestration already present;
there is no Agents SDK Runner migration, handoff or hosted tracing assumption.
Development assignments are runtime contracts/SDK, versioned evaluations/CI, and
architecture/evidence documentation, with the coordinator owning UI and integration.
Starting commit: `2861224`. Expectations and report validators are distinct from
agent-editable benchmark tasks. Runtime mode selection stays deterministic.

Architecture sources and offline renders are consolidated under ARCHITECTURE.md
and diagrams/. Diagrams are validated using pinned Mermaid CLI 12.2.0 and local
isolated Chrome. Diagram rendering proves syntax/layout, not deployment correctness.
Use AGENT_INVENTORY, EVALUATION_STRATEGY, FUNCTION_CONTRACTS and EVIDENCE_INDEX to
connect responsibilities, executable checks and limitations. Source documentation
never upgrades an unexecuted benchmark, live model or judge to a passing gate.

## Lifecycle implementation workflow

The [reviewed request](AGENT_LIFECYCLE_REQUEST.md) was read against the newer
executable baseline instead of restoring its historical inspected revision.
An isolated worktree preserves the original checkout. Development ownership was
split across policy/memory, judge/optimisation and worker/infrastructure modules;
the coordinator owns release packaging, runtime integration, schema migration,
CLI/gates and UI. Shared interfaces were agreed before dependent edits.

Independent cross-review found concrete disclosure-domain, transformed-identity,
worker-report-binding, network-refusal and holdout/usage edge cases. Findings require
code corrections and executable regressions; a review comment is not proof of a
fixed or deployed system. Exact executed results remain in [REPORT](../REPORT.md).

The release loader and both runtime loops retain deterministic permission checks.
The SDK receives only projected intent, structured observations and separately
labelled advisory lesson codes. Source and transformed identities differ. A local
memory reviewer can approve/revoke a lesson; the model cannot approve itself.
The optional judge has no tools, memory writes or promotion authority. Optimisation
suggests a release diff for human review rather than editing a running release.

Worked example: a failed Deployment may have one old ready replica. Current API
conditions and Service probes establish that state. A retrieved lesson can suggest
checking observed generation; it cannot establish that recovery occurred. A later
release comparison may recommend a lower-call strategy, but the human still reviews
its holdout outcomes and compatible assets before changing the selected release.

Ordinary CI and scripted demonstrations remain usable without paid credentials.
The local unsupported Docker runtime is recorded as blocked. Pinned diagram
rendering verifies syntax/layout, not live networking, model quality or production
readiness. [Lens](LENS.md) is optional reviewer tooling; the enterprise roadmap
remains proposed until its own accountable owners and execution evidence exist.

Preserve the successful Linux CI Kubernetes acceptance recorded by current main;
the Mac container limitation is separate. Keep the market dashboard usable without
models, memory, Lens or cloud
credentials. Promotion of a candidate agent is a human-reviewed release operation,
not a side effect of an optimisation experiment.

The [quality/cloud addendum](AKS_AUTOMATIC_AND_QUALITY.md) specifies optional AKS
Automatic compatibility, verified existing test coverage and a deliberately small
feature backlog. Keep one infrastructure owner and do not equate a cloud SKU with
application availability or completed enterprise controls.
