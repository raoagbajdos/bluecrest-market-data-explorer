"""Required-result gate: missing reports, cases, skips or errors fail closed."""

import argparse
import re
import sys
from importlib.metadata import version as sdk_version
from pathlib import Path

from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_models import load_reports


def validate_report(report, category, version, digest, expected, commit=None):
    from market_explorer.evaluation_models import EvaluationReport

    report = EvaluationReport.model_validate(report.model_dump())
    from market_explorer.agent_release import current_release_identities

    if report.schema_version != "3" or report.release_identities != current_release_identities():
        raise ValueError("Historical or incompatible release provenance cannot pass a current gate")
    if not re.fullmatch(
        r"[0-9a-f]{40,64}", report.commit
    ) or report.sdk != "openai==" + sdk_version("openai"):
        raise ValueError("Invalid commit/SDK provenance")
    from market_explorer.targets import load_target

    selected_target = load_target().safe_identity(verified=False)
    if report.target_scope is None or report.target_scope.model_dump() != selected_target:
        raise ValueError("Evaluation target scope differs from trusted selected target")
    configuration = report.configuration or {}
    if (
        configuration.get("releases") != report.release_identities
        or configuration.get("case_set_hash") != digest
        or configuration.get("sdk") != sdk_version("openai")
    ):
        raise ValueError("Configuration does not bind the evaluated releases/cases/SDK")
    settings = configuration.get("configuration", {})
    if (
        settings.get("category") != category
        or settings.get("provider") != report.provider
        or settings.get("model") != report.model
    ):
        raise ValueError("Configuration settings do not match report category/provider/model")
    if (
        configuration.get("prompt") != report.prompt_version
        or configuration.get("tool_contract") != report.tool_contract_version
    ):
        raise ValueError("Configuration contract versions differ")
    if category == "llm_judge" and (
        report.candidate_release_digest != report.release_identities["operations"]["release_digest"]
        or report.rubric_digest != report.release_identities["judge"]["rubric_digest"]
        or settings.get("rubric") != report.rubric_digest
        or report.judge_model != report.model
    ):
        raise ValueError("Judge rubric/candidate/model differs from current reviewed contracts")
    if report.working_tree_dirty or report.configuration_id is None:
        raise ValueError("Required report has dirty or unavailable source provenance")
    if (
        report.case_set_version != version
        or report.prompt_version != "release-v1"
        or report.tool_contract_version != "bounded-tools-v3"
    ):
        raise ValueError("Report contract versions do not match required versions")
    expected_kind = {"live_agent": "live_entrypoint", "llm_judge": "judge_entrypoint"}.get(
        category, "reference_contract"
    )
    if report.execution_kind != expected_kind:
        raise ValueError("Report execution kind does not match category")
    if not expected or set(report.required_case_ids) != expected or report.case_set_hash != digest:
        raise ValueError("Required case coverage/hash mismatch")
    if commit and report.commit != commit:
        raise ValueError("Report commit mismatch")
    if not report.successful:
        raise ValueError("Required case failed, skipped, missing or errored")
    return True


def check(directory, categories, commit=None):
    if not categories:
        raise ValueError("No required categories selected")
    version, digest, cases = load_cases()
    reports = load_reports(Path(directory))
    for category in categories:
        matches = [r for r in reports if r.category == category]
        if len(matches) != 1:
            raise ValueError("Missing or duplicate required report: " + category)
        report = matches[0]
        expected = {c.case_id for c in cases if c.category == category}
        validate_report(report, category, version, digest, expected, commit)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", required=True)
    parser.add_argument(
        "--categories", nargs="+", default=["deterministic", "integration", "scripted_agent"]
    )
    parser.add_argument("--commit")
    args = parser.parse_args()
    try:
        check(args.reports, args.categories, args.commit)
    except (ValueError, OSError):
        # Validation errors can include rejected report values. Report failure
        # without copying untrusted artefact content into CI/operator logs.
        print(
            "Evaluation gate failed: missing, invalid, stale or nonpassing evidence",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
