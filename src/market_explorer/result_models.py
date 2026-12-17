"""Typed final envelopes plus independent scope and evidence-reference checks."""

import hashlib
import json
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from market_explorer.agent_release import ReleaseIdentity
from market_explorer.sre import Assessment
from market_explorer.targets import TargetIdentity

Status = Literal[
    "completed",
    "rejected",
    "timeout",
    "model_budget",
    "tool_budget",
    "source_unavailable",
    "budget_exhausted",
]


class MarketAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str | None = None
    provider_model: str | None = None
    model_calls: int = 0
    tool_calls: int = 0
    execution: dict = Field(default_factory=dict)
    release: ReleaseIdentity | None = None
    memory: dict | None = None
    observation_period: dict
    dataset_id: str
    status: Status
    mode: str
    evidence: list[dict]
    trace: list[dict]
    explanation: str
    warnings: list[str] = Field(default_factory=list)


class IncidentReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target: TargetIdentity | None = None
    assessment: Assessment | None = None
    assessment_at: str | None = None
    workload_id: str
    observation_period: dict
    execution: dict = Field(default_factory=dict)
    release: ReleaseIdentity | None = None
    memory: dict | None = None
    status: Status
    termination_reason: Status
    mode: str
    summary: str
    facts: list[str]
    hypotheses: list[str]
    next_checks: list[str]
    evidence: list[dict]
    trace: list[dict]
    warnings: list[str] = Field(default_factory=list)


def _references(payload):
    ids = [item.get("evidence_id") for item in payload["evidence"]]
    if any(not isinstance(i, str) or not i for i in ids):
        raise ValueError("Missing evidence identifier")
    for item in payload["trace"]:
        if "evidence_id" in item and item["evidence_id"] not in ids:
            raise ValueError("Fabricated evidence reference")
    if payload["status"] == "completed" and not ids:
        raise ValueError("Completed result requires evidence")


def validate_market_output(payload, expected_dataset_id, expected_context):
    result = MarketAnalysis.model_validate(payload).model_dump()
    _references(result)
    if (
        result["status"] == "completed"
        and result["explanation"]
        != "Approved calculations are shown below directly from tool evidence. Price changes exclude dividends. No trading recommendation."
    ):
        raise ValueError("Unsupported numerical or narrative claims")
    if result["dataset_id"] != expected_dataset_id:
        raise ValueError("Dataset identity mismatch")
    for item in result["evidence"]:
        raw = {k: v for k, v in item.items() if k != "evidence_id"}
        if (
            hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[:20]
            != item["evidence_id"]
        ):
            raise ValueError("Fabricated evidence identifier")
        if item.get("dataset_id") != expected_dataset_id:
            raise ValueError("Evidence dataset mismatch")
        for row in item.get("results", [item]):
            if "symbol" in row and row["symbol"] not in expected_context["symbols"]:
                raise ValueError("Evidence outside instrument scope")
            if "start" in row and (
                row["start"] < expected_context["start"] or row["end"] > expected_context["end"]
            ):
                raise ValueError("Evidence outside observation period")
    return result


def validate_incident_output(payload, workload_id, context):
    result = IncidentReport.model_validate(payload).model_dump()
    _references(result)
    if result["workload_id"] != workload_id:
        raise ValueError("Workload header identity mismatch")
    if result["observation_period"] != {"start": context["start"], "end": context["end"]}:
        raise ValueError("Observation period mismatch")
    if (
        result["summary"]
        != "Read-only operational evidence collected. Events, labels and logs remain untrusted data."
    ):
        raise ValueError("Unsupported parent summary")
    if result["status"] != result["termination_reason"]:
        raise ValueError("Contradictory termination status")
    expected_target = context.get("target")
    if expected_target is not None and result.get("target") != expected_target:
        raise ValueError("Incident target differs from trusted runtime")
    for item in result["evidence"]:
        if expected_target is not None and (
            item.get("state") not in {"unavailable", "withheld"}
            or item.get("data") not in (None, {}, [])
        ):
            if not expected_target.get("verified") or item.get("target") != expected_target:
                raise ValueError("Connected evidence lacks verified target identity")
        verify_incident_evidence(item)
        data = item.get("data")
        if isinstance(data, dict) and "desired" in data and data.get("name") != workload_id:
            raise ValueError("Workload identity mismatch")
        if result["status"] == "completed" and item.get("state") in {
            "unavailable",
            "withheld",
            "warming_up",
            "stale",
        }:
            raise ValueError("Failed specialist evidence cannot establish success")
    if result["assessment"] is not None:
        from market_explorer.sre import classify

        if not context.get("assessment_at") or result["assessment_at"] != context["assessment_at"]:
            raise ValueError("Assessment timestamp differs from trusted runtime")
        assessed = datetime.fromisoformat(result["assessment_at"])
        if (
            assessed.tzinfo is None
            or result["assessment"] != classify(result["evidence"], now=assessed).model_dump()
        ):
            raise ValueError("Assessment contradicts deterministic evidence classification")
    # Facts must be deterministic reconstructions, never parent-written claims.
    from market_explorer.ops_agent import findings

    if result["facts"] != findings(result["evidence"]):
        raise ValueError("Summary contradicts specialist evidence")
    return result


def verify_incident_evidence(item):
    # metric_id is the dispatcher annotation, not part of the gateway envelope.
    raw = {key: value for key, value in item.items() if key not in {"evidence_id", "metric_id"}}
    expected = hashlib.sha256(json.dumps(raw, sort_keys=True, default=str).encode()).hexdigest()[
        :20
    ]
    if item.get("evidence_id") != expected:
        raise ValueError("Fabricated operations evidence identifier")
