"""Finite, operator-invoked investigation; never a Kubernetes change executor."""

import argparse
import asyncio
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from market_explorer.agent_release import CURRENT_RELEASE_VERSION
from market_explorer.budget import ExecutionBudget, Limits
from market_explorer.ops_agent import investigate
from market_explorer.overnight import run_scheduled
from market_explorer.provider import ScriptedSteps
from market_explorer.targets import load_target

WORKLOADS = ("market-explorer", "incident-demo")


class OvernightPlan(ScriptedSteps):
    """Reviewed five-observation plan using the existing permission/budget loop."""

    def __init__(self, workload: str):
        super().__init__(
            [
                {"tool": "get_deployment_details", "arguments": {"workload_id": workload}},
                {"tool": "get_endpoints", "arguments": {"workload_id": workload}},
                {"tool": "get_termination_summaries", "arguments": {"workload_id": workload}},
                {
                    "tool": "get_metric_series",
                    "arguments": {"workload_id": workload, "metric_id": "restart_increase"},
                },
                {"tool": "get_recovery_proposals", "arguments": {"workload_id": workload}},
                {"final": True},
            ]
        )

    async def propose(self, question, context, evidence):
        proposal = await super().propose(question, context, evidence)
        if proposal.get("tool") == "get_metric_series":
            # Reuse the scope selected by the operations loop. Computing a second
            # wall-clock window here could exceed that scope by milliseconds.
            proposal = {
                **proposal,
                "arguments": {
                    **proposal["arguments"],
                    "start": context["start"],
                    "end": context["end"],
                },
            }
        return proposal


async def run(
    workload: str,
    release_id: str = f"operations-{CURRENT_RELEASE_VERSION}",
    *,
    overnight: bool = False,
) -> dict:
    """The worker chooses a small plan, while production code enforces every call.

    Example: deployment evidence is stored first, events second, then finalisation
    references those observations. Three decisions permit exactly two tool calls;
    an unavailable gateway remains an unavailable result, never a healthy fixture.
    """
    if workload not in WORKLOADS:
        raise ValueError("Unsupported workload")
    if os.environ.get("OPS_AGENT_MODE", "scripted") != "scripted":
        raise ValueError("Hosted inference is disabled: no verified model-egress route")
    from market_explorer.agent_release import load_release

    release = load_release(role="operations", release_id=release_id)
    provider = (
        OvernightPlan(workload)
        if overnight
        else ScriptedSteps(
            [
                {"tool": "get_deployment_details", "arguments": {"workload_id": workload}},
                {"tool": "get_recent_events", "arguments": {"workload_id": workload}},
                {"final": True},
            ]
        )
    )
    answer = await investigate(
        (
            "Review current deployment, endpoints, terminations and reset-aware restarts"
            if overnight
            else "Review approved deployment and event observations"
        ),
        workload_id=workload,
        provider=provider,
        release=release,
        budget=ExecutionBudget(
            Limits(model_requests=6 if overnight else 3, tool_calls=5 if overnight else 2),
            scope={"workload_id": workload},
        ),
    )
    if answer["status"] == "completed":
        provider.assert_consumed()
    return answer


async def scheduled_run(workload: str, release_id: str, directory: Path) -> dict:
    """Persist only shared-loop reports; locks/cooldown do not grant API authority.

    Example: two ticks in the same hour use the same target/workload/window key.
    The first records a sanitized report; a second within fifteen minutes returns
    suppressed. No notification or repair is performed by either tick.
    """
    target = load_target()
    if not target.configured or workload not in target.workloads:
        raise ValueError("Scheduled collection requires a configured target and workload")
    outcome = None

    async def collect():
        nonlocal outcome
        report = await run(workload, release_id, overnight=True)
        outcome = report.get("status")
        return report

    result = await run_scheduled(
        collect,
        directory=directory,
        target_ref=target.safe_identity()["target_ref"],
        workload_id=workload,
        window=datetime.now(UTC).strftime("%Y-%m-%dT%H:00Z"),
    )
    if result["status"] == "recorded":
        result["investigation_status"] = outcome
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", choices=WORKLOADS, required=True)
    parser.add_argument("--release", default=f"operations-{CURRENT_RELEASE_VERSION}")
    parser.add_argument(
        "--overnight", action="store_true", help="Use the fixed five-observation SRE plan"
    )
    parser.add_argument(
        "--scheduled", action="store_true", help="Guard and persist a scheduled SRE run"
    )
    parser.add_argument(
        "--state-directory", type=Path, help="Trusted operator-owned local state directory"
    )
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--output", type=Path)
    destination.add_argument("--stdout", action="store_true")
    args = parser.parse_args()
    if bool(args.state_directory) != args.scheduled:
        parser.error("--scheduled and --state-directory must be supplied together")
    try:
        answer = (
            asyncio.run(scheduled_run(args.workload, args.release, args.state_directory))
            if args.scheduled
            else asyncio.run(run(args.workload, args.release, overnight=args.overnight))
        )
        # Runtime finish applies the shared release policy; never print exceptions,
        # prompts, gateway credentials or unrestricted source payloads.
        payload = json.dumps(answer, allow_nan=False, sort_keys=True)
        if len(payload.encode()) > 128000:
            raise ValueError("Investigation report exceeds export budget")
        if args.output:
            args.output.write_text(payload + "\n")
        else:
            print(payload)
        passed = answer["status"] == "completed" or (
            args.scheduled
            and (
                answer["status"] == "suppressed"
                or answer.get("investigation_status") == "completed"
            )
        )
        return 0 if passed else 1
    except Exception:
        print('{"status":"failed","reason":"investigation_unavailable"}')
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
