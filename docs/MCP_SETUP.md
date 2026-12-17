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

## Opt-in Microsoft operator servers

These servers are separate from the market agent and operations worker. Neither
runtime receives Azure, AKS, Python development or browser tools. Existing root
entries are preserved. Installation, native client registration, protocol execution
and live infrastructure acceptance are four separate results.

Reviewed on 17 December 2026: official [Azure MCP 3.0.3 release](https://github.com/microsoft/mcp/releases/tag/Azure.Mcp.Server-3.0.3)
and [Azure/aks-mcp v0.0.22](https://github.com/Azure/aks-mcp/tree/v0.0.22).
The reviewed Intel macOS assets and SHA256 digests are in
[`operator-pins.json`](../configs/mcp/operator-pins.json). No guessed npm package,
floating `latest`, or prerelease is installed. Other platforms require a reviewed
asset/pin addition; the installer fails explicitly there.

```sh
uv run python scripts/install-operator-mcp.py
uv run python scripts/verify-operator-mcp.py
```

The installer writes only ignored `.local/operator-mcp/`, verifies the archive
hash before extracting, and does not log in, register clients or provision cloud
resources. The verifier uses fresh temporary HOME/Azure configuration, absent
kubeconfig and controlled `az`/`kubectl` executables. It performs actual stdio
initialization, list/schema discovery and tool calls. Azure guidance responses are
real published guidance; AKS command execution is a labelled CLI fixture. It
requires successful allowed commands and failures for mutation/wrong namespace,
then saves only schemas, arguments, error flags and response byte counts in
`.local/operator-mcp/verification.json`. Do not mistake this for live RBAC or AKS
acceptance. No tool response bodies or tokens are exported.

The restricted Azure discovery surface is exactly:

| Tool | Accepted example arguments | Purpose |
| --- | --- | --- |
| `get_azure_bestpractices_get` | `{"resource":"general","action":"all"}` | General Azure architecture guidance |
| `get_azure_bestpractices_ai_app` | `{}` | Azure AI application guidance |
| `azureterraformbestpractices_get` | `{}` | Azure Terraform guidance |

All three calls succeeded against 3.0.3. Their actual input schemas are retained by
the verifier. The server uses `--read-only --disable-proxy-tools` plus three
explicit `--tool` flags. A guessed `bestpractices` namespace initially discovered
zero tools; that failure led to actual discovery and exact-name selection. Do not
broaden to the Terraform namespace: it also exposes tools outside this guidance
scope. Guidance informs design; deterministic validation and approved deployment
controls still decide what can execute.

AKS uses stdio with `--access-level readonly --enabled-components kubectl
--allow-namespaces bluecrest --timeout 15`. Actual discovery exposes
`call_kubectl`, requiring a `command` string. This broad developer tool is for one
trusted local operator and their separately restricted short-lived kubeconfig.
The publisher explicitly describes it as neither a multi-user authorization
service nor a sandbox. Filters supplement Kubernetes RBAC; they cannot grant
cluster authorization. Do not expose HTTP transport, production credentials,
mutations, Helm/Cilium/Hubble/Inspektor Gadget, or runtime-agent access.

### Native client opt-in

Observed installed clients: VS Code **1.150.0**, Codex **0.178.0-alpha.5**. Examples
are configuration templates; native UI activation/registration was not executed.
Merge chosen entries manually, preserving existing settings:

- [`vscode.operator.example.json`](../configs/mcp/vscode.operator.example.json)
  uses editor-managed `.vscode/mcp.json` `servers` and `${workspaceFolder}` paths,
  as documented by [VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers).
  Workspace trust and first-start approval remain explicit operator actions.
- [`codex.operator.example.toml`](../configs/mcp/codex.operator.example.toml)
  uses project `.codex/config.toml` `mcp_servers`, initially `enabled=false`, as
  documented by [Codex](https://developers.openai.com/codex/mcp/). Launch from this
  repository root and opt in to one reviewed entry at a time.

Do not copy these over existing files or write global configuration. For AKS,
first create the dedicated local identity in [Lens review](LENS.md), and keep its
kubeconfig outside source control. Registering a server does not prove successful
initialization or live infrastructure access. Architecture discussions need only
Azure guidance; AKS is unnecessary unless explicitly investigating a cluster.

The Python environment tool now reports Black **26.12.0**. `format` means
`python -m black --check .`; Ruff remains lint/import checking. Actual protocol
tests cover discovery/schema/allowed checks/invalid and unknown arguments,
bounded output, timeout and explicit MCP cancellation. Cancellation terminates
the process group and waits for cleanup: a fixture's descendant never reaches its
scheduled output write. These are controlled process tests, not sandbox claims.

For a code walkthrough: `check="format"` selects the fixed Black tuple; the model
cannot append a path or argument. The server writes process output into isolated
temporary files, waits under the shared deadline, then returns only the bounded
first 12,000 bytes of each stream with an explicit truncation flag. If the client sends a cancellation
notification, the async tool signals its worker thread, which kills/reaps the
process group before cancellation finishes. No arbitrary Python evaluator exists.

See [MCP inventory](MCP_INVENTORY.md) for ownership and evidence categories.
