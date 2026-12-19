# Submission readiness review — 19 December 2026

Reviewed GitHub `main` at `d633f6c2f641e79fc3a1f425f6a2422c6c434e37`.
All 486 tracked files were retrieved or matched to their Git blob hashes before
this review. The changes from this review are documentation only: application,
agent release, container, Helm, Terraform and workflow implementation bytes are
unchanged. The remaining feature branch is an ancestor of this reviewed main,
not a source of unmerged feature commits.

## Current acceptance and the remaining blocker

[Checks run 50295164001](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50295164001)
evaluated that exact main revision. **Nine jobs passed and four failed**. The
Python suite passed **610 tests**, with five warnings; Black, Ruff, mypy, browser
smoke, YAML/workflow checks, Helm/schema/monitoring checks, source security and
actual app-profile kind deployment/cleanup passed. The SDK/MCP job passed 70
tests already included in the full suite. Offline catalogue reports passed
12 deterministic, 10 integration and 11 scripted-agent cases; these are not
additional independent Python test totals.

The three Azure matrix jobs each retained **83 passing, 14 failing, zero skipped
Checkov checks**. They scan the same infrastructure directory, so this is 14
unresolved findings repeated across environments, not 42 distinct findings.
`required-results` failed its prerequisite check, and the subsequent aggregate
evaluation-gate command was skipped. **The overall Checks run is failed.**
The findings remain visible in [the Azure guide](docs/AZURE.md); no scan exclusion,
required gate or infrastructure setting was changed to make the result green.

The original assignment's CSV dashboard, Docker and no-cost Kubernetes path have
working acceptance evidence. Optional Azure is not production accepted. The
successful [full observability run 50292379911](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50292379911)
at `edd00d572d1368c5860e180e0584d78dc3be95fc` covers monitoring, desk
RBAC/network boundaries, the bounded investigation Job, failed-rollout alerting,
human-controlled recovery and cleanup. No application or infrastructure source
changed between that revision and the reviewed main. This remains evidence for
its recorded revision, not a new full-cluster run on the review host.

## Fresh local checks in this review

- `uv sync --locked --no-editable`: passed with Python 3.12.16 and the committed
  dependency lock; no dependency or lockfile changes.
- Black: all 103 Python files unchanged; Ruff and strict YAML lint: passed;
  mypy: no issues in 39 source files.
- Focused regression command below: **105 passed, three deprecation warnings**
  in 16.19 seconds. This overlaps the 610-test CI suite; do not add the totals.
- CSV startup preflight: 520 validated rows, exit 0. The documented `--serve`
  entry point returned HTTP 200 / `ok` at `/_stcore/health`, and its process group
  was terminated after verification. This health check does not replace the
  rendered browser smoke already recorded in CI.
- `bash -n` passed for all 18 shell scripts.
- The four corrected guides have balanced code fences, no trailing whitespace,
  valid relative links/checked heading anchors, and all five forwarding ports
  match the controller's actual `ACCESS` mapping.

```sh
uv run --locked --no-editable pytest -q \
  tests/test_analytics.py tests/test_dataset_metadata.py tests/test_app.py \
  tests/test_mcp.py tests/test_ops.py tests/test_provider_sdk.py
```

The review host has no Docker CLI or local Docker socket; no cluster was started
here. No Azure resources, paid model calls, reviewer invitations or submission
were made. The repository is private; reviewer access must be arranged through
the agreed recruitment route before sending a repository link.

## Reviewer documentation corrections

Corrected the older demo's forwarding ports, cleanup command, incident exercise
name and the need to stop owned forwards before verification. Clarified the
structured `csv_validated` startup event, current Calico enforcement evidence,
the historical architecture audit, and the current Black/Ruff responsibilities.
Optional live agents choose approved tool calls from released task intent and
structured context; Python constructs final conclusions. The docs no longer
claim unrestricted natural-language interpretation or passing Azure acceptance.

---

# Verification and readability review — 18 December 2026

## Fresh CI for the annotated source

[Checks run 50292379849](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50292379849)
evaluated `edd00d572d1368c5860e180e0584d78dc3be95fc`. The full locked Python
suite passed again: **610 passed, 5 warnings in 42.64 seconds**. Black, Ruff,
mypy, rendered browser smoke, the 70-test overlapping SDK/MCP subset, all three
offline evaluation categories, YAML/workflow validation, manifests/rules, source
security and actual app-profile kind deployment/cleanup passed. Overall Checks
still **failed**: the Azure scan retained **83 passed, 14 failed, 0 skipped**,
all three Azure static jobs failed, and required-results correctly failed.

[Full observability run 50292379911](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50292379911)
**passed** on the same annotation commit. The actual full-profile acceptance
reported rollout, Service routing, browser/real MCP, monitoring and desk
RBAC/network checks passed. The bounded investigation Job, controlled failed
rollout, firing alert, recovery, resolved alert and ownership-checked teardown
also passed. Sanitized evidence was uploaded as artifact `17225336054`. The
intentional rollout failure inside the incident demonstration is an exercised
negative case, not an overall workflow failure.

### Small CI corrections and the remaining-work prompt

The follow-up fixes shell syntax coverage: `bash -n scripts/*.sh` parses only the
first expanded script, so the workflow now checks each file explicitly. A local
negative control proved that an invalid second script is missed by the old
invocation and rejected by the new loop with exit 2.

The manifests job now reuses the existing checksum-verifying Helm/promtool
bootstrap and verifies kubeconform 0.7.0 before extracting it. Its pinned archive
SHA256 was checked against the maintainer's published
[CHECKSUMS](https://github.com/yannh/kubeconform/releases/download/v0.7.0/CHECKSUMS)
and a freshly downloaded 7,491,807-byte archive. Edited workflow YAML and its Bash
blocks parse successfully. The corrected `manifests-rules` job then passed in
[Checks run 50294165353](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50294165353)
on `af7a4a51bb3a1b2c65a9b3a81490287a1bb87878`, including checksum verification,
Helm/schema/rule checks and the per-file Bash syntax loop. This follow-up changes
CI and documentation only; application and infrastructure source remain the
versions exercised by the successful full observability run. Its Python/browser
job also passed the complete 610-test suite again; the source security,
YAML/workflow, SDK/MCP and three offline evaluation-category jobs passed. The
Azure scan again retained 83 passing and 14 failing checks. Actual app-profile
kind acceptance and teardown passed as well. The completed Checks workflow is
therefore still **failed overall** because its three Azure static jobs failed;
required-results failed and its aggregate evaluation gate was skipped. No
failed or skipped required gate is presented as a successful acceptance.

[VERIFICATION_HANDOFF.md](docs/VERIFICATION_HANDOFF.md) contains the reviewed
Codex prompt for reconciling local source, running existing checks and finishing
Azure, Automatic, kagent, provider and Lens acceptance where prerequisites exist.
It lists all 14 retained scanner findings and avoids duplicate deployment paths.


This section records a bounded comments/docstrings pass against GitHub `main`
`138e41dc3a4b996f3c5d92872c7cb17f165ece56`. Later sections retain historical results.
No cloud or live-model acceptance is inferred from static checks.

## Evidence available before the annotation commit

- [Checks run 50284859775](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50284859775)
  evaluated `138e41d`: 610 Python tests, browser smoke, SDK/MCP, the three offline
  evaluation categories and actual app-profile kind acceptance passed. The focused
  SDK/MCP job's 70 tests overlap the full suite; they are not 70 additional tests.
- That run is **failed overall**. The Azure security scan reported 83 passed and
  14 failed Checkov checks. All three Azure static jobs and `required-results`
  failed; the aggregate evaluation gate was skipped. Passing component jobs do
  not make the whole pipeline green.
- [Full observability run 50153032991](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50153032991)
  passed at `ddac79e6edbf33c96fc53539d705cebfa7062b27`: deployment, Service traffic,
  browser/MCP, monitoring, desk RBAC/network checks, bounded investigation and
  incident/alert recovery. The comparison to `138e41d` contains documentation and
  instruction changes only. This remains evidence for its recorded revision.
- The visible remote tree does not contain the newly described AKS Automatic or
  kagent implementations. If present in another checkout, reconcile that source
  before testing it. The custom investigation Job is not kagent. Standard AKS/ACR
  live acceptance and Lens desktop acceptance remain unexecuted. Komodor,
  Foundry and Azure SRE Agent remain roadmap options.

## Executed annotation checks

Added targeted explanations to six Python files, five Bash wrappers and six YAML
files. Comments cover contracts, CSV provenance, calculation assumptions,
Streamlit reruns, lifecycle ownership, reviewed Azure plans, probes, scoped
identities and network-policy limitations. Existing release-hashed agent modules
were not changed, so historical release manifests remain intact.

- Black 26.12.0: all six edited Python files pass.
- Ruff 0.17.7: all six edited Python files pass.
- Python compilation and executable AST comparison, excluding genuine docstrings:
  all six pass. This is a no-behaviour-change check, not a runtime acceptance test.
- `bash -n`: all five edited wrappers pass.
- YAML lint 1.38.0: the edited YAML selection passes with the repository's
  configuration; raw Helm templates remain subject to the separate render gate.
- Non-comment text equality: all 11 edited Bash/YAML files pass against the
  source snapshot; commands, Helm directives and YAML values remain unchanged.
- `tests/test_analytics.py` and `tests/test_dataset_metadata.py`: **23 passed**,
  one environment/plugin deprecation warning. This local subset used Python
  3.12.16, NumPy 2.3.5 and pandas 2.2.3 from the available runtime, so it is not
  represented as a fresh locked-environment full-suite run.
- Actual CSV startup preflight: 520 rows accepted, exit 0. A negative-price CSV
  was rejected, exit 1. No Streamlit server was started by these preflights.

The review host has no Docker daemon, Azure CLI or Lens desktop. Local cluster
execution was performed by the linked GitHub Actions runners, not this host.
Cloud and Lens acceptance remain unexecuted. The completed revision-specific CI
results, including failures and skipped gates, are recorded above. This final
results update changes documentation only; it does not relabel earlier evidence
with the results-update commit's SHA.

---

# Azure MCP, isolated environments and overnight SRE

Current implementation uses agent patch release **2.0.3**, v3 tool/result/evaluation
contracts and v2 disclosure/memory policies. Historical1.0.0/1.0.1/2.0.0 assets are
preserved. The complete [request](docs/AZURE_SRE_REQUEST.md),
[baseline](docs/evidence/azure-sre/baseline.json),
[release/check results](docs/evidence/azure-sre/patch-release-2.0.3.json) and
[retained security findings](docs/evidence/azure-sre/security-and-release.json)
separate the baseline, implementation and executed acceptance.

Executed current local validation: **610 full-suite tests passed**, including 22
new alert-transition predicate/transport tests, plus 45 focused
worker/tool/metrics checks and 43 package/render/worker checks for the image startup
change. All 33 required evaluation cases and the exact-commit gate passed on
`ac306ee52ef1b2bd6281269063254da4c5c920c5`. Actual MCP cancellation
increments the cancelled counter without an execution error; the Prometheus fixture
excludes denials, timeouts, budgets and cancellation from execution/dependency error
counts. All12gateway operations retain their own finite labels. Black, Ruff, mypy,
YAML/actionlint, Helm/kubeconform, promtool and installed-wheel checks pass.

Real market MCP, operations-MCP unavailable-source rendering and all3release
identities passed actual browser checks against2.0.3. Full desktop/narrow smoke
passed on 2.0.1; the current focused checks exercised real stdio MCP calls.
UI remains at
http://127.0.0.1:18509, with final screenshots under
`.local/evidence/overnight-ui-2.0.3/`.

Linux Checks on implementation commit1ea2ea9 passed Python/browser, SDK/MCP,
manifest/rule, all3evaluation categories and actual app-kind acceptance. That run's
aggregate correctly failed security:15Checkov findings and one Gitleaks false
positive in public Lens instruction prose. The latter received an exact immutable
location review/exclusion, and history/dependency rescans now pass. Those failures are historical. Current core acceptance on `ac306ee` passed;
the aggregate remains failed by the retained Azure security findings.

The da00b43 Linux app-kind path passed. Its full profile also passed deployment,
Service routing, browser/MCP, monitoring and desk RBAC/network checks. The five-read
worker completed with verified target, six scripted decisions, five tool calls and
a bound proposal. The surrounding network-control test then failed: its Pod moved
to monitoring but retained bluecrest's target ConfigMap mount. The
[retained evidence](docs/evidence/azure-sre/overnight-first-run.json) distinguishes
worker success from workflow failure. Patch2.0.2 strips all non-tmp control mounts,
records attempted failure stages and regression-tests the actual rendered control.
The later `ac306ee` full acceptance passed; this earlier failure remains recorded.

Local Docker/kind is still blocked by the unsupported Podman shim. Live Azure
provisioning/private networking/Entra/ACR/CNI/scrapes, Lens desktop, notifications
and paid model/judge calls remain unverified or disabled. Current Checkov3.4.15 reports
**83 passed, 14 failed, 0 skipped**, with no suppressions. Deployment readiness
is therefore blocked. No paid resources or models, real notifications or repairs
were executed. The optional CronJob is suspended and cannot remediate workloads.

Final core acceptance on implementation commit
`ac306ee52ef1b2bd6281269063254da4c5c920c5` passed the
[full Linux kind workflow](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50147627552).
The five-read worker completed in **6.266 seconds**, with five connected
observations, six scripted decisions, no retries and a verified target. All network
allow/deny assertions and cancellation cleanup passed. The human-authorized
synthetic incident was broken, investigated, recovered to generation 3 with one
ready replica/endpoint, verified through the Service dataplane, and cleaned up.
The owned cluster was then deleted. Image/package validation confirmed all three
2.0.3 release resources and commit provenance in the non-root image.
[Digest-verified artifact evidence](docs/evidence/azure-sre/final-core-acceptance.json)
records the observed image ID, release digests, report hashes and exact source.
This is scripted orchestration over real Kubernetes/MCP/Prometheus, not model grading.

[Checks](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50147627572)
passed Python/browser (588 tests), SDK/MCP, all 33 evaluation cases, source security,
manifest/rule validation and app-kind. The aggregate correctly failed all three
Azure profile jobs on the same 15 unresolved security findings. No live Azure
plan/apply or Lens desktop result is implied by the passing local-cloud-free core.
This report-only follow-up does not change evaluated executable or release bytes.

The subsequent offline Terraform review explicitly enables the supported ACR
zone flag for new environments. Formatting, provider validation and three targeted
provider-mocked environment plans passed. Checkov now reports **83 passed,
14 failed, no skips or parsing errors**; its exit remains 1. The
[retained finding register](docs/AZURE.md#retained-iac-findings-and-closure-requirements)
records the exact design/configuration dependency and acceptance criterion for
each remaining control. The [new scan evidence](docs/evidence/azure-sre/iac-zone-review.json)
preserves the original 82/15 results as history. AzureRM 4.78.0 can replace an
existing ACR when the flag changes, so an existing-registry migration needs explicit
saved-plan review and digest preservation. No cloud state was modified. Runtime
source, chart, image recipe and immutable 2.0.3 release resources remain unchanged
from the successful core acceptance above.

# Implementation and verification report

## Main consolidation, Black and reviewer comments — 2026-12-17

The owner explicitly requested merging the verified remote branches into `main`,
deleting merged branches, and working from main thereafter. The remote inventory
contained `main` at `4df764a` and one feature branch at `174ba42`. That feature branch
includes the owner's newer VS Code lifecycle implementation and the earlier
documentation/hardening work; the older staging snapshot was not used as its base.
All 396 source blobs and the canonical tree/commit were verified before editing.
Uncommitted or unpushed files on the owner's laptop are outside this remote inventory.

### Consolidation changes

- Black 26.12.0 is now the single Python formatter in project configuration,
  VS Code, Make and CI. Ruff remains the linter/import checker, with mypy for source
  types. The lock adds Black, platformdirs and pytokens without upgrading or
  removing any existing package version. CI's exact uv0.13.13 successfully checks
  and installs that lock in an isolated environment.
- All 85 tracked Python files pass Black. Comments explain data-release projection,
  evidence identities, scope checks, advisory memory, MCP contracts and release
  fingerprints. Helm/workflow comments explain API-token separation, permissions,
  readiness, bounded worker execution, network scope and evidence selection.
- The three current releases are `market-1.0.1`, `operations-1.0.1` and
  `judge-1.0.1`. New manifests bind the final commented/formatted implementation;
  all three 1.0.0 manifests remain byte-identical to the source baseline. Six new
  regressions cover archive mismatch, overwrite denial, isolated compatible
  proposals, invalid versions and incompatible schema rejection. Rollback still
  requires matching historical code/image; an old identifier is not a bypass.
- The Python and integration-catalogue jobs explicitly install pinned render-test
  tools. Tests prefer an explicit `HELM_BINARY`, then the workspace installation,
  instead of a hardcoded parent-directory path or an accidental runner version.
- Full local observability acceptance now runs for relevant PR/main changes and
  remains manually available. It verifies the actual worker, monitoring, RBAC,
  network denials, incident/recovery and cleanup. Ordinary jobs use scripted
  decisions and controlled provider transports, without paid model calls.
- README's stale planned-lifecycle table is replaced with implemented capabilities
  and genuinely optional platform work. Main-only workflow guidance, the original
  build brief, release guide, standards and production roadmap now agree.
  [kagent/Komodor options](docs/SRE_AGENT_PLATFORM_OPTIONS.md) records current
  requirements, conflicting kagent version guidance and the separate Komodo product.
  No external SRE platform, cloud resource or vendor account was installed.

### Executed local verification

`PATH="$PWD/.local/bin:$PATH" uv run --locked pytest -q` completed with **411 passed**,
0 failures/errors/skips and 3 upstream deprecation warnings in 50.78s. This includes
the actual installed-wheel, SDK controlled-transport, MCP subprocess and Helm-render
contracts. `black --check`, Ruff and mypy passed; mypy checked 35 source modules.
Strict yamllint passed for the configured workflow/infrastructure scope. The
checksum-verified local installer supplied kind0.31.0, kubectl1.35.0 and Helm3.19.0;
installing those CLIs is not a local cluster deployment.

An earlier focused run had four missing-Helm prerequisite failures and one SDK test
that accidentally initialized the host's SOCKS proxy. Providing the pinned Helm
binary and an explicit fail-on-use controlled transport fixed those causes; the
full 411-test run passed afterwards. No failing assertion was removed or converted
into a skip. An independent review found 19 formatting-only Python ASTs unchanged,
checked the intentional release/default/test changes and verified old manifest bytes.

These local results describe the consolidation candidate before publication.
Exact-source required and full-profile Actions must pass before the authorized
merge. Their final run identities, merge outcome and branch cleanup are recorded
on [PR1](https://github.com/raoagbajdos/bluecrest-market-data-explorer/pull/1), rather
than relabelling older evidence. Historical reports below retain their original
revisions. Azure provisioning, real judge calibration and Lens GUI acceptance
remain separate, unexecuted capabilities.

## Governed lifecycle implementation — 2026-12-17

Work is isolated on `feat/agent-lifecycle-and-enterprise-roadmap` under
`.local/worktrees/agent-lifecycle`; the original main worktree/UI was preserved.
The reviewed request from draft PR1 was merged with the newer executable baseline.

**Verified executable revision: `1bea41099c414e99fd39f70edf4cecefe2e4110e`.**
[Required CI](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50095181293)
passed all11 jobs and405 tests; [full CI](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50095179621)
passed actual monitoring, worker/network/cancellation, incident/rollback and owned
cleanup. [Machine-readable evidence](docs/evidence/agent-lifecycle/verification-summary.json)
retains commands, scope, results and complete release identities. A subsequent
documentation-only commit preserves this evaluated SHA rather than relabelling it.

A transient merge-resolution mistake was corrected in a follow-up commit without
rewriting history. [Baseline metadata](docs/evidence/agent-lifecycle/baseline.json)
retains the actual prerequisite blocker and36-test baseline, not future acceptance.

### Implemented

- Structured data minimisation before runtime SDK dispatch, judge input, memory
  persistence and trace export. Logs, event prose, labels and secrets are withheld;
  transformed envelopes carry a new hash and separate source reference. Actual
  controlled SDK requests verify planted values absent while useful readiness and
  metric observations remain. Fixed boundary errors withhold rejected values.
- Three packaged role releases bind prompts, actual MCP schemas, result schemas,
  provider/model/endpoint settings, budgets, policies and implementation bytes.
  Runtime rejects incompatible configuration before dependent work. An installed
  wheel is exercised outside the checkout; Docker carries a separate source/build
  record, and the controller requires a network-disabled non-root image check.
- Reviewed, scoped, expiring operational memory with immutable retrieval snapshots,
  separate proposal/reviewer/revoke/delete commands and readonly runtime retrieval.
  Historical advice cannot populate current facts. Local reviewer names are a
  demonstration workflow, without enterprise authentication or multiwriter storage.
- Optional tool-free SDK judge, strict component grades, hard-gate veto, usage and
  actual rubric/candidate/memory provenance through the existing evaluation system.
  Schema1 remains readable history; current schema2 requires complete configuration
  and clean exact-source identity. Mocked grading never becomes paid quality proof.
- Finite offline strategy search, frozen controls/partitions, aggregate budgets,
  regression rejection and a one-use holdout ledger. The CLI is explicitly simulated;
  an injected real evaluator is supported but no performance gain was measured.
  Human review records cannot change a running release, memory or deployment.
- Opt-in investigation Job reusing the production operations loop and scoped gateway,
  without Kubernetes API credentials or remediation tools. Reciprocal gateway ingress
  and DNS/gateway-only egress are explicit. Hosted model egress remains disabled.
  Full-profile acceptance invokes worker, reachable network controls, denied paths
  and owned cancellation; static render alone does not establish these behaviours.
- Quality and investigation views expose release/memory/evaluation/experiment
  provenance. Lens remains optional operator desktop tooling. Architecture, process,
  promotion diagrams, worked examples, project skills and recreation instructions
  describe the actual contracts and remaining enterprise work.

### Executed verification

| Check | Actual result |
| --- | --- |
| `make doctor PROFILE=full` on this Mac | **Blocked**, exit2: unsupported Podman shim/no supported Docker Engine daemon. No local cluster created/adopted. |
| Integrated complete Python suite | **381 passed** at `57b8521`, zero failures/errors/skips,58.12s;3 upstream deprecation warnings. The earlier370-test integration pass preceded final privacy, control-probe and concurrent artifact checks. [Sanitised JUnit](docs/evidence/agent-lifecycle/full-suite.xml). |
| First integration failure | **308 passed/56 failed**,53.60s. Two fixture assumptions and concurrent implementation-pin invalidation were corrected; failures were not called skips. [Retained failure metadata](docs/evidence/agent-lifecycle/integration-failures.json). |
| Python static/startup | Ruff check passed;142 files formatted; mypy35 source modules passed; startup validated520 synthetic rows. |
| Installed package |12 release tests include actual wheel build, independent locked environment install and three-role resource loading outside source/Git. No editable link substitutes for this check. |
| Actual SDK/MCP boundaries | Controlled real AsyncOpenAI requests and real MCP subprocesses passed; no hosted model request or billing. |
| Helm/platform | Strict schema checks passed64 base,28 full,4 Azure and14 worker resources;0 invalid/errors/skips. Invalid dependency/policy/deadline controls failed as required. |
| Worker/image acceptance contract tests |32 focused controller/worker tests passed3.86s. Actual local image/Job/CNI execution remains blocked. |
| Rendered browser | LocalChrome smoke at port8502 passed charts/controls/CSV, real scripted MCP, release display, all navigation and narrow layout;0 page errors. Actual captures under `.local/lifecycle-ui`. Public original logo/navy theme retained. |
| Simulated optimiser | One explicitly dirty-source simulation at6ceaaea completed10 trial evaluations;32 estimated calls and0 actual model/tool calls. Repeating it failed holdout-reuse protection. No release approval or measured improvement is claimed. |
| Paid/judge preflight | No opt-in, missing credentials and missing human approval each failed closed in actual unpaid CLI checks. No paid grading or human calibration agreement was measured. |
| Source/dependency security | Gitleaks8.30.1 scanned103 commits with0 leaks; pip-audit2.10.1 reported0 known advisories in applicable locked dependencies. No automatic fixes. |

Two preliminary exact-source gates correctly failed after concurrent branch
reconciliation and the worker-control correction changed source during execution.
All29 cases executed, but commit/dirty-source checks refused acceptance; neither
was reclassified as success. The control now runs credential-free in monitoring,
which the existing desk ingress allows, while worker probes remain in bluecrest.
No traffic policy was broadened. A subsequent local browser repeat failed at the
provenance tab after CSV download, with0 JavaScript page errors. Download now
uses prepared bytes without a server rerun, avoiding the tab-selection race;
19 focused app/Quality tests passed after this change. The complete local browser recheck passed after the download change, including
provenance, scripted MCP, release display and narrow layout;0 page errors. Actual
[desktop](docs/evidence/agent-lifecycle/markets-desktop.png),
[narrow](docs/evidence/agent-lifecycle/markets-narrow.png) and
[Quality](docs/evidence/agent-lifecycle/quality-&-evals.png) captures are retained.
All29 offline cases and the exact-source shared gate also passed at `d9c8746`;
they overlap the collected pytest suite and are not an additional29 unique tests. Concurrent artifact-export hardening, gateway
seccomp and the optional AKS Automatic design were preserved by a normal merge.

At `57b8521`, all29 offline cases passed (11 deterministic,7 integration,
11 scripted), and the shared clean-source exact-commit gate passed.
[Checks50092418538](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50092418538)
passed all11 required jobs, including actual non-root image/package/source binding,
app-kind rollout, Service routing, browser/MCP and owned teardown.
[Image evidence](docs/evidence/agent-lifecycle/app-57b8521-image-release.json) records
local image ID `sha256:00cb5f56fbeb70d5195e4bf573e23e4d57cde56acc0769298732fe5d914c36f1`;
a registry digest remains unknown. This Mac's unsupported runtime is a separate
local blocker, not a substitute for or denial of actual supported-runner success.

Full-profile run50092412127 at57b8521 **failed**, not skipped/pass. Image,
rollout, Service and deployed browser/MCP passed, then monitoring reached two
healthy targets and gateway counter0→4 but failed the immediate rule check.
[Failure verification](docs/evidence/agent-lifecycle/full-57b8521-failed-verification.json)
and [monitoring stages](docs/evidence/agent-lifecycle/full-57b8521-failed-monitoring.json)
preserve the actual boundary. Worker/incident steps did not run; owned teardown
passed. A second run50093412690 atd9c8746 failed the earlier immediate target check
after gateway counter0→5; its rollout/Service/browser and owned teardown passed.
The coarse metadata does not establish the missing/unhealthy target or rule cause.
Bounded strict target/rule readiness and safe reason/count evidence are being
validated; neither dependency is accepted until its actual predicate passes. Superseded full run50091999111 was
cancelled, not passed. Full workflow50094378095 atd806a30 subsequently **passed** actual monitoring,
desk isolation, worker report/network/cancellation, incident collection, rollback,
scenario cleanup and cluster teardown. The latest1bea410 required
[Checks50095181293](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50095181293)
passed all11 jobs: **405 collected tests**, zero failures/skips,42.32s, plus the
three category reports (29 overlapping cases) and shared exact-commit gate.
CI Ruff check/format and mypy35 modules passed; deployed browser had0 page errors.
The installed image check runs asUID10001 with a read-only filesystem and no
network, and the worker used no Kubernetes API token. The latest full run50095179621 at1bea410 also **passed**. Its actual counters
were gateway2→5 and appCSV7→8, gauge520; two targets, five recently evaluated rules
and13 RBAC expectations passed. Worker evidence shows three scripted decisions,
two real gateway-backed MCP tool calls, completed termination and empty advisory
memory snapshot. Six network checks passed, and cancellation removed its Pod.
Broken revision generation2 retained old Service availability; recovery generation3
and both scripted incident reports completed. Scenario/cluster teardown passed.
[Current full evidence](docs/evidence/agent-lifecycle/full-1bea410-github.json),
[worker](docs/evidence/agent-lifecycle/worker-1bea410.json),
[network](docs/evidence/agent-lifecycle/worker-1bea410-network.json),
[cancellation](docs/evidence/agent-lifecycle/worker-1bea410-cancellation.json) and
[recorded connected UI](docs/evidence/agent-lifecycle/kubernetes-connected-1bea410.png)
are selected actual artefacts, without kubeconfig, token or raw logs;
the earlier final-integration CI runs remain historical. Required failures,
missing reports and unexpected skips remain failures. No paid model calls, cloud
provisioning, Lens GUI inspection or approved model-gateway egress were executed.


### Reviewed secret-scan finding in the evidence commit

Documentation commit33aca57 failed the secret-scan job on one `generic-api-key`
finding: the simulated experiment's deterministic holdout identity. Coordinator
and independent reviewer reproduced it exactly as SHA256 of canonical public
case-set, empty-memory and holdout-case identifiers. It grants no service access
and contains no credential. [.gitleaksignore](.gitleaksignore) exempts only that
immutable commit/file/rule/line fingerprint; other history and future findings
remain scanned. Changing a current field would not remove the historical finding.
The original source-security job failure remains recorded; its superseded
overall workflow was cancelled when the correction was pushed. Actual full-history redacted Gitleaks then
scanned116 commits with0 unignored findings, and the locked dependency audit
reported0 known advisories. [Review evidence](docs/evidence/agent-lifecycle/secret-scan-review.json)
records the scope; no blanket file/rule exception or history rewrite was used.

### Evaluated release identities and commands

All three initial releases are version1.0.0. Their complete canonical digests are:

| Role | Release digest |
| --- | --- |
| market | `11bca94f9f5de54085ad7ef1a6705e6a5da9c5f53089c9abe246a8d0e2c57b6c` |
| operations | `2f83e9f6b66cbf8c7fff705f77fb9d5b2854f0aa7ec6565d0e7c9204659d47d1` |
| judge | `26fa385e46b8a1590e04157c1122daef565dd8a8c2328a6a63d1e33a89334840` |

Commands actually executed in the locked environment included:

```sh
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv run python -m market_explorer.startup
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit 1bea41099c414e99fd39f70edf4cecefe2e4110e
```

The explicit SHA above identifies these recorded results. Regenerating evidence
for a later clean checkout must use that checkout’s actual HEAD. The category/gate
commands also ran locally through `.venv/bin/python`
using the locked environment; direct invocation avoided concurrent editable rebuilds
on this Mac. Installed-wheel checks use an independent environment. The supported
full runner executed doctor/up, the explicit worker command, all five incident
steps and down. No paid model call or cloud provisioning is implied by those runs.

### Reviewer demonstration and production limits

Open **http://localhost:8502** for this worktree's scripted UI, or follow README's
clean checkout startup. Inspect a CSV chart → Quality releases/report status → the
explicitly simulated comparison. With a supported Docker daemon use
`make doctor PROFILE=full`, `make demo-up PROFILE=full`, `make demo-verify`, then
`uv run python scripts/run-investigation-job.py --workload market-explorer` and
`make demo-access`. Inspect observed deployment/metric evidence and the Job's
release/empty-or-approved advisory memory separately. `make demo-down` removes
only proven-owned resources. A missing dependency stays unavailable.

See [release guide](docs/AGENT_RELEASES.md), [worker](docs/INVESTIGATION_JOB.md),
[memory](docs/AGENT_MEMORY.md), [Lens](docs/LENS.md) and
[production roadmap](docs/PRODUCTION_ROADMAP.md). Production work includes
enterprise data classification/identity and authenticated review, transactional
memory/retention/deletion, signed releases, a verified enforcing model gateway,
real human-labelled judge calibration, representative protected evaluation data,
AKS-specific identity/client integration and rollout/rollback assurance. Interview
context does not establish a company infrastructure inventory.


## AKS Automatic review and targeted hardening — 2026-12-17

This increment reconciles the earlier documentation branch with inspected `main`
at `4df764a1da5fc18f40e737d491f925b94604c153`, preserving the implementation and
execution evidence below. The current baseline [Checks run 50078643867](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50078643867)
completed all 11 jobs successfully. Its Python job reports **252 passed**, and its
required kind job exercised the deployed application. The earlier successful full
profile remains attributed to `bf4616c` and run50076159932; neither baseline is
evidence for subsequent untested changes.

### Actual changes

- The browser failure upload previously included the whole `.local/evidence`
  directory, including raw Streamlit output. It now runs a small standard-library
  exporter and uploads only a fresh allowlisted directory after that exporter
  succeeds. No raw logs, unknown files or unrestricted error text are selected.
  Original job failures remain failures. There is no evidence that an actual
  secret was exposed by the previous synthetic CI runs.
- Four new subprocess regression tests execute the real exporter. They cover
  planted secrets in excluded logs/metadata, strict safe-value selection, symlink
  inputs/output parents, stale output directories and oversized metadata. Fixed
  screenshots are copied unchanged: this is a synthetic-demo artifact boundary,
  **not screenshot redaction for confidential production interfaces**.
- The gateway Pod now explicitly selects `seccompProfile: RuntimeDefault`, matching
  the application's existing setting. Existing identities and permissions are
  unchanged. Helm/rendered and runtime acceptance remain separate evidence.
- [AKS_AUTOMATIC_AND_QUALITY.md](docs/AKS_AUTOMATIC_AND_QUALITY.md) specifies an
  optional Automatic profile through the existing azd/Bicep/Helm ownership chain,
  required identity/network/admission adaptations, quality gates and at most three
  small feature additions. The lifecycle Codex brief, Azure guide, interview notes
  and README now reflect the passing baseline rather than the earlier cluster
  blocker. **The Automatic profile itself is not implemented or provisioned.**

### Verification and remaining work

Focused local execution: **5 passed** in `tests/test_artifact_hygiene.py`, comprising
the four new browser-export regressions and the existing integration-export test.
The unchanged integration exporter was fetched at the inspected main SHA for this
focused run; no wider local checkout is implied. Ruff 0.17.7 checks
and formatting passed for the changed Python files. Workflow YAML parsed, and the
gateway's literal security context parsed with the expected seccomp profile.
Documentation checks parsed 16 Markdown files, resolved 156 local links against
the inspected tree plus additions, and syntax-checked 26 shell example blocks.
Examples were not executed; no new diagram-rendering result is claimed. Current
main content was preserved apart from three reviewed stale-wording corrections.
These targeted checks do not claim a full local checkout, Helm execution, a new
full-profile cluster run or cloud deployment. Subsequent branch Actions are the
source of evidence for the integrated change, with their own commit/run identities.

The first branch Checks run at `a1c0777` (50087320427; PR run50087336263) exposed
one extra trailing blank line in `.github/workflows/checks.yml`. The strict YAML
job correctly failed; the workflow was normalised to one final newline and pinned
yamllint 1.38.0 passed locally with the repository's actual configuration. Those
initial failures remain historical; a subsequent commit must pass its own checks.

The verified baseline already covers unit/contract/regression tests, actual SDK
controlled transport, real MCP subprocesses, UI smoke, required app-kind acceptance
and a separately successful full-kind scenario. Remaining supply-chain work is
explicit: exact-image OS/package scanning and SBOM, base-image digests with updates,
and verified archives for all downloaded platform tools. Remote branch-protection
enforcement could not be established through the available read permissions.
Azure authentication, provisioning and live cloud smoke remain unexecuted; no paid
cloud resource or live-model call was performed in this increment.

## Final integration pass — 2026-12-17

The executable implementation was verified at `bf4616c`. Work began on clean
`main` at `60f671d`, tracking the existing private GitHub origin. The complete
[request](docs/FINAL_INTEGRATION_REQUEST.md), [machine-readable results](docs/evidence/final-integration/verification-summary.json)
and [claim map](docs/EVIDENCE_INDEX.md) distinguish actual execution from controlled
fixtures and optional capabilities. Saved reports retain their evaluated SHA and
become historical after subsequent commits.

### Completed implementation

- Six Azure Make targets connect Azure CLI, azd, Bicep and the existing Helm chart.
  The controller validates exact versions, configuration/schema, subscription,
  environment, resource ownership, endpoint and image identity. Commands use
  argument lists and deadlines. Verification exercises the rendered application;
  cleanup supports a proven-owned partially provisioned resource group. Cloud
  mutation remains explicitly disabled by default.
- The existing OpenAI SDK and application-owned JSON decision loop remain in place.
  Received usage survives interrupted streams and callback failure; unknown usage
  and cost remain unavailable. Blank/oversized model names fail before client
  creation. No second agent framework or native function-call API was introduced.
- README now maps requirements to implementation and explains the actual stack,
  dependency authority, setup, ports, optional integrations and limits. The one-shot
  creation brief, architecture, CI diagram and AI usage record were updated.
- Required CI includes pinned redacted history scanning, locked dependency auditing,
  credential-free Azure static validation, category gates and deployed app checks.
  Monitoring consumer names are checked against actual pinned Helm output.
- Local verification checks the exact built image, HTTP health, actual Service
  routing and rendered browser behaviour. Full-profile verification additionally
  checks gateway routing, monitoring samples/rules, token-based RBAC and desk
  network isolation. Stage reports preserve failure rather than manufacturing pass.

### Executed checks

| Capability and environment | Commands actually executed | Result |
| --- | --- | --- |
| Local complete regression | `uv sync --locked`; `uv run pytest --junitxml=.local/final-integration/full-suite.xml` | **252 passed**, 0 failed/errors/skips, 46.02s; 3 upstream deprecation warnings. Python 3.12.10, pytest 9.2.0. Sanitized JUnit: `evals/reports/checks/full-suite.xml`. |
| Local Python checks/startup | `uv run ruff check .`; `uv run ruff format --check .`; `uv run mypy src`; `uv run python -m market_explorer.startup` | Passed: 114 formatted Python files, 29 typed modules, 520 validated rows. |
| Actual SDK and MCP | Full pytest plus focused SDK/MCP runs | 18 real AsyncOpenAI 2.54.0 controlled-transport tests; actual MCP subprocess startup/discovery/call/error/shutdown. Offline transport is not a live provider call. See [SDK verification](docs/SDK_VERIFICATION.md). |
| Local catalogue and shared gate | `UV_NO_EDITABLE=1 uv run python -m market_explorer.evaluation` for `deterministic`, `integration`, `scripted_agent`; `UV_NO_EDITABLE=1 uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit <bf4616c full SHA>` | **23 passed**: 9 deterministic, 4 integration, 10 scripted; 0 failed/errors/skips, clean source and exact commit gate. Reports: `evals/reports`. |
| Local rendered UI | `UV_NO_EDITABLE=1 uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --browser-executable '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' --expect-unavailable --screenshots .local/final-integration/ui-bf4616c` | Passed charts, moving average, zoom/legend, CSV, provenance, real scripted MCP, filters, all navigation and narrow layout; 0 JavaScript page errors. Saved desktop/narrow captures are standalone UI, with unavailable operations. |
| YAML/workflows/shell | `uv run yamllint --strict .yamllint .github infra azure.yaml`; `.local/bin/actionlint -shellcheck= -pyflakes=`; `bash -n scripts/*.sh` | Passed. Helm Go templates remain outside generic YAML formatting. |
| Helm and resource schemas | `bash scripts/validate-platform.sh` | Eight base profiles: 64 resources; full: 28; Azure app: 4. Strict validation: 0 invalid/errors/skips. Expected invalid values/missing CRDs fail. Local runs and actual CI manifests job passed. |
| Monitoring static contracts | `promtool check rules infra/monitoring/alerts.json`; `promtool test rules infra/monitoring/rules.test.yaml`; `uv run python infra/monitoring/verify-static.py --rendered-stack .local/platform-validation/monitoring-stack.yaml` | Passed 5 rule definitions and rule fixtures, 8 actual decoded dashboard expressions, and rendered Service/CR/generated Secret/access contracts. Promtool 3.17.0. |
| Source/dependency security | `bash scripts/security-check.sh`, locally and required CI | Gitleaks 8.30.1 local scan at 09b7471: 70 commits, 0 leaks. pip-audit 2.10.1: 81 applicable locked dependencies, 0 advisories, 0 audit skips. Later required CI also passed. No automatic fixes applied. |
| Azure prerequisites/static validation | `make azure-doctor`; `make azure-validate` | Passed at 25b7d6f: az 2.74.0, azd 1.41.0, Bicep 0.50.24, Helm 3.19.0; exact-tag schema, Bicep contracts and shared chart. Authentication/provisioning are not established. |
| Azure optional cloud commands | `make azure-check`; `make azure-verify`; `make azure-deploy`; `make azure-down` | All exit nonzero as **blocked**. Check/verify lack eight explicit sandbox variables; deploy/down have cloud mutation disabled. Selected JSON is saved in `docs/evidence/final-integration`. No cloud action ran. |
| This Mac's container prerequisites | `make doctor` | **Blocked**, exit nonzero: unsupported Podman shim and no supported Docker Engine daemon. 8 host CPUs/16 GiB RAM do not overcome that blocker. Review UI owns port8501; demo ports remain free. |
| Actual required GitHub Actions | [Run 50076161529](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50076161529) at `bf4616c` | **All 11 jobs passed**, including image build/load, app-kind rollout, actual Service routing, browser/MCP and owned teardown; also security, Azure static and exact category aggregation. |
| Actual optional full profile | [Run50076159932](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50076159932) at `bf4616c` | **Passed** profile acceptance, completed rollout investigation, failed-new-revision/old-Service availability proof, rollback recovery, scenario cleanup and cluster teardown. Both agent reports have completed status and termination. |

The app workflow runs `make doctor`, `make demo-up PROFILE=app` and `make demo-down`.
The full workflow runs `make doctor PROFILE=full` and `make demo-up PROFILE=full`.
`demo-up` invokes profile verification. The full workflow then invokes
`bash scripts/incident-demo.sh prepare`, `break`, `collect`, `recover`, `cleanup`.
All completed successfully. Actual full-profile observations: gateway counter2→5,
application CSV counter8→9 and gauge520; 2 healthy scrape targets,5 healthy rule
evaluations,13 expected RBAC decisions and actual allowed/denied network traffic
in both desks. Broken revision generation2 retained one ready/available old replica;
recovery generation3 had one updated/ready/available replica. Separate in-cluster
Service HTTP and operator port-forward checks succeeded in both phases. Selected
JSON and network probe results are saved in `docs/evidence/final-integration`.

### Findings, independent review and earlier failures

Actual CI initially exposed an unnecessary `rg` prerequisite (run 50062891591 at
60f671d), then a deployed-browser failure despite a ready Pod (50063408887 at
2794ad0). Subsequent required app runs 50064350050,50065999365,50070502828 and
50072159436 passed. None of the failed required runs was relabelled as success.

Full runs 50065997514 and50069951060 failed browser assertions after healthy
rollout; their retained coarse stage metadata does not prove a more precise cause.
Run 50067666631 passed the full deployed browser/MCP then failed monitoring.
Superseded runs 50065438124 and50067339772 were cancelled, not passed.

Independent review and execution corrected these concrete defects:

- Azure version substring acceptance, malformed kubeconfig handling, incomplete
  cleanup and absent rendered-app verification. 25 controlled Azure tests now cover
  positive paths and version/scope/permission/timeout/malformed-output boundaries.
- Lost SDK usage on interruption and callbacks, covered at the actual SDK boundary.
- Substituted-image acceptance, pre-namespace CNI diagnostic loss, socket-only health
  checks, cold browser assertion bounds and incomplete operational-view assertions.
- Stale monitoring Service/CR/Secret names and a namespace-only gauge query that
  included the gateway's zero registry alongside the app's 520 rows.
- Optional synchronous gateway reads on every market rerender. Shared navigation is
  configuration-only; operational pages still fetch and display actual evidence.
  This is a real dependency fix, not proof of the sole cause of prior browser failures.
- A missing required application Service dataplane gate. An owned-image allowed-client
  Job does not join the app Service selector. The full profile additionally uses a
  fixed operator-only exec from the real app Pod to the authenticated gateway Service.
  Model tools and gateway RBAC were not expanded. Ten controlled routing tests and a
  lifecycle failure-propagation test passed; shared 165s CLI and outer 180s bounds apply.
- Run 50072158358 at `09b7471` passed the deployed browser/MCP, both live scrape targets,
  all 5 rule evaluations, app gauge 520, app counter 8→9 and gateway counter 1→4, then
  failed rejection RBAC checks. Installed kubectl help confirmed TYPE/NAME selects
  a named resource. Explicit `--subresource` flags now test log/exec/attach/proxy,
  require exact yes/no plus exit status, and reject an intentional permission leak
  in a production Bash harness. The Role permissions were not relaxed.

One local scripted case failed when its editable `.pth` file was marked
UF_HIDDEN again. Workspace-only `chflags -R nohidden .venv` followed by actual rerun
passed. The final UI also passed using `UV_NO_EDITABLE=1` and an installed workspace
package, removing its dependency on that editable file. No global Python configuration
or source import workaround was introduced.
Independent workers reviewed Azure, SDK, routing, monitoring and documentation;
[AI_USAGE](AI_USAGE.md) records their actual ownership and findings.

[Full run50073840697](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50073840697)
at `25b7d6f` passed profile acceptance but failed during the incident. It exposed stale-condition rollback checks
and an incomplete diagnostic run passing the older independent-observation gate.
Recovery now waits for the current generation, identity and strict readiness predicate.
The scenario uses the same production MCP/runner with a deployment/events policy,
three decisions and two tools. Status and termination must both be completed; partial
answers now fail the incident gate. Four recovery-race tests and 16 collector tests
passed, including a real MCP/controlled gateway round trip. General UI diagnostic
policy remains separate; this focused scenario does not establish every possible
metric/log investigation or live-model decision quality.

### Remaining limits and optional commands

No live model request, Azure sandbox authentication, AKS deployment, provisioning
or deletion ran. Azure check/verify need the explicit sandbox variables listed in
[the saved blocker](docs/evidence/final-integration/azure-check.json) and the
[Azure guide](docs/AZURE.md); mutation/deletion need separate explicit opt-ins.
The Azure verifier is implemented but unexecuted against AKS. Its API-server
port-forward alone does not establish Azure ClusterIP dataplane behaviour.

After separately approving credentials, model and a three-request budget, the
unexecuted live check is:

```sh
BLUECREST_ENABLE_LIVE_EVAL=1 uv run python -m market_explorer.evaluation \
  --category live_agent --allow-live --model APPROVED_MODEL \
  --repetitions 1 --max-requests 3 --output .local/live-reports
```

This Mac's container runtime remains blocked; real container/kind evidence comes
from ephemeral Linux CI, not an AKS deployment. Grafana dashboard JSON/queries were
validated, but its live login/dashboard browser journey was not exercised. Rule
evaluation health and fixtures do not assert live alert firing. No container OS vulnerability scanner
was configured. Scans establish only their recorded scope. No general model-quality,
production-availability, hostile-tenant isolation, replay/batch or exactly-once claim
is inferred. The earlier sections below are historical and retain their original
counts and verification limits.

### Implementation commits

These source commits follow the requested format and preserve existing history.
The documentation/evidence commit follows this verified implementation revision.

| Commit | Message |
| --- | --- |
| `2794ad0` | feat: remove unused runtime prerequisite blocking kind CI |
| `436c0d2` | feat: verify configured SDK boundaries and retain interrupted usage |
| `19b279e` | feat: connect bounded Azure commands to shared application deployment |
| `3d74817` | feat: explain implemented stack and consolidate reviewer integration setup |
| `93236c9` | feat: verify Azure resource and kubeconfig scope rejection |
| `fead042` | feat: verify rendered Azure application and recover partial sandbox cleanup |
| `cb90822` | feat: retain CNI diagnostics before application namespace creation |
| `4b0cff9` | feat: retain sanitized browser failure evidence for deployed app checks |
| `dafdaed` | feat: require credential-free Azure static validation in CI |
| `179bbab` | feat: wait for application health before deployed browser verification |
| `050663e` | feat: bind monitoring consumers to actual rendered chart resource names |
| `e89b799` | feat: validate monitoring producer and consumer names in CI |
| `0da7a47` | feat: keep monitoring contract regression lint clean |
| `58c1085` | feat: retain full-profile browser failures and completed check stages |
| `be37763` | feat: apply bounded assertion timeout to cold deployed browser checks |
| `e8c975d` | feat: record staged monitoring evidence and isolate metric rendering checks |
| `0a29412` | feat: separate workload status and targeted monitoring verification |
| `70fd1bd` | feat: verify completed operational views and correct Grafana access links |
| `b1799cf` | feat: scope monitoring sample verification to its emitting services |
| `09b7471` | feat: keep market controls independent of optional operational API reads |
| `d9c280e` | feat: prove application and gateway Service routing from the app network |
| `446f06e` | feat: separate allowed-client Service proof from app gateway execution |
| `ce80a62` | feat: bound aggregate routing verification within the coordinator deadline |
| `3504ecc` | feat: require actual Service routing before deployed browser verification |
| `25b7d6f` | feat: verify actual Kubernetes subresource permissions with explicit flags |
| `279efd8` | feat: wait for the rollback generation before checking incident rollout |
| `bf4616c` | feat: require completed bounded rollout investigation in incident evidence |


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


Trusted target integration in progress (2026-12-17): a trusted registry selects one
environment; TLS endpoint and live kube-system/bluecrest namespace UIDs precede
workload and Prometheus observations. Gateway requests bind environment/cluster
references. Helm mounts the same registry into app/gateway/worker, grants only
get on two named namespace metadata objects, and accepts immutable image digests.
The owned kind controller records observed UIDs and API endpoint. Focused target
tests: 9 passed; four changed gateway/target modules mypy: passed; Helm lint: passed.
The expanded operations run was 57 passed, 2 failed: one stale MCP discovery set
(now updated for five new read/proposal tools) and old release fingerprints, which
remain failures until the reviewed 2.0.0 resources are prepared. No live target
identity, AKS provisioning or NetworkPolicy enforcement is claimed by these tests.

The second integration milestone adds structured-v2 disclosure with trusted target
references and hashed workload lifetimes; source UIDs and arbitrary strings stay
outside model, judge and trace payloads. Runtime retrieves memory only after a
fresh, matching verified deployment observation and binds the selected snapshot
into execution configuration identity. Current result/tool schemas move to v3 and
release 2.0.0; 1.0.0/1.0.1 resources remain untouched. Actual MCP discovery captured
3 market and 12 operations tools for the new contracts. Disclosure tests:20passed;
target/disclosure/render/controller focused checks:41passed; full source mypy passed.
The new manifests are still development drafts until integration acceptance and
commit; no running release has been promoted automatically.

Azure/SRE release integration (2026-12-17): release2.0.0 now binds fresh v3
schemas/contracts and v2 disclosure/memory policies. Original1.0.0/1.0.1 assets
remain unchanged. Runtime and final validation enforce matching observed target,
current evidence, deterministic timestamped assessment and workload-scoped memory.
The five-read overnight plan exports only reviewed proposal references; execution
and real notifications remain disabled. Unexpected dependency failures are counted
as errors, including through nested MCP task groups; policy refusals remain separate.

Executed: full pytest543passed before the final nested-error and UI freshness
review; follow-up operations/lifecycle57passed, including mismatched workload memory
refusal; full source mypy passed; Black/Ruff/YAML/actionlint passed. Actual Helm/
kubeconform application/full/Azure/worker renders passed with zero skipped
resources. Promtool validated5rules and semantic transition fixtures. Offline
`make azure-validate AZURE_ENV=dev|uat|prod` passed for all3 selections, using
Terraform1.17.3/AzureRM4.78.0. Independent Azure review54tests passed after fixing
mutation opt-in, namespace bootstrap, foreign saved-plan ownership, TLS override
and acceptance-Service selector collisions.

Actual browser evidence: two complete scripted smoke passes, plus final real
operations-MCP unavailable-source assessment and saved-report caption checks.
Screenshots: `.local/evidence/overnight-ui/{markets-desktop,markets-narrow,
performance,incident-assessment,quality-&-evals}.png`. UI at127.0.0.1:18509 uses the
local public BlueCrest original and central navy palette, with no affiliation claim.
Current unavailable target is explicitly unverified/unknown, never healthy.

Retained blockers: local Docker command is a Podman shim, so local kind/image
acceptance remains blocked; supported Linux CI must establish those properties.
Checkov3.4.15 remains failed:82passed15failed0skipped0parse errors, with sanitized
findings in docs/evidence/azure-sre/security-and-release.json. Live Azure plan/apply,
private DNS/Entra/backend authorization, image pull, deny-path CNI, live telemetry,
Lens desktop and paid model/judge grading remain unverified. No cloud resources,
paid calls or real notifications were created. Required failures remain failures.


Fresh-runner prerequisite follow-up: the d3ba003 Python job correctly failed with
584passed/1failed because the new PromQL evaluator test required promtool, while
that job installed only kind/kubectl/Helm. The workspace bootstrap now includes
checksum-verified Prometheus3.17.0 promtool on Linux/macOS amd64/arm64; no daemon or
cluster is created. Its official Darwin archive checksum and executable version
were actually verified locally, and the real query fixture passed after install.
The test remains required; its initial missing-tool failure was not suppressed.


The2ba099c retry passed Python/browser, app-kind, all33evaluation cases and all
non-IaC static/security checks. Full monitoring deployment passed, but worker
acceptance failed before its report was retained; its cause is not established.
The next operator runner retains only owned Job phase/exit reason, bounded runtime
status/budget/tool progress, observation states and finite probe booleans before
teardown. Raw logs, messages, prompts, arguments and credentials are omitted; tests
verify filtering and refuse foreign Job reads. The failed run remains failed.

Patch2.0.3 makes jsonschema import lazy in the shared metrics helper, so gateway
spawn startup no longer imports it unnecessarily. Local fresh-process median wall
time changed1.123s→1.087s; this is not evidence of a CI root cause or resolution.
No8s/30sdeadline, retry, concurrency, permission or model budget was relaxed.
Focused worker/tool/metrics45tests, Black/Ruff/mypy/YAML/actionlint passed after
repairing the recurring workspace-only macOS hidden editable-import flags. Earlier
collection failures remain in local logs. Current release digests are recorded in
`docs/evidence/azure-sre/patch-release-2.0.3.json`; full acceptance must rerun.


The bbd1e6c full retry produced definitive
[deadline evidence](docs/evidence/azure-sre/worker-deadline-failure.json): the worker
returned timeout, with four connected observations and cancellation on
get_recovery_proposals (model5/tool5). Its Pod exited1/Error; no worker OOM was
reported. This establishes the loop deadline failure, not a particular underlying
latency cause. No deadline or permission was relaxed.

The image now precompiles locked package bytecode during build, retaining the
read-only runtime and PYTHONDONTWRITEBYTECODE=1. Gateway CPU burst limit increases
from500m to1core; its50mrequest/512Milimit stay fixed. Five fresh read workers still
perform live UID checks and remain individually killable.43package/render/worker
checks and all applicable static platform checks passed. Live completion within
the original budget remains subject to the next exact-commit CI result.


The live-alert acceptance review found that prior full workflows verified healthy
rule evaluation and recovered the synthetic incident before the deployed two-minute
rollout alert necessarily fired. Those workflows passed their implemented checks;
they did not prove live alert firing/resolution. The host-only
`wait-incident-alert.py --state firing|resolved` stage now waits for the exact
unchanged alert, verifies owned cluster/workload identity and fresh source telemetry,
then requires a positive healthy rollout and no active matching instance after the
explicit operator recovery. Missing/stale data and expired waits fail. Finite
failure reasons and both transition reports are retained in existing artifacts.

Local full suite: 610 passed, 5 upstream warnings, 93.06 seconds. Independent
review reran all 22 focused tests and found no blocker. Black/Ruff/mypy, YAML and
actionlint passed. The helper uses trusted existing Prometheus; requests' network
timeout is an inactivity timeout, and response size is checked after buffering,
not an adversarial absolute HTTP/memory bound. Actual transition acceptance belongs
to the exact pushed workflow and its alert-firing/alert-resolved evidence; fixture
checks and earlier workflows are not substituted. No model calls, notifications,
new monitoring stack or permissions were added. Runtime 2.0.3 assets remain frozen.


## Standalone solution explainer — 17 December 2026

Added `docs/solution-overview.html`, linked from README: the original embedded logo,
observed public colours, actual UI capture, three interactive architecture views,
agent roles, patterns, tech stack, evaluation layers, deployment commands and
production dependencies. The local-only calculator labels every time-saving
assumption as illustrative and preserves negative results; no productivity study
or live model-quality evidence is invented. Evidence identity is pinned to the
previously evaluated 76208da/ddac79e implementation, not this documentation commit.

Actual Playwright/Chrome checks passed desktop1440px and mobile390px/320px,
embedded images, original logo-byte identity, view controls, default/zero/negative/
invalid calculator values, internal links/unique IDs, JavaScript-disabled reading,
all-diagram print rendering and a17-page PDF. A320px slash-separated lifecycle
string initially overflowed by5px; wrapping was corrected and the final regression
passed. No external requests or browser page errors occurred. Independent factual
review confirmed cloud/model/repair/status distinctions and clarified shared backend
ownership and image-ID terminology. The [verification receipt](docs/evidence/solution-overview.json)
binds the final HTML digest; local screenshots/PDF are under
`.local/evidence/solution-overview/`. These are document checks, not a rerun of the
610-test application baseline. The14 retained IaC findings remain blocking.

## Repository onboarding and operator documentation — 18 December 2026

Reviewed executable source at `a202ce07e4537732adc524a6a67e72eb474c5145`.
This change reorganises documentation; it does not install kagent, implement AKS
Automatic, change runtime code, or provision infrastructure.

The README now starts with a task selection and root-directory quick start.
`docs/START_HERE.md` covers VS Code checkout, the standalone app, local kind,
full monitoring, browser URLs, stop/restart and common failures.
`docs/REPOSITORY_GUIDE.md` maps folders to tasks and adds four introductory
Mermaid diagrams. The existing stack explanation moved to
`docs/TECHNOLOGY_STACK.md`, and `docs/README.md` provides a documentation index.

`docs/AZURE.md` is a step-by-step runbook with two further Mermaid diagrams.
It distinguishes infrastructure provisioning, importing azd outputs, supplying
an already published private-ACR image, application deployment, verification and
browser access. It explicitly documents exported terminal variables, exact tool
versions, separate private backend/network/publisher prerequisites, browser setup,
reviewed-plan controls and outstanding live acceptance. The Automatic proposal
and reviewer environment were corrected to Terraform ownership; the latter no
longer calls the implemented investigation Job merely planned.

An independent review identified two command-guide defects, both corrected:
non-editable Python source changes need explicit project rebuild/reinstallation,
and Azure users need the browser installed before mandatory deployment smoke
verification. The cloud diagram now distinguishes API-server port forwarding
from separate Service-dataplane checks.

### Executed documentation checks

- 11 navigation/operator/reference Markdown files checked.
- 301 relative links resolved against the current Git tree plus new guides;
  local target anchors checked where source was materialised.
- 36 shell blocks passed `bash -n`.
- 22 `make -n` command variants resolved to the existing Makefile recipes.
  These were dry runs; no recipe was executed.
- Eight Mermaid blocks passed the actual Mermaid parser (six new introductory
  diagrams and two existing architecture blocks). Mermaid CLI 12.2.0 was used
  with a scratch-only DOM environment for parsing.
- Whitespace, balanced fences and final newlines checked.

Browser rendering was not completed: the host Chromium wrapper lacked its
executable, and the Playwright browser download returned HTTP 403. This is a
renderer-environment limitation, not a claimed visual acceptance pass. No app,
Docker/kind, Azure operation, model call or full pytest rerun was performed for
this documentation-only change.

The pre-existing [Checks run at the reviewed source](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50159463707)
failed the dev/uat/prod Azure static security stages and the aggregate gate.
This documentation change neither fixes those findings nor relabels that run.
The retained 14 IaC failures and separate cloud acceptance remain explicit in
[the Azure guide](docs/AZURE.md).

Start operating from [START_HERE](docs/START_HERE.md); use
[the folder map](docs/REPOSITORY_GUIDE.md) to follow the running components.


