# Verify the repository in VS Code with Codex

[Start the application](START_HERE.md) · [Executed results](../REPORT.md) ·
[Azure runbook](AZURE.md) · [Evidence index](EVIDENCE_INDEX.md)

This is a ready-to-use implementation and verification prompt. Give Codex this
file while the repository is open in VS Code. It deliberately uses the existing
controllers and tests instead of introducing a second deployment system.

## Context to preserve

The source inspected on 18 December 2026 was GitHub `main` at
`138e41dc3a4b996f3c5d92872c7cb17f165ece56`. A subsequent annotation commit,
`edd00d572d1368c5860e180e0584d78dc3be95fc`, added comments/docstrings to 17 files
and recorded validation. Its application statements, shell commands and YAML
values are unchanged. Read the latest REPORT before interpreting these dates.

At the inspected baseline, AKS Automatic and kagent were proposals, not runnable
integrations. A newer user-supplied table describes both as implemented. They may
exist in the user's local checkout: locate that code before making a claim or
building a duplicate implementation. The existing custom investigation Job is
not kagent. Komodor, Foundry and Azure SRE Agent are roadmap options; Lens has an
operator guide but no demonstrated desktop acceptance.

## Prompt

You are working in `raoagbajdos/bluecrest-market-data-explorer`. Complete a
verification and readability pass. Keep the repository easy to follow and work
on `main`, preserving the user's VS Code work. Use coherent `feat: description`
commits. Do not force-push, discard work or turn a failed check into a printed
success message. Do not add new platforms merely to increase the feature count.

### 1. Establish which source you are testing

Read root and nested AGENTS.md, README, REPORT, START_HERE, the Azure runbook and
the relevant workflow files. Inspect the working tree, local commit and remote
main. Reconcile concurrent changes safely; do not reset the checkout or silently
commit unrelated work. Locate actual Automatic/kagent implementation paths and
their tests. If the source is absent, report that precisely instead of treating
the user's capability table as implementation evidence.

Record the tested revision, dirty-tree state, Python/tool versions and image
identity. A historical passing run stays attributed to its actual revision.
Preserve immutable agent release manifests: some bind source bytes, so even
comments can require a properly prepared new release. Never rewrite a historical
manifest or weaken the hash check to make a changed implementation pass.

### 2. Run the existing local quality and contract checks

Run commands from the repository root. Follow START_HERE for platform-specific
prerequisites. Use the locked Python environment and pinned tool installers.
The full Python suite needs Helm and promtool; missing tools must not silently
skip required checks.

```bash
# Install the Python versions selected by this repository's lockfile.
uv sync --locked

# Install reviewed local tools; this does not create a Kubernetes cluster.
bash scripts/install-demo-tools.sh

# Check formatting, import order, ordinary YAML and Python types.
make format-check
make lint
uv run --locked mypy src

# Run the existing regression suite and the real CSV startup preflight.
uv run --locked pytest
uv run --locked python -m market_explorer.startup

# These focused tests overlap the full suite; do not add their counts together.
uv run --locked pytest tests/test_mcp.py tests/test_ops.py tests/test_provider_sdk.py

# Syntax-check every shell script, including files after the first glob match.
for script in scripts/*.sh; do
  # bash -n accepts one script; check each file and preserve its failure status.
  bash -n "$script" || exit "$?"
done
```

Use the existing Checks workflow for its version-pinned actionlint/kubeconform,
security and browser checks. It runs `bash scripts/validate-platform.sh`
after installing kubeconform. The local demo-tool installer does not install
kubeconform: to reproduce that gate locally, follow the workflow's separate
version-pinned kubeconform download and literal checksum verification before
extracting the binary. The workflow reuses the demo installer for Helm/promtool.
Raw Helm templates need rendered-manifest validation, not only
YAML lint. Do not invent equivalent mock checks when the real command is available.
Fix concrete failures and rerun the relevant
check before broadening the test run. A change to a security boundary needs
positive and negative regression cases; a comment-only edit does not need a new
test that repeats the comment.

### 3. Exercise the actual local Kubernetes runtime

Use a supported Docker host, the pinned local tools and the browser prerequisites
documented in START_HERE. Respect the controllers' clean-source and ownership
checks. Keep the app and full profiles distinct; the full profile also has
monitoring, diagnostic access and traffic-boundary acceptance.

```bash
# Measure prerequisites before creating the disposable, explicitly named cluster.
make doctor PROFILE=full

# Build the identified image, install the full profile and run its live checks.
make demo-up PROFILE=full

# Execute the bounded scripted investigator as an actual Kubernetes Job.
uv run --locked python scripts/run-investigation-job.py --workload market-explorer --overnight
```

`demo-up` already invokes live verification. Use `make demo-verify PROFILE=full`
as a separate recheck after a relevant change or a diagnosed failure; it is not
required immediately after a successful `demo-up`.

Run the controlled incident sequence from `.github/workflows/observability.yml`
only against this owned disposable environment: prepare, break, collect, wait for
the firing alert, recover, wait for the resolved alert, then cleanup. Never point
this demonstration at an existing trading or shared environment. Check real
Service routing, browser behaviour, Prometheus samples/targets, rollout status,
RBAC denials, network denials and Job completion. An installed NetworkPolicy
object does not prove that traffic is blocked.

Retain sanitized evidence before teardown. Use the existing ownership-checked
`make demo-down` in cleanup, including after a failed attempt; report cleanup
failures instead of hiding them. Do not delete a same-named cluster that the
controller cannot prove it owns. Docker/build/cluster unavailability is a blocker,
not a successful mock execution.

### 4. Verify agent and evaluation boundaries

Keep deterministic Python tests, actual MCP transport, controlled OpenAI SDK
transport, scripted agent decisions and real model calls separate. Existing
ordinary CI requires no paid model calls. Credentials or a coding-assistant
subscription do not establish provider API availability or a billing allowance.

```bash
# Produce reports for each existing offline category on the actual source revision.
uv run --locked python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run --locked python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run --locked python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports

# Check that the reports belong to this commit; never relabel historical reports.
uv run --locked python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
```

A locally passing evaluation gate covers those reports, not all required CI jobs.
The CI aggregate must still reject failed prerequisites. Check unsupported tools,
invalid arguments, out-of-scope resources, timeouts, retry/model/tool budgets,
stale or unavailable metrics, malformed final output and contradictory evidence.
Memory and judge suggestions must not bypass deterministic authorization or
promote themselves into trusted configuration.

If a real-provider run is already authorized within a defined budget, use the
existing opt-in path and a small representative case set. Record the exact model,
SDK, latency and available usage/cost evidence. Otherwise retain a live-provider
acceptance blocker. Do not export credentials, raw sensitive logs, private prompt
content or hidden reasoning into traces or test artifacts.

### 5. Review the Azure security gate before live acceptance

Use `scripts/install-terraform.sh` and the existing offline validation command
for each of `dev`, `uat` and `prod`. Do not substitute a cloud apply for a static
test. The baseline security gate has **83 passed and 14 failed Checkov checks**;
the findings below are concrete follow-up work, not a claim of 14 exploitable
vulnerabilities. Confirm them against the latest scan.

| Resource | Retained check IDs | Review focus |
| --- | --- | --- |
| State storage account | CKV_AZURE_206, CKV_AZURE_33, CKV2_AZURE_1 | Replication, Queue logging and customer-managed keys |
| State container | CKV2_AZURE_21 | Blob read logging |
| Application ACR | CKV_AZURE_165, CKV_AZURE_167, CKV_AZURE_166, CKV_AZURE_164 | Geo-replication, untagged retention, image quarantine/scanning and trust |
| Standard AKS | CKV_AZURE_172, CKV_AZURE_170, CKV_AZURE_117, CKV_AZURE_4, CKV_AZURE_226, CKV_AZURE_232 | CSI rotation, SLA tier, disk encryption, Azure Monitor, ephemeral OS disks and system-node isolation |

For each finding, inspect the actual resource and current official Azure/provider
documentation. Fix an applicable control with a meaningful regression test.
Record unsupported, obsolete or context-dependent checks with their rationale;
do not blanket-suppress findings or quietly change the security policy. Avoid
paid resilience options solely for a green score, obsolete signing features, or
retention policies that remove digest-addressed rollback images. Unresolved
findings remain visible and keep the relevant required gate failed.

### 6. Finish optional acceptance only where prerequisites exist

**Standard AKS and ACR:** validate explicit tenant, subscription, region,
environment, backend state, private DNS/routing and operator identity. Inspect a
saved plan before apply and use the existing approval binding. Test immutable
image publication/promotion separately from deployment: the existing Azure
controller consumes an already-promoted digest. Verify ACR pull, deployed image
identity, Entra/RBAC boundaries, probes, metrics and scoped workload traffic.
Record that `azure-verify` creates temporary acceptance Jobs; it is not a purely
read-only command. No live cloud acceptance is established by a mocked plan.

**AKS Automatic:** first locate the claimed isolated implementation. Verify its
pinned provider/API/CLI compatibility, environment isolation and actual resource
plan using current official documentation. Exercise the profile without silently
converting or destroying the standard cluster, sharing its state, or deploying
all three environments. Record actual rollout, ACR pull, policy and monitoring
acceptance only if that profile really ran.

**kagent:** locate the pinned chart/controller, CRDs, agent resources, identity
and tool integration. Render/lint tests are configuration evidence. A runtime
claim needs the controller and resources healthy plus an actual bounded agent
interaction through the intended authenticated tools. Prove denied access to
Secrets, unrelated namespaces and arbitrary shell/exec capabilities. Do not
replace the scoped gateway with unrestricted cluster-admin tools. If the model
provider is unavailable, separate successful platform installation from blocked
end-to-end model acceptance. The custom Python Job cannot stand in for kagent.

**Lens:** use the documented explicit reviewer identity and kubeconfig in the
actual Lens desktop app. Verify the expected context, namespace, workloads and
available metrics against the same cluster; retain a sanitized manual acceptance
record. Opening Grafana or running kubectl does not establish Lens GUI access.
Report missing metrics or denied actions accurately rather than adding broad
permissions. If desktop access is unavailable, provide the operator steps.

**Komodor, Foundry and Azure SRE Agent:** leave these as roadmap options unless
their actual integration exists and was tested. Do not create parallel enterprise
platforms to complete a documentation table.

Paid infrastructure and paid model calls require an already authorized bounded
scope and the existing repository safeguards. If those prerequisites are absent,
finish all feasible static/local work and provide exact remaining steps. Do not
relax authorization, private networking or cost controls to remove a blocker.

### 7. Keep explanations useful and finish with evidence

For Python, prefer concise module/function/class docstrings explaining purpose,
input/output contracts, side effects and meaningful failure modes. Add comments
at phase boundaries and non-obvious decisions. For Bash, explain strict mode,
quoting, environment selection and subprocess handoff where needed. For YAML,
explain selectors, identity, probes, resources, volumes and traffic boundaries
next to the relevant fields. Avoid narrating every assignment or copying long
tutorials into production files. Black owns Python formatting; Ruff checks lint
and imports. Use YAML lint plus rendered-manifest validation.

Update REPORT, the capability table and the existing guides once results exist.
Keep launch commands in START_HERE/AZURE instead of duplicating runbooks. For each
capability record: source SHA, command/workflow, real or mocked dependencies,
result, sanitized evidence reference, remaining blocker and cleanup outcome.
Use explicit states: passed, failed, blocked, not run, or not implemented.

Finish with the commits, actual test counts, workflow links and remaining work.
Do not say “everything is verified” if cloud, model, desktop or required security
acceptance is still missing. The desired result is a working, understandable
prototype with defensible evidence, not a larger unsupported feature list.
