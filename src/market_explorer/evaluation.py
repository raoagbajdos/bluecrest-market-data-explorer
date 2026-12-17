"""Execute versioned contract cases through existing production-path pytest checks."""

import argparse
import hashlib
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


def source_identity(configuration=None):
    """Identity covers executable source, cases and fixtures, excluding outputs/caches."""
    immutable_build = False
    try:
        changed = subprocess.check_output(
            ["git", "diff", "--name-only", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).splitlines()
        changed += subprocess.check_output(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).splitlines()
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.SubprocessError):
        import re

        commit = os.environ.get("APP_COMMIT_SHA", "")
        if not re.fullmatch(r"[0-9a-f]{40,64}", commit) or not os.environ.get("AGENT_BUILD_RECORD"):
            raise ValueError("No verified source/build identity") from None
        changed = []
        immutable_build = True
    relevant = []
    for name in changed:
        path = Path(name)
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        if name.startswith(
            (
                "src/",
                "tests/",
                "scripts/",
                ".github/",
                "infra/",
                "agent_releases/",
                "prompts/",
                "policies/",
                "memory/",
                "evals/cases/",
                "evals/fixtures/",
            )
        ) or name in {
            "pyproject.toml",
            "uv.lock",
            "Dockerfile",
            "azure.yaml",
            "evals/required-v1.json",
        }:
            relevant.append(name)
    _, case_hash, _ = load_cases()
    from market_explorer.agent_memory import empty_snapshot
    from market_explorer.agent_release import current_release_identities

    releases = current_release_identities()
    configuration = configuration or {}
    allowed = {
        "category",
        "mode",
        "provider",
        "model",
        "rubric",
        "memory_snapshot_digest",
        "repetitions",
        "max_requests",
        "limits",
    }
    if set(configuration) - allowed:
        raise ValueError("Evaluation configuration contains unapproved fields")
    from market_explorer.targets import load_target

    # This binds the selected trusted configuration without contacting Kubernetes.
    # For example, identical workload names in dev/prod produce different hashes;
    # neither identity claims an observed healthy cluster merely by being selected.
    target_scope = load_target().safe_identity(verified=False)
    identity = {
        "target_scope": target_scope,
        "case_set_hash": case_hash,
        "source_kind": "immutable_build" if immutable_build else "worktree",
        "releases": releases,
        "memory_snapshot": configuration.get("memory_snapshot_digest", empty_snapshot().digest),
        "sdk": importlib.metadata.version("openai"),
        "prompt": "release-v1",
        "tool_contract": "bounded-tools-v3",
        "configuration": configuration or {},
    }
    return {
        "commit": commit,
        "working_tree_dirty": bool(relevant),
        "target_scope": target_scope,
        "configuration": identity,
        "configuration_id": hashlib.sha256(
            json.dumps(identity, sort_keys=True).encode()
        ).hexdigest(),
    }


def bounded_process(command, **kwargs):
    """Terminate pytest and its ordinary MCP descendants on a case deadline."""
    timeout = kwargs.pop("timeout")
    kwargs.pop("capture_output")
    kwargs.pop("check")
    if os.name != "posix":
        raise RuntimeError("Evaluation execution requires POSIX process-group cleanup")
    with subprocess.Popen(
        command,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        **kwargs,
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


def run_case(case, evidence_directory=None):
    started = time.monotonic()
    nodes = []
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
                evidence=save_case_evidence(case, nodes, evidence_directory, outcome, reason),
                explanation="Reference contract: "
                + case.expected_outcome
                + "; question is descriptive, not a live prompt. "
                + (
                    ""
                    if outcome == "passed"
                    else "Required assertions/process did not pass; inspect sanitized JUnit and rerun the source node locally."
                ),
                process_exit_code=process.returncode,
            )
        except (subprocess.TimeoutExpired, ET.ParseError) as exc:
            return CaseResult(
                case_id=case.case_id,
                outcome="errored",
                duration_seconds=time.monotonic() - started,
                termination_reason=type(exc).__name__,
                evidence=save_case_evidence(
                    case, [], evidence_directory, "errored", type(exc).__name__
                ),
                explanation="Execution did not produce a valid required result",
                process_exit_code=None,
            )


def save_case_evidence(case, nodes, directory, outcome, reason):
    """Persist status/name/time only; never raw assertions, stdout, requests or traces."""
    refs = [case.pytest_node]
    if directory is None:
        return refs
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (case.case_id + ".xml")
    safe = ET.Element("testsuite", name=case.case_id, tests=str(len(nodes) or 1))
    for original in nodes:
        target = ET.SubElement(
            safe,
            "testcase",
            name=original.attrib.get("name", "contract").split("[")[0],
            time=original.attrib.get("time", "0"),
        )
        for status in ("failure", "error", "skipped"):
            if original.find(status) is not None:
                ET.SubElement(
                    target, status, message="Required contract did not pass; raw payload omitted"
                )
    if not nodes:
        target = ET.SubElement(safe, "testcase", name=case.case_id)
        ET.SubElement(target, "error", message=reason)
    ET.ElementTree(safe).write(path, encoding="unicode")
    refs.append("evidence/" + path.name)
    return refs


def write_report(report, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = directory / report.category
    stem.with_suffix(".json").write_text(report.model_dump_json(indent=2) + "\n")
    counts = report.counts
    returned_ids = {result.case_id for result in report.results}
    missing = sorted(set(report.required_case_ids) - returned_ids)
    stem.with_suffix(".md").write_text(
        f"# {report.category}\n\nRun: `{report.run_id}` · Commit: `{report.commit}`\n\n"
        + f"Evaluated: {report.evaluated_at} · Mode: {report.mode}\n\n"
        + f"Case set: {report.case_set_version} / `{report.case_set_hash}`\n\n"
        + f"Schema: {report.schema_version} · Release identities: {json.dumps(report.release_identities, sort_keys=True)}\n\n"
        + "Target configuration (not live evidence): "
        + (
            report.target_scope.model_dump_json()
            if report.target_scope
            else "historical / unavailable"
        )
        + "\n\n"
        + f"Prompt: {report.prompt_version} · Tools: {report.tool_contract_version} · SDK: {report.sdk}\n\n"
        + f"Provider: {report.provider or 'not used'} · Model: {report.model or 'not used'} · Dirty source: {report.working_tree_dirty}\n\n"
        + ", ".join(f"{v} {k}" for k, v in counts.items())
        + f"\n\nMissing required cases: {', '.join(missing) or 'none'}\n\n"
        + "\n".join(
            f"- {r.case_id}: {r.outcome} ({r.duration_seconds:.3f}s, exit={r.process_exit_code}, {r.termination_reason}) — {r.explanation}\n"
            + "  Evidence: "
            + ", ".join(f"`{ref}`" for ref in r.evidence)
            for r in report.results
        )
        + "\n\nReported usage (unavailable is not zero cost):\n\n```json\n"
        + json.dumps(report.usage, indent=2)
        + "\n```"
        + "\n"
    )
    suite = ET.Element(
        "testsuite", name=report.category, tests=str(len(report.results) + len(missing))
    )
    properties = ET.SubElement(suite, "properties")
    ET.SubElement(properties, "property", name="evaluation_category", value=report.category)
    ET.SubElement(properties, "property", name="commit", value=report.commit)
    failures = errors = 0
    for result in report.results:
        node = ET.SubElement(
            suite, "testcase", name=result.case_id, time=str(result.duration_seconds)
        )
        if result.outcome == "errored":
            errors += 1
            ET.SubElement(node, "error", message=result.termination_reason)
        elif result.outcome != "passed" or result.case_id not in report.required_case_ids:
            failures += 1
            ET.SubElement(node, "failure", message=result.termination_reason)
    for case_id in missing:
        node = ET.SubElement(suite, "testcase", name=case_id, time="0")
        ET.SubElement(node, "error", message="Required case was not executed")
        errors += 1
    suite.set("failures", str(failures))
    suite.set("errors", str(errors))
    ET.ElementTree(suite).write(stem.with_suffix(".xml"), encoding="unicode")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--category",
        required=True,
        choices=["deterministic", "integration", "scripted_agent", "live_agent", "llm_judge"],
    )
    parser.add_argument("--output", default=".local/evals/reports")
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--provider", default="openai", choices=["openai"])
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--max-requests", type=int, default=6)
    parser.add_argument("--candidate-input")
    for role in ("market", "operations", "judge"):
        parser.add_argument(f"--{role}-release")
    args = parser.parse_args()
    for role in ("market", "operations", "judge"):
        selected = getattr(args, role + "_release")
        if selected:
            os.environ[role.upper() + "_AGENT_RELEASE"] = selected
    if args.category == "llm_judge":
        from market_explorer.judge import run_judge_cli

        return run_judge_cli(args)
    if args.category == "live_agent":
        from market_explorer.live_evaluation import run_live_cli

        return run_live_cli(args)
    version, digest, cases = load_cases()
    selected = [case for case in cases if case.category == args.category]
    configuration = {"category": args.category, "mode": "offline contract execution"}
    identity = source_identity(configuration)
    results = [run_case(case, Path(args.output) / "evidence") for case in selected]
    finished_identity = source_identity(configuration)
    identity["working_tree_dirty"] = (
        identity["working_tree_dirty"]
        or finished_identity["working_tree_dirty"]
        or identity["commit"] != finished_identity["commit"]
        or identity["configuration_id"] != finished_identity["configuration_id"]
    )
    from market_explorer.agent_memory import empty_snapshot
    from market_explorer.agent_release import current_release_identities

    report = EvaluationReport(
        schema_version="3",
        release_identities=current_release_identities(),
        prompt_version="release-v1",
        tool_contract_version="bounded-tools-v3",
        memory_snapshot_digest=empty_snapshot().digest,
        category=args.category,
        run_id=str(uuid.uuid4()),
        **identity,
        case_set_version=version,
        case_set_hash=digest,
        sdk="openai==" + importlib.metadata.version("openai"),
        mode="offline contract execution",
        evaluated_at=datetime.now(UTC).isoformat(),
        required_case_ids=[case.case_id for case in selected],
        results=results,
    )
    write_report(report, args.output)
    print(json.dumps(report.counts))
    return 0 if report.successful else 1


if __name__ == "__main__":
    sys.exit(main())
