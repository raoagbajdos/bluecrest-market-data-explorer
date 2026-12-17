"""Read actual trusted evaluation artefacts; missing or old evidence is visible."""

import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import streamlit as st

from market_explorer.evaluation import source_identity
from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_gate import validate_report
from market_explorer.evaluation_models import EvaluationReport

LABELS = {
    "deterministic": "Deterministic Python",
    "integration": "SDK, MCP and infrastructure integration",
    "scripted_agent": "Scripted orchestration — no live LLM",
    "live_agent": "Live runtime model evaluations",
    "development_agent": "Development-agent assessments",
    "llm_judge": "Optional LLM-as-judge assessments",
}


def current_commit() -> str | None:
    configured = os.environ.get("APP_COMMIT_SHA")
    if configured and re.fullmatch(r"[0-9a-f]{40,64}", configured):
        return configured
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True, timeout=2
        ).strip()
        return commit if re.fullmatch(r"[0-9a-f]{40,64}", commit) else None
    except (OSError, subprocess.SubprocessError):
        return None


def read_evidence(directory: Path):
    """Bounded reading, no UI-selected paths, and no exception payload disclosure."""
    reports: list[EvaluationReport] = []
    problems: list[str] = []
    if not directory.exists():
        return reports, problems
    if not directory.is_dir():
        return [], ["Configured evaluation report location is not a directory."]
    paths = sorted(directory.glob("*.json"))
    if len(paths) > 48:
        return [], ["Report count exceeds the configured display budget."]
    for path in paths:
        try:
            path.resolve().relative_to(directory.resolve())
            with path.open("rb") as file:
                raw = file.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Report too large")
            reports.append(EvaluationReport.model_validate_json(raw))
        except (OSError, ValueError):
            problems.append(
                f"{path.name}: report invalid or unreadable; no passing result inferred."
            )
    return reports, problems


def report_currency(report, commit, case_hash, expected_ids):
    """A schema-valid historical report is still historical, not a current gate."""
    return {
        "commit_matches": bool(commit) and report.commit == commit,
        "case_set_matches": report.case_set_hash == case_hash,
        "coverage_matches": set(report.required_case_ids) == set(expected_ids),
    }


def render():
    st.header("Quality & Evals")
    st.write(
        "Executed contract evidence, separated by evaluation category. "
        "Scripted orchestration is not live-model performance. Missing evidence is not a pass."
    )
    # This is trusted process configuration, not an arbitrary path widget/model tool.
    directory = Path(os.environ.get("EVAL_REPORT_DIR", ".local/evals/reports"))
    reports, problems = read_evidence(directory)
    commit = current_commit()
    try:
        current_dirty = source_identity()["working_tree_dirty"]
    except (OSError, ValueError, subprocess.SubprocessError):
        current_dirty = True
    if current_dirty:
        st.warning(
            "Current executable source is modified or its identity is unavailable; no report is a clean current gate."
        )
    st.caption(f"Current application commit: {commit or 'Unavailable'}")
    st.caption(
        "Report source: trusted EVAL_REPORT_DIR configuration; no evaluations run on this page."
    )
    st.button("Refresh evaluation evidence")
    for problem in problems:
        st.error(problem)
    try:
        case_version, case_hash, cases = load_cases()
    except (OSError, ValueError):
        st.error("Case catalogue unavailable or invalid. Current coverage cannot be established.")
        return
    tabs = st.tabs(list(LABELS.values()))
    for tab, (category, label) in zip(tabs, LABELS.items(), strict=True):
        with tab:
            matching = [report for report in reports if report.category == category]
            if not matching:
                st.info(f"{label}: not run / report unavailable.")
                continue
            # Models validate timezone-aware timestamps; sorting compares instants.
            matching.sort(key=lambda r: datetime.fromisoformat(str(r.evaluated_at)), reverse=True)
            for index, report in enumerate(matching):
                with st.expander(f"{report.run_id} · {report.evaluated_at}", expanded=index == 0):
                    expected = [case.case_id for case in cases if case.category == category]
                    currency = report_currency(report, commit, case_hash, expected)
                    try:
                        validate_report(
                            report, category, case_version, case_hash, set(expected), commit
                        )
                        gate_eligible = True
                    except ValueError:
                        gate_eligible = False
                        st.warning(
                            "Saved evidence does not satisfy the current required-report contract."
                        )
                    if not currency["commit_matches"]:
                        st.warning(
                            "Historical or unverified commit: this report is not evidence for the current code."
                        )
                    if report.working_tree_dirty:
                        st.warning(
                            "This evaluation included uncommitted executable changes; it is not a clean commit gate."
                        )
                    if not currency["case_set_matches"] or not currency["coverage_matches"]:
                        st.warning(
                            "Case-set identity or required coverage differs from the current catalogue."
                        )
                    if (
                        report.successful
                        and all(currency.values())
                        and not report.working_tree_dirty
                        and not current_dirty
                        and gate_eligible
                    ):
                        st.success("Current required contract cases passed for this category.")
                    elif not report.successful:
                        st.error(
                            "Required report is not passing: inspect failed, missing, skipped or errored cases."
                        )
                    st.caption(
                        f"Commit evaluated: {report.commit} · Category: {report.category} · Mode: {report.mode}"
                    )
                    st.caption(
                        f"Case set: {report.case_set_version} / {report.case_set_hash} · SDK: {report.sdk}"
                    )
                    st.caption(
                        f"Provider: {report.provider or 'Not used'} · Model: {report.model or 'Not used'}"
                    )
                    st.write(report.counts)
                    st.dataframe(
                        [
                            {
                                "case": result.case_id,
                                "outcome": result.outcome,
                                "duration_seconds": result.duration_seconds,
                                "termination": result.termination_reason,
                                "exit_code": result.process_exit_code,
                            }
                            for result in report.results
                        ],
                        hide_index=True,
                        width="stretch",
                    )
                    for result in report.results:
                        st.write(f"**{result.case_id}**: {result.explanation}")
                        for reference in result.evidence:
                            st.code(reference, language="text")
                    # No raw provider events, questions, logs or credentials are rendered.
                    safe_usage = {
                        key: report.usage[key]
                        for key in (
                            "state",
                            "status",
                            "input_tokens",
                            "output_tokens",
                            "reported_tokens",
                            "cost",
                        )
                        if key in report.usage
                    }
                    st.json(safe_usage)
                    st.caption(
                        "Missing usage/cost remains unavailable. Categories are never combined into an agent accuracy score."
                    )
    st.caption(
        f"Display fetched at {datetime.now(UTC).isoformat()}; evaluation timestamps above are unchanged."
    )
