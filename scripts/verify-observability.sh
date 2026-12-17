#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
umask 077
mkdir -p .local/evidence
# Only named stage outcomes and finite numeric observations enter this report.
record_check() {
  uv run python - "$1" "$2" <<'PYREPORT'
import json,sys
from pathlib import Path
p=Path('.local/evidence/monitoring-checks.json')
d=json.loads(p.read_text()) if p.exists() else {'passed':False,'completed':{},'observations':{}}
name=sys.argv[1] or d.get('active_check','initialisation')
d['active_check']=name
if sys.argv[2]=='passed': d['completed'][name]=True
if sys.argv[2]=='failed': d['failed_check']=name; d['passed']=False
if name=='complete' and sys.argv[2]=='passed': d['passed']=True
p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
PYREPORT
}
on_error() {
  code=$?
  trap - ERR
  record_check '' failed || : # Reporting failure never replaces the mandatory exit.
  exit "$code"
}
trap on_error ERR
# Repeated execution starts a new report, not a prior successful gate.
printf '%s\n' '{"passed":false,"completed":{},"observations":{}}' > .local/evidence/monitoring-checks.json
record_check ownership active
uv run python scripts/demo.py assert-owned
record_check ownership passed
record_check resource_discovery active
K=(kubectl --context kind-bluecrest-demo)
umask 077
mkdir -p .local/evidence
"${K[@]}" -n monitoring get prometheus bluecrest-monitoring-kube-prometheus -o yaml > .local/evidence/prometheus-spec.yaml
"${K[@]}" -n bluecrest get servicemonitor,service,endpointslice -o yaml > .local/evidence/scrape-path.yaml
"${K[@]}" -n monitoring get prometheusrule bluecrest-demo -o yaml > .local/evidence/rules.yaml
record_check resource_discovery passed
record_check scrape_config active
# Inspect the generated scrape configuration without exposing credentials in output.
"${K[@]}" -n monitoring get secret prometheus-bluecrest-monitoring-kube-prometheus -o jsonpath='{.data.prometheus\.yaml\.gz}' | uv run python -c 'import base64,gzip,sys; from pathlib import Path; Path(".local/evidence/prometheus-generated.yaml").write_bytes(gzip.decompress(base64.b64decode(sys.stdin.buffer.read())))'
uv run python -c 'from pathlib import Path; assert "serviceMonitor/bluecrest/market-explorer" in Path(".local/evidence/prometheus-generated.yaml").read_text(), "Application scrape configuration missing"'
record_check scrape_config passed
record_check forwards active
"${K[@]}" -n monitoring port-forward --address 127.0.0.1 service/bluecrest-monitoring-kube-prometheus 19090:9090 > .local/evidence/prometheus-forward.log 2>&1 &
PROM_PID=$!
"${K[@]}" -n bluecrest port-forward --address 127.0.0.1 service/ops-gateway 18080:8080 > .local/evidence/gateway-forward.log 2>&1 &
GATEWAY_PID=$!
"${K[@]}" -n bluecrest port-forward --address 127.0.0.1 service/market-explorer 18501:8501 > .local/evidence/app-forward.log 2>&1 &
APP_PID=$!
trap 'kill "$PROM_PID" "$GATEWAY_PID" "$APP_PID" 2>/dev/null || true' EXIT
uv run python - <<'PY'
import time,json,math
import requests
from pathlib import Path
def progress(name, completed=False, **observations):
    p=Path('.local/evidence/monitoring-checks.json')
    d=json.loads(p.read_text()); d['active_check']=name
    if completed: d['completed'][name]=True
    assert all(isinstance(v,(int,float)) and math.isfinite(v) for v in observations.values())
    d['observations'].update(observations)
    p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
for _ in range(30):
    try:
        if requests.get('http://127.0.0.1:19090/-/ready',timeout=2).ok and requests.get('http://127.0.0.1:18080/healthz',timeout=2).ok:
            break
    except requests.RequestException:
        pass
    time.sleep(1)
else:
    raise SystemExit('Port forwards did not become ready')
progress('forwards', True)
progress('gateway_counter')
headers={'Authorization':'Bearer '+Path('.local/ops-token').read_text().strip()}
def query(expr):
    r=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':expr},timeout=5)
    r.raise_for_status()
    body=r.json()
    assert body['status']=='success',body
    return body['data']['result']
expr='sum(ops_gateway_requests_total{namespace="bluecrest",service="ops-gateway",operation="get_workload_health"})'
before=query(expr)
base=float(before[0]['value'][1]) if before else 0
assert math.isfinite(base) and base>=0
progress('gateway_counter', gateway_counter_before=base)
for _ in range(3):
    r=requests.post('http://127.0.0.1:18080/v1/get_workload_health',json={},headers=headers,timeout=10)
    r.raise_for_status()
for _ in range(12):
    current=query(expr)
    after=float(current[0]['value'][1]) if current else None
    if after is not None: assert math.isfinite(after) and after>=0
    if after is not None and after>=base+3:
        break
    time.sleep(5)
else:
    raise SystemExit('Known gateway actions were not collected by Prometheus')
progress('gateway_counter', True, gateway_counter_after=after)
progress('targets')
import runpy
readiness=runpy.run_path('scripts/wait-monitoring-rules.py')
def fetch_targets(timeout):
    response=requests.get('http://127.0.0.1:19090/api/v1/targets',timeout=timeout)
    response.raise_for_status()
    return response.json()
def observe_targets(state):
    p=Path('.local/evidence/monitoring-checks.json'); d=json.loads(p.read_text())
    d['target_discovery']=state
    p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
selected=readiness['wait_targets'](fetch_targets,observe_targets)
progress('targets', True, healthy_target_count=len(selected))
progress('rules')
# Prometheus Operator reconciliation and the first rule evaluation are asynchronous.
# Poll the exact required set, retaining only finite diagnostics; no missing gate
# or unhealthy/unevaluated rule can become a pass through waiting.
wait_rules=readiness['wait_rules']
def fetch_rules(timeout):
    response=requests.get('http://127.0.0.1:19090/api/v1/rules',timeout=timeout)
    response.raise_for_status()
    return response.json()
def observe_rules(state):
    p=Path('.local/evidence/monitoring-checks.json'); d=json.loads(p.read_text())
    d['rule_discovery']=state
    p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
selected_rules=wait_rules(fetch_rules,observe_rules)
progress('rules', True, healthy_rule_count=len(selected_rules))
Path('.local/evidence/alert-states.json').write_text(__import__('json').dumps([{k:r.get(k) for k in ('name','health','lastError','state','lastEvaluation')} for r in selected_rules],indent=2))
Path('.local/evidence/scrape-verification.txt').write_text(f'Gateway counter observed: {base} -> {current}\nTargets healthy: {len(selected)}\nAlert rules discovered\n')
print('Actual gateway request counter increment collected; both targets healthy; rules discovered')
PY
record_check app_counter_baseline active
# Capture the live app's operation counter BEFORE the browser performs actual loads.
uv run python - <<'PYBEFORE'
from pathlib import Path
import requests,json,math
r=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'sum(market_csv_load_total{namespace="bluecrest",service="market-explorer",status="success"})'},timeout=5)
r.raise_for_status()
rows=r.json()['data']['result']
# Before the app has loaded a page, an absent counter is an uninitialised baseline.
before=float(rows[0]['value'][1]) if rows else 0.0
assert math.isfinite(before) and before>=0
Path('.local/evidence/app-counter-before').write_text(str(before))
p=Path('.local/evidence/monitoring-checks.json'); d=json.loads(p.read_text()); d['observations']['app_counter_before']=before; p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
PYBEFORE
record_check app_counter_baseline passed
record_check browser_metrics active
# Render the live application, producing CSV/calculation samples in its own process.
browser_args=()
if [[ -n "${DEMO_BROWSER_EXECUTABLE:-}" ]]; then browser_args=(--browser-executable "$DEMO_BROWSER_EXECUTABLE"); fi
uv run python scripts/browser-smoke.py --url http://127.0.0.1:18501 --metrics-only --screenshots .local/evidence/monitoring-browser "${browser_args[@]}"
record_check browser_metrics passed
record_check application_samples active
uv run python - <<'PY'
import time,requests,json,math
from pathlib import Path
before=float(Path('.local/evidence/app-counter-before').read_text())
for _ in range(12):
    body=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'market_dataset_rows{namespace="bluecrest",service="market-explorer"}'},timeout=5).json()
    rows=body.get('data',{}).get('result',[])
    counter=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'sum(market_csv_load_total{namespace="bluecrest",service="market-explorer",status="success"})'},timeout=5).json()['data']['result']
    row_values=[float(row['value'][1]) for row in rows]
    counter_after=float(counter[0]['value'][1]) if counter else None
    assert all(math.isfinite(v) and v>=0 for v in row_values)
    assert counter_after is None or (math.isfinite(counter_after) and counter_after>=0)
    p=Path('.local/evidence/monitoring-checks.json'); d=json.loads(p.read_text()); d['observations'].update(app_gauge_values=row_values, app_counter_after=counter_after); p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    if rows and all(value==520 for value in row_values) and counter_after is not None and counter_after>before:
        print('Real application dataset gauge collected: 520 rows; CSV operation counter increased',before,'->',counter[0]['value'][1])
        break
    time.sleep(5)
else:
    raise SystemExit('Application sample not collected')
PY
record_check application_samples passed
record_check gateway_identity active
# Mint a short-lived token for the actual gateway ServiceAccount, not an admin impersonation.
"${K[@]}" config view --raw --minify -o json | uv run python -c 'import json,sys; d=json.load(sys.stdin); d["users"]=[]; d["contexts"][0]["context"]["user"]="gateway-verification"; json.dump(d,sys.stdout)' > .local/gateway-verification.kubeconfig
TOKEN=$("${K[@]}" -n bluecrest create token ops-gateway --duration=10m)
kubectl --kubeconfig .local/gateway-verification.kubeconfig config set-credentials gateway-verification --token="$TOKEN" >/dev/null
unset TOKEN
D=(kubectl --kubeconfig .local/gateway-verification.kubeconfig --context kind-bluecrest-demo)
record_check gateway_identity passed
# TYPE/NAME means a named resource, not a subresource. Use the supported explicit
# kubectl flag so reading Pod proxy is tested independently of reading a Pod.
check_permission() {
  expected=$1 namespace=$2 verb=$3 resource=$4 subresource=${5:-}
  args=("${D[@]}" -n "$namespace" auth can-i "$verb" "$resource")
  if [[ -n "$subresource" ]]; then args+=(--subresource="$subresource"); fi
  if answer=$("${args[@]}"); then
    status=0
  else
    status=$?
  fi
  uv run python - "$expected" "$namespace" "$verb" "$resource" "$subresource" "$answer" "$status" <<'PYRBAC'
import json,sys
from pathlib import Path
expected,namespace,verb,resource,subresource,answer,status=sys.argv[1:]
status=int(status)
actual=answer if answer in {'yes','no'} else 'error'
passed=actual==expected and status==(0 if expected=='yes' else 1)
p=Path('.local/evidence/monitoring-checks.json'); d=json.loads(p.read_text())
d.setdefault('rbac_checks',[]).append(dict(namespace=namespace,verb=verb,resource=resource,subresource=subresource or None,expected=expected,actual=actual,exit_code=status,passed=passed))
p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
PYRBAC
  [[ "$answer" == "$expected" && "$status" == "$([[ "$expected" == yes ]] && echo 0 || echo 1)" ]]
}
record_check rbac_permitted active
for resource in pods deployments.apps replicasets.apps events; do
  check_permission yes bluecrest get "$resource"
done
check_permission yes bluecrest get pods log
record_check rbac_permitted passed
record_check rbac_rejected active
check_permission no bluecrest get secrets
check_permission no bluecrest create pods exec
check_permission no bluecrest create pods attach
check_permission no bluecrest get pods proxy
check_permission no bluecrest delete pods
check_permission no bluecrest patch deployments.apps
check_permission no bluecrest get nodes
check_permission no default get pods
record_check rbac_rejected passed
record_check complete passed
