"""Explicit paid opt-in, using the same market entry point and report schema."""

import asyncio
import json
import os
import time
import uuid
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from market_explorer.agent import investigate
from market_explorer.budget import ExecutionBudget, Limits
from market_explorer.data import load_dataset
from market_explorer.evaluation import source_identity, write_report
from market_explorer.evaluation_cases import ROOT, load_cases
from market_explorer.evaluation_models import CaseResult, EvaluationReport


def check_opt_in(args):
    """Complete all mandatory checks before constructing a provider or MCP process."""
    if not args.allow_live or os.environ.get("BLUECREST_ENABLE_LIVE_EVAL") != "1":
        raise ValueError("Live evaluation needs --allow-live and BLUECREST_ENABLE_LIVE_EVAL=1")
    if args.provider != "openai" or not args.model or not args.model.strip():
        raise ValueError("Select the supported provider and an explicit model")
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        raise ValueError("Approved live provider credentials are not configured")
    if (
        os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != "https://api.openai.com/v1"
    ):
        raise ValueError("This live evaluation profile permits the official provider endpoint only")
    if not 1 <= args.repetitions <= 3 or not 1 <= args.max_requests <= 7:
        raise ValueError("Repetitions must be 1..3 and total requests 1..7")
    if source_identity({"category": "live_agent"})["working_tree_dirty"]:
        raise ValueError("Live evaluation requires clean, reviewed executable source")


def known_market_result(answer):
    """Independent hand arithmetic; a refusal or unrelated description is not success."""
    if answer.get("status") != "completed" or answer.get("mode") != "Live OpenAI model":
        return False
    results = [
        row
        for item in answer.get("evidence", [])
        for row in item.get("results", [item])
        if row.get("symbol") == "TEST"
    ]
    for row in results:
        metrics = row.get("metrics", {})
        change = metrics.get("price_change", {}).get("value")
        drawdown = metrics.get("max_drawdown", {}).get("value")
        if (
            isinstance(change, (int, float))
            and isinstance(drawdown, (int, float))
            and abs(change - (-1.0)) <= 1e-9
            and abs(drawdown - (-10.0)) <= 1e-9
        ):
            return True
    return False


async def run_live(args):
    check_opt_in(args)
    case_version, digest, cases = load_cases()
    selected = [case for case in cases if case.category == "live_agent"]
    if len(selected) != 1 or selected[0].case_id != "live-known-market-comparison":
        raise ValueError("The trusted live case set must be explicitly reviewed before expansion")
    case = selected[0]
    snapshot = load_dataset(ROOT / "evals/fixtures/hand-prices-v1.csv")
    budget = ExecutionBudget(
        Limits(model_requests=args.max_requests, tool_calls=6, deadline=30, concurrency=1),
        scope={"symbols": ["TEST"], "start": "2025-01-01", "end": "2025-01-03"},
    )
    repetitions = []
    started = time.monotonic()
    previous = {key: os.environ.get(key) for key in ("MARKET_AGENT_MODE", "OPENAI_MODEL")}
    os.environ.update(MARKET_AGENT_MODE="live", OPENAI_MODEL=args.model)
    try:
        for index in range(args.repetitions):
            try:
                answer = await investigate(
                    "Compare TEST price change and maximum drawdown for the approved observations.",
                    snapshot,
                    ["TEST"],
                    "2025-01-01",
                    "2025-01-03",
                    budget=budget.child({"symbols": ["TEST"]}),
                    case_id=case.case_id,
                )
                execution = answer.get("execution", {})
                repetitions.append(
                    {
                        "repetition": index + 1,
                        "outcome": "passed" if known_market_result(answer) else "failed",
                        "termination_reason": answer.get("status", "unavailable"),
                        "provider_mode": answer.get("mode", "unavailable"),
                        "dataset_id": snapshot.dataset_id,
                        "fixture_version": case.fixture_version,
                        "execution": execution,
                        "evidence_references": [
                            item["evidence_id"] for item in answer.get("evidence", [])
                        ],
                    }
                )
            except Exception as exc:  # noqa: BLE001 - sanitized failure, never raw SDK payload
                repetitions.append(
                    {
                        "repetition": index + 1,
                        "outcome": "errored",
                        "termination_reason": type(exc).__name__,
                        "execution": {},
                        "provider_mode": "unavailable",
                        "dataset_id": snapshot.dataset_id,
                        "evidence_references": [],
                    }
                )
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    # Usage is reported per leaf run, not summed again from a parent's aggregate.
    usage_rows = [row["execution"].get("usage", {}) for row in repetitions]
    complete = all(row.get("state") == "complete" for row in usage_rows)
    available = any(row.get("input_tokens") is not None for row in usage_rows)
    usage = {
        "state": "complete" if complete else "partial" if available else "unavailable",
        "input_tokens": (
            sum(row.get("input_tokens") or 0 for row in usage_rows) if available else None
        ),
        "output_tokens": (
            sum(row.get("output_tokens") or 0 for row in usage_rows) if available else None
        ),
        "cost": None,
        "repetitions": len(repetitions),
        "budget": budget.snapshot(),
    }
    outcome = (
        "errored"
        if any(row["outcome"] == "errored" for row in repetitions)
        else "passed" if all(row["outcome"] == "passed" for row in repetitions) else "failed"
    )
    run_id = str(uuid.uuid4())
    detail_name = f"live-repetitions-{run_id}.jsonl"
    from market_explorer.agent_memory import empty_snapshot
    from market_explorer.agent_release import current_release_identities

    report = EvaluationReport(
        schema_version="2",
        release_identities=current_release_identities(),
        prompt_version="release-v1",
        tool_contract_version="bounded-tools-v2",
        memory_snapshot_digest=empty_snapshot().digest,
        category="live_agent",
        execution_kind="live_entrypoint",
        run_id=run_id,
        **(
            await asyncio.to_thread(
                source_identity,
                {
                    "category": "live_agent",
                    "provider": args.provider,
                    "model": args.model,
                    "repetitions": args.repetitions,
                    "limits": vars(budget.limits),
                },
            )
        ),
        case_set_version=case_version,
        case_set_hash=digest,
        sdk="openai==" + version("openai"),
        provider=args.provider,
        model=args.model,
        mode="live runtime model; explicit paid opt-in",
        evaluated_at=datetime.now(UTC).isoformat(),
        required_case_ids=[case.case_id],
        usage=usage,
        results=[
            CaseResult(
                case_id=case.case_id,
                outcome=outcome,
                duration_seconds=time.monotonic() - started,
                termination_reason=(
                    "all_repetitions_passed"
                    if outcome == "passed"
                    else "required_repetition_failed"
                ),
                evidence=[detail_name],
                explanation=f"{len(repetitions)} live repetitions on hand-prices-v1; all repetitions required. No broad reliability claim.",
                process_exit_code=None,
            )
        ],
    )
    directory = Path(args.output)
    write_report(report, directory)
    (directory / detail_name).write_text(
        "".join(json.dumps(row, allow_nan=False) + "\n" for row in repetitions)
    )
    return report


def run_live_cli(args):
    try:
        report = asyncio.run(run_live(args))
    except (OSError, ValueError) as exc:
        # Stable error class only: errors must not copy credentials/provider payloads.
        print(f"Live evaluation not started: {type(exc).__name__}")
        return 2
    print(json.dumps(report.counts))
    return 0 if report.successful else 1
