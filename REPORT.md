# Implementation and verification report

## Agent lifecycle documentation and production roadmap — 2026-12-17

### Delivered scope

This is a **documentation-only change** based on inspected source
`0da7a47e9c243eafe197785aff86e615e719f608`. Application code, Docker, Helm,
GitHub workflow configuration and runtime dependencies were not changed.
The new implementation request is `docs/AGENT_LIFECYCLE_REQUEST.md`; the operator
guide is `docs/LENS.md`; the enterprise TODOs are `docs/PRODUCTION_ROADMAP.md`.
Related README, architecture, inventory, evaluation, SDK, reviewer, Azure,
interview and evidence documents now link and explain the proposed extension.

The proposed work covers complete agent release identity, reviewed/scoped memory,
optional LLM judging, bounded offline hill climbing, a finite in-cluster SRE
investigation Job, Lens review and possible Foundry/SRE Agent integration.
None is promoted to implemented or executed status by this documentation update.

Source review identified concrete prerequisites: obtain a successful existing
Kubernetes acceptance on a supported container runtime; implement disclosure
controls before sending sensitive tool data to models; plan an explicitly
constrained model-egress path; and migrate report schema/CLI/gates/UI together.
Current bounded logs are not redacted logs. Existing version strings and the
reserved judge category do not establish full release management or a judge runner.

### Documentation verification actually performed

- Parsed all **15 staged Markdown documents**, checked fence closure and confirmed
  that existing document content was preserved. No structural errors were found.
- Resolved **126 local Markdown link targets** against staged documents and the
  pinned repository tree; zero missing targets. This was not a full external-link
  availability test.
- Ran `bash -n` on **25 shell example blocks**; all passed syntax checking. Their
  application, cluster and cloud commands were not executed in this session.
- Reviewed **four new Mermaid diagrams** for flow and trust boundaries, including
  explicit hard-failure rejection, optional judging and human approval/decline.
  Graphical rendering was not performed. An attempted parse with a bundled Mermaid
  module could not run in the available Node DOM environment; it is not recorded
  as a successful render or parse.
- An independent source/documentation review found no outstanding substantive
  defects after the diagram corrections. It separately checked local links,
  Lens commands/service naming and the cited official product distinctions.

No application regression suite, live Kubernetes acceptance, Lens GUI, hosted-model
evaluation or Azure deployment was run locally during this documentation review.
Publishing the branch and PR triggers configured GitHub Actions; their actual
status/results belong to that commit's checks and are not established by the
documentation checks above. Historical counts and environment blockers below
retain their original scope and source identity; they are not verification of
these proposed features.

Primary documentation was checked on 17 December 2026. Product status remains a
dated reference, not proof of tenant entitlement or a working integration.

## Reviewer Kubernetes and trading-team milestone — 2026-12-17

### Implemented

- `Makefile` exposes doctor, demo-up (app/full), demo-verify, demo-access and demo-down
  through one standard-library controller. Legacy deployment wrappers call it.
  Docker Engine24+/cgroupv2, kind0.31.0, kubectl1.35.0, Helm3.19.0, uv0.13.13 and
  Python3.12 are the documented reviewer toolchain. CLI bootstrap installs only
  workspace binaries after SHA256 checks.
- Dedicated kubeconfig, explicit context, repository marker, exact container IDs,
  APIUID and generated marker/creation labels prevent same-name adoption/deletion.
  Partial bootstrap checkpoints permit proven-owner recovery; dead-API/unproven
  cleanup fails closed. A lifecycle lock prevents overlapping up/down. Partial
  upgrades remain installing and cannot pass verification/access as the old profile.
- Same Helm chart for app/full/Azure. Streamlit restricted to tested replica1;
  CSV preflight precedes HTTP startup. Shutdown grace is30s; actual connection
  draining remains unverified. Full enables Calico, existing monitoring/gateway
  and two quota-constrained synthetic desk namespaces with distinct read Roles.
- Actual DNS/allowed/denied traffic and scoped identity gates are executable;
  policy existence is never accepted as proof of enforcement. Gateway remains
  read-only and Bluecrest-scoped; the desk selector is not an authorization boundary.
- Persistent operator prepare/break/collect/recover/cleanup actions guard disposable
  incident resources. Agent facts distinguish rollout failure from availability.
  Sanitized reports require endpoint, port-forward and actual ServiceHTTP proof;
  recovery needs current observedGeneration/newest revision readiness. No runtime
  agent receives mutation tools.
- Data gains exact date validation, deterministic convention metadata and injected
  UTC loadclock outside evidence hashes. Historical session date, loadtime and
  absent replay/freshness policy remain distinct. Input bytes are never repaired.
- Optional azd1.41.0/Bicep path reuses the application chart through one owned hook.
  Azure opt-in gates precede cloud commands. No chargeable provisioning ran.
- Default CI now contains a required ephemeral app-kind job; full monitoring/desks
  and incident exercise remain manual. Sanitized artefacts exclude kubeconfigs,
  ownership files, credentials, raw logs and unrestricted objects. No remote CI
  execution is claimed.

[Reviewer guide](docs/REVIEWER_ENVIRONMENT.md), [desks](docs/TRADING_TEAMS.md),
[incident](docs/INCIDENT_DEMO.md), [Azure](docs/AZURE.md), [data contract](docs/DATA_CONTRACT.md),
[architecture](docs/ARCHITECTURE.md) and [demo script](docs/DEMO.md) are the handover.

### Actual results and environment

- Full regression: **179 passed in34.04s**, zero skips/failures, two existing
  upstream deprecation warnings. Earlier iterative175/178 runs are superseded.
- The required category gate passed: **23/23 offline cases** (9 deterministic,
  4 integration,10 scripted), evaluated from clean source
  `a2ef80f3055d444134b070c922632f32f892e2bb`. Saved reports retain that SHA
  after documentation commits; local current reports are regenerated separately.
- Independent reviews reran **9 lifecycle tests** and **9 incident tests**. The
  final full suite also covers lock, dirty-source and wrong-token denials.
- Ruff/importsort/format passed (**103 files**); mypy passed (**29 modules**);
  startup validated **520 observations**. YAML/actionlint/Bash syntax passed.
- Strict rendered validation: eight base feature combinations (**64 resources**),
  reviewer-full (**28**) and Azure-app (**4**), all valid with zero schema skips.
  Values and missing-CRD controls reject invalid inputs. This does not validate
  every external monitoring/Calico CRD or establish installation.
- promtool: **5 rules** accepted, rule tests passed, **8 actual decoded dashboard
  expressions** parsed. Three new diagrams rendered with MermaidCLI12.2.0;
  the sequence diagram's initial semicolon parse error was corrected and rerendered.
  All **12 SVGs** parsed and local documentation links passed.
- Browser smoke on restarted localhost8501 passed charts, slider, zoom/legend,
  CSV, provenance, real scripted MCP, filters, six-page navigation and narrow
  layout with no JS page errors. Captures: `.local/ui-reviewer-final`. Local
  standalone metrics use19100 to avoid collisions with concurrent test processes.
- Azure: actual azd binary1.41.0 version and exact-tag schema passed; Bicep0.50.24
  compiled without warnings; opt-in guards failed closed before cloud calls.
  No login/provision/build/pull/AKS success is claimed.

Measured blocked machine: macOS26.7.3 x86_64, **8 host CPUs,16GiB host RAM**, about
**461GiB free host disk** at doctor time (not VM capacity). Python3.12.10 and all
pinned local CLIs were measured; browser available. Docker CLI is a **Podman5.1.2
shim**, daemon unavailable; Docker-host CPU/memory/storage could not be measured.
Ports18501/18080/19090/13000/19093 were free; unrelated standalone Streamlit8501
was occupied. This is not a successful deployment baseline or minimum requirement.

Actual `make doctor`, `make demo-up`, `make demo-up PROFILE=full`, `make demo-verify`,
`make demo-access` and `make demo-down` each returned **make exit2** (recipe exit1):
setup stopped at prerequisites without creating a cluster; verify/access refused
missing ownership; down could not enumerate kind without the runtime. There is
no passing install/teardown to report. `.local/reviewer/make-results.json` and
`.local/demo/doctor.json` preserve actual failure evidence. A sanitized version is
[committed for review](docs/evidence/reviewer-runtime-blocker.json). No unrelated context
or existing cluster was adopted/deleted.

Exact commands executed include:
```sh
bash scripts/install-demo-tools.sh
make doctor
make demo-up
make demo-up PROFILE=full
make demo-verify
make demo-access
make demo-down
uv run pytest --junitxml=.local/reviewer/full-suite.xml
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run python -m market_explorer.startup
uv run yamllint --strict .yamllint .github infra azure.yaml
.local/bin/actionlint -shellcheck= -pyflakes=
bash -n scripts/*.sh
bash scripts/validate-platform.sh
.local/bin/promtool check rules infra/monitoring/alerts.json
.local/bin/promtool test rules infra/monitoring/rules.test.yaml
uv run python infra/monitoring/verify-static.py
uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --browser-executable "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --expect-unavailable --screenshots .local/ui-reviewer-final
```

### Unverified limits

Live kind app/full startup times, RBAC/Calico enforcement, scrape arrival, full
incident/recovery, SIGTERM draining and Azure deployment remain unverified. No
minimum hardware, production availability, tenant security or model-quality score
is invented. No replay/batch was added while core live acceptance is blocked.
Local reports, images, binaries, secrets and kubeconfigs survive demo-down; guides
explain inspection/deletion. No paid model call, Azure resource, remote workflow,
push, public publishing or company-cluster access occurred. Historical sections
below retain their original counts and blockers.


## Architecture and engineering review — 2026-12-17

### Actual pattern and changes

The finished application uses deterministic page routing into bounded market-data
and operations specialists. Default decisions are scripted and labelled; optional
live modes use genuine model-driven tool loops. There is no deployed manager or
conversation handoff. Shared child-budget support is an executable composition
contract, not evidence of a deployed coordinator. Development coordinator, workers
and independent reviewer are separate roles, documented in AI_USAGE.md.

The review preserved shared pure analytics, market-service caching, strict MCP
registries and the HTTP gateway identity boundary. It corrected these concrete
issues rather than introducing a new framework:

- Finite CSV values could overflow ratios/variance into inf/NaN and successful
  evidence. Derived values now fail explicitly before evidence; chart transforms
  reject overflow and the UI shows a visible warning. Warmup gaps stay missing.
- A failed replacement investigation could render an earlier success. Both
  screens clear their saved answer before new execution; regressions demonstrate
  success followed by failure and verify the earlier answer disappears.
- Chart/sidebar price labels assumed GBP for any valid currency. They now use
  the validated CSV currency, with a USD fixture.
- Thirteen tracked bytecode files made routine execution dirty. They were removed
  and remain ignored. Ruff I rules, workspace editor settings and EditorConfig
  establish consistent explicit formatting with no unsafe fixes on save.
- YAML/workflow-aware checks were absent and Helm skipped missing schemas. CI now
  requires yamllint/actionlint and all eight strict application-profile renders,
  with chart values schema and a vendored ServiceMonitor schema.

[Implementation audit](docs/ARCHITECTURE_AUDIT.md) gives claim/status/code/evidence
mapping. [ADRs](docs/decisions/README.md) record alternatives, costs and revisit
conditions; [standards](docs/ENGINEERING_STANDARDS.md) give exact commands and limits.
The existing eight diagrams were retained and a CSV ingestion diagram was added
and actually rendered. [Speaker notes](docs/INTERVIEW_DEFENCE.md) explain the choices.

### Executed verification

- Focused regressions: **28 passed in 11.80s**; independent reviewer separately
  ran the initial 26 fix regressions (**26 passed in 12.80s**) and inspected that
  assertions and permission boundaries were preserved.
- Ruff lint/import order and format: passed, **94 files** already formatted.
  mypy: passed, **29 modules**. Startup: **520 observations**, no model credentials.
- yamllint1.38.0 and actionlint1.7.12: passed. Duplicate-key YAML and missing-workflow
  prerequisite negative controls both failed with exit **1**. actionlint explicitly
  disables optional ShellCheck/Pyflakes subprocesses; Bash script syntax passed.
- Helm3.19.0 and kubeconform0.7.0: **8 profiles, 64 valid resources, zero schema
  skips/errors** against Kubernetes1.35.0, including application ServiceMonitor.
  Invalid replicas, missing CRD capability and malformed ServiceMonitor negative
  controls were rejected. These are renders, not installations.
- External monitoring chart96.5.0 rendered; its complete CRD catalogue is not
  schema-validated. promtool accepted **5 alert rules**, rule tests passed and
  **8 decoded dashboard expressions** parsed.
- Nine SVGs parsed; the new CSV diagram rendered with Mermaid CLI12.2.0.

Final full regression: **154 passed in 58.53s**, zero failures/skips, two retained
upstream deprecation warnings. All **23 required offline cases** passed (9
reference deterministic, 4 integration, 10 scripted); required-report gate passed
against clean source **c74aad07c32a072383ff9c3d942de59e5968a51e**. Versioned examples under
evals/reports carry that actual SHA; subsequent documentation commits make them
historical, not evidence automatically reassigned to the current commit. Current
local reports are regenerated separately after the final documentation commit.

Final browser smoke passed charts, slider, legend/zoom, CSV download, provenance,
real scripted MCP, filter scoping, six-page navigation and 390px layout, with no
JavaScript page errors. The restarted app uses current source, explicit scripted
modes and unavailable monitoring; no provider credentials are needed. Captures
are in .local/ui-architecture-audit and docs/screenshots. The initial concurrent
pytest/browser capture showed a temporary metrics-port conflict; a repeat after
pytest exited passed again and confirmed the app bound port9100. Final captures
use that restored state. Local UI remains running
at http://localhost:8501.

Exact final commands (workspace .local/bin contains the documented pinned tools):
```sh
uv sync --locked
uv run pytest --junitxml=.local/audit/full-suite.xml
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run python -m market_explorer.startup
uv run yamllint --strict .yamllint .github infra
.local/bin/actionlint -shellcheck= -pyflakes=
bash scripts/validate-platform.sh
.local/bin/helm template bluecrest-monitoring .local/charts/kube-prometheus-stack -n monitoring -f infra/monitoring/values.yaml > .local/platform-validation/monitoring-stack.yaml
.local/bin/promtool check rules infra/monitoring/alerts.json
.local/bin/promtool test rules infra/monitoring/rules.test.yaml
uv run python infra/monitoring/verify-static.py
bash -n scripts/*.sh
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --browser-executable "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --expect-unavailable --screenshots .local/ui-architecture-audit
```
The macOS editable-install hidden-flag repair remained workspace-only. All nine
SVGs, local documentation links and git diff whitespace checks passed. The earlier
architecture milestone reports below are historical, including their counts.

### Remaining limits

Current environment check: `kind` unavailable; `docker info` exited **125**, unable
to connect to the Podman socket. No live installation, target discovery, sample
arrival, effective RBAC, policy enforcement or incident recovery is claimed.
No paid live-model call, LLM judge, controlled development benchmark, remote CI,
push, public publishing or company-cluster access occurred. The external monitoring
chart schema gap, permissive third-party typing and optional shell lint exclusions
are explicit. Historic evidence below retains its original source identity/counts.


## Evaluation, SDK and architecture milestone — 2026-12-17

### Implemented and verified

The existing market dashboard/branding, Kubernetes profile, monitoring/gateway and
separate market/operations capabilities are preserved. The supported OpenAI Python
SDK is pinned to **2.54.0**; existing application-owned orchestration remains the
single approach. No Agents SDK Runner, handoff, arithmetic/query/authorization LLM
agent or new runtime coordinator was introduced.

- `budget.py` implements shared concurrency-safe model/tool/retry/deadline/context/
  result/output/token limits. Charges precede activity, child scopes only narrow,
  cancellation cleans active work, and production-loop tests cover joint child
  exhaustion, forbidden scope, repeated calls, timeout and cancellation.
- `result_models.py` validates required identity/period/status/evidence headers,
  actual evidence hashes/references, scope, deterministic facts and unsupported
  prose/claims. A schema alone is not arithmetic truth; independent hand fixtures
  and percentage invariants remain mandatory. Failed child evidence cannot become
  completed incident output.
- `provider.py` uses actual AsyncOpenAI APIs with retries deliberately disabled,
  even for supplied clients. Controlled HTTP tests exercise SDK parsing, next-step
  evidence, usage, errors and cleanup. Optional SDK streaming consumes actual SSE
  completion/usage and closes on cancellation; progress exposes only approved
  lifecycle metadata. Default dashboard execution remains nonstreaming.
- Normalized strict scripted steps drive the production loops and must be consumed;
  unexpected extra calls fail. Real MCP/Uvicorn subprocess tests remain. Trusted
  Snapshot source provenance ensures parent/market MCP use identical fixture bytes,
  without accepting a model-selected path. CSV reads now also cap bytes read.
- Sanitized execution records carry run/parent IDs, role/case/commit/configuration,
  approved tool arguments, evidence, actual call start/end/outcome, shared budget
  snapshots and termination. Build-provided commit identity works without Git.
  No hosted trace exporter or hidden reasoning is exported. Reported usage is
  complete/partial/unavailable; controlled SDK fixtures are not billed usage and
  missing cost remains null.
- One catalogue/required-ID manifest has **24 cases**: 9 deterministic, 4 integration,
  10 scripted and one separately selected live entry point. Reference questions are
  explicitly descriptive contract metadata, not live prompts. Positive completion
  cases prevent universal refusal from satisfying the scripted gate.
- Category reports emit JSON, Markdown, JUnit and persistent sanitized per-case
  evidence. Empty/duplicate/missing/failed/skipped/errored/invalid evidence fails;
  real process exits are preserved. Source identity before/after execution and
  case/prompt/tool/configuration versions prevent dirty or mismatched commit claims.
  Quality & Evals uses the same report validator as CLI and never runs a model or
  evaluation. Missing, historical, dirty or invalid evidence is explicit.
- CI retains static/tests/browser/manifests/rules and adds SDK/MCP, category jobs and
  an always-run prerequisite/report gate. Full kind and live-model workflows remain
  separately manual. Full integration uploads selected metadata rather than raw
  config, kubeconfigs, unrestricted diagnostics or environments. Seeded token/log
  strings in the artifact-hygiene fixture were absent from exported metadata.
- Agent inventory, function/script contracts, development rubrics, evidence index,
  strategy, walkthrough/interview notes and consolidated architecture are versioned.
  All eight Mermaid sources were actually rendered with pinned CLI 12.2.0 and
  installed Chrome; all eight rendered SVGs also passed XML parsing.

### Actual final verification

| Executed check | Result |
| --- | --- |
| `uv run pytest --junitxml=.local/evals/full-suite.xml` | **146 passed in 39.87 seconds**, zero skips/failures; two upstream deprecation warnings retained. |
| Deterministic reference report | **9 required, 9 executed, 9 passed**, zero failed/skipped/errored. |
| SDK/MCP integration reference report | **4 required, 4 executed, 4 passed**, zero failed/skipped/errored. |
| Scripted-agent reference report | **10 required, 10 executed, 10 passed**, zero failed/skipped/errored. |
| Required-report CLI gate with exact evaluated commit | Passed for all three offline categories. |
| Deliberately failed case control | Actual failing pytest subprocess exit **1** preserved; separately mutated synthetic gate-control report rejected with exit **1**. |
| Deliberately missing integration report control | CLI returned exit **1**, explicitly identifying the missing required report. |
| Ruff lint / format | Passed; final check reported 86 files formatted/already formatted. |
| mypy | Passed, no issues in 29 source modules. |
| Startup validation | Passed with 520 committed synthetic observations. |
| Browser | Markets interactions, real scripted MCP, six-page navigation including Quality, explicit unavailable/not-run states and 390px layout passed without JavaScript page errors. |
| Diagrams, shell, links and diff | Eight actual Mermaid renders/SVG parses; shell syntax and repository link/diff checks passed. |

Actual versioned category reports in `evals/reports/` identify evaluated source
commit **43df66238d017165f4537a6cd761581115a0c7ac** and a clean executable tree.
Their counts/configuration/case-set hashes are serialized and validated. Saved
examples intentionally become historical after subsequent evidence/documentation
commits; their commit fields are never rewritten to claim current coverage. Local
reports can be regenerated at `.local/evals/reports` for the current HEAD. The
representative 23-case catalogue does not replace all 146 regression invocations.
Sanitized regression JUnit is saved at `evals/reports/checks/full-suite.xml`.

The provenance gate also rejected an intermediate run with uncommitted nested
agent instructions; those changes were committed and all three categories rerun
from the clean source identified above. Missing-case JUnit emits an error instead
of an empty green suite. The Quality page and CLI share required-report validation.

Final browser command:
```sh
uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --browser-executable "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --expect-unavailable --screenshots .local/ui-quality-final
```
Actual captures are in `.local/ui-quality-final`; a versioned
[Quality & Evals capture](docs/screenshots/quality-evals.png) shows actual reports
at the evaluated commit, alongside the original logo and observed public navy.

The SDK tests use controlled HTTP/SSE and clearly normalized scripted decisions,
not actual model/billing responses. Optional live evaluation's guards, repetitions,
shared budget and same production/MCP path were tested through a controlled seam;
a scripted substitute fails its live outcome. **No live model evaluation, paid
request or LLM judge was executed**, and no live token/cost/quality score is claimed.
The live workflow requires explicit opt-in/default branch, a maintainer-configured
protected environment, credentials, clean source, a selected model and a defined
request/repetition budget. Its one fixed market case is not broad reliability proof.

### Development assessments and review

Task-specific existing diffs/commands and independent review are documented in
`docs/DEVELOPMENT_ASSESSMENTS.md`, with starting commits and concrete limitations.
Controlled application/platform/reviewer benchmark rubrics are defined but the
controlled benchmark was **not executed**; no invented performance percentage,
transcript, false-positive rate or seeded-defect recall is reported. Actual review
identified missing scope-before-call checks, contradictory final prose, partial
usage handling, output-size accounting, version/exit-code/report gaps, absence of a
positive scripted gate case and a wrongly named Prometheus-failure fixture. These
were corrected with executable regressions. Review is fallible evidence, not proof
of consistent ability on unrelated tasks.

An environment failure initially blocked workers: macOS UF_HIDDEN flags on the
editable `.pth` made Python skip the installed package. Diagnostic PYTHONPATH
runs were not final sign-off. Clearing hidden flags only inside the workspace
`.venv` after sync restored plain `uv run`; final full pytest/category runs used
ordinary installed-package imports. No global Python/editor/Codex configuration
was edited. Two retained warnings concern Starlette TestClient/httpx and Streamlit's
NumPy timedelta conversion; they were not suppressed to make a gate green.

### Unverified and unchanged limitations

No GitHub workflow was pushed, dispatched or executed remotely. No company or
production cluster was contacted. Docker/kind live collection, effective RBAC,
CNI enforcement and incident recovery retain the prior milestone's explicit
unverified status. This milestone tests controlled deployment decisions/exit codes,
not a successful live rollout. Fast offline CI does not imply full-kind acceptance.
Optional judge calibration/execution, controlled development benchmarks and broad
live-model quality remain unexecuted. Raw diagnostics/configuration can remain
local for debugging but are excluded from uploaded artifacts. Current user-facing
UI remains running on loopback port 8501.

Earlier sections below preserve historical milestones; their old counts and UI/
server/branding observations are not the current evaluation result.

## Branded observability milestone — 2026-12-17

### Implemented and verified locally

- Original validated synthetic CSV, pure analytics, market MCP and restricted market
  agent retained. The existing market agent gained no infrastructure tools.
- Public original 173×52 GIF retrieved locally, observed website navy/blue/white
  rechecked and documented in `docs/BRANDING.md`. Supported sidebar theme, local
  logo, central chart tokens and “Technical assessment prototype” subtitle.
- Markets/Kubernetes/Performance/Investigate/Architecture navigation, explicit data
  and provider sources, honest operational unavailable states, Pod readiness distinct
  from Running, pause/manual fragment refresh and submit-only investigations.
- Process-level Prometheus registry/listener, actual CSV/cached-calculation/agent/
  tool/gateway instrumentation and controlled labels. Actual metrics HTTP endpoint
  and registry lifecycle tested. Direct local endpoint inspection returned 520 rows
  and real load/run Counters; this was **not** a Prometheus-collected scrape claim.
- Authenticated gateway with one killable spawned worker, an eight-second operation
  deadline, bounded cleanup/body/output/log/list/query budgets, client closure,
  ownership UID chains, named PromQL and separate fetch/raw-source freshness.
- Separate strict operations MCP and scripted/live provider implementations. Tests
  include real stdio calls and actual local Uvicorn HTTP authentication/unavailable
  behaviour. Fixtures cover scope, NaN/stale/missing values, timezone offsets,
  process cleanup, untrusted data, matched memory/request comparisons and refusal
  to compare ambiguous/missing containers. No live model request was made.
- Pinned chart 96.5.0 local values, Operator/Prometheus/Grafana/Alertmanager,
  versioned dashboards, named metrics Services, CRD guard, selector configuration,
  gateway RBAC, five alert rules, guarded verification/incident/recovery scripts,
  deterministic browser CI and a manual full-profile kind/incident workflow.
- Focused project skills validated; monitoring skill independently forward-read
  against the actual unavailable-container environment. Optional official Microsoft
  Playwright MCP 0.0.87 initialized/discovered 25 tools, navigated the local app,
  waited for its rendered branded UI, captured an accessibility snapshot and
  resized to a narrow viewport. This proves direct protocol use, not native editor
  auto-registration. No global configuration was overwritten.

### Final executed checks

| Check | Actual result |
| --- | --- |
| `uv sync --locked` | Passed with resolved updated lockfile. |
| `uv run pytest` | **90 passed in 25.51 seconds**. |
| `uv run ruff check .` | All checks passed. |
| `uv run ruff format --check .` | 56 files already formatted. |
| `uv run mypy src` | No issues in 19 source files; third-party follow-imports limitation remains documented. |
| `uv run python -m market_explorer.startup` | Passed, 520 rows and original committed dataset identity. |
| Chrome deterministic browser script | Passed market charts/controls/zoom/legend/CSV/provenance/scripted MCP/filter scoping, all five pages, monitoring outages and genuine 390px Markets/chart layout; no page errors. |
| Helm 3.19.0 app and actual downloaded monitoring chart lint/render | Passed, including gateway/monitoring/optional-policy profile. Actual rendered Prometheus selectors, six-hour retention and one replica asserted. |
| kubeconform 0.7.0, Kubernetes 1.35 schema | 11 standard resources valid, zero invalid/errors; **one ServiceMonitor custom schema skipped**, not claimed validated. |
| promtool 3.17.0 rule syntax/timing | Five rules passed; versioned timing/healthy/absence/traffic fixture passed. |
| Actual decoded Grafana queries | Eight expressions parsed by promtool; raw nested JSON decoded before checking. |
| Actual scoped catalogue/freshness queries | All 24 generated PromQL expressions parsed by promtool using explicit test-owned Pod metadata; not live query/sample evaluation. |
| Shell syntax and skills | Shell syntax passed; three skill validators passed. |
| `git diff --check` | Passed. |

Browser command used the locked Playwright dependency and installed local Chrome:

```sh
MARKET_AGENT_MODE=scripted OPS_AGENT_MODE=scripted uv run streamlit run src/market_explorer/app.py --server.address=127.0.0.1 --server.port=8501 --server.headless=true --server.fileWatcherType=none --browser.gatherUsageStats=false
uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --browser-executable '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --expect-unavailable --screenshots .local/ui-delivery
```

Real copied captures are versioned under `docs/screenshots/`: desktop Markets,
unobstructed narrow Markets/chart, Kubernetes unavailable and Performance unavailable.
The local app is left running on loopback port 8501 for user inspection.

### Live acceptance still blocked, not a passing gate

`docker` is a Podman 5.1.2 wrapper. The existing VM is configured for four CPUs,
4 GiB RAM and 50 GiB disk on an eight-CPU/16 GiB host. A new `podman machine start`
reported success, but immediate inspection showed it stopped and the socket refused
connections. These are configuration observations, not measured stack resource use
or a tested minimum. `docker build -t bluecrest-market-explorer:observability-check .`
failed with exit **125**. `bash scripts/deploy-observability.sh` failed with exit
**127**, explicitly reporting missing `kind`. No VM reset, paid infrastructure,
company/production-cluster connection or deployment to another context occurred.

Accordingly, image build/run, actual full profile, generated live scrape config,
healthy discovered targets, actual Prometheus-collected changed application samples,
live CPU/memory, effective gateway RBAC, deployed rule discovery/state, controlled
incident observation/investigation/recovery and CNI enforcement are **unverified**.
Scripts require these real observations and fail rather than replacing them with
fixtures. The incident gateway-error exercise now requires a collected Counter
change and real successful recovery request. GitHub workflows are implemented,
pinned and unexecuted remotely; nothing was pushed or publicly published.

The default optional NetworkPolicy remains off and its enforcement unverified.
Therefore the default profile does **not** establish network blocking of app access
to raw Prometheus. Kubernetes credentials stay out of Streamlit, queries use the
gateway and a local bearer token, but this is not enterprise identity/tenant isolation.
Metric history and Grafana storage are ephemeral; persistent storage, Metrics Server,
HPA and enterprise controls remain outside verified scope. Notifications are local.

Priorities: restore a working local daemon/install kind, run the full scrape/RBAC/
incident gates, then validate a policy-capable CNI and real connectivity. Live-model
quality evaluation remains a separately credentialed opt-in; no paid calls are
needed for deterministic acceptance. Two unsuppressed upstream deprecation warnings
remain (Starlette TestClient/httpx and Streamlit's NumPy timedelta handling).

### Corrections made during verification

Independent review found lexical ISO-offset scope comparison, non-wall-clock source
timeouts, API-client cleanup gaps, alert scope/metric-label mismatches and insufficient
market before/after evidence. These were corrected with regressions. Dashboard
escaping concern was resolved by validating actual decoded deployed JSON and PromQL.
Visual inspection found white-on-white instrument chips and an obscuring mobile
sidebar; final browser tests check text contrast, actual Markets content, sidebar
collapse, chart bounds and no horizontal overflow. The original logo's transparent
white lettering now has a navy toolbar backing without changing the source GIF.

An initial integrated run failed because a gateway test tried to bind the same
metrics port as the AppTest/app process; the subprocess test now uses an isolated
ephemeral metrics port, and the full suite passed. Early exploratory MCP snapshot
asserted before Streamlit rendered; waiting for the actual title fixed the test.
A coordinator Helm rerun first used the wrong ignored chart directory; rerunning
against `.local/charts/kube-prometheus-stack` passed. None of these failures was
silently reported as a passing check. The preserved milestone request and actual
delegation/review/tool record are in AI_USAGE.md and docs/MILESTONE_REQUEST.md.

The earlier sections below are historical records of preceding milestones.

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
