"""Execute versioned contract cases through existing production-path pytest checks."""

import argparse
import importlib.metadata
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree as ET

from market_explorer.evaluation_cases import ROOT, load_cases
from market_explorer.evaluation_models import CaseResult, EvaluationReport


def bounded_process(command, **kwargs):
    """Terminate pytest and its ordinary MCP descendants on a case deadline."""
    timeout = kwargs.pop("timeout")
    kwargs.pop("capture_output")
    kwargs.pop("check")
    if os.name != "posix":
        raise RuntimeError("Evaluation execution requires POSIX process-group cleanup")
    with subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, **kwargs
    ) as child:
        try:
            stdout, stderr = child.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.communicate()
            raise
        return subprocess.CompletedProcess(command, child.returncode, stdout, stderr)


def run_case(case):
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as temporary:
        junit = Path(temporary) / "result.xml"
        try:
            process = bounded_process(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    case.pytest_node,
                    "--junitxml=" + str(junit),
                    "-q",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                timeout=case.limits["seconds"],
                text=True,
            )
            outcome = "errored"
            reason = "missing_or_empty_junit"
            if junit.exists() and junit.stat().st_size <= 1_000_000:
                nodes = ET.parse(junit).getroot().findall(".//testcase")
                if nodes:
                    outcome = "failed" if process.returncode else "passed"
                    if any(n.find("skipped") is not None for n in nodes):
                        outcome = "skipped"
                    if any(n.find("error") is not None for n in nodes):
                        outcome = "errored"
                    reason = (
                        "contract_assertions" if outcome == "passed" else "required_contract_failed"
                    )
            return CaseResult(
                case_id=case.case_id,
                outcome=outcome,
                duration_seconds=time.monotonic() - started,
                termination_reason=reason,
                evidence=[case.pytest_node],
                explanation="Reference contract: "
                + case.expected_outcome
                + "; question is descriptive, not a live prompt.",
                process_exit_code=process.returncode,
            )
        except (subprocess.TimeoutExpired, ET.ParseError) as exc:
            return CaseResult(
                case_id=case.case_id,
                outcome="errored",
                duration_seconds=time.monotonic() - started,
                termination_reason=type(exc).__name__,
                evidence=[case.pytest_node],
                explanation="Execution did not produce a valid required result",
                process_exit_code=None,
            )


def write_report(report, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = directory / report.category
    stem.with_suffix(".json").write_text(report.model_dump_json(indent=2) + "\n")
    counts = report.counts
    stem.with_suffix(".md").write_text(
        f"# {report.category}\n\nCommit: `{report.commit}`\n\n"
        + ", ".join(f"{v} {k}" for k, v in counts.items())
        + "\n\n"
        + "\n".join(f"- {r.case_id}: {r.outcome} — {r.explanation}" for r in report.results)
        + "\n"
    )
    suite = ET.Element("testsuite", name=report.category, tests=str(counts["required"]))
    for result in report.results:
        node = ET.SubElement(
            suite, "testcase", name=result.case_id, time=str(result.duration_seconds)
        )
        if result.outcome != "passed":
            ET.SubElement(node, "failure", message=result.termination_reason)
    ET.ElementTree(suite).write(stem.with_suffix(".xml"), encoding="unicode")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--category",
        required=True,
        choices=["deterministic", "integration", "scripted_agent", "live_agent"],
    )
    parser.add_argument("--output", default=".local/evals/reports")
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--provider", default="openai", choices=["openai"])
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--max-requests", type=int, default=6)
    args = parser.parse_args()
    if args.category == "live_agent":
        from market_explorer.live_evaluation import run_live_cli

        return run_live_cli(args)
    version, digest, cases = load_cases()
    selected = [case for case in cases if case.category == args.category]
    report = EvaluationReport(
        category=args.category,
        run_id=str(uuid.uuid4()),
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        case_set_version=version,
        case_set_hash=digest,
        sdk="openai==" + importlib.metadata.version("openai"),
        mode="offline contract execution",
        evaluated_at=datetime.now(UTC).isoformat(),
        required_case_ids=[case.case_id for case in selected],
        results=[run_case(case) for case in selected],
    )
    write_report(report, args.output)
    print(json.dumps(report.counts))
    return 0 if report.successful else 1


if __name__ == "__main__":
    sys.exit(main())
