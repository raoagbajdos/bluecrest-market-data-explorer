# Actual AI usage record
The user supplied a detailed assignment prompt asking for a working synthetic market dashboard, deterministic analytics, MCP tools, bounded application agent, Docker, kind, CI, operational documentation and honest verification. No private company information was supplied.

This repository was created in a Codex session. The exact model identifier is not asserted. The coordinator inspected an empty workspace and installed-tool versions, consulted official documentation, and delegated independent implementation with explicit ownership:
1. Application worker: data, analytics, charts, UI, startup and relevant tests.
2. Platform worker: Docker, Helm, kind, RBAC, diagnostics and CI.
3. Agent-tools worker: market MCP, bounded agent, deterministic evaluations.

Key coordinator prompt to workers: “Read root and nested AGENTS.md; own only assigned files; agree Snapshot(frame,dataset_id) and shared calculate/compare/describe functions; implement and verify actual behaviour; report limitations.” The reviewer is assigned independent inspection after implementation. These are actual task summaries, not a reconstructed verbatim history.

Accepted decisions: Streamlit/Plotly, Python 3.12, uv lockfile, supported MCP v1 maintenance API, deterministic percentage analytics, synthetic baked CSV, explicit isolated kind context. Changed initial packaging to specify src/market_explorer in Hatch after a real editable-install failure. Rejected assumptions: installed Docker CLI means a working daemon; MCP config means a successful call; scripted demonstration proves live-model quality.

Runtime model APIs require separate credentials and billing from coding-assistant subscriptions. No live-model quality claim is made. See REPORT.md for observed command results and limitations. No mock enterprise integration is represented as a passing check.

Independent cross-review: application worker reviewed agent orchestration and identified startup deadline/client-cleanup gaps; tools worker reviewed diagnostic access boundaries and noted best-effort event sampling. Fixes and limitations are recorded in code and docs. The review used native workers, not an independently launched quality-reviewer TOML process. Subsequent real tests exposed FastMCP v1 ignoring outer extra arguments; strict wrapper configuration and a subprocess regression assertion were added with the SDK pinned.

Follow-up on 2026-12-17: the user requested MCP configuration, one-shot recreation
instructions and Streamlit testing. The coordinator delegated separate ownership
of `instructions.md`, Python development MCP/tools tests, and independent UI
review/AppTest coverage. The coordinator integrated portable MCP JSON and setup
documentation, ran the complete Python checks and exercised the dashboard with
local Chrome through Playwright. Official VS Code/OpenAI documentation informed
the client schema and documentation endpoint. Independent review identified that
the first Python check timeout only killed its direct process; process-group
cleanup and a regression check were then requested. No live model request,
external message, cluster deployment or public publishing was performed. See the
current verification section in REPORT.md for executed evidence and limitations.
