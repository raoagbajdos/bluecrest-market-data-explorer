from datetime import UTC, datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from market_explorer import quality
from market_explorer.agent_memory import empty_snapshot
from market_explorer.agent_release import current_release_identities
from market_explorer.evaluation import source_identity
from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_gate import validate_report
from market_explorer.evaluation_models import CaseResult, EvaluationReport


def example_report():
    version, digest, cases = load_cases()
    selected = [case for case in cases if case.category == "deterministic"]
    identity = source_identity({"category": "deterministic"})
    return EvaluationReport(
        schema_version="3",
        release_identities=current_release_identities(),
        prompt_version="release-v1",
        tool_contract_version="bounded-tools-v3",
        target_scope=identity["target_scope"],
        configuration=identity["configuration"],
        configuration_id=identity["configuration_id"],
        memory_snapshot_digest=empty_snapshot().digest,
        category="deterministic",
        run_id="explicit-test-fixture",
        commit="a" * 40,
        case_set_version=version,
        case_set_hash=digest,
        sdk="openai==2.54.0",
        mode="offline reference contract",
        evaluated_at=datetime.now(UTC).isoformat(),
        required_case_ids=[case.case_id for case in selected],
        results=[
            CaseResult(
                case_id=case.case_id,
                outcome="passed",
                duration_seconds=0.1,
                termination_reason="test_fixture",
                evidence=[case.pytest_node],
                explanation="Synthetic UI-test report, not a real execution artefact",
                process_exit_code=0,
            )
            for case in selected
        ],
    )


def test_missing_invalid_and_outside_reports_never_become_pass(tmp_path):
    assert quality.read_evidence(tmp_path / "missing") == ([], [])
    (tmp_path / "broken.json").write_text('{"score":100}')
    outside = tmp_path.parent / "outside-evaluation-test.json"
    outside.write_text(example_report().model_dump_json())
    (tmp_path / "outside.json").symlink_to(outside)
    try:
        reports, errors = quality.read_evidence(tmp_path)
        assert not reports and len(errors) == 2
    finally:
        outside.unlink()


def test_quality_page_distinguishes_historical_and_not_run(monkeypatch, tmp_path):
    report = example_report()
    (tmp_path / "deterministic.json").write_text(report.model_dump_json())
    monkeypatch.setenv("EVAL_REPORT_DIR", str(tmp_path))
    monkeypatch.setattr(quality, "current_commit", lambda: "b" * 40)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.sidebar.radio[0].set_value("Quality & Evals").run(timeout=30)
    assert not app.exception
    assert any("Historical or unverified commit" in item.value for item in app.warning)
    assert any("Live runtime model evaluations: not run" in item.value for item in app.info)
    assert any("Development-agent assessments: not run" in item.value for item in app.info)
    assert not any("Current required contract cases passed" in item.value for item in app.success)


def test_quality_currency_checks_commit_hash_and_coverage():
    report = example_report()
    assert all(
        quality.report_currency(
            report, report.commit, report.case_set_hash, report.required_case_ids
        ).values()
    )
    mismatched = quality.report_currency(report, "b" * 40, "wrong", [])
    assert not mismatched["commit_matches"]
    assert not mismatched["case_set_matches"]
    assert not mismatched["coverage_matches"]
    assert mismatched["target_scope_matches"]


def test_unknown_build_identity_is_not_current(monkeypatch):
    monkeypatch.setenv("APP_COMMIT_SHA", "unavailable")
    monkeypatch.setattr(quality.subprocess, "check_output", lambda *a, **k: "unavailable")
    assert quality.current_commit() is None


def test_ui_and_cli_share_contract_version_and_provenance_validation():
    report = example_report()
    assert validate_report(
        report,
        report.category,
        report.case_set_version,
        report.case_set_hash,
        set(report.required_case_ids),
        report.commit,
    )
    report.prompt_version = "incorrect-contract"
    with pytest.raises(ValueError, match="versions"):
        validate_report(
            report,
            report.category,
            report.case_set_version,
            report.case_set_hash,
            set(report.required_case_ids),
            report.commit,
        )


def test_simulated_experiment_is_projected_and_labelled_in_ui(monkeypatch, tmp_path):
    import json

    experiment = {
        "schema_version": "1",
        "mode": "simulated",
        "simulated": True,
        "commit": "a" * 40,
        "experiment_digest": "b" * 64,
        "selected_before_holdout": "deployment_events",
        "challenger_eligible": True,
        "promotion": "human_review_required",
        "untrusted_notes": "PRIVATE_POSITION_TOKEN",
        "source_identity": {"working_tree_dirty": True, "notes": "PRIVATE_POSITION_TOKEN"},
    }
    (tmp_path / "experiment.json").write_text(json.dumps(experiment))
    rows, problems = quality.read_experiments(tmp_path)
    assert not problems and len(rows) == 1
    assert "PRIVATE_POSITION_TOKEN" not in json.dumps(rows)
    monkeypatch.setenv("OPTIMIZATION_REPORT_DIR", str(tmp_path))
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.sidebar.radio[0].set_value("Quality & Evals").run(timeout=30)
    assert not app.exception
    assert any("Simulated offline comparison" in item.value for item in app.info)
    assert any("Human review is required" in item.value for item in app.caption)
    assert not any("PRIVATE_POSITION_TOKEN" in item.value for item in app.json)


def test_release_and_advisory_memory_are_visible_separately():
    script = """
import streamlit as st
from market_explorer.quality import render_runtime_provenance
from market_explorer.agent_release import load_release
render_runtime_provenance({
    "release": load_release("operations").identity(),
    "memory": {"snapshot_digest": "c" * 64, "record_ids": ["lesson-example"]},
    "facts": ["Current observed ready replicas: 0"],
})
"""
    app = AppTest.from_string(script).run(timeout=30)
    assert not app.exception
    captions = " ".join(item.value for item in app.caption)
    from market_explorer.agent_release import CURRENT_RELEASE_VERSION

    assert (
        f"operations-{CURRENT_RELEASE_VERSION}" in captions and "Lessons retrieved: 1" in captions
    )
    assert "Historical lessons are advisory" in captions
    assert "ready replicas" not in captions


def test_runtime_target_and_assessment_are_separate_from_current_health():
    from market_explorer.targets import load_target

    scope = load_target().safe_identity(verified=False)
    script = f"""
from market_explorer.quality import render_runtime_provenance
render_runtime_provenance({{
    "target": {scope!r},
    "assessment": {{"severity":"unknown","confidence":"low","facts":[],"hypotheses":[],"missing_evidence":["current_observation_unavailable"],"evidence_ids":[],"next_checks":[]}},
}})
"""
    app = AppTest.from_string(script).run(timeout=30)
    assert not app.exception
    captions = " ".join(item.value for item in app.caption)
    assert "configured, not observed/verified" in captions
    assert "Assessment: unknown" in captions and "Confidence: low" in captions
    assert "Missing evidence: 1" in captions
