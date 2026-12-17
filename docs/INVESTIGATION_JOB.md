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

Operator verification additionally checks the report's typed incident schema,
semantic facts/references, requested workload, complete termination, complete
release identity and recorded build commit. It binds the actual Job-owned Pod's
runtime image ID to the ready application image ID. Existing worker identities or
policies must carry this repository's ownership labels; the gateway policy must
be owned by the known Helm release before it can be refreshed.

Before negative network probes, a separate token-free operator control Job
establishes TCP reachability of the API, desk and Prometheus targets. That control
has a distinct label and no gateway credential. Negative worker probes accept
only connection timeouts as evidence of a drop: connection refusal, DNS failure
or HTTP rejection cannot masquerade as CNI isolation. This local control Job is
not the restricted worker and is not an enterprise network design.

Review follow-up: nine focused tests passed (4.37s), including foreign identity/
policy rejection, forged completed-result rejection and connection-refusal failure.
Actual traffic acceptance still requires the supported named-cluster run.

Image acceptance is now part of `demo-up`, between build and kind image load.
A network-disabled, read-only container executes the installed release CLI as
UID10001, compares all reviewed releases/source with the host, and records the
observed local image ID separately from an unknown registry digest. Failure leaves
`image-release.json` nonpassing. This is an executable acceptance check, not a claim
that this Mac successfully ran Docker.

The full workflow explicitly runs the worker/operator verification before incident
injection and uploads only selected image/worker/network/cancellation JSON. A
separate token-free sleeping control Job tests cancellation: foreground deletion
must remove its Pod before the check passes. This tests Kubernetes cleanup, not
cancellation of an unexecuted hosted model request. Worker and control Jobs remain
bounded by deadlines and TTL; controls receive no gateway credential.

Static platform verification passed eight base profiles (64 resources), full
(28), Azure app (4) and worker (14), with zero invalid/errors/skips. Missing worker
gateway, disabled worker network policy and invalid deadline are rejected. Focused
image/lifecycle/worker tests passed32 cases; actual container/worker/CNI evidence
still requires the supported runtime and is recorded separately in REPORT.

The positive reachability control runs in `monitoring`, whose namespace is already
admitted by the desk ingress policy. A generic `bluecrest` control would itself
be denied by that independent policy and could not establish target availability.
All control ownership reads, creation, wait, logs and deletion explicitly select
`monitoring`. The control uses its default ServiceAccount with token mounting
disabled, a distinct selector and no gateway credential. The restricted worker
and its negative probes remain in `bluecrest`; no policy or Role was broadened.

Follow-up controlled verification: 15 worker/operator tests passed in 4.51s,
including the control namespace/identity, unchanged worker template and foreign
monitoring-Job rejection. Live traffic evidence remains a separate CI result.


## Executed supported-runner acceptance

Full workflow [50095179621](https://github.com/raoagbajdos/bluecrest-market-data-explorer/actions/runs/50095179621)
passed at `1bea41099c414e99fd39f70edf4cecefe2e4110e`: the actual Job completed,
used three scripted decisions and two real gateway-backed MCP calls, and recorded
`operations-1.0.0` plus the empty advisory-memory snapshot. All six network checks
passed: no API token, connected authenticated gateway, rejected unapproved workload,
and denied API/desk/Prometheus TCP destinations after reachable operator controls.
Cancellation removed the owned control Job and its Pod. Monitoring, desk separation,
incident/rollback and owned cluster cleanup also passed. This is an ephemeral Linux
kind result, not a local-Mac deployment, paid inference or enterprise tenant proof.

[Worker report](evidence/agent-lifecycle/worker-1bea410.json),
[network proof](evidence/agent-lifecycle/worker-1bea410-network.json),
[cancellation proof](evidence/agent-lifecycle/worker-1bea410-cancellation.json)
and [complete verification](../REPORT.md) retain their evaluated identities.
The earlier offline counts above remain historical controlled checks; they are not
added to the405 collected tests or29 overlapping reference cases from current CI.
