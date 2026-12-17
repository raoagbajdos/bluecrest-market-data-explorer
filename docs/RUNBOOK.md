# Operational runbook
All Kubernetes commands below require `--context kind-bluecrest-demo -n bluecrest`.
Do not infer a deployment target from the current context. No paid cluster is needed.

| Symptom | Inspect | Evidence and next decision |
|---|---|---|
| Container fails to start | `docker logs CONTAINER`; `uv run python -m market_explorer.startup` | CSV validation errors require repairing source data, then rebuilding. Do not bypass preflight. |
| Pending Pod | `kubectl describe pod POD` | Events identify resource pressure, scheduling or volume problems. Compare requests with node capacity. |
| CrashLoopBackOff | `kubectl logs POD --previous`; `kubectl describe pod POD` | Exit code and startup logs distinguish invalid CSV, permissions and process errors. |
| Failed readiness | `kubectl describe pod POD`; `kubectl logs POD` | Check port 8501 and /_stcore/health; readiness removes Service endpoints, liveness restarts. Startup probe gates other probes. |
| Image pull failure | `kubectl describe pod POD`; `kind get nodes --name bluecrest-demo` | Load the exact built image tag into this cluster. Default pullPolicy Never deliberately avoids remote fallback. |
| Service unavailable | `kubectl get svc,endpointslices,pods -o wide` | Selector app=market-explorer must match ready Pods; targetPort http maps to 8501. |
| Slow dashboard | `kubectl top pod` if metrics installed; inspect logs | Compare dataset size and request timings, CPU throttling and memory. No production SLO is claimed. |
| Stale/invalid CSV | provenance hash, startup validation log, image tag | Small demo CSV is baked into image; rebuild after changing it. Never silently fill prices. |
| MCP unavailable | `uv run python -m market_explorer.market_mcp` (use protocol client for calls), Codex MCP status | Check trusted project configuration, uv cwd, SDK lock and stderr. Stdout is protocol only. |
| Provider outage | agent trace and error status | Scripted mode remains usable. Provider availability must not determine Kubernetes liveness. |
| Diagnostic denied | inspect dedicated kubeconfig expiry and RBAC | Refresh one-hour token with scripts/diagnostic-identity.sh. Never fall back to administrator credentials. |

## Local deployment
`bash scripts/deploy-local.sh` builds a unique tag once, creates only bluecrest-demo,
loads that tag, installs Helm, waits, then tests Service and port-forward HTTP.
`kubectl --context kind-bluecrest-demo -n bluecrest port-forward svc/market-explorer 8501:8501`.
Review application render tests separately: health HTTP alone does not exercise Streamlit charts.

RollingUpdate uses surge=1/unavailable=0 for one replica. Streamlit uses persistent browser
connections and in-memory session state. A replacement Pod loses those sessions. Multiple
replicas need connection affinity and appropriate shared state; replicas alone do not guarantee continuity.

## Failure exercises (explicit opt-in local commands)
Record the working revision with `helm history market-explorer -n bluecrest --kube-context kind-bluecrest-demo`.
Delete only a selected application Pod using the explicit context; wait for a different Pod UID
and ready deployment. The Deployment controller replaces it.
Break a rollout using `helm upgrade market-explorer infra/helm/market-explorer --kube-context kind-bluecrest-demo -n bluecrest --reuse-values --set image.tag=intentionally-missing`.
Observe ImageNeverPull and bounded failed rollout. Restore explicitly with `helm rollback market-explorer REVISION --kube-context kind-bluecrest-demo -n bluecrest --wait --timeout 120s`.
Kubernetes does not automatically roll back failed Deployments.
Test invalid startup CSV using the ingestion tests; no valid-data health claim should precede validation.

## Diagnostic identity
`scripts/diagnostic-identity.sh` provisions a separate namespace-scoped ServiceAccount and
writes a one-hour kubeconfig under ignored .local. It tests actual allowed reads and denied
Secret/exec/mutation operations. RBAC lists Pods/events namespace-wide because native RBAC
cannot constrain list by labels; MCP filters application results. Use a dedicated demo namespace.
Never mount this identity into the application.

## Optional NetworkPolicy
The chart's disabled-by-default profile denies application egress and permits ingress only
from Pods labelled access=market-explorer. Standard policy cannot allow provider hostnames.
A live mode needs a separately designed egress gateway or appropriate IP policy.
The stock kind CNI's policy support depends on the actual node/CNI version; YAML acceptance
is not evidence of enforcement. Check [kind configuration](https://kind.sigs.k8s.io/docs/user/configuration)
and [Kubernetes NetworkPolicy](https://kubernetes.io/docs/concepts/services-networking/network-policies/).
Before claiming enforcement, enable profile then run labelled curl Pod (must succeed), unlabelled
curl Pod (must time out), and an app-network egress test (must fail). This profile is unverified locally.

Cleanup: `kind delete cluster --name bluecrest-demo` only. Remove .local credentials separately.

`bash scripts/failure-exercises.sh` automates these exercises with explicit rollback cleanup. It is implemented but unverified locally because the Podman VM stops immediately. Run only after a healthy demo installation.

## Full observability profile

The current profile is described in [OBSERVABILITY](OBSERVABILITY.md) and
[DEMO](DEMO.md). `bash scripts/deploy-observability.sh` installs the pinned community
stack and gateway only in the named local kind demo. `scripts/port-forward.sh`
accepts `app`, `gateway`, `prometheus`, `grafana` or `alertmanager`; all listen only
on loopback. Grafana credentials live in ignored local files/Secrets, never URLs.

The app retains `automountServiceAccountToken: false`. Gateway SA `ops-gateway`
can read namespaced Deployments, ReplicaSets, Pods, events and logs, with no Node,
Secrets, exec, attach, proxy, mutation or impersonation permission. The verifier
mints a short-lived token for this actual identity to test allowed and denied
operations; administrative impersonation is not accepted as equivalent evidence.

For a host-run gateway, set only its restricted `DIAGNOSTIC_KUBECONFIG`, trusted
`OPS_NAMESPACE`/`OPS_KUBE_CONTEXT=kind-bluecrest-demo`, `OPS_PROMETHEUS_URL` and
`OPS_GATEWAY_TOKEN`. Run `uv run uvicorn market_explorer.ops_gateway:app --host
127.0.0.1 --port 8080`, with `OPS_METRICS_PORT=9101` if the host app already owns
9100. The Streamlit process needs only `OPS_GATEWAY_URL` and the shared token,
never the kubeconfig. In-cluster gateway uses its dedicated SA instead.

Gateway operation workers have an eight-second wall-clock deadline and bounded
cleanup, one worker at a time. Busy/timeout/configuration failure returns unavailable;
do not retry by giving it admin credentials. Authentication failures and oversized
requests are counted as actual rejected requests. Local tokens are service-level
authentication, not enterprise user identity or tenant isolation.

The older optional policy description above is superseded by the current chart:
it permits app → gateway/DNS, gateway → monitoring/API, and monitoring → metrics.
It defaults off because CNI enforcement is unverified. Default kind therefore does
not establish network prevention of the app reaching raw Prometheus. Validate an
enforcing CNI with allowed/denied connectivity before claiming this boundary.

## ApplicationScrapeUnavailable

Inspect `up{namespace="bluecrest",service="market-explorer"}` and target discovery.
The rule includes absence as well as a discovered down target. Check the metrics
listener, named Service port, endpoints, ServiceMonitor label/namespace selection
and generated Prometheus configuration. A healthy Streamlit `/_stcore/health` does
not prove a metrics scrape. The verifier requires an actual changed operation
Counter and dataset Gauge in stored samples. Never disable application monitoring
to hide a broken target.

## DeploymentRolloutStalled

Inspect observed generation, updated/ready/available replicas and `Progressing`
conditions. Follow actual ReplicaSet/Pod owner references and waiting reasons.
An unavailable new image can leave the previous replica healthy; an availability
alert need not fire. Use the operator-only `incident-demo.sh image` exercise, inspect
its evidence, and let it restore/verify the known-good revision. The agent cannot
restart, scale, patch or roll back anything.

## ContainerRepeatedlyRestarting

Compare the cumulative restart count with a windowed `increase` estimate, container
state and timestamps. Read bounded approved-container logs only when relevant.
Restart counts do not themselves prove the cause; a replacement Pod may reset them.
The gateway does not gain Node or Secrets reads to fill an optional information card.

## DeploymentReadinessSustained

Compare desired and available replicas, Pod Ready condition and EndpointSlices.
“Running” is not sufficient. A failed readiness probe removes traffic eligibility;
liveness asks whether to restart a process. `incident-demo.sh readiness` changes a
disposable probe path, observes the result, restores it and checks recovery.

## GatewayElevatedErrors

Inspect controlled `error|rejected|unavailable|timeout` request statuses, traffic
counts and durations. The rule waits for sufficient traffic and sustained duration;
a few low-traffic failures must not produce an unsupported rate alert. Confirm
token configuration, approved operation/argument shape and actual upstream health.
`incident-demo.sh gateway-errors` generates a bounded set of real invalid requests
then a valid health request. It does not assert alert firing without observing it.

## Warming up, stale or unavailable metrics

Warming up means missing usable observations, not zero usage. Stale refers to the
latest raw source scrape being older than 120 seconds, separately from query/fetch
time. An unset resource limit is not zero; a low-count Histogram cannot establish
meaningful p95. Node measurements describe kind's container/VM environment.
Monitoring failure must leave Markets usable and must not launch a model request.

Useful local checks, once the daemon/tools work:

```sh
bash scripts/verify-observability.sh
kubectl --context kind-bluecrest-demo -n monitoring get pods,servicemonitors,prometheusrules
kubectl --context kind-bluecrest-demo -n bluecrest get deployments,pods,services,endpointslices
```

No Metrics Server/HPA, external notifications, persistent storage or live model
quality has been verified. See REPORT for exact executed results and runtime blockers.

## Overnight incident decision guide

Use only the configured environment's verified gateway and named catalogue IDs.
Facts cite fresh evidence; hypotheses and missing evidence stay separate. Reads
can expose sensitive content: prefer the typed summaries, not raw YAML or logs.

| Symptom | Checks and evidence limits | Proposed action, risk and verification |
| --- | --- | --- |
| Stalled rollout | Compare desired/updated/ready/available and observed generation; inspect owned conditions/events and endpoints. Old ready replicas may still serve. | Propose review/rollback to a known revision only after binding UID/generation/resourceVersion and external approval. Rollback can interrupt traffic. Verify fresh rollout and actual Service traffic; escalate unknown revision ownership. |
| Restarts/OOM | Five-minute reset-aware restart increase, current/last termination reason/time, memory working set versus configured request/limit and interval trend. Deleted Pod history is unavailable. | Review resource requests, application leaks and limits; avoid blind repeated restarts. A restart discards process state and does not fix a leak. Verify new observations across a full window; escalate absent historical evidence. |
| CPU pressure | Usage is millicores; requests/limits are cores. Check throttled-period ratio and workload demand; unset denominator is unknown. | Review CPU configuration/capacity with owner. Scaling or changing limits is a mutation and needs approved capacity/session design. Verify latency and throttling after a reviewed change, not merely Running phase. |
| Pending Pods/storage | Inspect Pod age, owned scheduling events and termination state. Node/PVC/inode collectors are not configured, so their absence cannot prove healthy infrastructure. | Escalate to the separately scoped platform/storage operator. Do not drain/cordon/delete nodes or PVCs. Confirm scheduling and endpoints after the owner action; storage actions can lose data. |
| Slow application | Check request rate, errors and sufficiently sampled p95/p99, plus CPU/memory. Low traffic cannot produce a trustworthy percentile. | Investigate dependencies and resource pressure before proposing changes. Verify the same latency window and actual requests after owner action; retain uncertainty when samples are sparse. |
| Missing telemetry | Check Service/ServiceMonitor discovery, actual target health, current raw sample time, rule evaluations and changing counters. Query time alone is insufficient. | Repair the telemetry path through its authorised owner. Do not declare workload healthy or repeatedly restart it. Verify fresh samples/rules and any separately authorised notification delivery. |

Diagnostic operator equivalents always specify the dedicated kubeconfig, context,
namespace, resource and timeout. For example, with operator-selected trusted values:

```sh
kubectl --kubeconfig "$REVIEW_KUBECONFIG" --context "$REVIEW_CONTEXT" -n bluecrest get deployment market-explorer --request-timeout=5s
kubectl --kubeconfig "$REVIEW_KUBECONFIG" --context "$REVIEW_CONTEXT" -n bluecrest rollout status deployment/market-explorer --timeout=20s
```

These are operator commands, not strings accepted by unattended tools. `rollout
restart`, `rollout undo`, `scale`, `patch`, `apply`, `delete`, `drain` and `cordon`
are mutations. `exec`, `cp`, `debug`, arbitrary `get --raw`, `proxy`, unrestricted
port-forward and `config view --raw` are excluded from unattended investigations.
Nighttime and model confidence confer no additional rights. Proposal expiry or a
changed target/UID/generation/resourceVersion requires fresh investigation and new
external approval; writing a report does not page anyone or verify recovery.


### Opt-in scheduled SRE collection

The existing investigation worker has a fixed five-observation SRE plan:
Deployment details → owned Service endpoints → owned Pod termination summaries →
reset-aware five-minute restart increase → review-only recovery proposal. It uses the existing operations MCP,
release checks, disclosure policy and shared budget (six scripted decisions,
five tool calls, zero model API calls). Run it once with:

```sh
uv run python -m market_explorer.investigation_job --workload incident-demo --overnight --stdout
```

For local scheduling state, trusted operator configuration must first select a
fully registered target. `--scheduled --state-directory .local/overnight-prod`
wraps that plan with a nonblocking lock, fifteen-minute cooldown, forty-second
deadline and twenty-four-report retention. Supply those flags with the same
workload/release and `--stdout`. Use separate state directories per environment.
Suppression is reported explicitly; a persisted failed investigation still gives
a failing process exit. Reports are sanitized by the existing runtime and contain
no raw logs, prompts, hidden reasoning or credentials. A collection result with
unknown health does not establish recovery.

The Helm `overnight` profile is opt-in, initially suspended and requires an
operator-provisioned `existingClaim`, gateway, target registry and enforcing-network
profile. It does not provision a PVC or enable cloud spending. Its CronJob uses
`concurrencyPolicy: Forbid`, no retries, a 180-second Job deadline, a tokenless
ServiceAccount and a fixed writable PVC mount `/var/lib/bluecrest/overnight`.
Keep claims separate per environment; confirm storage ownership and private report
access. Explicitly review the schedule and unsuspend only after actual gateway,
API identity and NetworkPolicy connectivity checks pass. Rendered policy objects
and unit tests are not evidence of enforcement or a successful overnight run.

Neither the worker nor CronJob sends notifications, uses hosted inference or
executes a recovery proposal. Authenticated notification delivery, external human
approval/execution and multi-host durable scheduling remain production work.
