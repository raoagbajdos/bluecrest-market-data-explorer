---
name: lens-acceptance
description: Perform optional Lens desktop acceptance against the existing owned local kind demo using the short-lived namespace reviewer identity.
---

Read docs/LENS.md and use scripts/lens-reviewer.py only after the controller's
supported-runtime and ownership checks pass. Select kind-bluecrest-demo explicitly;
never import the operator credential as a workaround for read-only denials.
Inspect version/licence and expiry, workloads/events/resources, denied Secrets,
logs/exec/mutations and the existing monitoring stack. No second Prometheus.

A missing desktop, licence, cluster or metrics access is blocked acceptance.
Record which prerequisite failed and continue independent core checks. Capture
only actual Lens views; Grafana/browser screenshots cannot establish Lens GUI
acceptance. Keep tokens/kubeconfig outside source control and out of screenshots.
The optional Lens MCP is separate, developer-only and requires a reviewed desktop
connection scope; do not register guessed executable/socket paths.
