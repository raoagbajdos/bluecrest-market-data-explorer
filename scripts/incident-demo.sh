#!/usr/bin/env bash
# Mutating operator CLI, never an agent tool. Owns only disposable incident-demo.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
uv run python scripts/demo.py assert-owned
K=(kubectl --context kind-bluecrest-demo -n bluecrest)
[[ $(kubectl --context kind-bluecrest-demo config view --minify -o jsonpath='{.contexts[0].context.cluster}') == kind-bluecrest-demo ]]
case "${1:-}" in
  prepare|break|collect|recover|cleanup|image|readiness|startup-delay|gateway-errors) exercise=$1 ;;
  *) echo 'Usage: incident-demo.sh image|readiness|startup-delay|gateway-errors' >&2; exit 2 ;;
esac
# Never overwrite or delete an unrelated same-named Service or Deployment.
for kind in deployment service; do
  identity=$("${K[@]}" get "$kind" incident-demo --ignore-not-found -o jsonpath='{.metadata.name}:{.metadata.labels.demo-purpose}')
  [[ -z "$identity" || "$identity" == incident-demo:controlled-incident ]] || {
    echo "Refusing unrelated $kind/incident-demo" >&2; exit 1;
  }
done
# Persistent scenario commands require ownership labels and explicit human recovery.
if [[ "$exercise" =~ ^(break|collect|recover|cleanup)$ ]]; then
  [[ $("${K[@]}" get deployment incident-demo -o jsonpath='{.metadata.labels.demo-purpose}') == controlled-incident ]]
  case "$exercise" in
    break)
      "${K[@]}" set image deployment/incident-demo app=bluecrest-deliberately-missing:invalid
      if "${K[@]}" rollout status deployment/incident-demo --timeout=90s; then
        echo 'Broken revision unexpectedly became healthy' >&2; exit 1
      fi
      # An API/connection error is not evidence of the intended failed revision.
      [[ $("${K[@]}" get deployment incident-demo -o jsonpath='{.status.conditions[?(@.type=="Progressing")].reason}') == ProgressDeadlineExceeded ]]
      echo 'Rollout did not complete; collect evidence, then explicitly recover.'  ;;
    collect) uv run python scripts/incident-report.py ;;
    recover)
      "${K[@]}" rollout undo deployment/incident-demo
      uv run python scripts/wait-incident-recovery.py
      "${K[@]}" rollout status deployment/incident-demo --timeout=120s
      uv run python scripts/incident-report.py --recovered ;;
    cleanup) "${K[@]}" delete deployment,service incident-demo --wait=true --timeout=90s ;;
  esac
  exit 0
fi
if [[ "$exercise" == gateway-errors ]]; then
  umask 077
  mkdir -p .local/evidence
  "${K[@]}" port-forward --address 127.0.0.1 service/ops-gateway 18080:8080 > .local/evidence/error-exercise-forward.log 2>&1 &
  PID=$!
  kubectl --context kind-bluecrest-demo -n monitoring port-forward --address 127.0.0.1 service/bluecrest-monitoring-kube-prometheus 19090:9090 > .local/evidence/error-exercise-prometheus-forward.log 2>&1 &
  PROM_PID=$!
  trap 'kill "$PID" "$PROM_PID" 2>/dev/null || true' EXIT
  uv run python - <<'PYTEST'
import requests,time
from pathlib import Path
headers={'Authorization':'Bearer '+Path('.local/ops-token').read_text().strip()}
for _ in range(20):
    try:
        if requests.get('http://127.0.0.1:18080/healthz',timeout=2).ok and requests.get('http://127.0.0.1:19090/-/ready',timeout=2).ok: break
    except requests.RequestException: pass
    time.sleep(1)
else: raise SystemExit('Gateway unavailable')
def observed_errors():
    r=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'sum(ops_gateway_requests_total{namespace="bluecrest",operation="get_metric_series",status="rejected"})'},timeout=5)
    r.raise_for_status()
    rows=r.json()['data']['result']
    return float(rows[0]['value'][1]) if rows else 0
before=observed_errors()
# Deliberate validation errors exercise the real request error counter, no mutations.
for _ in range(12):
    r=requests.post('http://127.0.0.1:18080/v1/get_metric_series',json={'metric_id':'unapproved_query'},headers=headers,timeout=5)
    assert r.status_code==400,r.status_code
r=requests.post('http://127.0.0.1:18080/v1/get_workload_health',json={},headers=headers,timeout=10)
r.raise_for_status()
for _ in range(12):
    after=observed_errors()
    if after>=before+12: break
    time.sleep(5)
else: raise SystemExit('Prometheus did not collect the twelve deliberate validation errors')
Path('.local/evidence/gateway-error-exercise.txt').write_text(f'Rejected counter: {before} -> {after}; recovery health request succeeded. Alert firing not asserted.\n')
print('Collected counter increased after twelve bounded validation errors; a live health request succeeded. Alert firing is not asserted.')
PYTEST
  exit 0
fi
if "${K[@]}" get deployment incident-demo >/dev/null 2>&1; then
  [[ $("${K[@]}" get deployment incident-demo -o jsonpath='{.metadata.labels.demo-purpose}') == controlled-incident ]]
fi
IMAGE=$("${K[@]}" get deployment market-explorer -o jsonpath='{.spec.template.spec.containers[0].image}')
cleanup() { "${K[@]}" delete deployment,service incident-demo --ignore-not-found --wait=true --timeout=90s; }
if [[ "$exercise" != prepare ]]; then trap cleanup EXIT; fi
cat <<YAML | "${K[@]}" apply -f -
apiVersion: apps/v1
kind: Deployment
metadata: {name: incident-demo, labels: {demo-purpose: controlled-incident}}
spec:
  replicas: 1
  progressDeadlineSeconds: 60
  selector: {matchLabels: {app: incident-demo}}
  template:
    metadata: {labels: {app: incident-demo, demo-purpose: controlled-incident}}
    spec:
      automountServiceAccountToken: false
      securityContext: {runAsNonRoot: true, runAsUser: 10001, runAsGroup: 10001}
      containers:
        - name: app
          image: $IMAGE
          imagePullPolicy: Never
          command: [python, -m, http.server, '8080', --directory, /tmp]
          ports: [{name: http, containerPort: 8080}]
          readinessProbe: {httpGet: {path: /, port: http}, periodSeconds: 2}
          resources: {requests: {cpu: 25m, memory: 32Mi}, limits: {cpu: 100m, memory: 64Mi}}
          securityContext: {readOnlyRootFilesystem: true, allowPrivilegeEscalation: false, capabilities: {drop: [ALL]}}
---
apiVersion: v1
kind: Service
metadata: {name: incident-demo, labels: {demo-purpose: controlled-incident}}
spec:
  selector: {app: incident-demo}
  ports: [{name: http, port: 8080, targetPort: http}]
YAML
"${K[@]}" rollout status deployment/incident-demo --timeout=90s
if [[ "$exercise" == prepare ]]; then exit 0; fi
case "$exercise" in
 image) "${K[@]}" set image deployment/incident-demo app=bluecrest-deliberately-missing:invalid ;;
 readiness) "${K[@]}" patch deployment incident-demo --type=json -p='[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/deliberately-absent"}]' ;;
 startup-delay) "${K[@]}" set env deployment/incident-demo DEMO_SLOW_OPERATION=true
   "${K[@]}" patch deployment incident-demo --type=json -p='[{"op":"replace","path":"/spec/template/spec/containers/0/command","value":["python","-c","import time; time.sleep(45)"]}]' ;;
esac
# Observe for a bounded period, then gather actual state; never assert an alert fired.
for _ in {1..6}; do "${K[@]}" get deployment,pods -l app=incident-demo; sleep 5; done
"${K[@]}" get deployment incident-demo -o yaml
"${K[@]}" get events --field-selector involvedObject.name=incident-demo --sort-by=.lastTimestamp
"${K[@]}" get endpointslice -l kubernetes.io/service-name=incident-demo -o yaml
printf 'Use Investigate for workload incident-demo now. Press Enter to restore (auto restore after 120s).\n'
read -r -t 120 _ || true
"${K[@]}" rollout undo deployment/incident-demo
uv run python scripts/wait-incident-recovery.py
"${K[@]}" rollout status deployment/incident-demo --timeout=120s
