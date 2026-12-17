"""One bounded CSV validation path for startup, dashboard and tools."""

import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from market_explorer.metrics import METRICS


@dataclass(frozen=True)
class Snapshot:
    frame: pd.DataFrame
    dataset_id: str
    # Trusted ingestion provenance, never a model-supplied tool argument.
    source_path: str | None = None
    # Retrieval metadata is deliberately outside the byte identity/evidence hash.
    loaded_at: str | None = None


def load_dataset(
    path: str | Path | None = None, *, clock: Callable[[], datetime] | None = None
) -> Snapshot:
    with METRICS.csv_load() as outcome:
        snapshot = _load_dataset(path, clock=clock)
        outcome["rows"] = len(snapshot.frame)
        return snapshot


def _load_dataset(
    path: str | Path | None = None, *, clock: Callable[[], datetime] | None = None
) -> Snapshot:
    started = time.monotonic()
    source = Path(path or os.environ.get("MARKET_DATA_PATH", "data/demo.csv"))
    if source.stat().st_size > 5_000_000:
        raise ValueError("CSV exceeds 5 MB limit")
    with source.open("rb") as file:
        raw = file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise ValueError("CSV exceeds 5 MB limit")
    frame = pd.read_csv(BytesIO(raw))
    required = {"date", "symbol", "close", "volume", "currency"}
    if set(frame.columns) != required:
        raise ValueError("CSV must contain exactly date,symbol,close,volume,currency")
    if not 1 <= len(frame) <= 50_000:
        raise ValueError("CSV must contain 1–50,000 observations")
    if frame.isna().any().any():
        raise ValueError("Missing required values")
    # pandas accepts some non-padded dates; reject ambiguous representations first.
    # These are session calendar days, not intraday instants or implied UTC prices.
    if not frame["date"].astype(str).str.fullmatch(r"\d{4}-\d{2}-\d{2}").all():
        raise ValueError("Dates must be exact YYYY-MM-DD session dates")
    frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m-%d", errors="raise")
    if not frame["symbol"].astype(str).str.fullmatch(r"[A-Z][A-Z0-9_]{0,15}").all():
        raise ValueError("Invalid symbol; uppercase identifiers only")
    for column in ("close", "volume"):
        frame[column] = pd.to_numeric(frame[column], errors="raise")
        if not np.isfinite(frame[column]).all():
            raise ValueError(f"Non-finite {column}")
    if (frame.close <= 0).any() or (frame.volume < 0).any():
        raise ValueError("Prices must be positive; volume must be non-negative")
    if (frame.volume % 1 != 0).any():
        raise ValueError("Volume must be integer units")
    if not frame.currency.astype(str).str.fullmatch(r"[A-Z]{3}").all():
        raise ValueError("Currency must be three uppercase letters")
    if frame.currency.nunique() != 1:
        raise ValueError("Comparison dataset must use one currency")
    if frame.duplicated(["symbol", "date"]).any():
        raise ValueError("Duplicate symbol/date")
    frame = frame.sort_values(["symbol", "date"]).reset_index(drop=True)
    identity = sha256(raw).hexdigest()
    print(
        json.dumps(
            {
                "event": "csv_validated",
                "dataset_id": identity,
                "rows": len(frame),
                "duration_ms": (time.monotonic() - started) * 1000,
            }
        ),
        file=sys.stderr,
    )
    loaded = (clock or (lambda: datetime.now(UTC)))()
    if loaded.tzinfo is None or loaded.utcoffset() is None:
        raise ValueError("Dataset load clock must return a timezone-aware datetime")
    return Snapshot(frame, identity, str(source.resolve()), loaded.astimezone(UTC).isoformat())
