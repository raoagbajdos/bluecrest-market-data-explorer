from datetime import UTC, datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from market_explorer import quality
from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_gate import validate_report
from market_explorer.evaluation_models import CaseResult, EvaluationReport


def example_report():
    version, digest, cases = load_cases()
    selected = [case for case in cases if case.category == "deterministic"]
    return EvaluationReport(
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
    assert not any(quality.report_currency(report, "b" * 40, "wrong", []).values())


def test_unknown_build_identity_is_not_current(monkeypatch):
    monkeypatch.setenv("APP_COMMIT_SHA", "unavailable")
    monkeypatch.setattr(quality.subprocess, "check_output", lambda *a, **k: "unavailable")
    assert quality.current_commit() is None


def test_ui_and_cli_share_contract_version_and_provenance_validation():
    report = example_report().model_copy(update={"configuration_id": "a" * 64})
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
