#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
uv run python scripts/demo.py assert-owned
K=(kubectl --context kind-bluecrest-demo)
umask 077
mkdir -p .local/evidence
"${K[@]}" -n monitoring get prometheus bluecrest-monitoring-kube-prometheus-prometheus -o yaml > .local/evidence/prometheus-spec.yaml
"${K[@]}" -n bluecrest get servicemonitor,service,endpointslice -o yaml > .local/evidence/scrape-path.yaml
"${K[@]}" -n monitoring get prometheusrule bluecrest-demo -o yaml > .local/evidence/rules.yaml
# Inspect the generated scrape configuration without exposing credentials in output.
"${K[@]}" -n monitoring get secret prometheus-bluecrest-monitoring-kube-prometheus-prometheus -o jsonpath='{.data.prometheus\.yaml\.gz}' | uv run python -c 'import base64,gzip,sys; from pathlib import Path; Path(".local/evidence/prometheus-generated.yaml").write_bytes(gzip.decompress(base64.b64decode(sys.stdin.buffer.read())))'
uv run python -c 'from pathlib import Path; assert "serviceMonitor/bluecrest/market-explorer" in Path(".local/evidence/prometheus-generated.yaml").read_text(), "Application scrape configuration missing"'
"${K[@]}" -n monitoring port-forward --address 127.0.0.1 service/bluecrest-monitoring-kube-prometheus-prometheus 19090:9090 > .local/evidence/prometheus-forward.log 2>&1 &
PROM_PID=$!
"${K[@]}" -n bluecrest port-forward --address 127.0.0.1 service/ops-gateway 18080:8080 > .local/evidence/gateway-forward.log 2>&1 &
GATEWAY_PID=$!
"${K[@]}" -n bluecrest port-forward --address 127.0.0.1 service/market-explorer 18501:8501 > .local/evidence/app-forward.log 2>&1 &
APP_PID=$!
trap 'kill "$PROM_PID" "$GATEWAY_PID" "$APP_PID" 2>/dev/null || true' EXIT
uv run python - <<'PY'
import time
import requests
from pathlib import Path
for _ in range(30):
    try:
        if requests.get('http://127.0.0.1:19090/-/ready',timeout=2).ok and requests.get('http://127.0.0.1:18080/healthz',timeout=2).ok:
            break
    except requests.RequestException:
        pass
    time.sleep(1)
else:
    raise SystemExit('Port forwards did not become ready')
headers={'Authorization':'Bearer '+Path('.local/ops-token').read_text().strip()}
def query(expr):
    r=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':expr},timeout=5)
    r.raise_for_status()
    body=r.json()
    assert body['status']=='success',body
    return body['data']['result']
expr='sum(ops_gateway_requests_total{namespace="bluecrest",operation="get_workload_health"})'
before=query(expr)
base=float(before[0]['value'][1]) if before else 0
for _ in range(3):
    r=requests.post('http://127.0.0.1:18080/v1/get_workload_health',json={},headers=headers,timeout=10)
    r.raise_for_status()
for _ in range(12):
    current=query(expr)
    if current and float(current[0]['value'][1])>=base+3:
        break
    time.sleep(5)
else:
    raise SystemExit('Known gateway actions were not collected by Prometheus')
targets=requests.get('http://127.0.0.1:19090/api/v1/targets',timeout=5).json()['data']['activeTargets']
selected=[t for t in targets if t['labels'].get('namespace')=='bluecrest']
assert {t['labels'].get('service') for t in selected}>={'market-explorer','ops-gateway'},selected
assert all(t['health']=='up' for t in selected),selected
rules=requests.get('http://127.0.0.1:19090/api/v1/rules',timeout=5).json()['data']['groups']
selected_rules=[r for g in rules if g['name']=='bluecrest-demo' for r in g['rules']]
expected={'ApplicationScrapeUnavailable','DeploymentRolloutStalled','ContainerRepeatedlyRestarting','DeploymentReadinessSustained','GatewayElevatedErrors'}
assert {r['name'] for r in selected_rules}==expected,selected_rules
assert all(r.get('health')=='ok' and not r.get('lastError') for r in selected_rules),selected_rules
# Discovery/evaluation health is verified separately from whether an alert should fire.
assert all(r.get('state') in {'inactive','pending','firing'} for r in selected_rules),selected_rules
Path('.local/evidence/alert-states.json').write_text(__import__('json').dumps([{k:r.get(k) for k in ('name','health','lastError','state','lastEvaluation')} for r in selected_rules],indent=2))
Path('.local/evidence/scrape-verification.txt').write_text(f'Gateway counter observed: {base} -> {current}\nTargets healthy: {len(selected)}\nAlert rules discovered\n')
print('Actual gateway request counter increment collected; both targets healthy; rules discovered')
PY
# Capture the live app's operation counter BEFORE the browser performs actual loads.
uv run python - <<'PYBEFORE'
from pathlib import Path
import requests
r=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'sum(market_csv_load_total{namespace="bluecrest",status="success"})'},timeout=5)
r.raise_for_status()
rows=r.json()['data']['result']
# Before the app has loaded a page, an absent counter is an uninitialised baseline.
Path('.local/evidence/app-counter-before').write_text(rows[0]['value'][1] if rows else '0')
PYBEFORE
# Render the live application, producing CSV/calculation samples in its own process.
browser_args=()
if [[ -n "${DEMO_BROWSER_EXECUTABLE:-}" ]]; then browser_args=(--browser-executable "$DEMO_BROWSER_EXECUTABLE"); fi
uv run python scripts/browser-smoke.py --url http://127.0.0.1:18501 "${browser_args[@]}"
uv run python - <<'PY'
import time,requests
from pathlib import Path
before=float(Path('.local/evidence/app-counter-before').read_text())
for _ in range(12):
    body=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'market_dataset_rows{namespace="bluecrest"}'},timeout=5).json()
    rows=body.get('data',{}).get('result',[])
    counter=requests.get('http://127.0.0.1:19090/api/v1/query',params={'query':'sum(market_csv_load_total{namespace="bluecrest",status="success"})'},timeout=5).json()['data']['result']
    if rows and float(rows[0]['value'][1])==520 and counter and float(counter[0]['value'][1])>before:
        print('Real application dataset gauge collected: 520 rows; CSV operation counter increased',before,'->',counter[0]['value'][1])
        break
    time.sleep(5)
else:
    raise SystemExit('Application sample not collected')
PY
# Mint a short-lived token for the actual gateway ServiceAccount, not an admin impersonation.
"${K[@]}" config view --raw --minify -o json | uv run python -c 'import json,sys; d=json.load(sys.stdin); d["users"]=[]; d["contexts"][0]["context"]["user"]="gateway-verification"; json.dump(d,sys.stdout)' > .local/gateway-verification.kubeconfig
TOKEN=$("${K[@]}" -n bluecrest create token ops-gateway --duration=10m)
kubectl --kubeconfig .local/gateway-verification.kubeconfig config set-credentials gateway-verification --token="$TOKEN" >/dev/null
unset TOKEN
D=(kubectl --kubeconfig .local/gateway-verification.kubeconfig --context kind-bluecrest-demo)
for resource in pods deployments.apps replicasets.apps events pods/log; do
  [[ $("${D[@]}" -n bluecrest auth can-i get "$resource") == yes ]]
done
for permission in 'get secrets' 'create pods/exec' 'create pods/attach' 'get pods/proxy' 'delete pods' 'patch deployments.apps' 'get nodes'; do
  read -r verb resource <<< "$permission"
  [[ $("${D[@]}" -n bluecrest auth can-i "$verb" "$resource") == no ]]
done
[[ $("${D[@]}" -n default auth can-i get pods) == no ]]
