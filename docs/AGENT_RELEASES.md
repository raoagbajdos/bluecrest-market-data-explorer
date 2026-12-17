# Reviewed agent releases

`src/market_explorer/resources/releases` selects three role-specific **2.0.3**
manifests by default and retains **1.0.0/1.0.1** manifests unchanged for
audit and rollback to their matching earlier image. They are packaged with prompts,
discovered MCP input schemas, result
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

The 1.0.1 patch binds the Black-formatted implementation and the added explanatory
comments. Formatting and comments leave the intended business behaviour unchanged,
but they still change the source bytes being verified. The version therefore moves
forward instead of rewriting a reviewed 1.0.0 manifest. Explicitly requesting
1.0.0 against the newer code is rejected by the same fingerprint check. A rollback
uses the old manifest **and** its matching code/image; a filename alone is not a
compatible runtime.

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
# Prepare the next version in an isolated proposal directory.
uv run python scripts/prepare-agent-release.py --version 2.0.4
```

This writes an unpromoted copy under `.local/release-proposals/resources` and does
not alter the incumbent package. A version must be explicit and must not already
exist in either the reviewed package or the proposal directory. The helper refuses
to overwrite reviewed releases and refuses conflicting shared schema bytes; a
schema change needs a separately reviewed asset version. All role manifests are
validated before any of their JSON files are written.

After reviewing source/schema changes, an operator can explicitly use
`--write-reviewed-resources` with a **new** version to prepare package manifests.
This is a development command, never called by runtime, CI or optimisation. Review
the new version and assets, update the trusted default, and validate the complete
package/image before deployment. Preserve the previous manifest/image as the
rollback unit. The helper is not a release registry or an automated promotion
service.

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


The 2.0.0 major release adds trusted local/dev/uat/prod target identity, result and
tool schema v3, structured disclosure v2 and reviewed memory v2. Current evaluation
schema3 binds the configured target separately from verified runtime observations.
Cluster/namespace UID verification precedes evidence; memory additionally keys the
observed Deployment lifetime. New fixed diagnostic tools include rollout, endpoint,
termination and bound recovery proposal reads. They grant no execution permission.
Historical1.0.x manifests/assets are audit/rollback resources for their matching
images and cannot run against changed current contracts or implementation bytes.


Patch2.0.1 preserves2.0.0 resources and fixes downstream verification of timestamped
assessments in the Job reviewer and optional judge. The judge independently binds
current target identity rather than accepting a candidate's declared scope. Recovery
proposals include a separately projected basis, retaining source/transformed hashes
and hashed resource-version bindings. The Linux acceptance workflow explicitly runs
the five-read overnight plan. No promotion or repair becomes automatic.


Patch2.0.2 adds finite labels for the new operations and separates tool cancellation,
timeout, budget exhaustion and policy denial from execution/dependency failures.
Both market and operational loops use those outcomes in traces and counters. The
network availability-control Pod drops bluecrest-specific mounts when moved to
monitoring. The original worker's5read result from2.0.1 remains successful evidence;
its surrounding network acceptance failure remains a failure until rerun.


Patch2.0.3 removes an unnecessary eager schema-library import from gateway worker
startup. Outcome semantics, permissions and8second/30second budgets are unchanged.
Local import timings are not proof of the live Job failure cause. Operator failure
capture now retains owned Job phase, exit reason, runtime status/tool progress and
probe booleans before teardown, without exporting raw logs or messages.
