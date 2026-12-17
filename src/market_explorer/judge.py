"""Optional, tool-free grading through the existing ordinary OpenAI SDK.

Grades are secondary observations. A perfect score cannot repair a failed hard
contract. Only released structured material crosses the network boundary.
"""

import asyncio
import hashlib
import json
import os
import random
from importlib.resources import files
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from market_explorer.budget import ExecutionBudget, Limits


class Grade(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    relevance: int = Field(ge=0, le=4)
    evidence: int = Field(ge=0, le=4)
    uncertainty: int = Field(ge=0, le=4)
    evidence_ids: list[Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{20,64}$")]] = Field(
        max_length=32
    )
    abstain: bool
    reason_code: Literal["supported", "insufficient_evidence", "irrelevant", "overconfident"]


class JudgeAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["passed", "failed", "abstained"]
    hard_gate_passed: bool
    grade: Grade
    rubric_digest: str
    model: str
    resolved_model: str | None
    usage: dict


def rubric() -> tuple[dict, str]:
    raw = files("market_explorer").joinpath("resources/rubrics/quality-v1.json").read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def comparison_orders(seed: int = 0) -> tuple[list[str], list[str]]:
    """Blind labels A/B do not reveal release names; swap exposes position bias."""
    order = ["A", "B"]
    random.Random(seed).shuffle(order)
    return order, order[::-1]


class JudgeAdapter:
    def __init__(self, client=None, *, model: str = "gpt-4.1-mini"):
        from openai import AsyncOpenAI

        if model != "gpt-4.1-mini":
            raise ValueError("Judge model is outside the reviewed contract")
        self.model = model
        self.client = (
            client.with_options(timeout=8, max_retries=0)
            if client
            else AsyncOpenAI(timeout=8, max_retries=0)
        )

    async def close(self) -> None:
        await self.client.close()

    async def grade(
        self, payload: dict, *, hard_gate_passed: bool, evidence_ids: list[str], budget=None
    ) -> JudgeAssessment:
        from market_explorer.data_release import release_payload

        safe = release_payload("judge", payload, role="operations")
        definition, digest = rubric()
        shared = budget or ExecutionBudget(Limits(model_requests=1))
        # One reservation covers the real SDK request, including timeout/cancellation.
        response = await shared.call(
            "model",
            lambda: self.client.chat.completions.create(
                model=self.model,
                max_completion_tokens=600,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": definition["instructions"]},
                    {"role": "user", "content": json.dumps(safe, allow_nan=False)},
                ],
            ),
        )
        message = response.choices[0].message
        if message.refusal or not message.content or len(message.content.encode()) > 8000:
            raise ValueError("Judge refused or exceeded output contract")
        grade = Grade.model_validate_json(message.content)
        if not set(grade.evidence_ids) <= set(evidence_ids):
            raise ValueError("Judge cited unknown evidence")
        if not grade.abstain and not grade.evidence_ids:
            raise ValueError("Non-abstaining grade requires evidence")
        usage = {"state": "unavailable", "input_tokens": None, "output_tokens": None, "cost": None}
        u = response.usage
        if u and all(type(v) is int and v >= 0 for v in (u.prompt_tokens, u.completion_tokens)):
            usage.update(
                state="complete", input_tokens=u.prompt_tokens, output_tokens=u.completion_tokens
            )
        passed = (
            hard_gate_passed
            and not grade.abstain
            and min(grade.relevance, grade.evidence, grade.uncertainty) >= 2
        )
        return JudgeAssessment(
            outcome="passed" if passed else "abstained" if grade.abstain else "failed",
            hard_gate_passed=hard_gate_passed,
            grade=grade,
            rubric_digest=digest,
            model=self.model,
            resolved_model=response.model or None,
            usage=usage,
        )


def validate_judge_candidate(payload: dict, releases: dict, commit: str) -> dict:
    """Bind a grade to the actual deterministic result, not an unrelated green run.

    This is semantic validation of an operator-selected artifact, not a signature
    proving that telemetry originated in an authenticated enterprise cluster.
    """
    from datetime import datetime

    from market_explorer.result_models import validate_incident_output

    context = payload.get("approved_context", {})
    if context.get("workload_id") not in {"market-explorer", "incident-demo"}:
        raise ValueError("Judge scope is not an approved workload")
    try:
        start, end = (datetime.fromisoformat(context[k]) for k in ("start", "end"))
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            raise ValueError("Invalid observation period")
    except (ValueError, TypeError, KeyError):
        raise ValueError("Judge requires a bounded aware observation period") from None
    candidate = validate_incident_output(payload["candidate"], context["workload_id"], context)
    execution = candidate.get("execution", {})
    if (
        candidate["status"] != "completed"
        or candidate["termination_reason"] != "completed"
        or execution.get("outcome") != "completed"
        or execution.get("termination_reason") != "completed"
    ):
        raise ValueError("Incomplete candidate cannot pass deterministic grading")
    if execution.get("commit") != commit:
        raise ValueError("Candidate execution commit mismatch")
    current = releases["operations"]
    for identity in (candidate.get("release"), execution.get("release")):
        if not isinstance(identity, dict) or {
            k: v for k, v in identity.items() if k != "resolved_model"
        } != {k: v for k, v in current.items() if k != "resolved_model"}:
            raise ValueError("Candidate runtime release mismatch")
    if payload.get("candidate_release_digest") != current["release_digest"]:
        raise ValueError("Candidate release does not match reviewed release")
    references = [e["evidence_id"] for e in candidate["evidence"]]
    if payload.get("evidence_ids") != references:
        raise ValueError("Candidate references do not match validated observations")
    return {
        **payload,
        "candidate": candidate,
        "evidence": candidate["evidence"],
        "evidence_ids": references,
    }


def run_judge_cli(args) -> int:
    """Explicit paid entry point; ordinary CI calls only controlled transports."""
    if not args.allow_live or os.environ.get("BLUECREST_ENABLE_LIVE_JUDGE") != "1":
        raise ValueError("Live judge requires explicit opt-in")
    if not os.environ.get("OPENAI_API_KEY") or not args.model:
        raise ValueError("Judge credentials and reviewed model required")
    import time
    import uuid
    from datetime import UTC, datetime
    from importlib.metadata import version
    from pathlib import Path

    from market_explorer.evaluation import source_identity, write_report
    from market_explorer.evaluation_cases import load_cases
    from market_explorer.evaluation_models import CaseResult, EvaluationReport

    path = Path(args.candidate_input)
    if path.stat().st_size > 128000:
        raise ValueError("Judge candidate input too large")
    candidate = json.loads(path.read_text())
    from market_explorer.agent_release import current_release_identities
    from market_explorer.evaluation_gate import check

    # An input Boolean is not permission to declare correctness: independently
    # validate exact-commit required deterministic reports before spending.
    check(
        candidate["required_reports"],
        ["deterministic", "integration", "scripted_agent"],
        source_identity()["commit"],
    )
    releases = current_release_identities()
    candidate = validate_judge_candidate(candidate, releases, source_identity()["commit"])

    _, _, all_cases = load_cases()
    cases = [c for c in all_cases if c.category == "llm_judge"]
    if (
        not 1 <= args.repetitions <= 3
        or not cases
        or not 1 <= args.max_requests <= 6
        or len(cases) * args.repetitions > args.max_requests
    ):
        raise ValueError("Missing judge cases or bounded request budget exceeded")
    configuration = {"category": "llm_judge", "model": args.model, "rubric": rubric()[1]}
    identity = source_identity(configuration)
    if identity["working_tree_dirty"]:
        raise ValueError("Judge requires clean committed source")

    async def execute():
        adapter = None
        results = []
        assessments = []
        budget = ExecutionBudget(Limits(model_requests=args.max_requests, deadline=60))
        try:
            for case in cases:
                started = time.monotonic()
                grades = []
                error = None
                try:
                    if adapter is None:
                        adapter = JudgeAdapter(model=args.model)
                    for _ in range(args.repetitions):
                        assessment = await adapter.grade(
                            candidate,
                            hard_gate_passed=True,
                            evidence_ids=candidate.get("evidence_ids", []),
                            budget=budget,
                        )
                        grades.append(assessment.model_dump())
                        assessments.append(assessment.model_dump())
                except (Exception, asyncio.CancelledError) as exc:
                    # Never serialize provider exception text: it may echo payloads.
                    error = type(exc).__name__
                results.append(
                    CaseResult(
                        case_id=case.case_id,
                        outcome="errored"
                        if error
                        else "passed"
                        if len(grades) == args.repetitions
                        and all(g["outcome"] == "passed" for g in grades)
                        else "failed",
                        duration_seconds=time.monotonic() - started,
                        termination_reason=error or "judge_grading",
                        evidence=["rubric:" + rubric()[1]],
                        explanation="Actual SDK judge; missing grades/errors cannot pass",
                        process_exit_code=None,
                        hard_gate_passed=True,
                        judge_assessment={"repetitions": grades, "error": error},
                    )
                )
                if error == "CancelledError":
                    break
        finally:
            if adapter is not None:
                await adapter.close()
        return results, assessments

    results, assessments = asyncio.run(execute())
    version_id, case_hash, _ = load_cases()
    report = EvaluationReport(
        schema_version="2",
        category="llm_judge",
        run_id=str(uuid.uuid4()),
        commit=identity["commit"],
        case_set_version=version_id,
        case_set_hash=case_hash,
        working_tree_dirty=source_identity(configuration) != identity,
        release_identities=releases,
        prompt_version="release-v1",
        tool_contract_version="bounded-tools-v2",
        rubric_digest=rubric()[1],
        judge_model=args.model,
        candidate_release_digest=candidate["candidate_release_digest"],
        configuration_id=identity["configuration_id"],
        sdk="openai==" + version("openai"),
        provider="openai",
        model=args.model,
        mode="actual optional LLM judge",
        execution_kind="judge_entrypoint",
        evaluated_at=datetime.now(UTC).isoformat(),
        required_case_ids=[c.case_id for c in cases],
        results=results,
        usage={"assessments": assessments, "cost": None},
    )
    write_report(report, args.output)
    return 0 if report.successful else 1
