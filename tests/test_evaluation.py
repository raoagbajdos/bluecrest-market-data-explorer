import json
from pathlib import Path

import pytest

from market_explorer.evaluation import run_case, write_report
from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_gate import check
from market_explorer.evaluation_models import CaseResult, EvaluationReport


def test_missing_report_fails(tmp_path):
    with pytest.raises(ValueError, match="Missing"):
        check(tmp_path, ["deterministic"])


def test_missing_case_cannot_be_green_in_junit_or_human_report(tmp_path):
    from xml.etree import ElementTree as ET

    report = EvaluationReport(
        category="deterministic",
        run_id="missing-case-fixture",
        commit="test",
        case_set_version="1.0",
        case_set_hash="fixture",
        sdk="fixture",
        mode="offline fixture",
        evaluated_at="2026-12-17T00:00:00Z",
        required_case_ids=["case-one", "case-two"],
        results=[
            CaseResult(
                case_id="case-one",
                outcome="passed",
                duration_seconds=0.1,
                termination_reason="completed",
                evidence=[],
                explanation="Fixture",
                process_exit_code=0,
            )
        ],
    )
    write_report(report, tmp_path)
    suite = ET.parse(tmp_path / "deterministic.xml").getroot()
    assert suite.attrib["errors"] == "1"
    assert suite.find(".//testcase[@name='case-two']/error") is not None
    assert "Missing required cases: case-two" in (tmp_path / "deterministic.md").read_text()


def test_duplicate_and_missing_cases_fail(tmp_path):
    original = Path("evals/cases/v1.json").read_text()
    body = json.loads(original)
    body["cases"].append(body["cases"][0])
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(body))
    with pytest.raises(ValueError):
        load_cases(path)
    body["cases"] = []
    path.write_text(json.dumps(body))
    with pytest.raises(ValueError):
        load_cases(path)


def test_deliberate_failure_preserves_process_exit_and_report(tmp_path):
    version, digest, cases = load_cases()
    failing = tmp_path / "test_required_failure.py"
    failing.write_text("def test_required():\n    assert False, 'deliberate required failure'\n")
    case = cases[0].model_copy(update={"pytest_node": str(failing)})
    result = run_case(case, tmp_path / "evidence")
    artifact = tmp_path / "evidence" / (case.case_id + ".xml")
    assert artifact.exists()
    assert "evidence/" + artifact.name in result.evidence
    assert "deliberate required failure" not in artifact.read_text()
    assert result.outcome == "failed" and result.process_exit_code == 1
    report = EvaluationReport(
        category=case.category,
        run_id="test-failure",
        commit="test",
        case_set_version=version,
        case_set_hash=digest,
        sdk="test",
        mode="offline",
        evaluated_at="2026-12-17T00:00:00Z",
        required_case_ids=[case.case_id],
        results=[result],
    )
    write_report(report, tmp_path)
    assert not report.successful
    with pytest.raises(ValueError):
        check(tmp_path, ["deterministic"])


def test_evaluation_timeout_kills_pytest_descendants(tmp_path):
    import subprocess
    import sys
    import time

    from market_explorer.evaluation import bounded_process

    script = (
        "import subprocess,sys,time; "
        "subprocess.Popen([sys.executable,'-c',"
        "\"import time;from pathlib import Path;time.sleep(1);Path('escaped').write_text('bad')\"]); "
        "time.sleep(30)"
    )
    with pytest.raises(subprocess.TimeoutExpired):
        bounded_process(
            [sys.executable, "-c", script],
            cwd=tmp_path,
            timeout=0.25,
            capture_output=True,
            check=False,
            text=True,
        )
    time.sleep(1.2)
    assert not (tmp_path / "escaped").exists()


def test_source_provenance_marks_executable_edits_not_reports(monkeypatch):
    from market_explorer import evaluation

    changed = [".local/evals/reports/deterministic.json", "src/market_explorer/__pycache__/a.pyc"]

    def git(command, **kwargs):
        if command[1] == "rev-parse":
            return "a" * 40 + "\n"
        return "\n".join(changed) if command[1] == "diff" else ""

    monkeypatch.setattr(evaluation.subprocess, "check_output", git)
    before = evaluation.source_identity({"category": "deterministic"})
    assert not before["working_tree_dirty"]
    changed.append("src/market_explorer/agent.py")
    after = evaluation.source_identity({"category": "deterministic"})
    assert after["working_tree_dirty"]
    assert len(after["configuration_id"]) == 64
    assert before["configuration_id"] == after["configuration_id"]


@pytest.mark.parametrize(
    "change", [{"case_id": "../escape"}, {"pytest_node": None}, {"category": "live_agent"}]
)
def test_case_loader_rejects_unsafe_or_mislabelled_execution(tmp_path, change):
    body = json.loads(Path("evals/cases/v1.json").read_text())
    body["cases"][0].update(change)
    file = tmp_path / "unsafe-cases.json"
    file.write_text(json.dumps(body))
    with pytest.raises(ValueError):
        load_cases(file)
