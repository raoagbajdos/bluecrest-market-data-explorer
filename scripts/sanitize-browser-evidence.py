"""Export bounded browser metadata and approved synthetic UI captures, never raw logs."""

import argparse
import json
from pathlib import Path

# These are the fixed filenames produced by browser-smoke.py for the synthetic demo.
# Copying a screenshot is not redaction: this exporter is not for confidential UIs.
SCREENSHOTS = (
    "markets-desktop.png",
    "markets-narrow.png",
    "markets-narrow-chart.png",
    "kubernetes.png",
    "performance.png",
    "investigate.png",
    "quality-&-evals.png",
    "architecture-and-runbooks.png",
    "failure.png",
)
STAGES = {
    "browser launch",
    "health",
    "initial charts",
    "market controls",
    "moving average control",
    "chart zoom and legend",
    "CSV download",
    "data provenance",
    "scripted MCP investigation",
    "instrument filter",
    "navigation",
    "narrow layout",
}
ERROR_TYPES = {"AssertionError", "TimeoutError", "Error", "OSError", "ValueError"}


def reject_symlinks(path: Path) -> None:
    """A safe leaf name must not traverse a linked directory or linked file."""
    absolute = path.absolute()
    if any(part.is_symlink() for part in (absolute, *absolute.parents)):
        raise ValueError("Browser evidence paths must not contain symlinks")


def read_bounded(path: Path, limit: int) -> bytes | None:
    reject_symlinks(path)
    if not path.is_file():
        return None
    # Read at most one extra byte so oversized files cannot allocate unlimited RAM.
    with path.open("rb") as handle:
        content = handle.read(limit + 1)
    if len(content) > limit:
        raise ValueError("Browser evidence exceeds its size limit")
    return content


def export(source: Path, destination: Path) -> None:
    reject_symlinks(source)
    reject_symlinks(destination)
    # Never upload leftovers from a previous run or erase an unowned directory.
    if destination.exists():
        raise ValueError("Browser evidence output must be a new directory")
    raw = read_bounded(source / "failure.json", 16_384)
    try:
        failure = json.loads(raw) if raw is not None else {}
    except (ValueError, UnicodeError):
        failure = {}
    if not isinstance(failure, dict):
        failure = {}
    stage, error = failure.get("stage"), failure.get("error_type")
    status, count = failure.get("health_status"), failure.get("page_error_count")
    summary = {
        "schema_version": "1",
        "stage": stage if isinstance(stage, str) and stage in STAGES else "unavailable",
        "error_type": error if isinstance(error, str) and error in ERROR_TYPES else "unavailable",
        "health_status": status if type(status) is int and 100 <= status <= 599 else None,
        "page_error_count": count if type(count) is int and 0 <= count <= 10_000 else None,
        "screenshots": [],
    }
    # Finish validation before creating anything uploadable. Unknown files are ignored.
    images = {}
    for name in SCREENSHOTS:
        image = read_bounded(source / name, 10_000_000)
        if image is not None:
            if not image.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Browser capture is not a PNG")
            images[name] = image
    summary["screenshots"] = list(images)
    destination.mkdir(parents=True, exist_ok=False)
    for name, content in images.items():
        (destination / name).write_bytes(content)
    (destination / "browser-summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=".local/evidence/screenshots")
    parser.add_argument("--output", default=".local/browser-safe-evidence")
    arguments = parser.parse_args()
    export(Path(arguments.source), Path(arguments.output))
