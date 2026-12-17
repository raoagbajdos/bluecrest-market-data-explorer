# Reviewed agent releases

`src/market_explorer/resources/releases` contains three role-specific 1.0.0
manifests. They are packaged with prompts, discovered MCP input schemas, result
schemas, rubric and policies. The loader checks all assets, actual implementation
bytes, supported role/capabilities, hard budget ceilings and compatible policies
before provider/MCP startup. A strategy preference cannot grant a tool. Runtime
MCP discovery must match the reviewed contract before a proposal is requested.

Inspect configuration without calling a model:

```sh
uv run python -m market_explorer.agent_release inspect --role operations
uv run python -m market_explorer.agent_release build-record --commit "$(git rev-parse HEAD)"
```

A release digest identifies canonical manifest content. For example, input
`{"b":2,"a":1}` becomes the bytes of `{"a": 1, "b": 2}` before SHA-256; reversing
input key order gives the same identity. Prompt assets hash their exact UTF-8
bytes, so adding a newline changes the prompt hash and then the manifest hash.
Implementation pins prevent edited executable code from advertising the old
reviewed identity. A digest proves content equality, not reviewer authentication.

The manifest cannot contain the hash of the commit containing that manifest: this
would be circular. Docker builds instead generate `/app/agent-build-record.json`
after source selection and bind the supplied source SHA to all three verified
releases. Runtime needs no `.git`. Unknown image digest stays null; the operator
records the observed local image ID/runtime imageID separately, without inventing
a registry digest. This is reproducibility metadata rather than signed supply-chain
attestation.

`tests/test_agent_release.py` builds a wheel and installs its locked runtime
requirements into an independent environment outside the checkout, without source
PYTHONPATH. `make demo-up` additionally runs the built image as UID10001, with a
read-only root filesystem, dropped capabilities and no network, and compares its
verified resources/source binding to the host. The image check must pass before
kind loading. A local Docker failure cannot count as image acceptance.

## Candidate and human review

Preparing a local proposal is separate from running or promoting it:

```sh
uv run python scripts/prepare-agent-release.py
```

This writes an unpromoted copy under `.local/release-proposals/resources` and does
not alter the incumbent package. During implementation, the explicit developer
flag `--write-reviewed-resources` regenerates the three initial demonstration
manifests after source/schema review. It is never called by runtime or optimisation.
For later releases, review a new semantic version, its selected strategy and assets;
retain the previous committed manifest/image as the rollback unit. The preparation
helper currently targets the initial 1.0.0 examples; it is not a release registry.

The optimiser emits `suggested_release_diff`, incumbent rollback strategy, frozen
inputs, regressions, repetitions and budget metadata. It cannot write manifests,
change running configuration, deploy or approve memory. The local
`promotion-record` command requires explicit `--approve`, reviewer and eligible
experiment, plus acknowledgement for simulation. It writes only a review record
with `running_release_changed=false`. Do not run approval simply to complete a
demo: the decision belongs to the reviewer. This is not enterprise authentication,
artifact signing or a fully validated release-activation service.

## Runtime and evaluation identities

Execution records include source commit, full release identity, actual provider
settings/scripted-plan fingerprint, limits and advisory-memory snapshot. Resolved
model is recorded only when safely recognised; unknown stays null. Full
configuration reproducibility does not imply deterministic model output.

Current evaluation schema2 binds the three releases, catalogue, SDK, configuration
and memory snapshot. The shared gate revalidates even previously constructed
Pydantic objects and refuses dirty source, changed contracts, missing cases,
unexpected skips, failure, invalid grades and old reports. Schema1 remains readable
historical evidence; it cannot satisfy current acceptance. No UI widget starts
paid evaluation, approves memory or activates a release.
