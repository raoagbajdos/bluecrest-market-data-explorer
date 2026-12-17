# Important deterministic contracts

| Function/script | Inputs → outputs | Side effects/dependencies | Failures and exit behaviour |
| --- | --- | --- | --- |
| `data.load_dataset` | Trusted path/default CSV → sorted Snapshot/frame plus byte hash | Actual bounded file read, CSV metrics/logging; no model-selected paths | Reject schema/date/duplicate/nonfinite/volume/currency/file/row violations; raises before a valid snapshot |
| `analytics.returns/calculate/rebased/drawdown` | Validated selected positive observations → deterministic values/evidence | Pure; no model, clock, network or implicit missing-value filling | Unknown instruments/windows/metrics rejected; insufficient observations return explicit null/warnings |
| `market_service.calculate/compare` | Snapshot identity and selection → copied analytic result | Bounded process caches and miss-only latency metric | Same analytic errors; cached hits do not count new work |
| `startup.main` | Trusted data/config, optional serve flag → validation then server | File validation; serve replaces process | Invalid required CSV exits nonzero before advertising successful startup |
| `Instruments.ensure_server` | Trusted port → one process listener | Locked thread/server creation; actual HTTP endpoint | Invalid/mismatched/in-use port is explicit; registry is not re-created on UI redraw |
| `Operations.workload/pod` | Approved workload or actual owned Pod → selected API fields | Restricted Kubernetes reads; explicit local/in-cluster identity | Context/scope/owner-chain/list bounds enforced; denial must precede downstream unauthorized reads |
| `Operations.get_metric_series` | Catalogue ID, approved workload, aware range → bounded matrix/unit/freshness | Fixed Prometheus templates; current ownership and time dependency | Reject arbitrary query/time/resource scope; empty/NaN/stale are not zero; source and fetch times distinct |
| `Operations.get_active_alerts` | No model-selected namespace → scoped vector | Fixed Prometheus ALERTS query | Query/transport/size errors remain unavailable; absence alone is not proof every rule was discovered |
| `Operations.get_recent_logs/events` | Approved resource/container and bounded lines → selected untrusted content | Real API reads, timestamps, byte/count/time limits | No Secrets/exec/mutations, arbitrary files or namespace arguments |
| Gateway operation | Bearer token, finite operation, arguments → structured response | One killable worker; bounded body, API and cleanup; metric counts | Auth/body/scope/source/deadline failures have non-success responses; no silent demo fallback |
| Budget/result/report validators | Explicit limits/context/evidence/schema → validated metadata/result | Injected clock/locks where applicable; no model authority | Invalid claims, scope expansion, missing identity/cases or impossible counts fail rather than normalize to success |
| `generate_data.py` | Fixed seed/business-day specification → fictional CSV | Seeded randomness and file write | Reproducibility is dataset generation, not live model determinism |
| `deploy-local.sh` | Trusted demo image/config → named kind app release | Docker, kind, Helm and changing live cluster state | Tool/daemon/build/rollout/service failures nonzero; explicit context and failure diagnostics |
| `deploy/verify-observability.sh` | Named local release → actual scrape/RBAC evidence | Live chart/API/Prometheus/browser/clock dependencies | No collected changed sample or missing target/rule is a failed gate, never a mocked pass |
| `incident-demo.sh` | Finite operator exercise → observation and recovery | Explicit disposable-resource mutations, bounded waits | Named-context guard; recovery checked; script is never a runtime-agent tool |

Reference arithmetic is independent of the implementation: prices 100,110,99 yield
+10% then −10%, overall −1%, maximum drawdown −10%. Sample return volatility uses
ddof=1 and annualisation sqrt(252); insufficient returns are unavailable. Rebased
first value is 100; positive scaling preserves returns; increasing prices have zero
drawdown. Floating assertions need explicit tolerances.

A deployment shell script is not pure simply because its YAML is static. Controlled
stub inputs can verify guards/decisions, while actual target discovery/recovery needs
a separate named-cluster integration. The environment's Docker/kind blockers do not
turn those live contracts into passing gates. See REPORT for actual execution.
