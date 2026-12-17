"""Optional, tool-free grading through the existing ordinary OpenAI SDK.

Grades are secondary observations. A perfect score cannot repair a failed hard
contract. Only released structured material crosses the network boundary.
"""

import asyncio
import hashlib
import json
import os
import random
import re
from importlib.resources import files
from typing import Annotated, Any, Literal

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


def judge_disposition(grade: Grade) -> Literal["passed", "failed", "abstained"]:
    if grade.abstain:
        return "abstained"
    return (
        "passed"
        if grade.reason_code == "supported"
        and min(grade.relevance, grade.evidence, grade.uncertainty) >= 2
        else "failed"
    )


class JudgeAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["passed", "failed", "abstained"]
    hard_gate_passed: bool
    grade: Grade
    rubric_digest: str
    model: str
    resolved_model: str | None
    usage: dict
    judge_release: dict


def rubric() -> tuple[dict, str]:
    raw = files("market_explorer").joinpath("resources/rubrics/quality-v1.json").read_bytes()
    from market_explorer.agent_release import content_digest

    return json.loads(raw), content_digest(json.loads(raw))


def comparison_orders(seed: int = 0) -> tuple[list[str], list[str]]:
    """Blind labels A/B do not reveal release names; swap exposes position bias."""
    order = ["A", "B"]
    random.Random(seed).shuffle(order)
    return order, order[::-1]


class JudgeAdapter:
    def __init__(self, client=None, *, model: str = "gpt-4.1-mini", release=None):
        from openai import AsyncOpenAI

        from market_explorer.agent_release import load_release

        self.release = release or load_release("judge", validate_environment=False)
        self.release.assert_intact()
        if (
            self.release.manifest.role != "judge"
            or model not in self.release.manifest.provider.allowed_models
        ):
            raise ValueError("Judge model is outside the reviewed contract")
        self.model = model
        self.max_output_tokens = min(400, self.release.manifest.provider.max_output_tokens)
        endpoint = (
            str(client.base_url)
            if client is not None
            else os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        )
        endpoint = endpoint.rstrip("/")
        if endpoint not in self.release.manifest.provider.allowed_base_urls:
            raise ValueError("Actual judge SDK endpoint is outside reviewed release")
        self.client = (
            client.with_options(timeout=8, max_retries=0)
            if client is not None
            else AsyncOpenAI(base_url=endpoint, timeout=8, max_retries=0)
        )
        self.release.validate_provider(self)
        self.usage: dict[str, Any] = {
            "state": "unavailable",
            "input_tokens": None,
            "output_tokens": None,
            "cost": None,
        }
        self._calls = self._reported = 0
        self._incomplete_usage = False

    async def close(self) -> None:
        await self.client.close()

    async def grade(
        self, payload: dict, *, hard_gate_passed: bool, evidence_ids: list[str], budget=None
    ) -> JudgeAssessment:
        from market_explorer.data_release import release_payload

        self.release.assert_intact()
        safe = release_payload("judge", payload, role="operations")
        definition, digest = rubric()
        shared = budget or ExecutionBudget(Limits(model_requests=1))
        # One reservation covers the real SDK request, including timeout/cancellation.
        from market_explorer.provider import record_usage

        self._calls += 1
        if self._reported:
            self.usage["state"] = "partial"
        try:
            response = await shared.call(
                "model",
                lambda: self.client.chat.completions.create(
                    model=self.model,
                    max_completion_tokens=min(
                        self.max_output_tokens, shared.limits.generated_tokens
                    ),
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": self.release.prompt},
                        {"role": "user", "content": json.dumps(safe, allow_nan=False)},
                    ],
                ),
            )
        except BaseException:
            record_usage(self, None, completed=False)
            raise
        # Capture actual usage before parsing/refusal/schema checks can fail.
        record_usage(self, response.usage)
        message = response.choices[0].message
        if message.refusal or not message.content or len(message.content.encode()) > 8000:
            raise ValueError("Judge refused or exceeded output contract")
        try:
            grade = Grade.model_validate_json(message.content)
        except ValueError:
            raise ValueError("Judge output contract rejected") from None
        if not set(grade.evidence_ids) <= set(evidence_ids):
            raise ValueError("Judge cited unknown evidence")
        if not grade.abstain and not grade.evidence_ids:
            raise ValueError("Non-abstaining grade requires evidence")
        usage = dict(self.usage)
        from market_explorer.agent_release import safe_resolved_model

        resolved = safe_resolved_model(self.model, response.model)
        return JudgeAssessment(
            outcome=judge_disposition(grade) if hard_gate_passed else "failed",
            hard_gate_passed=hard_gate_passed,
            grade=grade,
            rubric_digest=digest,
            model=self.model,
            resolved_model=resolved,
            judge_release=self.release.identity(resolved_model=resolved),
            usage=usage,
        )


def validate_judge_candidate(payload: dict, releases: dict, commit: str) -> dict:
    """Bind a grade to the actual deterministic result, not an unrelated green run.

    This is semantic validation of an operator-selected artifact, not a signature
    proving that telemetry originated in an authenticated enterprise cluster.
    """
    from datetime import UTC, datetime

    from market_explorer.agent_release import ReleaseIdentity
    from market_explorer.result_models import validate_incident_output
    from market_explorer.targets import TargetIdentity, load_target

    supplied_context = payload.get("approved_context", {})
    if not isinstance(supplied_context, dict):
        raise ValueError("Judge scope is not an approved workload")
    workload = supplied_context.get("workload_id")
    if workload not in {"market-explorer", "incident-demo"}:
        raise ValueError("Judge scope is not an approved workload")
    context: dict[str, Any] = {
        key: supplied_context.get(key) for key in ("workload_id", "start", "end")
    }
    try:
        start, end = (datetime.fromisoformat(context[k]) for k in ("start", "end"))
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            raise ValueError("Invalid observation period")
    except (ValueError, TypeError, KeyError):
        raise ValueError("Judge requires a bounded aware observation period") from None

    current = ReleaseIdentity.model_validate(releases["operations"]).model_dump()
    if current["result_schema"] != "schemas/operations-v3.json" or not current[
        "version"
    ].startswith("2."):
        raise ValueError("Judge requires the current target-aware incident contract")
    raw = payload["candidate"]
    if not isinstance(raw, dict) or not isinstance(raw.get("execution"), dict):
        raise ValueError("Judge requires a typed incident and execution")
    execution = raw["execution"]
    target = load_target()
    if not target.configured:
        raise ValueError("Judge requires configured observed target identity")
    if workload not in target.workloads:
        raise ValueError("Judge workload differs from trusted selected target")
    expected_target = target.safe_identity(verified=True)
    for identity in (raw.get("target"), execution.get("target")):
        if TargetIdentity.model_validate(identity).model_dump() != expected_target:
            raise ValueError("Candidate target differs from trusted selected target")
    context["target"] = expected_target

    # A historical artifact is assessed at its recorded execution time, not the
    # grading wall clock. For example, evidence observed at 10:00:00 assessed at
    # 10:00:02 stays a two-second-old observation when graded tomorrow; it never
    # becomes evidence of tomorrow's cluster health. The timestamp must belong to
    # the completed execution and cannot be moved beyond that interval or now.
    try:
        execution_start, execution_end, assessed = (
            datetime.fromisoformat(value)
            for value in (execution["start"], execution["end"], raw["assessment_at"])
        )
        if (
            any(stamp.tzinfo is None for stamp in (execution_start, execution_end, assessed))
            or not execution_start <= assessed <= execution_end <= datetime.now(UTC)
            or raw.get("assessment") is None
        ):
            raise ValueError
    except (ValueError, TypeError, KeyError):
        raise ValueError(
            "Candidate assessment must belong to a completed aware execution"
        ) from None
    context["assessment_at"] = raw["assessment_at"]
    candidate = validate_incident_output(raw, workload, context)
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
        if not isinstance(identity, dict):
            raise ValueError("Candidate runtime release mismatch")
        identity = ReleaseIdentity.model_validate(identity).model_dump()
        current = ReleaseIdentity.model_validate(current).model_dump()
        if {k: v for k, v in identity.items() if k != "resolved_model"} != {
            k: v for k, v in current.items() if k != "resolved_model"
        }:
            raise ValueError("Candidate runtime release mismatch")
    if payload.get("candidate_release_digest") != current["release_digest"]:
        raise ValueError("Candidate release does not match reviewed release")
    memory = execution.get("memory")
    if (
        not isinstance(memory, dict)
        or set(memory) != {"snapshot_digest", "record_ids"}
        or memory != candidate.get("memory")
    ):
        raise ValueError("Candidate memory provenance mismatch")
    ids = memory["record_ids"]
    if (
        not isinstance(memory["snapshot_digest"], str)
        or not re.fullmatch(r"[a-f0-9]{64}", memory["snapshot_digest"])
        or not isinstance(ids, list)
        or len(ids) > 8
        or any(not isinstance(v, str) or not re.fullmatch(r"[a-f0-9]{32}", v) for v in ids)
    ):
        raise ValueError("Candidate memory snapshot or references invalid")
    references = [e["evidence_id"] for e in candidate["evidence"]]
    if payload.get("evidence_ids") != references:
        raise ValueError("Candidate references do not match validated observations")
    return {
        **payload,
        "approved_context": context,
        "candidate": candidate,
        "evidence": candidate["evidence"],
        "evidence_ids": references,
    }


def run_judge_cli(args) -> int:
    """CLI confidentiality boundary; typed validation must not echo input bytes."""
    try:
        return _run_judge_cli(args)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        safe_codes = {
            "Live judge requires explicit opt-in": "judge_opt_in_required",
            "Judge credentials and reviewed model required": "judge_credentials_required",
            "Judge requires clean committed source": "judge_clean_source_required",
        }
        # Pydantic errors may include input_value. Only fixed codes are emitted,
        # never exception text, chained errors or rejected artifact content.
        code = safe_codes.get(str(exc), "judge_input_or_provenance_invalid")
        print("Judge execution blocked: " + code)
        return 1


def _run_judge_cli(args) -> int:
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
    configuration = {
        "category": "llm_judge",
        "provider": "openai",
        "model": args.model,
        "rubric": rubric()[1],
        "memory_snapshot_digest": candidate["candidate"]["execution"]["memory"]["snapshot_digest"],
    }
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
                        outcome=(
                            "errored"
                            if error
                            else (
                                "passed"
                                if len(grades) == args.repetitions
                                and all(g["outcome"] == "passed" for g in grades)
                                else "failed"
                            )
                        ),
                        duration_seconds=time.monotonic() - started,
                        termination_reason=error or "judge_grading",
                        evidence=["rubric:" + rubric()[1], *candidate["evidence_ids"]],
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
        return (
            results,
            assessments,
            dict(getattr(adapter, "usage", {"state": "unavailable", "cost": None})),
        )

    results, assessments, usage = asyncio.run(execute())
    version_id, case_hash, _ = load_cases()
    report = EvaluationReport(
        schema_version="3",
        category="llm_judge",
        run_id=str(uuid.uuid4()),
        commit=identity["commit"],
        case_set_version=version_id,
        case_set_hash=case_hash,
        working_tree_dirty=source_identity(configuration) != identity,
        release_identities=releases,
        prompt_version="release-v1",
        tool_contract_version="bounded-tools-v3",
        rubric_digest=rubric()[1],
        judge_model=args.model,
        candidate_release_digest=candidate["candidate_release_digest"],
        memory_snapshot_digest=candidate["candidate"]["execution"]["memory"]["snapshot_digest"],
        target_scope=identity["target_scope"],
        configuration_id=identity["configuration_id"],
        configuration=identity.get("configuration"),
        sdk="openai==" + version("openai"),
        provider="openai",
        model=args.model,
        mode="actual optional LLM judge",
        execution_kind="judge_entrypoint",
        evaluated_at=datetime.now(UTC).isoformat(),
        required_case_ids=[c.case_id for c in cases],
        results=results,
        usage={"assessments": assessments, **usage},
    )
    write_report(report, args.output)
    return 0 if report.successful else 1


class CalibrationCase(BaseModel):
    """Reviewed labels stay outside the grader's visible payload."""

    model_config = ConfigDict(extra="forbid", strict=True)
    case_id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,63}$")
    kind: Literal["useful", "evasive", "overconfident", "fluent_but_wrong"]
    payload: dict
    evidence_ids: list[str]
    hard_gate_passed: bool
    expected_outcome: Literal["passed", "failed", "abstained"]
    human_reviewed: bool = False
    reviewer: str | None = Field(default=None, max_length=80)


async def calibrate(
    adapter,
    cases: list[CalibrationCase],
    *,
    mode: Literal["mocked", "live_judge"] = "mocked",
    budget: ExecutionBudget | None = None,
) -> dict:
    """Measure reviewed labels with bounded calls; unreviewed fixtures spend none.

    Worked example: four mocked grades matching three reviewed fixture labels
    reports mock_label_matches=3/4, never '75% human agreement'. Actual agreement
    requires live execution plus externally reviewed labels; tiny N stays visible.
    """
    from market_explorer.execution import commit_identity

    if not cases or len(cases) > 16 or len({c.case_id for c in cases}) != len(cases):
        raise ValueError("Calibration requires1..16 unique cases")
    base = {
        "mode": mode,
        "commit": commit_identity(),
        "rubric_digest": rubric()[1],
        "human_agreement": None,
        "sample_size": len(cases),
        "model": getattr(adapter, "model", None),
    }
    if not all(c.human_reviewed and c.reviewer and c.reviewer.strip() for c in cases):
        return {**base, "status": "not_calibrated", "reason": "human_review_required"}
    if mode not in {"mocked", "live_judge"}:
        raise ValueError("Unknown calibration execution mode")
    if mode == "live_judge" and (
        not isinstance(adapter, JudgeAdapter)
        or os.environ.get("BLUECREST_ENABLE_LIVE_JUDGE") != "1"
    ):
        raise ValueError("Live calibration requires the approved SDK and explicit opt-in")
    shared = budget or ExecutionBudget(Limits(model_requests=len(cases), deadline=60))
    rows = []
    for case in cases:
        assessment = await adapter.grade(
            case.payload,
            hard_gate_passed=case.hard_gate_passed,
            evidence_ids=case.evidence_ids,
            budget=shared,
        )
        rows.append(
            {
                "case_id": case.case_id,
                "outcome": assessment.outcome if case.hard_gate_passed else "failed",
                "judge_outcome": judge_disposition(assessment.grade),
                "matches_label": judge_disposition(assessment.grade) == case.expected_outcome,
            }
        )
    matches = sum(row["matches_label"] is True for row in rows)
    return {
        **base,
        "status": "completed",
        "rows": rows,
        "mock_label_matches": matches if mode == "mocked" else None,
        "usage": dict(getattr(adapter, "usage", {"state": "unavailable", "cost": None})),
        "human_agreement": (
            {"matches": matches, "total": len(rows)} if mode == "live_judge" else None
        ),
        "reviewer_references": sorted(
            {hashlib.sha256((c.reviewer or "").encode()).hexdigest() for c in cases}
        ),
        "budget": shared.snapshot(),
        "limitation": "Local review declarations are not enterprise identity authentication; no broad agreement inference from a small sample.",
    }


async def compare_pair(
    adapter,
    candidates: list[dict],
    *,
    seed: int = 0,
    budget: ExecutionBudget | None = None,
    mode: Literal["mocked", "live_judge"] = "mocked",
) -> dict:
    """Grade blinded candidates in both orders without revealing release names.

    Each item contains payload, hard_gate_passed and evidence_ids. Candidate
    provenance stays in caller-owned metadata; the adapter receives only released
    observations. Four actual calls permit inspection of order-sensitive grades.
    """
    from market_explorer.data_release import release_payload

    if mode not in {"mocked", "live_judge"} or (
        mode == "live_judge"
        and (
            not isinstance(adapter, JudgeAdapter)
            or os.environ.get("BLUECREST_ENABLE_LIVE_JUDGE") != "1"
        )
    ):
        raise ValueError("Pair comparison execution mode is not approved")
    if len(candidates) != 2:
        raise ValueError("Pair comparison requires exactly two candidates")
    shared = budget or ExecutionBudget(Limits(model_requests=4, deadline=60))
    positions = [0, 1]
    random.Random(seed).shuffle(positions)
    outcomes = []
    for order in (positions, positions[::-1]):
        rows = []
        for index in order:
            candidate = candidates[index]
            # Explicit projection here is defence in depth for injected adapters;
            # the SDK adapter independently applies the same policy again.
            safe = release_payload("judge", candidate["payload"], role="operations")
            grade = await adapter.grade(
                safe,
                hard_gate_passed=candidate["hard_gate_passed"],
                evidence_ids=candidate["evidence_ids"],
                budget=shared,
            )
            rows.append(
                {
                    "blind_id": "A" if index == positions[0] else "B",
                    "assessment": grade.model_dump(),
                }
            )
        outcomes.append(rows)
    return {
        "mode": mode,
        "orders": outcomes,
        "rubric_digest": rubric()[1],
        "budget": shared.snapshot(),
        "promotion": "human_review_required",
        "limitation": "Order swapping exposes variation; it does not establish absence of bias.",
    }
