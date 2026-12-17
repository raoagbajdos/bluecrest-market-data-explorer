"""Read actual trusted evaluation artefacts; missing or old evidence is visible."""

import json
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
    from market_explorer.targets import load_target

    try:
        target_matches = (
            report.target_scope is not None
            and report.target_scope.model_dump() == load_target().safe_identity(verified=False)
        )
    except ValueError:
        target_matches = False
    return {
        "target_scope_matches": target_matches,
        "commit_matches": bool(commit) and report.commit == commit,
        "case_set_matches": report.case_set_hash == case_hash,
        "coverage_matches": set(report.required_case_ids) == set(expected_ids),
    }


def render_runtime_provenance(answer: dict) -> None:
    """Metadata is not a health observation; memory is never placed under facts."""
    from market_explorer.agent_release import ReleaseIdentity

    release = answer.get("release")
    if release is None:
        st.caption("Release provenance: unavailable")
    else:
        try:
            identity = ReleaseIdentity.model_validate(release)
            st.caption(f"Release: {identity.release_id} · Digest: {identity.release_digest}")
        except ValueError:
            st.warning("Release provenance invalid; no verified identity inferred")
    from market_explorer.targets import TargetIdentity

    target = answer.get("target") or (answer.get("execution") or {}).get("target")
    if target is not None:
        try:
            scope = TargetIdentity.model_validate(target)
            st.caption(
                f"Target: {scope.environment} · Namespace: {scope.namespace} · "
                f"Cluster reference: {scope.cluster_ref} · Target reference: {scope.target_ref}"
            )
            st.caption(
                "Target identity: observed and verified"
                if scope.verified
                else "Target identity: configured, not observed/verified"
            )
        except (ValueError, TypeError):
            st.warning("Target provenance invalid; no observed environment inferred")
    assessment = answer.get("assessment")
    if assessment is not None:
        from market_explorer.sre import Assessment

        try:
            classified = Assessment.model_validate(assessment)
            st.caption(
                f"Assessment: {classified.severity} · Confidence: {classified.confidence} · "
                f"Missing evidence: {len(classified.missing_evidence)} · "
                f"Recovery: {classified.recovery_status}"
            )
        except (ValueError, TypeError):
            st.warning("Assessment unavailable or invalid; no healthy state inferred")
    memory = answer.get("memory")
    if (
        isinstance(memory, dict)
        and isinstance(memory.get("snapshot_digest"), str)
        and re.fullmatch(r"[0-9a-f]{64}", memory["snapshot_digest"])
    ):
        ids = memory.get("record_ids", [])
        st.caption(f"Memory snapshot: {memory['snapshot_digest']} · Lessons retrieved: {len(ids)}")
        st.caption(
            "Historical lessons are advisory context; current facts require new observations."
        )


def read_experiments(directory: Path) -> tuple[list[dict], list[str]]:
    """Bounded metadata projection; no arbitrary strategy text enters the UI."""
    rows: list[dict] = []
    problems: list[str] = []
    if not directory.exists():
        return rows, problems
    from market_explorer.optimization import STRATEGIES

    for path in sorted(directory.glob("*.json"))[:16]:
        try:
            path.resolve().relative_to(directory.resolve())
            with path.open("rb") as file:
                raw = file.read(256001)
            if len(raw) > 256000:
                raise ValueError("Experiment exceeds display budget")
            body = json.loads(raw)
            if not isinstance(body, dict) or "experiment_digest" not in body:
                continue  # A holdout-consumption ledger is not an experiment report.
            if (
                body.get("schema_version") != "1"
                or body.get("mode") not in {"simulated", "controlled"}
                or type(body.get("simulated")) is not bool
                or (body["mode"] == "simulated") != body["simulated"]
                or body.get("selected_before_holdout") not in STRATEGIES
                or body.get("promotion") != "human_review_required"
            ):
                raise ValueError("Invalid experiment provenance")
            if (
                not isinstance(body.get("commit"), str)
                or not re.fullmatch(r"[0-9a-f]{40,64}", body["commit"])
                or not isinstance(body.get("experiment_digest"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", body["experiment_digest"])
                or type(body.get("challenger_eligible")) is not bool
            ):
                raise ValueError("Invalid experiment identity")
            rows.append(
                {
                    k: body.get(k)
                    for k in (
                        "mode",
                        "simulated",
                        "commit",
                        "experiment_digest",
                        "selected_before_holdout",
                        "challenger_eligible",
                        "promotion",
                    )
                }
            )
            rows[-1]["working_tree_dirty"] = body.get("working_tree_dirty") is not False
        except (ValueError, OSError, TypeError):
            problems.append("Experiment report invalid or unavailable; no improvement inferred.")
    return rows, problems


def render_lifecycle_metadata() -> None:
    from market_explorer.agent_release import current_release_identities

    try:
        identities = current_release_identities()
        with st.expander("Current agent releases"):
            st.json(identities)
            st.caption(
                "Reviewed configuration identity does not promise deterministic model output."
            )
    except (ValueError, OSError):
        st.warning("Release verification unavailable; no current provenance inferred.")
    st.subheader("Offline strategy comparisons")
    experiments, problems = read_experiments(
        Path(os.environ.get("OPTIMIZATION_REPORT_DIR", ".local/optimization"))
    )
    for problem in problems:
        st.warning(problem)
    if not experiments:
        st.info("Offline strategy comparison: not run / report unavailable.")
    for experiment in experiments:
        if experiment["simulated"]:
            st.info("Simulated offline comparison — no measured live-agent improvement.")
        st.json(experiment)
        st.caption("Human review is required. This report cannot modify a running release.")


def render():
    st.header("Quality & Evals")
    st.write(
        "Executed contract evidence, separated by evaluation category. "
        "Scripted orchestration is not live-model performance. Missing evidence is not a pass."
    )
    render_lifecycle_metadata()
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
    from market_explorer.targets import load_target

    try:
        st.caption("Configured evaluation target (not live evidence):")
        st.json(load_target().safe_identity(verified=False))
    except ValueError:
        st.warning("Trusted target configuration invalid; no current target acceptance inferred.")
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
                    except (ValueError, OSError):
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
                    if not currency["target_scope_matches"]:
                        st.warning(
                            "Evaluation target scope is missing or differs from the selected environment."
                        )
                    if report.target_scope is not None:
                        st.caption(
                            "Evaluated target configuration (not a live health observation):"
                        )
                        st.json(report.target_scope.model_dump())
                    if report.schema_version in {"1", "2"}:
                        st.warning(
                            f"Historical schema v{report.schema_version}: readable, but not current release acceptance."
                        )
                    st.caption(
                        f"Report schema: {report.schema_version} · Memory snapshot: {report.memory_snapshot_digest or 'Unavailable'}"
                    )
                    if report.release_identities:
                        st.caption(
                            "Evaluated releases: "
                            + ", ".join(
                                f"{role}={identity['release_digest']}"
                                for role, identity in report.release_identities.items()
                            )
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
