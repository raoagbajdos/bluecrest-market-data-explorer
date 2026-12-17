# Reviewed operational lessons

`MemoryStore` uses small local JSON files selected by trusted configuration.
`MemoryScope` accepts the named local demo or dev/uat/prod and approved workload
aliases. Explicit scopes additionally require SHA256 `cluster_ref` and
`workload_ref`. The workload reference hashes the observed Deployment UID, not its
reusable name. New lessons record policy `reviewed-memory-v2`; immutable v1 policy
resources remain historical artifacts.
A pending proposal contains finite symptom/advice codes and evidence references,
not arbitrary prose. A separate local reviewer approves it. Only approved, in-scope,
unexpired records are retrieved, with a maximum of three lessons. Retrieval returns
immutable tuples and a canonical content digest. Advice is never current evidence.

Example: pending lesson L is invisible; reviewing L exposes its approved check code
until its expiry. Revoking L immediately removes it from retrieval. Deleting L
removes the record from this file, not from previous exported hashes or backups.
Independent stores and readonly mode isolate evaluation snapshots from runtime
writes. These controls do not constitute enterprise authentication, transactional
multi-writer storage or a complete backup/deletion policy.

Operator commands use `python -m market_explorer.agent_memory --store FILE` followed
by `propose`, `review`/`approve`, `revoke` or `delete`. Reviewer values are the finite
demonstration identities `local-reviewer` and `demo-reviewer`. No model tool exposes
these commands, and retrieval cannot grant permissions or establish cluster health.

MemoryScope.principal is an audit label only; this local file store establishes
no per-principal or tenant authorization. Environment and workload scope come from
trusted callers. Enterprise identity and access control remain production work.


An operational proposal now requires the configured gateway to observe the selected
workload. `propose --workload incident-demo` loads the trusted target registry,
calls the fixed deployment-details operation, validates its evidence hash, verified
target identity and fresh API observation, then hashes the returned Deployment UID.
There is no environment, namespace, UID, arbitrary context or cluster argument in
the memory CLI. Configure `OPS_TARGET` and `OPS_TARGET_REGISTRY` as an operator;
a missing gateway or stale identity rejects the write. This does not execute a
repair or make a historical lesson authoritative.

Worked scope example: prod/cluster A/Deployment UID X approves lesson L. A dev
lookup cannot see L even if it uses the same workload alias. Another cluster B in
prod cannot see it either. Deleting X and recreating the Deployment with UID Y
changes `workload_ref`; L remains stored history but is ineligible for Y. Reviews,
expiry, revocation and the three-record retrieval bound apply within every scope.
The snapshot digest includes the stored identity fields, so identical advice in
two scopes does not collapse into one release/evaluation identity.

Historical local JSON records without either identity reference remain readable
with the explicit internal sentinel `legacy-local` and their original
`structured-v1` policy version. That compatibility scope supports historical
fixtures; runtime and CLI use observed hashes and cannot retrieve sentinel records.
Cloud scopes reject missing, sentinel, partial or non-SHA256 references. No legacy
lesson is silently migrated to a new cluster or recreated workload.
