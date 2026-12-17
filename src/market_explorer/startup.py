"""Fail before opening the dashboard port if required CSV data is invalid."""

import os
import sys

from market_explorer.data import load_dataset


def main() -> None:
    try:
        load_dataset()
    except Exception as exc:
        print(f"CSV startup validation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    if "--serve" in sys.argv:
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
