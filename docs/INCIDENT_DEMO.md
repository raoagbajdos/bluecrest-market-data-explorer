# Human-controlled incident demonstration

This operator workflow uses only the owned `kind-bluecrest-demo` environment and
its dedicated kubeconfig. Every command first invokes the reviewer ownership guard.
Failure injection/recovery are shell operator actions, never runtime agent tools.
Run the full reviewer profile before collecting operations-agent evidence.

```sh
make demo-up PROFILE=full
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
bash scripts/incident-demo.sh prepare
bash scripts/incident-demo.sh break
bash scripts/incident-demo.sh collect
# In the UI: Investigate → incident-demo; collect permitted evidence.
# Human decision, separate explicit invocation:
bash scripts/incident-demo.sh recover
bash scripts/incident-demo.sh cleanup
```

Prepare creates one disposable `incident-demo` Deployment/Service using the existing
image and a tiny Python HTTP server. RollingUpdate defaults keep the healthy old
replica while a deliberately missing new image cannot start. Break waits at most
90 seconds for the deliberately broken rollout and requires that it did not
complete. Collect verifies the failed revision condition independently, remaining
available replicas, ready Service endpoints and independent operator HTTP plus in-cluster Service DNS/HTTP requests.
Recovery explicitly rolls back and waits at most120 seconds, then repeats evidence
collection expecting updated/ready replicas equal the desired count.

`incident-report.py` calls the existing production operations-agent entry point
with forced scripted decisions and real read-only MCP/gateway evidence. No live
model call is made. Its observed deployment-count fact must match the independent
Kubernetes observation; no rigid tool sequence is required by the report check.
Failed/partial dependencies remain visible in `agent_status`; other incident
findings are not automatically graded as correct. Full live-model explanation
quality is not established by this scripted demonstration.

Reports in `.local/evidence/incidents/{broken-revision,recovered}.json` contain
image/build identifier, generation, selected counts/conditions, report timestamp,
agent facts/evidence references, endpoint count, connectivity result and checks.
The synthetic HTTP server does not calculate prices, so dataset use is explicitly
not applicable. Raw logs, credentials, full objects and provider reasoning are not
exported. Reports survive cluster cleanup and should be reviewed/deleted locally.

Ports18080/18081 are loopback-only temporary forwards; collisions fail explicitly.
An existing trusted OPS_GATEWAY_URL/token may be supplied; otherwise collection
forwards the installed gateway and reads ignored `.local/ops-token`. The operator HTTP check uses API-server port-forward. A separate bounded,
non-root proof Job must reach the incident Service through in-cluster DNS/ClusterIP;
its failure cannot be replaced by endpoint presence or port-forward success. Probe
Jobs retain no API token, use the healthy main application image, and are replaced
on the next collection only after their ownership label is checked.
Do not equate old-replica availability with new-revision readiness or endpoint
presence with end-to-end connectivity.

The older `image`, `readiness`, `startup-delay` and `gateway-errors` exercises remain
available for compatibility and are also ownership-guarded. They retain their
bounded automatic cleanup behaviour; the new explicit prepare/break workflow waits
for human recovery across separate commands. An existing incident Deployment with
missing controlled-incident ownership label is rejected instead of adopted. The
same protection applies independently to the incident Service and proof Job.

Static checks passed; no completed live incident/recovery is claimed on this
machine while its container runtime is unavailable. See REPORT.md for actual runs.
