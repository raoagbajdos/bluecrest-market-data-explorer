# MCP setup

Run `uv sync --locked` at repository root. [mcp.json](../mcp.json) is a portable
`mcpServers` configuration for these development tools:

| Server | Tools and limits |
| --- | --- |
| `marketData` | Python analytics: describe the trusted synthetic dataset, calculate metrics, compare at most eight instruments. No model-selected files. |
| `pythonDev` | Inspect Python/package versions; run fixed lint, format-check, typing, pytest or startup checks. No arbitrary Python, shell, paths or command arguments. |
| `kubernetesDiagnostics` | Gateway-backed deployment/Pod health, events, named metric series, alerts and bounded logs. Gateway configuration fixes cluster/namespace/ownership/query scope; no Kubernetes credentials enter this MCP process. |
| `openaiDocs` | Public documentation search/read for the optional live agent's OpenAI API integration. Network access required; no API key or model inference needed. |

## Load into a client

Launch the client **from this repository root**, with `uv` on PATH. uv project
selection is relative to that directory. The root
`mcp.json` is an import template, not a universally auto-discovered filename.

For a current Copilot harness that reads workspace-root `.mcp.json`, copy the
template once (without overwriting an existing local configuration):

```sh
cp -n mcp.json .mcp.json
```

Review the resulting file and the client's workspace trust/server controls. Remove
`kubernetesDiagnostics` until the authenticated gateway exists, and remove
`openaiDocs` for an entirely offline setup. Inspect the intended session's available
tools and make an actual call. The current [VS Code configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration)
documents the portable `mcpServers` format and native `.mcp.json` destination;
the older editor-managed `.vscode/mcp.json` uses a different `servers` schema.
Other clients may need their own native location or import operation. Do not
register the same tools through both native and forwarded configurations.

Codex uses TOML rather than this JSON. No `.codex/config.toml` exists in this
checkout. To configure a local client, add the desired entries to its project
configuration, for example:

```toml
[mcp_servers.marketData]
command = "uv"
args = ["run", "--locked", "python", "-m", "market_explorer.market_mcp"]

[mcp_servers.pythonDev]
command = "uv"
args = ["run", "--locked", "python", "-m", "market_explorer.python_tools"]

[mcp_servers.kubernetesDiagnostics]
command = "uv"
args = ["run", "--locked", "python", "-m", "market_explorer.ops_mcp"]
# Provide OPS_GATEWAY_TOKEN through the local client environment.
env = { OPS_GATEWAY_URL = "http://127.0.0.1:8080" }

[mcp_servers.openaiDocs]
url = "https://developers.openai.com/mcp"
```

For launch from another directory, set a trusted absolute `cwd` in the client's
local configuration; do not commit machine-specific paths. `codex mcp list`
establishes registration only. These instructions do not modify global settings.

## Python checks

`python_environment()` reports interpreter and installed package versions.
`run_python_check(check=...)` accepts only `lint`, `format`, `types`, `tests` or
`startup`. The checks run using the server's interpreter, in a fixed repository
directory, with a deadline and bounded returned output. `format` checks formatting
without rewriting files. Check execution requires POSIX process-group cleanup
(macOS/Linux), so timed-out checks and their child processes can be terminated
together. Captured output is stored in temporary files; only the returned output
is size-limited. These tools execute trusted repository code; behavioural
restrictions are not sandbox isolation. Keep the development server outside the
application container and the market agent's tool allowlist.

## Gateway-backed operations

The configured server uses `ops_mcp` → HTTP client → authenticated gateway.
After deploying the full profile, forward its loopback port:

```sh
bash scripts/port-forward.sh gateway
# In the client terminal, before launching the client:
export OPS_GATEWAY_TOKEN="$(cat .local/ops-token)"
```

The portable JSON uses `${OPS_GATEWAY_TOKEN}` interpolation. Adapt the expression
locally if your client uses another convention; a literal placeholder is not a
credential. No global configuration is changed and client registration is not
proved by these files. The market runtime agent never gets this operations server.

Named operations cover workload health, Deployment/Pod details, events, catalogue
metric series, active alerts and bounded logs. Raw PromQL, namespace/context,
Secrets, shell and mutations are forbidden arguments. `OPS_AGENT_MODE=scripted`
is a labelled deterministic plan using real gateway evidence when connected.
`OPS_AGENT_MODE=live` requires opt-in API credentials; implementation is present
but live model execution is unverified. Both modes have the same validated scope.

## Legacy direct development diagnostics

The original `market_explorer.diagnostics` remains optional development code; it
is not the configured operations adapter. Its direct identity setup is:

After a deployment to the explicitly named local kind cluster, create the dedicated
short-lived read-only identity:

```sh
scripts/diagnostic-identity.sh
```

See [RUNBOOK](RUNBOOK.md) and `infra/rbac/diagnostics.yaml` for prerequisites,
scope and verification. The script writes `.local/diagnostics.kubeconfig` and
checks allowed/denied permissions. Its token expires after approximately one
hour; rerun the script to refresh it. `.local/` is ignored; never commit its contents
or mount this identity into application containers. The legacy module selects
this credential file through trusted process configuration. Without it, calls fail
closed. No cluster was deployed merely by adding this configuration. Events are a
bounded best-effort sample, not a complete audit history; logs are untrusted content.

## Verify protocol separately from registration

```sh
uv run pytest tests/test_mcp.py tests/test_diagnostics.py tests/test_ops.py tests/test_python_tools.py
```

These tests use actual SDK stdio subprocess discovery/calls. Diagnostic boundary
tests do not establish live cluster access or effective RBAC. Likewise, committing
configuration does not prove client registration or remote documentation transport.
The documentation endpoint is published in [OpenAI's Docs MCP guide](https://developers.openai.com/learn/docs-mcp).
Stdout is reserved for MCP protocol; diagnostics belong on stderr.

## Optional exploratory Playwright MCP

[mcp.playwright.json](../mcp.playwright.json) pins Microsoft's `@playwright/mcp`
**0.0.87** with an isolated in-memory profile, headless installed Chrome, no
page-supplied WebMCP tools and explicit local origins. Its CLI flags were tested.
Node.js 20+ and supported Chrome are prerequisites. Review/merge its server into
native client configuration without overwriting existing entries. Automatic client
registration is not claimed.

The origin option is a browsing aid, not a security boundary, including redirects;
see the [publisher documentation](https://github.com/microsoft/playwright-mcp).
Keep it development-only with synthetic local pages and no company credentials.
Neither runtime agent receives browser tools. Deterministic Python Playwright
checks are pinned and run in CI; exploration does not replace them.

Grafana MCP is intentionally omitted: the bounded gateway and provisioned
dashboards cover this review without another raw-query path or credential.
Authenticated local Grafana links remain available.
