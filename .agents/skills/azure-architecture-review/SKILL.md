---
name: azure-architecture-review
description: Review this repository's Azure architecture with the pinned official Azure guidance MCP and environment-specific deployment evidence.
---

Read docs/AZURE.md, docs/MCP_SETUP.md and the selected trusted environment
configuration. Use only the three exact guidance tools and actual argument
schemas documented there. Guidance is advisory; never infer deployed resources,
permissions or private endpoint reachability from a best-practice response.

Keep developer MCP outside application allowlists. Do not log in or provision
cloud resources merely to fetch guidance. Review dev/uat/prod identity isolation,
private API access, approved budget, immutable image promotion, scoped gateway and
telemetry separately. Record concrete design gaps and commands/evidence required
to close them. Hand infrastructure planning to the repository's Terraform skill
when Terraform changes are requested; do not introduce a second resource owner.
