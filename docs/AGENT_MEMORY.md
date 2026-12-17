# Reviewed operational lessons

`MemoryStore` uses small local JSON files selected by trusted configuration.
`MemoryScope` accepts only the named demo environment and approved workload aliases.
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
