---
name: verify-monitoring
description: Verify the local demo's Prometheus scrape chain, metric meaning, query scope and alert rules without claiming configuration proves live collection.
---

Read `docs/OBSERVABILITY.md`, `infra/monitoring/values.yaml` and the fixed query
catalogue in `src/market_explorer/ops_service.py`. Target only `kind-bluecrest-demo`.
Use the pinned chart and explicit namespace/release labels; empty selectors and
existing CRDs are not evidence that a target is selected.

Trace metric → named metrics port → Service → ServiceMonitor → generated Prometheus
configuration → discovered healthy target → stored sample → approved query.
`scripts/verify-observability.sh` verifies these with real gateway actions and a
rendered app; it must fail if samples do not change. Keep source observation time
separate from API fetch/query evaluation time. Nonfinite/empty samples are missing.

Run promtool validation and timing tests, Helm rendering, and actual allowed/denied
requests using the gateway identity where a cluster is available. Check CPU cores
versus millicores, working-set bytes versus MiB, unset limits and low-sample latency.
Report unavailable Docker, untested CNI enforcement and unexecuted live checks
explicitly. Do not substitute fixture telemetry for a failed integration gate.

The optional investigation Job has its own labels/ServiceAccount and cannot join
the application Service selector. Its allowed gateway route and gateway ingress
must be tested together; test denied destinations only after a bounded control
probe proves those destinations reachable. Connection refusal is not proof of
NetworkPolicy denial. See `docs/INVESTIGATION_JOB.md`. Approved memory or a past
experiment must never supply a current Prometheus sample or healthy status.


The verifier uses `scripts/wait-monitoring-rules.py` for bounded target discovery
and first evaluation: both expected services must be healthy, and all five named
rules must have healthy recent evaluations. Check `target_discovery` and
`rule_discovery` finite diagnostics in monitoring-checks.json. Missing, unhealthy,
malformed and late responses fail; waiting never substitutes for the predicate.
