"""Export selected integration metadata; raw diagnostic files remain local."""

import argparse
import json
from pathlib import Path

ALERTS = {
    "ApplicationScrapeUnavailable",
    "DeploymentRolloutStalled",
    "ContainerRepeatedlyRestarting",
    "DeploymentReadinessSustained",
    "GatewayElevatedErrors",
}


def summarize(source: Path, destination: Path, job_status: str):
    if job_status not in {"success", "failure", "cancelled"}:
        raise ValueError("Unsupported CI outcome")
    states = []
    path = source / "alert-states.json"
    if path.is_file() and path.stat().st_size <= 1_000_000:
        try:
            rows = json.loads(path.read_text())
            if isinstance(rows, list):
                for row in rows[:20]:
                    if isinstance(row, dict) and row.get("name") in ALERTS:
                        states.append(
                            {
                                "name": row["name"],
                                "state": (
                                    row.get("state")
                                    if row.get("state") in {"inactive", "pending", "firing"}
                                    else "unavailable"
                                ),
                                "evaluation_health": (
                                    "ok" if row.get("health") == "ok" else "unavailable"
                                ),
                            }
                        )
        except (ValueError, OSError):
            pass  # Unavailable metadata is never a passing result.
    output = {
        "schema_version": "1",
        "job_outcome": job_status,
        "alert_states": states,
        "local_evidence_files_present": [
            name
            for name in ("scrape-verification.txt", "alert-states.json", "scrape-path.yaml")
            if (source / name).is_file()
        ],
        "limitation": "File presence is not a passing gate. Raw configuration, kubeconfigs, logs, events, tokens and environments are excluded.",
    }
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "integration-summary.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=".local/evidence")
    parser.add_argument("--output", default=".local/sanitized-integration")
    parser.add_argument("--job-status", required=True)
    args = parser.parse_args()
    summarize(Path(args.source), Path(args.output), args.job_status)
