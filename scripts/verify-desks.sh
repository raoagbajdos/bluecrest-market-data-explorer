#!/usr/bin/env bash
# No API identity reaches an LLM. Operator checks use explicit impersonation.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
: "${KUBECONFIG:?Use the dedicated demo kubeconfig via make demo-verify PROFILE=full}"
uv run python scripts/demo.py assert-owned
K=(kubectl --context kind-bluecrest-demo)
mkdir -p .local/evidence/desks
for desk in aurora meridian; do
  ns=desk-$desk
  other=desk-aurora; [[ "$desk" == aurora ]] && other=desk-meridian
  actor="system:serviceaccount:$ns:desk-viewer"
  [[ $("${K[@]}" auth can-i list pods -n "$ns" --as="$actor") == yes ]]
  [[ $("${K[@]}" auth can-i list pods -n "$other" --as="$actor") == no ]]
  [[ $("${K[@]}" auth can-i get secrets -n "$ns" --as="$actor") == no ]]
  "${K[@]}" -n "$ns" rollout status deployment/desk-feed --timeout=120s
  image=$("${K[@]}" -n "$ns" get deployment desk-feed -o jsonpath='{.spec.template.spec.containers[0].image}')
  # A single probe proves DNS and allowed HTTP first, then requires cross-desk
  # HTTP to fail. A missing CNI enforcement makes this Job fail, never skip/pass.
  "${K[@]}" -n "$ns" delete job desk-network-proof --ignore-not-found --wait=true
  cat <<YAML | "${K[@]}" apply -f -
apiVersion: batch/v1
kind: Job
metadata: {name: desk-network-proof, namespace: $ns, labels: {team: $desk, app: network-proof, environment: demo, version: local}}
spec:
  backoffLimit: 0
  activeDeadlineSeconds: 45
  template:
    metadata: {labels: {app: network-proof, team: $desk}}
    spec:
      restartPolicy: Never
      automountServiceAccountToken: false
      securityContext: {runAsNonRoot: true, runAsUser: 10001, runAsGroup: 10001}
      containers:
        - name: proof
          image: $image
          imagePullPolicy: Never
          resources: {requests: {cpu: 25m, memory: 32Mi}, limits: {cpu: 100m, memory: 64Mi}}
          securityContext: {readOnlyRootFilesystem: true, allowPrivilegeEscalation: false, capabilities: {drop: [ALL]}}
          command:
            - python
            - -c
            - |
              import socket, urllib.request
              socket.gethostbyname('kubernetes.default.svc.cluster.local')
              with urllib.request.urlopen('http://desk-feed.$ns.svc.cluster.local:8501/demo.csv',timeout=8) as response:
                  assert response.status == 200
                  assert b'date,symbol,close' in response.read(100)
              socket.gethostbyname('desk-feed.$other.svc.cluster.local')
              try:
                  urllib.request.urlopen('http://desk-feed.$other.svc.cluster.local:8501/demo.csv',timeout=5)
              except urllib.error.HTTPError:
                  raise SystemExit("FAIL: HTTP error proves cross-desk network reachability")
              except (TimeoutError, OSError):
                  print('PASS: DNS, own-desk CSV; cross-desk HTTP denied')
              else:
                  raise SystemExit('FAIL: cross-desk HTTP accessible; policy is not enforced')
YAML
  if ! "${K[@]}" -n "$ns" wait --for=condition=complete job/desk-network-proof --timeout=60s; then
    "${K[@]}" -n "$ns" logs job/desk-network-proof
    exit 1
  fi
  "${K[@]}" -n "$ns" logs job/desk-network-proof > ".local/evidence/desks/$desk.txt"
  "${K[@]}" -n "$ns" get deployments,services --as="$actor" > ".local/evidence/desks/$desk-view.txt"

done
echo 'PASS: both scoped identities, DNS/CSV paths and actual cross-desk traffic rejection'
