# Interview speaker notes

**Why Streamlit?**

It provides a useful Python dashboard with interactive controls quickly; Plotly handles exploratory time-series charts. Session memory and rerun behaviour need explicit care.

**Why this contract?**

A small daily price schema makes units, duplicates, provenance and deterministic ordering reviewable. GBP means pounds and comparisons do not silently perform FX conversion.

**Why deterministic calculations behind an LLM?**

Financial values should be reproducible and testable against hand arithmetic. The model selects approved tools; it does not become an arithmetic authority.

**What makes it agentic?**

A provider proposes a tool, the application validates it, real MCP returns evidence, the provider receives results and continues or finishes within coded budgets. The offline provider demonstrates the loop without an LLM.

**Why MCP boundaries?**

Typed narrow tools expose domain operations rather than arbitrary filesystem, shell or infrastructure access. The market agent cannot invoke diagnostic tools.

**What do AGENTS.md and SKILL.md do?**

AGENTS supplies persistent repository guidance. Skills package repeatable procedures invoked by name. Neither creates an OS security boundary.

**Why Deployment and Service?**

Deployment reconciles a replaceable application Pod and supports rollout history. Service supplies stable selection and port routing while Pod addresses change.

**How do probes differ?**

Startup allows initial boot time, readiness controls Service eligibility, and liveness restarts an unresponsive process. Optional model availability is not a liveness dependency.

**How does diagnostic identity work?**

A distinct ServiceAccount is bound to a namespace Role with limited reads. A separate short-lived kubeconfig is kept untracked. Actual allowed and forbidden operations must be checked with those credentials.

**How do I diagnose failed rollout?**

Use the explicit demo context, inspect Deployment conditions, Pod states, events and bounded logs. Check image, resources, config and readiness, then explicitly roll back a known-good release if appropriate. Deployment does not automatically roll back.

**What changes for multiple replicas?**

Streamlit keeps session state in process and uses persistent connections. Add affinity and externalised state before scaling; rolling replacement can lose sessions.

**What changes on sensitive on-prem systems?**

Add approved private model/network paths, enterprise identity, feed entitlements, auditing, secrets lifecycle and data classification. This synthetic local example is not evidence of production trading deployment.

**What was actually tested?**

Use REPORT.md for commands and observed results. Framework tests, protocol tests and chart rendering checks establish different properties. Unavailable container and live checks remain unverified.

**What would I improve in another week?**

First unblock local runtime verification and run failure/RBAC exercises; add browser Plotly interaction coverage, then live-model quality evaluation with approved credentials. Add production auth and operational controls only against concrete requirements.
