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
