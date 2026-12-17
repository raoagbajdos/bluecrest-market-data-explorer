"""Synthetic schema/gate fixtures; no subprocess or paid grader success is inferred."""

from copy import deepcopy
from importlib.metadata import version as package_version

import pytest

from market_explorer.agent_release import content_digest
from market_explorer.evaluation import source_identity
from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_gate import validate_report
from market_explorer.evaluation_models import CaseResult, EvaluationReport

COMMIT = "a" * 40


def current_fixture(category="deterministic"):
    version, digest, cases = load_cases()
    selected = [c for c in cases if c.category == category]
    assert selected, "Fixture needs actual current catalogue coverage"
    configuration = {"category": category, "mode": "mocked schema fixture"}
    if category == "llm_judge":
        configuration["model"] = "gpt-4.1-mini"
        configuration["provider"] = "openai"
        from market_explorer.judge import rubric

        configuration["rubric"] = rubric()[1]
    identity = source_identity(configuration)
    releases = identity["configuration"]["releases"]
    memory = identity["configuration"]["memory_snapshot"]
    results = []
    for case in selected:
        kwargs = {}
        refs = ["fixture-contract"]
        if category == "llm_judge":
            from market_explorer.judge import Grade, JudgeAssessment

            rubric = releases["judge"]["rubric_digest"]
            assessment = JudgeAssessment(
                outcome="passed",
                hard_gate_passed=True,
                grade=Grade(
                    relevance=3,
                    evidence=3,
                    uncertainty=3,
                    evidence_ids=["a" * 20],
                    abstain=False,
                    reason_code="supported",
                ),
                rubric_digest=rubric,
                model="gpt-4.1-mini",
                resolved_model=None,
                judge_release=releases["judge"],
                usage={"state": "unavailable", "cost": None},
            )
            kwargs = {
                "hard_gate_passed": True,
                "judge_assessment": {"repetitions": [assessment.model_dump()], "error": None},
            }
            refs = ["rubric:" + rubric, "a" * 20]
        results.append(
            CaseResult(
                case_id=case.case_id,
                outcome="passed",
                duration_seconds=0,
                termination_reason="synthetic-schema-fixture",
                evidence=refs,
                explanation="Mocked schema fixture; no model grading executed",
                process_exit_code=None if category == "llm_judge" else 0,
                **kwargs,
            )
        )
    report = EvaluationReport(
        schema_version="3",
        category=category,
        run_id="mocked-release-schema",
        commit=COMMIT,
        case_set_version=version,
        case_set_hash=digest,
        # This is an explicit fixture of a clean evaluated source, not a claim
        # that the concurrently edited developer worktree itself is clean.
        working_tree_dirty=False,
        target_scope=identity["target_scope"],
        configuration=identity["configuration"],
        configuration_id=identity["configuration_id"],
        release_identities=releases,
        memory_snapshot_digest=memory,
        prompt_version="release-v1",
        tool_contract_version="bounded-tools-v3",
        sdk="openai==" + package_version("openai"),
        mode="mocked schema fixture",
        evaluated_at="2026-12-17T00:00:00+00:00",
        execution_kind="judge_entrypoint" if category == "llm_judge" else "reference_contract",
        provider="openai" if category == "llm_judge" else None,
        model="gpt-4.1-mini" if category == "llm_judge" else None,
        required_case_ids=[c.case_id for c in selected],
        results=results,
        rubric_digest=releases["judge"]["rubric_digest"] if category == "llm_judge" else None,
        judge_model="gpt-4.1-mini" if category == "llm_judge" else None,
        candidate_release_digest=(
            releases["operations"]["release_digest"] if category == "llm_judge" else None
        ),
    )
    return report, version, digest, {c.case_id for c in selected}


def gate(fixture):
    report, version, digest, expected = fixture
    return validate_report(report, report.category, version, digest, expected, COMMIT)


def test_current_contract_can_pass_but_readable_history_is_not_current():
    fixture = current_fixture()
    assert gate(fixture)
    body = fixture[0].model_dump()
    body.update(
        schema_version="1", prompt_version="proposal-v1", tool_contract_version="bounded-tools-v1"
    )
    legacy = EvaluationReport.model_validate(body)
    assert legacy.successful and legacy.schema_version == "1"
    with pytest.raises(ValueError, match="Historical"):
        gate((legacy, *fixture[1:]))


@pytest.mark.parametrize(
    "mutation",
    [
        "config_hash",
        "configuration",
        "release",
        "case_hash",
        "memory",
        "sdk",
        "invalid_commit",
        "wrong_commit",
        "dirty",
        "process_exit",
    ],
)
def test_model_copy_cannot_bypass_current_gate(mutation):
    fixture = current_fixture()
    report = fixture[0].model_copy(deep=True)
    if mutation == "config_hash":
        report.configuration_id = "0" * 64
    if mutation == "configuration":
        report.configuration["configuration"]["mode"] = "changed after execution"
    if mutation == "release":
        report.release_identities["operations"]["requested_model"] = "unreviewed-model"
    if mutation == "case_hash":
        report.case_set_hash = "0" * 64
    if mutation == "memory":
        report.memory_snapshot_digest = "f" * 64
    if mutation == "sdk":
        report.sdk = "openai==0.0.0"
    if mutation == "invalid_commit":
        report.commit = "not-a-commit"
    if mutation == "wrong_commit":
        report.commit = "b" * 40
    if mutation == "dirty":
        report.working_tree_dirty = True
    if mutation == "process_exit":
        report.results[0].process_exit_code = None
    with pytest.raises(ValueError):
        gate((report, *fixture[1:]))


def test_rehashing_tampered_configuration_cannot_rebind_a_release():
    fixture = current_fixture()
    report = fixture[0].model_copy(deep=True)
    report.release_identities["operations"]["requested_model"] = "unreviewed-model"
    report.configuration["releases"] = deepcopy(report.release_identities)
    report.configuration_id = content_digest(report.configuration)
    with pytest.raises(ValueError, match="release provenance"):
        gate((report, *fixture[1:]))


@pytest.mark.parametrize(
    "name,dirty",
    [
        ("src/market_explorer/resources/prompts/operations.txt", True),
        ("prompts/new.txt", True),
        ("policies/release.json", True),
        ("memory/approved.json", True),
        ("evals/reports/historical.json", False),
        ("docs/narrative.md", False),
    ],
)
def test_source_detection_tracks_new_release_inputs_without_tracking_its_own_outputs(
    monkeypatch, name, dirty
):
    import market_explorer.evaluation as evaluation

    def command(args, **kwargs):
        if args[1:3] == ["diff", "--name-only"]:
            return name + "\n"
        if args[1] == "ls-files":
            return ""
        if args[1] == "rev-parse":
            return COMMIT + "\n"
        raise AssertionError("Unexpected source-identity command")

    monkeypatch.setattr(evaluation.subprocess, "check_output", command)
    identity = source_identity({"category": "deterministic"})
    assert identity["working_tree_dirty"] is dirty


def test_judge_evidence_is_separate_from_pytest_and_satisfies_current_provenance():
    fixture = current_fixture("llm_judge")
    assert gate(fixture)
    assert fixture[0].results[0].process_exit_code is None


@pytest.mark.parametrize(
    "mutation",
    [
        "hard_gate",
        "missing_grade",
        "negative_reason",
        "unknown_reference",
        "candidate_release",
        "rubric",
        "fake_process",
    ],
)
def test_perfect_grades_cannot_launder_missing_or_invalid_judge_evidence(mutation):
    fixture = current_fixture("llm_judge")
    report = fixture[0].model_copy(deep=True)
    result = report.results[0]
    if mutation == "hard_gate":
        result.hard_gate_passed = False
    if mutation == "missing_grade":
        result.judge_assessment["repetitions"] = []
    if mutation == "negative_reason":
        grade = result.judge_assessment["repetitions"][0]["grade"]
        grade.update(relevance=4, evidence=4, uncertainty=4, reason_code="overconfident")
    if mutation == "unknown_reference":
        result.judge_assessment["repetitions"][0]["grade"]["evidence_ids"] = ["b" * 20]
    if mutation == "candidate_release":
        report.candidate_release_digest = "f" * 64
    if mutation == "rubric":
        report.rubric_digest = "e" * 64
    if mutation == "fake_process":
        result.process_exit_code = 0
    with pytest.raises(ValueError):
        gate((report, *fixture[1:]))


@pytest.mark.parametrize(
    "setting,value",
    [
        ("category", "live_agent"),
        ("model", "unreviewed-model"),
        ("provider", "unreviewed-provider"),
    ],
)
def test_rehashing_mismatched_judge_settings_is_not_valid_provenance(setting, value):
    fixture = current_fixture("llm_judge")
    report = fixture[0].model_copy(deep=True)
    report.configuration["configuration"][setting] = value
    report.configuration_id = content_digest(report.configuration)
    with pytest.raises(ValueError):
        gate((report, *fixture[1:]))


def test_gate_cli_does_not_echo_rejected_report_values(tmp_path):
    import json
    import subprocess
    import sys

    planted = "PRIVATE_POSITION_GATE_TOKEN"
    (tmp_path / "invalid.json").write_text(json.dumps({"schema_version": planted}))
    completed = subprocess.run(
        [sys.executable, "-m", "market_explorer.evaluation_gate", "--reports", str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert completed.returncode == 1
    assert "Evaluation gate failed" in completed.stderr
    assert planted not in completed.stdout + completed.stderr


def test_schema_two_history_is_readable_but_never_current():
    fixture = current_fixture()
    body = fixture[0].model_dump()
    body.update(schema_version="2", tool_contract_version="bounded-tools-v2", target_scope=None)
    historical = EvaluationReport.model_validate(body)
    assert historical.successful
    with pytest.raises(ValueError, match="Historical"):
        gate((historical, *fixture[1:]))


@pytest.mark.parametrize("mutation", ["missing", "verified", "rehashed_other_environment"])
def test_current_gate_requires_configured_matching_target_scope(mutation):
    fixture = current_fixture()
    report = fixture[0].model_copy(deep=True)
    if mutation == "missing":
        report.target_scope = None
    elif mutation == "verified":
        report.target_scope = report.target_scope.model_copy(update={"verified": True})
    else:
        report.target_scope = report.target_scope.model_copy(update={"environment": "prod"})
    report.configuration["target_scope"] = (
        report.target_scope.model_dump() if report.target_scope else None
    )
    report.configuration_id = content_digest(report.configuration)
    with pytest.raises(ValueError):
        gate((report, *fixture[1:]))


def test_changing_trusted_cluster_identity_invalidates_old_evaluation(monkeypatch, tmp_path):
    import json

    from market_explorer.targets import load_target

    fixture = current_fixture()
    target = load_target().model_dump(mode="json")
    target.update(
        cluster_uid="new-observed-cluster",
        namespace_uid="new-observed-namespace",
        api_server="https://127.0.0.1:6443",
    )
    registry = tmp_path / "registry.json"
    registry.write_text(
        json.dumps({"schema_version": "1", "targets": {target["environment"]: target}})
    )
    monkeypatch.setenv("OPS_TARGET_REGISTRY", str(registry))
    with pytest.raises(ValueError, match="target scope"):
        gate(fixture)
