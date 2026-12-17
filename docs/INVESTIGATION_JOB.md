# Finite in-cluster investigation

Implemented operator command (run only after the owned full profile is healthy):

```sh
uv run python scripts/run-investigation-job.py --workload market-explorer
```

The operator verifies repository ownership and the installed full profile, renders
the existing chart with the recorded image, and creates the explicitly selected
Job. It never changes the gateway Role. Its gateway NetworkPolicy is refreshed
from that same chart to admit this worker; the worker policy allows only gateway
HTTP and DNS. Disabling the worker in normal Helm values renders no worker Job,
ServiceAccount or worker policy. Running the operator command again replaces only
a Job with the matching repository-owner label and investigation purpose.

The worker invokes the existing operations loop and real MCP subprocess using
three scripted decisions: deployment, events, finish. Its two-tool budget and
existing timeouts apply. It records a reviewed operations release. Scripted is not
a live model assessment; live mode is rejected because no approved model gateway
route is implemented. No internet-wide HTTPS exception is added.

The worker receives the gateway bearer credential by Secret reference. It receives
no Kubernetes API token or operator kubeconfig. The gateway remains the only API
identity. Its service-level credential does not establish enterprise per-user
entitlements. Namespace operators who can create labelled Pods remain trusted;
NetworkPolicy labels are not an authenticated tenant identity.

The Job uses non-root execution, seccomp, dropped capabilities, no privilege
escalation, read-only root, bounded temporary storage/resources, deadline, zero
retries and completed-Job TTL. Kubernetes does not execute Docker HEALTHCHECK;
the finite worker command replaces the dashboard command and exits on completion.
Failure/unavailable terminal states exit nonzero and cannot create a passing report.
Results are written to `.local/evidence/investigation-job.json`, excluding rejected
payloads, credentials and raw logs. Historical lessons never establish current facts.

Helm and controlled worker boundary tests are separate from live acceptance. The
current unsupported local container runtime prevents a local Job/CNI acceptance
claim. Run the operator command and network verification on the supported named
kind environment; missing monitoring remains unavailable, never a healthy zero.
Cancellation uses explicit operator deletion of the owned Job; it is not a model
tool. TTL removes completed resources but is not an exactly-once guarantee.

The operator runner also creates a finite network-proof Job with the same worker
ServiceAccount and Pod selector. It requires DNS resolution before denial checks,
a connected authenticated gateway result, rejection of an unapproved workload,
absence of the API token, and TCP rejection to the Kubernetes API, a desk namespace
and the unexpected Prometheus destination. This prevents a DNS failure being
misreported as network isolation. Results are selected booleans in
`.local/evidence/investigation-network.json`; prior success is cleared before a
new run. A failing network proof keeps the operator command nonzero.

Executed offline verification: four focused worker boundary/rendered-chart tests
passed (3.07s); Ruff lint/format and diff whitespace checks passed. These tests
establish configuration and early rejection, not a live Job or CNI enforcement.
