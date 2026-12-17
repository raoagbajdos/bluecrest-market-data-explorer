# Fictional desk boundaries

Full reviewer profile adds `values-desks.yaml` to the same application Helm release.
`desk-aurora` and `desk-meridian` are fictional business desk namespaces. Each has
one small synthetic CSV HTTP workload built from the existing application image;
these are not real feeds, execution engines or market entitlements.

Each namespace has its own `desk-viewer` ServiceAccount and RoleBinding. That role
can get/list Pods, Services, events, Deployments and ReplicaSets only in its desk.
It cannot read Secrets, mutate workloads or inspect the other desk. No API token is
mounted into the synthetic workload. An operator uses explicit impersonation to
prove allowed/denied reads and print the scoped operational view; no UI selector or
agent instruction acts as authorization. The investigation agent retains its
existing approved bluecrest workload scope and gains no desk/cluster credentials.

A ResourceQuota bounds aggregate requested CPU/memory, limits and Pod count.
Workload requests/limits constrain each replica; labels identify team, app,
environment and image version. Replicas remain one. This is an allocation example,
not a measured production sizing recommendation.

NetworkPolicy selects all desk Pods and denies traffic by default. Allowed paths:

- Same-desk HTTP to port8501 for the synthetic CSV.
- Desk DNS to labelled CoreDNS in kube-system, UDP/TCP53.
- Monitoring namespace ingress to port8501 (reserved synthetic HTTP path; no claim
  that this CSV server emits Prometheus metrics).

Cross-desk HTTP has no ingress or egress allowance. `scripts/verify-desks.sh`
first proves both service names resolve, own-desk CSV HTTP succeeds, then requires
cross-desk HTTP failure from a real disposable Job in each namespace. If a CNI does
not enforce policies, the forbidden call succeeds and the Job fails. DNS failure or an HTTP error response cannot masquerade as a cross-desk rejection:
an HTTP response proves the forbidden network path was reached. Root reviewer setup installs an
enforcing CNI; default kind networking alone is not considered proof.

```sh
make demo-up PROFILE=full
make demo-verify PROFILE=full
# Scoped identity/network checks can also be repeated after ownership validation:
KUBECONFIG=.local/demo/kubeconfig bash scripts/verify-desks.sh
```

Jobs and scoped text results remain under the demo namespaces and
`.local/evidence/desks`; teardown deletes cluster resources and retains local
reports/images. Proof Jobs are replaced on repeated checks. Current implementation
received Helm rendering and strict Kubernetes1.35 schema validation (20 resources
for base+desks), shell and YAML checks. Actual RBAC, CNI traffic and resource
allocation remain unverified until the real reviewer environment completes.
Namespaces, quotas and this limited traffic test do not establish hostile multi-
tenant security, kernel isolation or production network controls.
