import asyncio

import pytest

from market_explorer.budget import BudgetExceeded, ExecutionBudget, Limits


@pytest.mark.asyncio
async def test_children_share_global_atomic_limit():
    parent = ExecutionBudget(Limits(model_requests=1, concurrency=2), scope={"symbols": ["A", "B"]})

    async def work():
        await asyncio.sleep(0.01)
        return {"ok": True}

    results = await asyncio.gather(
        *(parent.child({"symbols": [s]}).call("model", work) for s in ["A", "B"]),
        return_exceptions=True,
    )
    assert sum(isinstance(x, BudgetExceeded) for x in results) == 1
    assert parent.snapshot()["model"] == 1 and parent.snapshot()["active"] == 0


@pytest.mark.asyncio
async def test_cancellation_releases_slot_and_cancels_work():
    budget = ExecutionBudget()
    stopped = asyncio.Event()

    async def work():
        try:
            await asyncio.sleep(20)
        finally:
            stopped.set()

    task = asyncio.create_task(budget.call("tool", work))
    await asyncio.sleep(0.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert stopped.is_set() and budget.snapshot()["active"] == 0


def test_child_scope_and_context_limits():
    parent = ExecutionBudget(scope={"symbols": ["A"]})
    with pytest.raises(ValueError):
        parent.child({"symbols": ["B"]})
    with pytest.raises(ValueError):
        parent.child({"symbols": ["A"]}).assert_scope({"symbols": ["B"]})
    with pytest.raises(BudgetExceeded):
        parent.check_size("x" * 200000, 100)


@pytest.mark.asyncio
async def test_forbidden_or_excessive_child_context_never_dispatches():
    parent = ExecutionBudget(scope={"symbols": ["A"]})
    child = parent.child({"symbols": ["A"]})

    async def forbidden():
        pytest.fail("Forbidden downstream activity")

    with pytest.raises(ValueError):
        await child.call("tool", forbidden, context={"symbols": ["B"]})
    with pytest.raises(BudgetExceeded):
        await child.call("tool", forbidden, context={"question": "x" * 200000})
    assert child.snapshot()["tool"] == 0


@pytest.mark.asyncio
async def test_specialist_deadline_cancels_and_no_hidden_retries():
    budget = ExecutionBudget(Limits(call_timeout=0.01))

    async def slow():
        await asyncio.sleep(1)

    with pytest.raises(TimeoutError):
        await budget.call("tool", slow)
    assert budget.snapshot()["active"] == 0
    with pytest.raises(BudgetExceeded):
        await budget.call("retry", slow)


@pytest.mark.parametrize(
    "field",
    [
        "model_requests",
        "tool_calls",
        "retries",
        "concurrency",
        "context_bytes",
        "result_bytes",
        "output_bytes",
        "generated_tokens",
    ],
)
def test_discrete_limits_reject_fractional_values(field):
    with pytest.raises(ValueError):
        Limits(**{field: 0.5})


@pytest.mark.asyncio
async def test_real_runtime_children_jointly_exhaust_shared_parent():
    from market_explorer.agent import run_loop
    from market_explorer.analytics import describe
    from market_explorer.data import load_dataset
    from market_explorer.provider import ScriptedSteps

    snapshot = load_dataset()
    parent = ExecutionBudget(Limits(model_requests=3), scope={"symbols": ["CREST_A", "CREST_B"]})

    async def work(symbol):
        child = parent.child({"symbols": [symbol]})
        provider = ScriptedSteps([{"tool": "describe_dataset", "arguments": {}}, {"final": True}])

        async def call(name, args):
            return describe(snapshot)

        return await run_loop(
            "Describe",
            {"symbols": [symbol], "start": "2025-01-02", "end": "2025-12-31"},
            call,
            provider,
            snapshot.dataset_id,
            budget=child,
        )

    # Released specialists are serial; separate runs still debit one parent.
    answers = [await work("CREST_A"), await work("CREST_B")]
    assert {answer["status"] for answer in answers} == {"completed", "budget_exhausted"}
    assert parent.snapshot()["model"] == 3
    assert all(answer["execution"]["parent_run_id"] == parent.run_id for answer in answers)
