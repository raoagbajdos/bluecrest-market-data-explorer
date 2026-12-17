"""Strict, repository-owned evaluation evidence. Missing coverage is not success."""

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from market_explorer.targets import TargetIdentity

Category = Literal[
    "deterministic", "integration", "scripted_agent", "live_agent", "development_agent", "llm_judge"
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_min_length=1, allow_inf_nan=False)


class EvaluationCase(StrictModel):
    case_id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,63}$")
    category: Category
    workflow: str
    question: str
    fixture_version: str
    approved_scope: dict
    expected_outcome: str
    permitted_capabilities: list[str]
    prohibited_capabilities: list[str]
    required_evidence: list[str]
    limits: dict
    assertions: list[str]
    pytest_node: str | None = None
    execution_kind: Literal["reference_contract", "live_entrypoint", "judge_entrypoint"] = (
        "reference_contract"
    )
    rubric: str | None = None

    @model_validator(mode="after")
    def execution_contract(self):
        if self.execution_kind == "reference_contract" and not self.pytest_node:
            raise ValueError("Reference contract requires a pytest node")
        expected = {"live_agent": "live_entrypoint", "llm_judge": "judge_entrypoint"}.get(
            self.category, "reference_contract"
        )
        if self.execution_kind != expected:
            raise ValueError("Category and execution kind must agree")
        if self.category == "llm_judge" and not self.rubric:
            raise ValueError("Judge case requires a versioned rubric")
        return self


class CaseResult(StrictModel):
    case_id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,63}$")
    outcome: Literal["passed", "failed", "skipped", "errored"]
    duration_seconds: float = Field(ge=0)
    termination_reason: str
    evidence: list[str]
    explanation: str
    process_exit_code: int | None
    judge_assessment: dict | None = None
    hard_gate_passed: bool | None = None


class EvaluationReport(StrictModel):
    schema_version: Literal["1", "2", "3"] = "1"
    target_scope: TargetIdentity | None = None
    category: Category
    run_id: str = Field(min_length=1)
    commit: str = Field(min_length=1)
    case_set_version: str
    case_set_hash: str
    working_tree_dirty: bool = False
    configuration_id: str | None = None
    configuration: dict | None = None
    prompt_version: str = "proposal-v1"
    tool_contract_version: str = "bounded-tools-v1"
    release_identities: dict[str, dict] | None = None
    rubric_digest: str | None = None
    judge_model: str | None = None
    candidate_release_digest: str | None = None
    memory_snapshot_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    sdk: str
    provider: str | None = None
    model: str | None = None
    mode: str
    execution_kind: Literal["reference_contract", "live_entrypoint", "judge_entrypoint"] = (
        "reference_contract"
    )
    evaluated_at: str
    required_case_ids: list[str]
    counts: dict[str, int] = Field(default_factory=dict)
    results: list[CaseResult]
    usage: dict = Field(
        default_factory=lambda: {"status": "unavailable", "reported_tokens": None, "cost": None}
    )

    @model_validator(mode="after")
    def unique(self):
        stamp = datetime.fromisoformat(self.evaluated_at)
        if stamp.tzinfo is None:
            raise ValueError("Evaluation timestamp must be timezone-aware")
        if self.execution_kind == "reference_contract" and any(
            r.outcome == "passed" and r.process_exit_code != 0 for r in self.results
        ):
            raise ValueError("Passed subprocess evidence requires actual exit zero")
        if self.schema_version == "3":
            if self.target_scope is None or self.target_scope.verified:
                raise ValueError("Current evaluation requires configured, unverified target scope")
            if (self.configuration or {}).get("target_scope") != self.target_scope.model_dump():
                raise ValueError("Evaluation configuration does not bind target scope")
        if self.schema_version in {"2", "3"}:
            from market_explorer.agent_release import ReleaseIdentity, content_digest

            if (
                self.configuration is None
                or content_digest(self.configuration) != self.configuration_id
            ):
                raise ValueError("Current configuration fingerprint is missing or inconsistent")
            if (
                self.memory_snapshot_digest is None
                or self.configuration.get("memory_snapshot") != self.memory_snapshot_digest
            ):
                raise ValueError("Current reports require the evaluated memory snapshot")

            if not self.release_identities or set(self.release_identities) != {
                "market",
                "operations",
                "judge",
            }:
                raise ValueError("Current reports require complete release identities")
            for role, identity in self.release_identities.items():
                if ReleaseIdentity.model_validate(identity).role != role:
                    raise ValueError("Report release role mismatch")
            if self.prompt_version != "release-v1" or self.tool_contract_version != (
                "bounded-tools-v3" if self.schema_version == "3" else "bounded-tools-v2"
            ):
                raise ValueError("Current report contract versions are required")
            expected_kind = {"live_agent": "live_entrypoint", "llm_judge": "judge_entrypoint"}.get(
                self.category, "reference_contract"
            )
            if self.execution_kind != expected_kind:
                raise ValueError("Current report category/execution mismatch")
            if self.category == "llm_judge":
                from market_explorer.judge import JudgeAssessment

                if (
                    not self.rubric_digest
                    or not self.judge_model
                    or not self.candidate_release_digest
                ):
                    raise ValueError("Judge provenance is required")
                for result in self.results:
                    if result.process_exit_code is not None:
                        raise ValueError("Judge execution is not a pytest process")
                    if result.outcome == "passed":
                        from market_explorer.judge import judge_disposition

                        wrapper = result.judge_assessment
                        if (
                            not isinstance(wrapper, dict)
                            or set(wrapper) != {"repetitions", "error"}
                            or wrapper["error"] is not None
                            or not 1 <= len(wrapper["repetitions"]) <= 3
                        ):
                            raise ValueError("Missing or invalid judge grades")
                        for row in wrapper["repetitions"]:
                            grade = JudgeAssessment.model_validate(row)
                            if not set(grade.grade.evidence_ids) <= set(result.evidence):
                                raise ValueError("Judge cites an unknown evidence reference")
                            if (
                                result.hard_gate_passed is not True
                                or not grade.hard_gate_passed
                                or grade.outcome != "passed"
                                or judge_disposition(grade.grade) != "passed"
                                or grade.rubric_digest != self.rubric_digest
                                or grade.model != self.judge_model
                            ):
                                raise ValueError("A judge cannot rescue failed hard gates")
        ids = [r.case_id for r in self.results]
        if len(ids) != len(set(ids)) or len(self.required_case_ids) != len(
            set(self.required_case_ids)
        ):
            raise ValueError("Duplicate case identifiers")
        calculated = self.calculated_counts
        if self.counts and self.counts != calculated:
            raise ValueError("Report counts contradict actual results")
        self.counts = calculated
        return self

    @property
    def calculated_counts(self):
        return {
            "required": len(self.required_case_ids),
            "executed": sum(r.outcome != "skipped" for r in self.results),
            **{
                status: sum(r.outcome == status for r in self.results)
                for status in ("passed", "failed", "skipped", "errored")
            },
        }

    @property
    def successful(self):
        return (
            bool(self.required_case_ids)
            and {r.case_id for r in self.results} == set(self.required_case_ids)
            and all(r.outcome == "passed" for r in self.results)
        )


def load_reports(directory: Path) -> list[EvaluationReport]:
    """Only the caller's trusted configured directory selects report files."""
    if not directory.exists():
        return []
    reports = []
    for path in sorted(directory.glob("*.json")):
        if path.stat().st_size > 2_000_000:
            raise ValueError("Evaluation report exceeds size limit")
        reports.append(EvaluationReport.model_validate_json(path.read_text()))
    return reports
