"""Required-result gate: missing reports, cases, skips or errors fail closed."""

import argparse
import sys
from pathlib import Path

from market_explorer.evaluation_cases import load_cases
from market_explorer.evaluation_models import load_reports


def validate_report(report, category, version, digest, expected, commit=None):
    if report.working_tree_dirty or report.configuration_id is None:
        raise ValueError("Required report has dirty or unavailable source provenance")
    if (
        report.case_set_version != version
        or report.prompt_version != "proposal-v1"
        or report.tool_contract_version != "bounded-tools-v1"
    ):
        raise ValueError("Report contract versions do not match required versions")
    expected_kind = "live_entrypoint" if category == "live_agent" else "reference_contract"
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
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
