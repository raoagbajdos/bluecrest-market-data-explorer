# Repeatable reviewer environment

[Start here](START_HERE.md) gives the first-run sequence and browser URLs.
This page is the deeper reference for runtime compatibility, ownership and checks.
Run its commands from the repository root; see the
[folder map](REPOSITORY_GUIDE.md) for where each component lives.

The local path uses the existing application Helm chart, Docker Engine24+ with
cgroupv2, kind0.31.0, Kubernetes1.35.0, Helm3.19.x, kubectl1.35.x, Python3.12 and
uv0.13.13. Linux and Docker Desktop on macOS are the intended Docker environments;
native Windows is not supported (use WSL2). A Podman executable masquerading as
Docker is detected and is not the supported runtime. No daemon is installed or
started implicitly. Default setup requires no Azure/model credentials or paid cloud.

```sh
uv sync --locked
# Optional: checksum-verified workspace-only CLI installation (no runtime/cluster).
bash scripts/install-demo-tools.sh
# A browser is needed for actual rendered-app verification:
uv run python -m playwright install chromium
# On Linux use --with-deps; macOS can use installed Google Chrome automatically.
make doctor
make demo-up                 # app profile; creates, builds, installs and verifies
make demo-up PROFILE=full    # alternatively upgrade app to monitoring + two desks
make demo-verify             # detects recorded installed profile
make demo-access             # prints loopback app URL and exact forward command
make demo-access START=true  # foreground forward; Ctrl-C ends access
make demo-access SERVICE=grafana START=true  # full only
make demo-down
```

The app URL is http://127.0.0.1:18501 while the forward runs. Other full-profile
ports are gateway18080, Prometheus19090, Grafana13000 and Alertmanager19093.
`SERVICE=prometheus|gateway|grafana|alertmanager` selects a forward. Doctor checks
these ports, host CPU/memory/disk and measured Docker-host CPU/memory separately;
8501/8080/9090/3000 are also reported as potentially occupied unrelated ports.
It does not kill a listener. Stop your own conflicting forward before verification.

An earlier Mac run was blocked by its unsupported runtime; run doctor to assess
your current machine. The recorded full-profile Linux CI pass used
2 CPUs,8.32 GB RAM and Docker29.4.2 with cgroupv2; see the
[saved doctor record](evidence/final-integration/github-full-doctor.json) and
[executed results](../REPORT.md). This observed run is not a minimum hardware or
startup-time guarantee.
Full monitoring and Calico have additional consumption beyond application requests;
inspect the actual doctor report and resource settings. Runtime-VM disk availability
is not inferred from free host disk. Successful verification records must identify
the actual machine/runtime and selected profile; a doctor success alone is insufficient.

## Ownership and failure behaviour

`Makefile` calls `scripts/demo.py`; legacy deploy/port-forward scripts are wrappers,
not a second deployment implementation. All Kubernetes calls use context
`kind-bluecrest-demo` and ignored `.local/demo/kubeconfig`. The caller's default
kubeconfig/context is not read or edited. Cloud hooks use a different kubeconfig.

A cluster called bluecrest-demo without this repository's ownership record is
rejected. Reuse/teardown require the repository path, exact Docker node IDs, API
cluster UID and random ownership marker. Initial bootstrap also gives nodes a random
creation label. Node IDs and UID are checkpointed before the ConfigMap write, so a
ConfigMap interruption can resume or be safely torn down using that proof.
Matching cluster names alone never authorize deletion. These guards prevent
operator mistakes; a hostile local administrator can modify the trusted local files.

If bootstrap fails before the API exposes the creation label, ownership cannot be
proven: automation fails closed, retains owner.json/kind.json and refuses deletion.
Inspect `kind get nodes --name bluecrest-demo`, exact Docker container identities,
creation times and `.local/demo/kind.json` manually. Do not delete/adopt an existing
cluster just to make a retry pass. After independently resolving/removing the
incomplete cluster, `make demo-down` clears the stale marker only when kind reports
that the cluster is absent. Do not fabricate marker fields. A dead API may require
this manual inspection even for a previously owned cluster.

Builds require reviewed changes committed, so the image SHA identifies its source.
Helm configuration/cache are workspace-local. A kernel lifecycle lock serializes
up/down mutations and releases automatically after process exit.

Upgrade intent/status is saved before mutations. Partial full installation is not
reported as an installed app profile: verification/access refuse until retrying
`make demo-up` completes. Automatic full-to-app downgrade is refused; use down/up.
Installation and verification are distinct: verification writes passed=false before
checks and only sets true after all required checks complete. Process failures are
nonzero; make conventionally reports its own exit2 for a failed recipe.

Failures retain selected Pod phase/readiness/waiting/termination reasons and exact
inspection commands in this document. To inspect more locally, use only the
owned dedicated kubeconfig and context, for example:

```sh
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig --context kind-bluecrest-demo -n bluecrest get pods
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig --context kind-bluecrest-demo -n bluecrest describe deployment market-explorer
```

Free-text events/logs and Secrets are not CI exports. A failing command reports its
tool/exit; unrestricted output is deliberately omitted. Invalid-chart diagnosis can
also use `helm lint infra/helm/market-explorer` locally.

## Profiles, readiness and verification

App: one Streamlit replica, no token mount, non-root read-only filesystem, writable
bounded /tmp, resource limits, startup/readiness/liveness probes and 30s termination
grace. The Docker command validates the baked CSV before executing Streamlit.
Readiness therefore establishes successful startup dataset validation plus an HTTP
health endpoint; it does not verify every chart, provider, gateway or telemetry query.
Each Markets view also validates source bytes. The browser verifier independently
checks charts, controls, CSV, real scripted MCP, navigation and narrow layout.
Optional model/monitoring absence does not disable the core application. There is
no PDB redundancy claim; schema restricts Streamlit replicas to its tested count1.
Graceful shutdown is configured; actual connection draining is unverified here.

Both profiles install pinned Calico3.33.1 with kind's default CNI disabled and wait
for Calico, Node and CoreDNS readiness. The fetched upstream manifest has a checked
SHA256; external Calico CRDs are not represented as fully locally schema-validated.
Full adds the existing pinned monitoring release, gateway, app network policies and
[fictional desks](TRADING_TEAMS.md). Full verification requires actual targets,
changed operation Counters, alert evaluation health, RBAC/DNS and allowed/denied
traffic. A policy object's presence cannot pass the traffic gate. The incident
workflow separately verifies [human-controlled recovery](INCIDENT_DEMO.md).

Ordinary CI now provisions/verifies/removes app profile on an ephemeral hosted Linux
runner. Full remains a separate manual workflow and is not reported passed when
unexecuted. A temporary CI cluster supplies no persistent reviewer URL. These jobs
are implemented; no remote execution is claimed from local static tests.

## Storage and optional cloud

Down deletes only the owned kind cluster and its in-cluster ephemeral monitoring,
workloads, volumes and namespaces. Local images, CLI binaries, dependency caches,
reports, screenshots, kubeconfig, generated secrets and ownership-free diagnostic
files remain. Secrets `.local/ops-token`, `.local/grafana-password` and kubeconfigs
are ignored, permission-restricted and never artifact-uploaded; remove them manually
when no longer needed. Doctor/verification/diagnostics JSON and selected screenshots
are exportable; owner.json is not an authentication credential but is not exported.

[Optional azd/AKS](AZURE.md) reuses this chart with Terraform-owned infrastructure
and the guarded controller's azd hooks. Bicep files are inactive references;
`infra/azure/values.yaml` remains an active Helm input. Azure requires its separate
configuration, private network access, reviewed plan and paid-resource opt-in.
It is never invoked by local-kind commands or ordinary CI. No replay/batch or
exactly-once scheduling is claimed: the required CSV-on-startup path is preserved.

Sources: [kind release](https://github.com/kubernetes-sigs/kind/releases/tag/v0.31.0),
[Calico kind guidance](https://docs.tigera.io/calico/latest/getting-started/kubernetes/kind).
See REPORT.md for actual results, which distinguish controlled contracts, static
renders, configured CI, executed kind acceptance and unexecuted Azure/live-model acceptance.

## Optional Lens review and implemented investigator

Use [LENS.md](LENS.md) for the desktop setup and existing Prometheus service.
Lens is optional and subject to its installation/licence. Import the dedicated
kubeconfig only after the owned cluster passes verification; the normal kind
operator credential is not read-only and must never be supplied to an agent.

The [investigation Job](INVESTIGATION_JOB.md) is implemented and has an explicit
operator command after a healthy owned full-profile deployment:

```sh
# Starts the finite scripted worker and its verification controls, not kagent.
uv run --locked python scripts/run-investigation-job.py --workload market-explorer
```

Read [REPORT.md](../REPORT.md) for revision-specific execution evidence. This
documentation update does not establish a new live Job, Lens GUI connection or
model assessment. The older [build brief](AGENT_LIFECYCLE_REQUEST.md) is an
acceptance reference, not evidence that this feature remains unimplemented.

