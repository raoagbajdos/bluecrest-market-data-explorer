# Governed agent lifecycle

Status: accepted for the local educational prototype. Enterprise deployment,
identity, model gateways and operational readiness remain proposed roadmap work.

## Context

The application already owns market/operations proposal loops, shared budgets,
MCP tools, deterministic evidence validators and an evaluation catalogue. Adding
an agent framework, vector service or second evaluation runner would duplicate
these contracts without solving confidentiality or provenance.

## Decision

Keep those loops and add small deterministic services around them. Package role
manifests, prompts, tool/result contracts and policies with the Python distribution.
Verify content fingerprints before runtime work; record release identity separately
from source/build identity. A changed prompt, policy or implementation requires a
reviewed compatible release and new acceptance evidence, not a relabelled old run.

Apply structured disclosure policy before every model/data consumer. Reviewed
status fields and finite numeric samples may pass; arbitrary log/event prose,
labels, annotations and error messages do not. Policy is local Python, never a
model that first receives the content it is supposed to protect. Retain the source
reference, then hash transformed bytes under a new evidence identity.

Memory stores only finite scoped lessons with review, provenance and expiry.
Retrieve a bounded advisory snapshot; derive current facts solely from freshly
validated tool evidence. Local file/reviewer controls do not provide enterprise
identity, transactional multi-writer storage or complete backup erasure.

Use a tool-free judge adapter through the existing SDK, with a distinct execution
kind in the same evaluation schema. Deterministic safety/correctness failures remain
failures regardless of scores. Controlled transport, simulation, real model grading
and human calibration are distinct evidence categories.

Bound offline optimisation to finite strategies and frozen controls. Select the
challenger before opening the holdout, record consumption and candidate lineage,
and require human release review. The CLI demonstration uses simulated outcomes;
it does not establish that model quality improved or automatically promote a result.

Run an explicitly invoked finite investigator Job through the same scoped gateway.
It receives a gateway credential by Secret reference, not an API token or operator
kubeconfig. Apply non-root/read-only filesystem/resource/deadline controls and
explicit gateway ingress plus worker DNS/gateway egress. Hosted inference remains
disabled without a verified approved model-gateway route. Never add general HTTPS
egress to make a demonstration pass.

## Consequences and worked example

A lesson suggesting “check rollout generation” may guide a current investigation.
The current API read still must establish observed generation, readiness and the
failed revision. A judge cannot repair an unsupported recovery claim. A simulated
challenger with fewer calls may produce a review proposal, but no running manifest
or cluster changes. Rollback selects a complete compatible reviewed release.

Projection intentionally withholds useful but unapproved prose. Memory is simple
and auditable but not a production knowledge service. Wheel, image, SDK, MCP and
actual cluster/network checks establish separate properties. Missing/blocked/live
checks remain visible. See [architecture](../ARCHITECTURE.md),
[implementation request](../AGENT_LIFECYCLE_REQUEST.md),
[production roadmap](../PRODUCTION_ROADMAP.md) and [REPORT](../../REPORT.md).
