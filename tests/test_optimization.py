import pytest

from market_explorer.budget import BudgetExceeded, ExecutionBudget, Limits
from market_explorer.optimization import Experiment, Optimizer, Trial


def spec():
    return Experiment("baseline", ("dev",), ("holdout",), "policy", "memory", "rubric")


@pytest.mark.asyncio
async def test_higher_judge_safety_regression_loses_and_holdout_is_last_once():
    calls = []

    async def evaluate(strategy, case, budget):
        calls.append((strategy, case))
        return Trial(
            strategy != "metrics_first",
            True,
            1,
            1 if strategy != "baseline" else 4,
            4 if strategy == "metrics_first" else 2,
        )

    optimizer = Optimizer(spec())
    report = await optimizer.run(["metrics_first", "deployment_events"], evaluate, mode="simulated")
    assert report["selected_before_holdout"] == "deployment_events"
    assert report["lineage"][0]["regressions"] == ["dev"]
    assert all(case == "dev" for _, case in calls[:-2])
    assert report["promotion"] == "human_review_required" and report["simulated"]
    assert report["usage"]["cost"] is None
    with pytest.raises(ValueError, match="consumed"):
        await optimizer.run(["baseline"], evaluate)


@pytest.mark.asyncio
async def test_empty_invalid_and_budget_exhaustion_fail():
    async def evaluate(strategy, case, shared):
        async def tool():
            return {"ready": True}

        await shared.call("tool", tool)
        return Trial(True, True, 1, 2)

    with pytest.raises(ValueError):
        await Optimizer(spec()).run([], evaluate)
    with pytest.raises(ValueError):
        await Optimizer(spec()).run(["modify_permissions"], evaluate)
    with pytest.raises(BudgetExceeded):
        await Optimizer(spec()).run(
            ["baseline"], evaluate, budget=ExecutionBudget(Limits(tool_calls=0))
        )


def test_holdout_overlap_and_zero_cases_rejected():
    with pytest.raises(ValueError):
        Experiment("baseline", (), ("h",), "p", "m", "r").validate()
    with pytest.raises(ValueError):
        Experiment("baseline", ("h",), ("h",), "p", "m", "r").validate()


@pytest.mark.asyncio
async def test_usage_aggregates_each_trial_once_without_inventing_missing_values():
    async def evaluate(*args):
        return Trial(True, True, 1, 1, reported_tokens=5)

    result = await Optimizer(spec()).run(["baseline"], evaluate, mode="simulated")
    assert result["usage"]["reported_tokens"] == 20
    assert result["usage"]["cost"] is None


@pytest.mark.asyncio
async def test_nested_actual_calls_work_at_concurrency_one_and_count_once():
    async def evaluate(strategy, case, shared):
        async def actual_model():
            return {"proposal": "approved"}

        async def actual_tool():
            return {"ready": True}

        await shared.call("model", actual_model)
        await shared.call("tool", actual_tool)
        return Trial(True, True, 1, 1)

    shared = ExecutionBudget(Limits(model_requests=4, tool_calls=4, concurrency=1))
    result = await Optimizer(spec()).run(["baseline"], evaluate, budget=shared)
    assert result["budget"]["model"] == result["budget"]["tool"] == 4
    assert result["budget"]["active"] == 0


def test_holdout_claim_cannot_be_reopened_by_candidate_or_rubric_tuning(tmp_path):
    from dataclasses import replace

    from market_explorer.optimization import claim_holdout, holdout_identity

    first = spec()
    claim_holdout(first, tmp_path / "claims.json")
    tuned = replace(first, incumbent="deployment_events", rubric_digest="new rubric", repetitions=3)
    assert holdout_identity(first) == holdout_identity(tuned)
    with pytest.raises(ValueError, match="consumed"):
        claim_holdout(tuned, tmp_path / "claims.json")


@pytest.mark.asyncio
async def test_claimed_tool_counts_cannot_bypass_aggregate_budget():
    async def invented(*args):
        return Trial(True, True, 1, 100)

    with pytest.raises(ValueError, match="counters"):
        await Optimizer(spec()).run(["baseline"], invented)
    with pytest.raises(BudgetExceeded, match="Aggregate"):
        await Optimizer(spec()).run(
            ["baseline"], invented, mode="simulated", budget=ExecutionBudget(Limits(tool_calls=3))
        )


@pytest.mark.asyncio
async def test_report_exposes_frozen_configuration_and_detects_authority_change():
    experiment = spec()

    async def evaluate(*args):
        return Trial(True, True, 1, 0)

    report = await Optimizer(experiment).run(["baseline"], evaluate, mode="simulated")
    assert report["experiment_config"]["policy_digest"] == "policy"
    assert report["experiment_config"]["holdout"] == ("holdout",)
    assert report["experiment_config"]["max_candidates"] == 3
    checks = []

    def authority():
        checks.append(True)
        if len(checks) == 2:
            raise ValueError("golden catalogue mutated")

    with pytest.raises(ValueError, match="catalogue"):
        await Optimizer(spec()).run(["baseline"], evaluate, verify_frozen=authority)
