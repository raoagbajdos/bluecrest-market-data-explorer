# One-shot repository creation instructions

Copy the prompt below into a coding assistant working in an empty, trusted local directory. It is self-contained: the assistant should create the files, resolve dependencies, implement the system, run the checks and report actual results in one session. This is a functional recreation specification; dependency resolution and generated metadata need not be byte-identical to another checkout. Running this prompt against an existing checkout means preserving unrelated work and bringing that checkout into compliance.

---

Build **BlueCrest Market Explorer**, an educational synthetic market dashboard with shared deterministic Python analytics, a bounded MCP investigation agent and optional local Kubernetes deployment. Deliver a complete working repository rather than scaffolding, placeholders or a plan. State prominently that it has no affiliation with BlueCrest and makes no claims about confidential architecture. No real market feed, enterprise integration or trading recommendation is required.

## Working rules

- Use Python 3.12 and `uv`, a `src` layout, a real resolved `uv.lock`, and conventional commits for coherent increments when local git commits are appropriate. Never push, publish, submit, create paid infrastructure or make paid model requests.
- Read existing `AGENTS.md` files before editing. Create root and nested instructions for application, tests and infrastructure ownership. Delegate disjoint application, platform and review work when agent support exists; agree shared interfaces first. The coordinator owns packaging and integration. An independent reviewer reports findings separately. Role instructions are not sandbox isolation.
- Never commit secrets, kubeconfigs, caches or local virtual environments. Ignore `.venv/`, `.local/`, credentials and generated caches. Do not overwrite unrelated user files.
- Do not expose arbitrary filesystem paths, shell execution, general Python execution, Kubernetes exec or secret access as model tools. Only trusted process configuration chooses data and credentials.
- Only deploy locally to explicitly named kind cluster `bluecrest-demo`, using explicit context `kind-bluecrest-demo` on every kubectl/Helm operation. Never use an implicit or unrelated context. Missing tools or a stopped container daemon are reportable limits, not passing gates.

## Repository and dependencies

Create the following layout with functioning contents:

```text
pyproject.toml, uv.lock, README.md, AGENTS.md, REPORT.md, AI_USAGE.md
instructions.md, mcp.json, .gitignore, Dockerfile
src/AGENTS.md
src/market_explorer/{__init__,data,analytics,charts,app,startup,market_mcp,agent,diagnostics,python_tools}.py
tests/AGENTS.md
tests/test_{analytics,app,mcp,agent,diagnostics,python_tools}.py
data/demo.csv
scripts/{generate_data.py,browser-smoke.py,deploy-local.sh,verify-local.sh,diagnostic-identity.sh,failure-exercises.sh}
infra/AGENTS.md
infra/kind/cluster.yaml
infra/helm/market-explorer/{Chart.yaml,values.yaml,templates/application.yaml,templates/networkpolicy.yaml}
infra/rbac/diagnostics.yaml
docs/{ARCHITECTURE,DATA_CONTRACT,MCP_SETUP,AI_WORKFLOW,RUNBOOK,CODE_WALKTHROUGH,INTERVIEW_DEFENCE}.md
evals/README.md
```

Use Hatchling with explicit wheel package `src/market_explorer`. Require `>=3.12,<3.13`; use Streamlit `>=1.45,<2`, Plotly `>=6,<7`, pandas `>=2.2,<3`, NumPy `>=2,<3`, MCP Python SDK `==1.30.0`, OpenAI SDK `>=2,<3`, and Kubernetes Python client `>=35,<36`. Dev dependencies include pytest, pytest-asyncio, Ruff, mypy and pandas-stubs. Configure Ruff line length 100 and source typing with checked untyped function bodies. Explain any third-party typing exclusions. Resolve rather than fabricate a lockfile; thereafter use `uv sync --locked`.

## Dataset and validation

Generate and commit fictional prices with `random.Random(20261217)`, processing `CREST_A` starting at 100 and `CREST_B` starting at 125 in that order. For each symbol iterate pandas business days from `2025-01-02` through `2025-12-31` inclusive. On each date multiply price by `1 + rng.gauss(0.0003, 0.011)`, round close to four decimals and draw volume with `rng.randint(10000, 100000)`. Write exactly `date,symbol,close,volume,currency` columns, with ISO dates and `GBP`. This produces 520 rows. Prices are GBP pounds, not pence; volume is instrument units.

Implement one shared loader for UI, startup and MCP. Default to `data/demo.csv` from repository root, with any alternate path restricted to trusted configuration. Limit input to 5 MB and 50,000 rows. Reject empty input, extra/missing columns, missing values, invalid dates/symbols, duplicate symbol/date pairs, nonfinite or nonpositive prices, nonfinite/noninteger/negative volumes and inconsistent currencies. Sort by symbol then date. Return a snapshot containing the validated frame and SHA-256 of raw bytes. Read current bytes on UI reruns so file changes cannot silently reuse stale data.

## Pure analytics and charts

Keep calculations pure and shared by UI and MCP. Inputs include snapshot, symbol(s), inclusive start/end and approved metric names. Reject unsupported symbols, reversed/invalid dates, unknown metrics and empty selections. Preserve per-symbol effective dates and counts; do not silently align, forward-fill, infer missing dates or convert currencies.

- Consecutive simple return: `p[t] / p[t-1] - 1`.
- Period price change: `p[last] / p[first] - 1`, returned in percent.
- Rebasing: `p[t] / p[first] * 100` within the selected window.
- Moving average: full requested observation count, calculated within the selection.
- Drawdown: `p[t] / max(p[0:t]) - 1`; maximum drawdown is its minimum, in percent.
- Volatility: sample standard deviation of simple returns (`ddof=1`) times `sqrt(252)`, in percent. Explain the annualisation assumption.
- One observation cannot establish period change or maximum drawdown. Fewer than two returns cannot establish sample volatility. Return null and explicit warnings when unavailable, never misleading zero or NaN/Infinity.

Attach units, effective dates, observation counts, dataset identity and evidence identity to results. A hand fixture `100,110,99` must yield returns `+10%,-10%`, period change `-1%`, drawdown `[0,0,-10%]`, and volatility `sqrt(0.02)*sqrt(252)*100` percent. Distinguish price change from dividend-inclusive total return.

## Streamlit behaviour

Implement a wide dashboard titled BlueCrest Market Explorer, labelled synthetic/educational/unaffiliated. Sidebar: instrument multiselect defaulting to both symbols, bounded inclusive date range, moving-average slider 1–60 default 20. Handle incomplete/empty selections without exceptions. Invalid data produces a clear error and stops rendering.

Provide tabs **Market dashboard**, **Data quality & provenance**, and **Ask about this dataset**. Show three metrics per symbol, effective dates/counts, Plotly price and rebased comparison charts with moving averages, selected rows and CSV download. Explain unavailable metrics and missing-observation handling. Provenance shows validation status, SHA-256 identity, source, seed, currency and date coverage.

Investigation must use an explicit form submit; ordinary widget reruns never trigger a provider call. Default label: **Scripted demonstration — no LLM used.** Store answer with dataset identity, symbol selection and date range; changing these invalidates displayed evidence until another submit. A moving-average change may retain the answer because it does not change analytic scope. Show validated evidence and execution trace, not hidden model reasoning. Optional provider errors must not crash the dashboard.

`python -m market_explorer.startup` validates required data before any server opens and exits nonzero on failure. `--serve` validates then launches Streamlit on port 8501, headless. The app must also work via `streamlit run src/market_explorer/app.py`.

## MCP and bounded agent

Use the pinned SDK's real FastMCP stdio API. Reserve stdout for protocol and send logs to stderr. Market MCP binds a validated startup snapshot and exposes only `describe_dataset`, `calculate_metrics` and `compare_symbols`. Strictly reject extra fields and malformed requests, including generated top-level SDK wrappers. Calculation request allows symbol, ISO start/end and 1–3 metrics from `price_change`, `max_drawdown`, `volatility`; comparison accepts 1–8 symbols. Describe takes no arguments.

The agent validates question length 1–1000, proposal shape, allowlisted tool names, argument schemas, approved instruments and date bounds. It may narrow context but cannot expand it. Numerical evidence comes only from analytics tools. Reject model prose/numeric claims in proposals and reject mismatched dataset identity or missing evidence identity. Use a real MCP subprocess and initialize/discover/call/cleanly close it.

Provide a deterministic scripted provider: propose one comparison using approved context, then finish after evidence exists. It demonstrates orchestration without interpreting arbitrary language. An optional OpenAI provider is enabled only by trusted `MARKET_AGENT_MODE=live` and environment credentials. Do not issue a live call during build/testing. Use bounded SDK timeout, disabled automatic retry multiplication, bounded completion size and explicit client cleanup. Default loop limits: three provider requests, four tool calls, 8 seconds per call, 30 seconds overall including connection startup and cleanup, 32 KB tool results and 8 KB provider content. Finalization without evidence is rejected. Report status, counts, trace, provenance and mode explicitly.

Add a project `mcp.json` and document its client schema, working-directory requirements and trust/setup steps. Use locked local Python commands for the market server and useful bounded Python/Kubernetes project tools. Prefer the repository's diagnostic MCP over broad administrator Kubernetes servers. Do not add arbitrary execution tools merely because they are called Python tools. Pin any additional external server and verify its documented invocation/schema. Client registration is distinct from successful protocol invocation; do not claim one proves the other. Keep client-specific adapters explicit and avoid duplicate active registrations.

The development-only Python MCP exposes `python_environment()` for interpreter and selected package versions, and `run_python_check(check)` accepting only `lint`, `format`, `types`, `tests`, `startup`. Map these to fixed current-interpreter `-m` commands for Ruff lint, Ruff format check, mypy source checks, pytest and startup validation. Fix the working directory to the trusted repository, disable shell and stdin, impose a 60-second timeout with POSIX process-group cleanup of descendants, return at most 12 KB per output stream with truncation flags, and report nonzero/timeout results as failures. Reject extra arguments and execution on platforms without the required cleanup support. Temporary capture files need not have a disk quota; distinguish that from the returned-output cap. It executes trusted repository code with the process's privileges, so it is not a sandbox. Keep it outside the application container and the market agent allowlist.

Diagnostic MCP is development-only and opt-in. Require `DIAGNOSTIC_KUBECONFIG` for a dedicated restricted identity; no admin/default-kubeconfig fallback. Fix context to `kind-bluecrest-demo`, namespace `bluecrest`, deployment `market-explorer`. Expose deployment status, at most 20 relevant recent events (bounded best-effort sampling), and application pod logs only. Validate pod identifier and application label; bound logs to 1–200 lines and 16 KB, API requests to 5 seconds. Mark logs as untrusted content. Never expose secrets, exec, arbitrary namespaces, shell, paths or mutation.

## Local infrastructure

Create a multistage locked-dependency Docker image running non-root with baked synthetic data, read-only filesystem compatibility and writable `/tmp`. The app Pod must not mount a service-account API token. Provide CPU/memory requests and limits, bounded startup/readiness/liveness probes and a ClusterIP Service. Use one replica and explain in-process Streamlit/WebSocket/session state; replica scaling needs a separate state and affinity design.

Deployment script checks tools, explicitly creates/selects only kind `bluecrest-demo`, builds a unique image tag, loads that exact image into the named cluster and uses Helm with explicit context/namespace and bounded rollout waits. Verification includes actual Service reachability from a bounded test Pod, beyond checking YAML or rollout status.

Provide namespace-scoped read-only diagnostic RBAC, a script to generate its ignored local kubeconfig, and executable allowed/denied permission checks. Keep its identity out of app containers. Provide deliberate Pod replacement, broken rollout, rollback and invalid-data startup exercises. Optional NetworkPolicy defaults off; never claim enforcement until actual allowed/denied connectivity tests pass with an enforcing network provider. Include cleanup commands with explicit cluster/context names.

If CI is included, run locked Python checks and Helm validation with least permissions and reviewed action version pins. Keep local/container integration evidence distinct from remotely executed CI. No fabricated enterprise gate or successful placeholder.

## Acceptance and evidence

Write meaningful tests rather than mirroring implementation. Run at least:

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run python -m market_explorer.startup
```

Cover hand arithmetic, missing observations/short samples, invalid datasets, boundary rejection, hashes and stable sorting. Use actual subprocess MCP initialization, tool discovery, valid calls, invalid arguments, clean shutdown and diagnostic missing-credential rejection. Agent tests use deterministic scripted providers and test budgets, timeouts, scope, provenance and malicious/unsupported proposals without any paid calls.

Use Streamlit AppTest for initial rendering, six default metrics, filter and moving-average reruns, empty/incomplete selections, invalid-data handling, explicit-submit-only provider calls and stale-answer scoping. Include an actual scripted investigation through the real MCP path. Start a local headless server, verify `/_stcore/health` and the HTML root, and stop any server created only for testing. Distinguish HTTP shell responses from a fully rendered browser session. Where a local browser is available, verify chart rendering, controls and download; otherwise explicitly mark browser-only checks unverified.

If local container tooling works, lint/render Helm, build/run the image, deploy only to the named kind cluster and execute the Service/RBAC/failure checks. If tooling fails, record the exact failure and retain implemented-but-unverified status. Do not weaken or replace a failed gate with a no-op.

Document architecture/data contracts, actual tools used, bounded MCP setup, run/debug/cleanup commands, design tradeoffs and interview explanations. `REPORT.md` must identify implemented-and-verified, implemented-but-unverified, mocked and planned features, commands executed, real results and material limits. Do not invent timing, test counts, active MCP registrations, successful CI, browser evidence, cluster enforcement or live-model quality. `AI_USAGE.md` records actual assistance without implying unobserved tools/subscriptions were used.

Finish by fixing discovered defects, rerunning affected checks and giving a concise delivery summary with executed results and remaining limitations. Leave the repository reviewable and runnable with the committed data and no credentials.
