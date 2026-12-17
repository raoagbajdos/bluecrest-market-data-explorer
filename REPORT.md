# Implementation and verification report

## UI preview follow-up — 2026-12-17

Started the dashboard in explicitly scripted mode on `127.0.0.1:8501`, opened
`http://localhost:8501` in the local browser and left it running for user inspection.
`uv run pytest tests/test_app.py` passed all six tests in 8.87 seconds. The Chrome
smoke script reran against port 8501 and passed health, both charts, slider,
zoom/legend interactions, CSV download, provenance, scripted MCP and filter checks
with no JavaScript page errors. A local preview screenshot is saved at
`.local/ui/dashboard.png` (ignored, not a committed asset).

Branding inspection found no company logo or configured Streamlit theme in the
application: the title and emoji use default Streamlit styling. Read-only inspection
of https://www.bluecrestcapital.com/ found its white-text logo image and a computed
body background of `rgb(36, 63, 116)` (`#243F74`) with white text. This observes the
public website, not a formal company brand guide. No logo or colour changes were
made during this test/preview request.

## Follow-up verification — 2026-12-17

Added portable `mcp.json` entries for the existing market analytics and restricted
Kubernetes diagnostic servers, a new bounded Python development server, and the
official public OpenAI documentation endpoint. `docs/MCP_SETUP.md` explains native
client import, repository-root launch, optional restricted credentials and trust.
No active client registration is claimed. Actual SDK smoke calls using commands
read directly from `mcp.json` initialized and discovered all three local servers:
market description and Python startup checks passed; Kubernetes deployment status
rejected the absent restricted credential file as expected. This establishes
configuration launch/protocol behaviour, not live Kubernetes access. The remote
documentation endpoint's invocation remains unverified.

Added self-contained `instructions.md` for functional one-shot recreation, README
entry points, and ignore rules for local credentials, client copies and caches.
The checkout does not contain the `.codex` role/config files described in the
original implementation record below; setup documentation now states that limit
and provides explicit TOML examples instead of linking to absent files.

Four additional Streamlit AppTest cases cover selected-symbol/date metrics and
rows, empty selections/windows, a real scripted investigation through MCP with
rerun persistence, and provider-error isolation. Independent review found no
application correctness issue in these paths. An initial cold AppTest run timed
out in the existing initial-render case; the unchanged focused rerun passed all
six UI tests in 8.16 seconds, and the complete suite subsequently passed 42 tests
in 22.66 seconds. Final results after the development-tool timeout correction are
recorded below.

A real local headless Streamlit server on `127.0.0.1:18501` and Chrome driven by
Playwright passed `scripts/browser-smoke.py`: health endpoint, six initial metrics,
both Plotly charts, moving-average widget updates, zoom range changes, legend
toggle state, 520-row CSV download with both symbols, provenance tab, completed
scripted MCP investigation/evidence/trace, and stale-evidence handling after
removing an instrument. No JavaScript page errors were observed. The first script
attempt used an outdated anchor selector for a Plotly button; it was corrected to
the actual accessible button and rerun successfully. No application change was
needed. This is a Chrome smoke test, not cross-browser or exhaustive UI coverage.
The temporary browser context and test server were stopped.

Executed browser commands (Playwright was temporary tooling; `uv.lock` unchanged):

```sh
uv run streamlit run src/market_explorer/app.py --server.address=127.0.0.1 --server.port=18501 --server.headless=true --browser.gatherUsageStats=false
uv run --with playwright python scripts/browser-smoke.py --browser-executable '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
```

Independent review identified that the first Python development check deadline
terminated only its direct process, potentially leaving pytest's MCP descendants
running. The follow-up implementation uses POSIX process-group cleanup and rejects
unsupported execution platforms; returned output is capped, while temporary capture
files have no disk quota. The tools execute trusted repository code and are not a
sandbox. They remain outside the market agent's allowlist. No live model calls,
cluster deployment, RBAC enforcement check, container build, remote CI, push or
publishing was performed in this follow-up. Historical infrastructure limitations
below remain unverified.

Final executed checks after the process-group correction:

| Command/check | Result |
| --- | --- |
| `uv sync --locked` | Passed; existing lockfile unchanged. |
| `uv run pytest` | **44 passed in 18.01 seconds**, including six AppTest cases and ten Python development MCP tests. |
| `uv run ruff check .` | All checks passed. |
| `uv run ruff format --check .` | 34 files already formatted. |
| `uv run mypy src` | Success, no issues in ten source files. |
| `uv run python -m market_explorer.startup` | Passed; 520 rows validated with the committed dataset SHA-256. |
| Playwright/Chrome smoke script above | Passed all exercised interactions; no JavaScript page errors. |
| `git diff --check` | Passed. |

The remaining sections preserve the original implementation record; their earlier
test counts, tool-registration observations and server availability are historical.

## Implemented and verified locally
- Python 3.12.10 project with uv 0.13.13 and genuinely resolved uv.lock. MCP is pinned to supported maintenance version 1.30.0; Streamlit 1.68.0, Plotly 6.9.0 and OpenAI SDK 2.54.0 are locked.
- Seeded synthetic CSV: 520 rows, SHA-256 `d0635b50b99eeb6f448d0c349e763569ca5bb1215eb24c11f82e55931505b7bc`. Shared bounded validation, intentional sorting and explicit GBP pounds.
- Shared deterministic calculations, hand arithmetic, unavailable metrics and malformed data rejection.
- Streamlit dashboard with Plotly charts, rebased comparison, moving averages, metrics, provenance, selected observations/download, agent form, evidence and trace. AppTest verifies rendering and paid-call rerun boundaries; browser chart interactions remain unverified.
- Market MCP real SDK subprocess initialise, discovery, valid metrics call, errors and clean shutdown. Diagnostic subprocess discovery, missing-credential rejection and path/log boundaries. Scripted investigation completed with one tool call and two provider requests.
- Agent allowlist, strict arguments, approved context, call/output/time budgets, unsupported prose/numeric-claim rejection, evidence provenance checks and tool errors. Independent review found deadline excluding connection startup and provider cleanup gaps; fixes included outer timeout and client lifecycle handling.
- Ruff lint/format passed. Helm 3.19.0 lint and rendering (including optional policy) passed. Shell syntax checks passed.
- Local startup read/validated the CSV before serving; observed CSV load 38.96 ms on this machine with concurrent checks. This is one measurement, not a performance benchmark or SLO. HTTP GET /_stcore/health returned `ok`; GET / returned the Streamlit HTML shell.

## Implemented but not verified end to end
Docker multi-stage non-root image, Helm chart, isolated kind path, actual Service test Pod, restricted diagnostic identity/credential generator, allowed/denied permission assertions and local failure exercises. Docker CLI is a Podman 5.1.2 wrapper. Initial connection failed; the existing VM reported startup success then immediately stopped. Docker build exited 125 and kind could not connect to the socket. No image build, cluster rollout, effective RBAC, Pod replacement, broken rollout, explicit rollback or startup-failure Pod is claimed as executed successfully.

CI workflows are written with remotely resolved action SHA pins, least-privilege permissions and push-only container integration; not executed remotely. Nothing has been pushed or submitted. A private GitHub repository was created and configured as origin: https://github.com/raoagbajdos/bluecrest-market-data-explorer .

Codex project roles/config and six skills are implemented. `codex mcp list` reported no configured servers in this session; project trust/loading needs confirmation in the standalone client. SDK protocol tests prove actual tools separately. No installed coding-assistant subscription/model identifier is inferred.

Live OpenAI mode is implemented but unverified. No live request was made. Optional policy enforcement/allowed-denied connectivity is unverified; YAML acceptance does not prove enforcement. kind default networking must be checked before enabling the profile. Diagnostic events are a bounded best-effort sample.

## Mocked and planned
Scripted agent is explicitly labelled “Scripted demonstration — no LLM used.” It demonstrates orchestration and does not evaluate natural-language model quality. No mock enterprise gate is reported as successful. Enterprise integrations, HPA, monitoring stack, production auth and real market feeds remain planned.

## Executed commands and next checks
`uv sync`, `uv lock`, generator, startup, Ruff, pytest, mypy, Helm lint/template, bash syntax, real SDK smoke calls, HTTP curl and attempted Docker/kind commands were executed. Initial editable installation failed until Hatch package discovery was configured. Initial AppTest relative-path failure was corrected for the installed Streamlit version and rechecked. Actual final Python check results are appended below.

After restoring the container daemon:
```sh
PATH="$PWD/.local/bin:$PATH" scripts/deploy-local.sh
PATH="$PWD/.local/bin:$PATH" scripts/diagnostic-identity.sh
PATH="$PWD/.local/bin:$PATH" scripts/failure-exercises.sh
```
Then verify optional NetworkPolicy with a policy-capable network provider and actual allowed/denied Pods, inspect active Codex MCP registrations after trust, and perform browser chart checks. Live answer-quality evaluation requires separately approved API credentials. Do not use any other existing Kubernetes context.

Final pytest rerun: **30 passed in 9.22 seconds**. Final Ruff lint and formatting: all checks passed, 36 files formatted. Effective remote visibility confirmed PRIVATE. Earlier mypy found inference/content-union issues; these were corrected rather than ignored. A concurrent-cache mypy internal error prompted a fresh nonincremental run. Source typing deliberately skips following third-party implementation imports (see AI_WORKFLOW for limitation).
Final fresh type check: `uv run mypy --no-incremental src` succeeded, no issues in 9 source files. After the schema-registry typing correction, the real MCP subprocess regression reran: 1 passed in 2.68 seconds. Local Streamlit server remains available on port 8501 for inspection. Five coherent implementation commits plus this verification record were made locally; no push occurred.
