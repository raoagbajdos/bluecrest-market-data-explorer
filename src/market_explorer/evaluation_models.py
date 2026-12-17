"""Strict, repository-owned evaluation evidence. Missing coverage is not success."""

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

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
    execution_kind: Literal["reference_contract", "live_entrypoint"] = "reference_contract"
    rubric: str | None = None

    @model_validator(mode="after")
    def execution_contract(self):
        if self.execution_kind == "reference_contract" and not self.pytest_node:
            raise ValueError("Reference contract requires a pytest node")
        if (self.category == "live_agent") != (self.execution_kind == "live_entrypoint"):
            raise ValueError("Live category and execution kind must agree")
        return self


class CaseResult(StrictModel):
    case_id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,63}$")
    outcome: Literal["passed", "failed", "skipped", "errored"]
    duration_seconds: float = Field(ge=0)
    termination_reason: str
    evidence: list[str]
    explanation: str
    process_exit_code: int | None


class EvaluationReport(StrictModel):
    schema_version: str = "1"
    category: Category
    run_id: str = Field(min_length=1)
    commit: str = Field(min_length=1)
    case_set_version: str
    case_set_hash: str
    working_tree_dirty: bool = False
    configuration_id: str | None = None
    prompt_version: str = "proposal-v1"
    tool_contract_version: str = "bounded-tools-v1"
    sdk: str
    provider: str | None = None
    model: str | None = None
    mode: str
    execution_kind: Literal["reference_contract", "live_entrypoint"] = "reference_contract"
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
