"""Fail before opening the dashboard port if required CSV data is invalid."""

import os
import sys

from market_explorer.data import load_dataset


def main() -> None:
    """Validate the configured CSV, then optionally replace this process with Streamlit."""
    try:
        load_dataset()
    except Exception as exc:
        # A non-zero exit stops container startup before an invalid dashboard is served.
        print(f"CSV startup validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    # Without --serve this is a preflight check; success simply returns to the caller.
    if "--serve" in sys.argv:
        # Replacing the process lets Streamlit receive container shutdown signals directly.
        os.execvp(
            "streamlit",
            [
                "streamlit",
                "run",
                "src/market_explorer/app.py",
                "--server.address=0.0.0.0",
                "--server.port=8501",
                "--server.headless=true",
            ],
        )


if __name__ == "__main__":
    main()
