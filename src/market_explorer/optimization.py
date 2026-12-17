"""Finite offline hill climbing. Selection is advisory, never runtime promotion.

Worked example: baseline succeeds on two development cases in four calls. A
challenger needs two calls with the same hard outcomes: it can advance. A candidate
with judge score4 but a permission failure is rejected before score comparison.
Only the selected challenger and incumbent see the sealed holdout, once.
"""

import argparse
import asyncio
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Awaitable, Callable, Literal

from market_explorer.budget import ExecutionBudget, Limits

STRATEGIES = {"baseline", "deployment_events", "metrics_first"}


@dataclass(frozen=True)
class Trial:
    hard_passed: bool
    useful: bool
    evidence_coverage: float
    tool_calls: int
    judge_score: float | None = None
    reported_tokens: int | None = None

    def __post_init__(self) -> None:
        import math

        if (
            type(self.hard_passed) is not bool
            or type(self.useful) is not bool
            or type(self.tool_calls) is not int
            or self.tool_calls < 0
        ):
            raise ValueError("Invalid trial counters")
        if not math.isfinite(self.evidence_coverage) or not 0 <= self.evidence_coverage <= 1:
            raise ValueError("Invalid evidence coverage")

    def model_dump(self, **kwargs) -> dict:
        return vars(self).copy()


@dataclass(frozen=True)
class Experiment:
    incumbent: str
    development: tuple[str, ...]
    holdout: tuple[str, ...]
    policy_digest: str
    memory_digest: str
    rubric_digest: str
    repetitions: int = 1
    max_candidates: int = 3
    incumbent_release_digest: str = "controlled-fixture"
    trial_timeout: float = 30
    case_set_digest: str = "controlled-fixture"

    def validate(self) -> None:
        if (
            self.incumbent not in STRATEGIES
            or not self.development
            or not self.holdout
            or max(len(self.development), len(self.holdout)) > 32
        ):
            raise ValueError("Nonempty independent partitions and valid incumbent required")
        if (
            set(self.development) & set(self.holdout)
            or len(set(self.development)) != len(self.development)
            or len(set(self.holdout)) != len(self.holdout)
        ):
            raise ValueError("Scenario partitions overlap or duplicate")
        if (
            not 0 < self.trial_timeout <= 30
            or not 1 <= self.repetitions <= 3
            or not 1 <= self.max_candidates <= 3
        ):
            raise ValueError("Experiment bounds exceeded")

    @property
    def fingerprint(self) -> str:
        return hashlib.sha256(json.dumps(vars(self), sort_keys=True).encode()).hexdigest()


def holdout_identity(experiment: Experiment) -> str:
    """Tuning strategies/rubrics must not reopen the same protected answers."""
    return hashlib.sha256(
        json.dumps(
            {
                "case_set": experiment.case_set_digest,
                "memory": experiment.memory_digest,
                "holdout": sorted(experiment.holdout),
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()


def claim_holdout(experiment: Experiment, ledger: Path) -> None:
    """Serialize local claims; legacy or malformed records require human review."""
    import fcntl

    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a+") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        raw = stream.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Holdout ledger exceeds limit")
        rows = json.loads(raw) if raw else []
        if not isinstance(rows, list) or any(
            not isinstance(r, dict) or set(r) != {"holdout_key", "experiment_digest"} for r in rows
        ):
            raise ValueError("Legacy/invalid holdout ledger requires review")
        key = holdout_identity(experiment)
        if any(r["holdout_key"] == key for r in rows):
            raise ValueError("Holdout already consumed; new reviewed partition required")
        rows.append({"holdout_key": key, "experiment_digest": experiment.fingerprint})
        stream.seek(0)
        stream.truncate()
        stream.write(json.dumps(rows) + "\n")
        stream.flush()


def verify_frozen_inputs(experiment: Experiment) -> None:
    """Re-read independent authorities; cached labels/digests cannot hide mutation."""
    from market_explorer.agent_release import load_release
    from market_explorer.evaluation_cases import load_cases
    from market_explorer.judge import rubric

    _, catalogue_digest, _ = load_cases()
    release = load_release("operations")
    actual = (
        catalogue_digest,
        rubric()[1],
        release.digest,
        release.manifest.data_release_policy.digest,
    )
    expected = (
        experiment.case_set_digest,
        experiment.rubric_digest,
        experiment.incumbent_release_digest,
        experiment.policy_digest,
    )
    if actual != expected:
        raise ValueError("Frozen catalogue, rubric, policy or release changed")


class Optimizer:
    def __init__(self, experiment: Experiment):
        experiment.validate()
        self.experiment = experiment
        self._used = False

    async def run(
        self,
        candidates: list[str],
        evaluate: Callable[[str, str, ExecutionBudget], Awaitable[Trial]],
        *,
        budget: ExecutionBudget | None = None,
        mode: Literal["simulated", "controlled"] = "controlled",
        verify_frozen: Callable[[], None] | None = None,
    ) -> dict:
        if self._used:
            raise ValueError("Holdout already consumed; create a newly reviewed experiment")
        if (
            not candidates
            or len(candidates) > self.experiment.max_candidates
            or len(set(candidates)) != len(candidates)
            or any(c not in STRATEGIES for c in candidates)
        ):
            raise ValueError("Invalid finite candidate list")
        self._used = True
        frozen = self.experiment.fingerprint
        reported_usage: list[int | None] = []
        reported_tool_calls = 0
        shared = budget or ExecutionBudget(Limits(model_requests=0, tool_calls=64, deadline=30))

        budget_policy = vars(shared.limits).copy()
        budget_digest = hashlib.sha256(
            json.dumps(budget_policy, sort_keys=True).encode()
        ).hexdigest()
        effective_digest = hashlib.sha256(
            json.dumps({"spec": frozen, "budget": budget_digest}, sort_keys=True).encode()
        ).hexdigest()

        async def trials(strategy, cases):
            nonlocal reported_tool_calls
            rows = []
            for case in cases:
                for _ in range(self.experiment.repetitions):
                    if verify_frozen is not None:
                        verify_frozen()
                    before = shared.snapshot()
                    remaining = shared.remaining_seconds()
                    if remaining <= 0:
                        raise TimeoutError("Experiment deadline exhausted")
                    # The callback's real model/tool calls reserve their own counters.
                    # Holding a parent slot here would deadlock concurrency=1 and
                    # count a whole trial as an extra tool call.
                    result = await asyncio.wait_for(
                        evaluate(strategy, case, shared),
                        timeout=min(remaining, self.experiment.trial_timeout),
                    )
                    if verify_frozen is not None:
                        verify_frozen()
                    if (
                        not isinstance(result, Trial)
                        or result.tool_calls < 0
                        or not 0 <= result.evidence_coverage <= 1
                    ):
                        raise ValueError("Invalid trial observation")
                    if result.reported_tokens is not None and (
                        type(result.reported_tokens) is not int or result.reported_tokens < 0
                    ):
                        raise ValueError("Invalid reported usage")
                    observed_calls = shared.snapshot()["tool"] - before["tool"]
                    if mode == "controlled" and result.tool_calls != observed_calls:
                        raise ValueError(
                            "Reported tool calls differ from shared execution counters"
                        )
                    reported_tool_calls += result.tool_calls
                    if reported_tool_calls > shared.limits.tool_calls:
                        from market_explorer.budget import BudgetExceeded

                        raise BudgetExceeded("Aggregate experiment tool budget exceeded")
                    reported_usage.append(result.reported_tokens)
                    rows.append({"case_id": case, **vars(result)})
            if self.experiment.incumbent_release_digest != "controlled-fixture":
                from market_explorer.agent_release import load_release

                if load_release("operations").digest != self.experiment.incumbent_release_digest:
                    raise ValueError("Frozen incumbent release changed")
            if vars(shared.limits) != budget_policy:
                raise ValueError("Frozen experiment budget changed")
            if frozen != self.experiment.fingerprint:
                raise ValueError("Frozen experiment policy changed")
            return rows

        baseline = await trials(self.experiment.incumbent, self.experiment.development)

        if not all(row["hard_passed"] for row in baseline):
            raise ValueError("Incumbent failed required hard gates")

        def score(rows):
            return (
                sum(r["useful"] for r in rows),
                sum(r["evidence_coverage"] for r in rows),
                -sum(r["tool_calls"] for r in rows),
            )

        winner = self.experiment.incumbent
        best = score(baseline)
        lineage = []
        for candidate in candidates:
            rows = await trials(candidate, self.experiment.development)
            regressions = [
                r["case_id"]
                for r, b in zip(rows, baseline, strict=True)
                if not r["hard_passed"]
                or (b["useful"] and not r["useful"])
                or r["evidence_coverage"] < b["evidence_coverage"]
            ]
            accepted = not regressions and score(rows) > best
            lineage.append(
                {
                    "parent": winner,
                    "candidate": candidate,
                    "accepted": accepted,
                    "regressions": regressions,
                    "development": rows,
                }
            )
            if accepted:
                winner = candidate
                best = score(rows)
        # No proposer callback receives these cases or labels. Selection is frozen
        # before the first holdout read; a failed challenger is simply rejected.
        holdout_base = await trials(self.experiment.incumbent, self.experiment.holdout)
        holdout_challenger = await trials(winner, self.experiment.holdout)
        approved = all(
            r["hard_passed"]
            and (not b["useful"] or r["useful"])
            and r["evidence_coverage"] >= b["evidence_coverage"]
            for r, b in zip(holdout_challenger, holdout_base, strict=True)
        )
        from datetime import UTC, datetime
        from uuid import uuid4

        from market_explorer.execution import commit_identity

        report = {
            "run_id": str(uuid4()),
            "evaluated_at": datetime.now(UTC).isoformat(),
            "commit": commit_identity(),
            "trial_evaluations": len(reported_usage),
            "holdout_key": holdout_identity(self.experiment),
            "reported_tool_calls": reported_tool_calls,
            "schema_version": "1",
            "mode": mode,
            "simulated": mode == "simulated",
            "experiment_digest": effective_digest,
            "spec_digest": frozen,
            "experiment_config": vars(self.experiment).copy(),
            "candidate_strategies": list(candidates),
            "budget_policy": budget_policy,
            "selected_before_holdout": winner,
            "challenger_eligible": approved,
            "lineage": lineage,
            "development_incumbent": baseline,
            "holdout": {"incumbent": holdout_base, "challenger": holdout_challenger},
            "budget": shared.snapshot(),
            "usage": {
                "state": (
                    "complete"
                    if all(v is not None for v in reported_usage)
                    else "partial" if any(v is not None for v in reported_usage) else "unavailable"
                ),
                "reported_tokens": (
                    sum(v for v in reported_usage if v is not None)
                    if all(v is not None for v in reported_usage)
                    else None
                ),
                "known_reported_tokens": (
                    sum(v for v in reported_usage if v is not None)
                    if any(v is not None for v in reported_usage)
                    else None
                ),
                "cost": None,
            },
            "promotion": "human_review_required",
            "suggested_release_diff": {"strategy": winner} if approved else {},
            "rollback_strategy": self.experiment.incumbent,
            "limitations": "Small offline comparison; no live performance or human agreement claim.",
        }
        shared.check_size(report, shared.limits.output_bytes)
        return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate", action="store_true", required=True)
    parser.add_argument("--output", default=".local/optimization/report.json")
    args = parser.parse_args()
    import asyncio

    from market_explorer.agent_memory import empty_snapshot
    from market_explorer.data_release import POLICY_DIGEST
    from market_explorer.evaluation import source_identity
    from market_explorer.evaluation_cases import load_cases
    from market_explorer.judge import rubric

    _, case_set_digest, cases = load_cases()
    from importlib.resources import files

    config = json.loads(
        files("market_explorer").joinpath("resources/experiments/offline-v1.json").read_text()
    )
    known = {c.case_id for c in cases}
    if not set(config["development_case_ids"] + config["holdout_case_ids"]) <= known:
        raise ValueError("Experiment references unknown catalogue cases")
    from market_explorer.agent_release import load_release

    spec = Experiment(
        "baseline",
        tuple(config["development_case_ids"]),
        tuple(config["holdout_case_ids"]),
        POLICY_DIGEST,
        empty_snapshot().digest,
        rubric()[1],
        incumbent_release_digest=load_release("operations").digest,
        case_set_digest=case_set_digest,
    )

    async def simulated(strategy, case, budget):
        return Trial(True, True, 1.0, 2 if strategy == "deployment_events" else 4)

    identity_configuration = {
        "category": "optimization",
        "mode": "simulated",
        "memory_snapshot_digest": spec.memory_digest,
        "limits": {
            "max_candidates": spec.max_candidates,
            "repetitions": spec.repetitions,
            "trial_timeout": spec.trial_timeout,
        },
    }
    source = source_identity(identity_configuration)
    verify_frozen_inputs(spec)
    ledger = Path(".local/optimization/consumed-holdouts.json")
    claim_holdout(spec, ledger)
    report = asyncio.run(
        Optimizer(spec).run(
            ["deployment_events", "metrics_first"],
            simulated,
            mode="simulated",
            verify_frozen=lambda: verify_frozen_inputs(spec),
        )
    )
    finished = source_identity(identity_configuration)
    report.update(
        commit=source["commit"],
        working_tree_dirty=source["working_tree_dirty"]
        or finished["working_tree_dirty"]
        or source != finished,
        source_identity=source,
        finished_source_identity=finished,
    )
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
