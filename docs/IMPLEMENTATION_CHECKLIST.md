# Observability milestone checklist

This checklist tracks implementation work. Passing evidence belongs in REPORT.md;
an implemented file does not establish a successful live integration.

- [x] Preserve the existing CSV, analytics, market MCP and agent regression checks.
- [x] Source local branding and apply supported theme/navigation with clear sources.
- [x] Render the pinned local monitoring chart, dashboards and alert rules.
- [x] Instrument actual operations and prove rerun-safe registry/server lifecycle.
- [x] Add the authenticated scoped operations gateway and typed bounded queries.
- [x] Connect Kubernetes/Performance screens without making markets depend on them.
- [x] Add the separate bounded operations investigation MCP/agent and rejection tests.
- [x] Add explicit incident/recovery scripts and source-controlled CI checks.
- [x] Verify browser desktop/narrow layouts and monitoring failure states.
- [x] Attempt the real local stack and record runtime/tooling blockers accurately.
- [x] Independently review boundaries, metric meaning and remaining evidence gaps.
- [x] Update walkthroughs, skills, one-shot instructions and actual usage record.

## Live acceptance remaining blocked

- [ ] Build/run the image with a working container daemon and install kind.
- [ ] Observe healthy discovered targets and changed app samples collected by Prometheus.
- [ ] Verify effective gateway RBAC and optional CNI allowed/denied connectivity.
- [ ] Observe, investigate and recover a controlled incident on the actual cluster.
- [ ] Execute GitHub workflows remotely; no push or dispatch occurred here.

The implementation/static/browser items above are complete; these unchecked live
items are not passing gates and must not be described as verified.
