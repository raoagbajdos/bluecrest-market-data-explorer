# Optional Lens desktop review

**Status: documented setup, not an executed acceptance result.** This guide is
based on repository source at `0da7a47e9c243eafe197785aff86e615e719f608` and official
Lens documentation checked on 17 December 2026. No successful cluster connection,
Lens GUI session, or Lens metrics display was established during this documentation
update. Record subsequent results in [REPORT.md](../REPORT.md).

Lens is an optional desktop Kubernetes IDE for the reviewer. The Streamlit
application, bounded operations gateway, Prometheus and Grafana remain independently
usable. This integration does not embed Lens in Streamlit, install a Lens server in
the cluster, or connect to BlueCrest infrastructure.

## 1. Establish the existing local environment first

Follow [the reviewer environment guide](REVIEWER_ENVIRONMENT.md) for Docker,
Python, uv, browser and workspace CLI prerequisites. Run these commands from the
repository root after committing reviewed source; the image identifies that commit.

```sh
# Check the full profile's prerequisites before creating any local resources.
make doctor PROFILE=full

# Create or upgrade only this repository's owned, disposable kind environment.
# Full adds the existing monitoring, gateway and synthetic trading-desk examples.
make demo-up PROFILE=full

# Require actual checks for the recorded profile; setup alone is not acceptance.
make demo-verify

# Print the application URL and exact loopback forwarding command.
make demo-access

# Start the application forward in this terminal; Ctrl-C stops that forward.
make demo-access START=true
```

Use `make demo-up PROFILE=app` when only the application is required. That profile
does not supply the monitoring views below. A failed full installation must be
resolved through the existing controller, not treated as a successful app profile.
Do not adopt a same-named cluster or edit ownership records to bypass a failure.

## 2. Connect Lens to the dedicated kubeconfig

Install and activate Lens under an appropriate licence. The
[licensing FAQ](https://docs.lenshq.io/faq/subscription-and-licensing/) describes
Lens ID and subscription eligibility; enterprise use must not be assumed free.
Lens absence does not fail the application's core verification.

In Lens, open **Preferences → Kubernetes → Manage Kubeconfigs → Add from
filesystem** and select the absolute path to this checkout's
`.local/demo/kubeconfig`. Open **Kubernetes Clusters → Local Kubeconfigs**, then
select context **`kind-bluecrest-demo`**. This follows the official
[local-cluster setup](https://docs.lenshq.io/k8slens/getting-started/add-clusters/add-local-cluster/).
Do not merge this configuration into a global kubeconfig or commit its contents.

**This kind kubeconfig is an operator credential, not a read-only identity.**
Read-only commands and careful UI use do not reduce its granted permissions. The
application's gateway uses a separate restricted identity; Streamlit has no
Kubernetes API token. A future restricted reviewer configuration needs its own
credential, Roles/RoleBindings, and verified denials.

These read-only checks use the same explicit file and context. The workspace
binary path assumes the optional repository CLI installer was used.

```sh
# Show workload summaries without dumping configuration or credentials.
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig \
  --context kind-bluecrest-demo -n bluecrest get deployments,pods,services

# Observe this specific rollout; this command does not initiate a deployment.
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig \
  --context kind-bluecrest-demo -n bluecrest \
  rollout status deployment/market-explorer --timeout=30s

# Discover the configured monitoring Service and its exposed ports.
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig \
  --context kind-bluecrest-demo -n monitoring \
  get service bluecrest-monitoring-kube-prometheus

# Check an operator permission without exercising it. This may correctly say yes:
# it describes this operator identity, not the restricted runtime gateway.
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig \
  --context kind-bluecrest-demo -n bluecrest auth can-i patch deployments
```

## 3. Reuse Prometheus; do not install a second stack

Both [`scripts/demo.py`](../scripts/demo.py) and
[`scripts/verify-observability.sh`](../scripts/verify-observability.sh) configure
the following service. This is a source-backed expectation; the preceding command
must establish that it exists in the reviewer's running cluster.

| Lens setting | Expected local value |
| --- | --- |
| Prometheus service address | `monitoring/bluecrest-monitoring-kube-prometheus:9090` |
| Installation | Existing `bluecrest-monitoring` Helm release |
| Provider to inspect | Prometheus Operator / matching kube-prometheus provider |
| Namespace | `monitoring` |

Use Lens cluster settings to select the matching provider and existing service
when autodetection is insufficient. The official
[metrics guide](https://docs.lenshq.io/k8slens/cluster/cluster-metrics/) explains
provider selection and service-address format. Provider/query compatibility and
access must still be tested. Do not enable Lens's installation toggles for another
Prometheus, kube-state-metrics or node-exporter deployment.

The existing local stack uses ephemeral storage and short retention; it provides
no production monitoring availability or external notification guarantee. A
missing graph must remain unavailable while service discovery, permissions,
scrape targets and query compatibility are investigated. Broader gateway privileges
are not a fix for a desktop metrics problem.

## 4. Review evidence in the UI

Inspect `bluecrest` Deployments and Pods, ready replicas, restart counts, events,
probes, requests/limits, Services, and scoped RBAC. Compare the actual container
image with the recorded demo build. Inspect the two synthetic desk namespaces only
within the demo scope. Free-text logs/events may contain sensitive information in
a real environment; do not paste them into models or export them indiscriminately.

Use the existing alternatives in separate terminals when useful:

```sh
# Open the existing dashboards through loopback forwards; neither installs software.
make demo-access SERVICE=grafana START=true
make demo-access SERVICE=prometheus START=true
```

Record Lens version, licence prerequisite, commit, context, profile, observed
workloads, metrics outcome and any blocked capability. A screenshot supports the
specific displayed state, not network isolation or successful incident recovery.
The [evaluation strategy](EVALUATION_STRATEGY.md) keeps these evidence categories
separate. Use [the existing controller](REVIEWER_ENVIRONMENT.md) for eventual
cleanup; do not delete arbitrary resources through Lens.

## 5. Optional Lens MCP: developer-only and disabled by default

Lens has an [MCP integration](https://docs.lenshq.io/k8slens/mcp-server/getting-started/)
requiring a running desktop and a Plus, Pro or Enterprise subscription. If an
operator explicitly chooses it, copy configuration from their installed Lens;
the bundled executable and socket paths vary by machine. Do not add guessed
personal paths or automatic Lens registration to the repository's root MCP setup.

The [access model](https://docs.lenshq.io/k8slens/mcp-server/how-it-works/) can reach
all clusters known to that Lens instance. Its kubectl tool is read-only, but other
tools can prepare changes or alter Lens state. Review connected clusters and
client approvals before enabling it. It does not replace the application's
restricted gateway, become a runtime dependency, or establish enterprise
authorization. See [the lifecycle request](AGENT_LIFECYCLE_REQUEST.md) and
[production roadmap](PRODUCTION_ROADMAP.md) for those separate proposals.

## Lifecycle worker review

The explicitly invoked `ops-investigator` Job is described in
[INVESTIGATION_JOB.md](INVESTIGATION_JOB.md). Use the same existing cluster and
Prometheus instance. Inspect its finite status, non-root security context,
`automountServiceAccountToken: false`, Secret reference (never its value), and
worker/gateway NetworkPolicy selectors. A rendered Job is not an executed Job;
Lens access still uses the operator credential described above. No Lens GUI
acceptance was performed during the worker implementation.
