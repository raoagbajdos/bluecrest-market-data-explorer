"""Selected-window price analytics; no dividend adjustment or implicit filling."""

import json
from hashlib import sha256
from typing import Any

import numpy as np
import pandas as pd

from market_explorer.data import Snapshot

METRICS = ("price_change", "max_drawdown", "volatility")


def _finite(values: pd.Series) -> pd.Series:
    """Finite CSV inputs can still overflow a ratio or variance in float64."""
    if not np.isfinite(values).all():
        raise ValueError("Calculation exceeds finite numeric range")
    return values


def returns(prices: pd.Series) -> pd.Series:
    """Return fractional changes, omitting the first price with no predecessor."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        # For [100, 110, 99], pct_change gives [NaN, 0.10, -0.10]; omit only that NaN.
        return _finite(prices.pct_change(fill_method=None).iloc[1:])


def rebased(prices: pd.Series) -> pd.Series:
    """Express prices relative to the first selected observation, which becomes 100."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        return _finite(prices / prices.iloc[0] * 100) if len(prices) else prices.copy()


def moving_average(prices: pd.Series, window: int) -> pd.Series:
    """Average complete observation windows, leaving incomplete leading windows missing."""
    if not 1 <= window <= 252:
        raise ValueError("Moving average window must be 1–252")
    result = prices.rolling(window, min_periods=window).mean()
    # Leading missing values mean the window is not full; later NaN/inf is an error.
    _finite(result.iloc[window - 1 :])
    return result


def drawdown(prices: pd.Series) -> pd.Series:
    """Measure each price's fractional fall from its running peak within this window."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        # [100, 120, 90] has running peaks [100, 120, 120] and drawdowns [0, 0, -0.25].
        return _finite(prices / prices.cummax() - 1)


def describe(snapshot: Snapshot) -> dict:
    """Describe the synthetic data's scope and conventions alongside an evidence ID."""
    frame = snapshot.frame
    result: dict[str, Any] = {
        "dataset_id": snapshot.dataset_id,
        "synthetic": True,
        "symbols": sorted(frame.symbol.unique().tolist()),
        "observation_count": len(frame),
        "start": str(frame.date.min().date()),
        "end": str(frame.date.max().date()),
        "currency": str(frame.currency.iloc[0]),
        "source": "Seeded fictional daily prices",
        "contract_version": "historical-daily-v1",
        "price_convention": "Raw unadjusted close in currency units; no dividends or FX conversion",
        "observation_time": "YYYY-MM-DD session calendar date; no intraday timezone supplied",
        "freshness_policy": "Historical snapshot; no expected-update deadline",
    }
    result["evidence_id"] = sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()[:20]
    return result


def selected(snapshot: Snapshot, symbol: str, start: str, end: str) -> pd.DataFrame:
    """Copy one instrument's observations inside the inclusive requested date range."""
    if symbol not in snapshot.frame.symbol.unique():
        raise ValueError("Unknown instrument")
    try:
        first = pd.Timestamp(start)
        last = pd.Timestamp(end)
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid date range") from exc
    if first.tz is not None or last.tz is not None or first > last:
        raise ValueError("Invalid date range")
    frame = snapshot.frame
    # A copy keeps later calculations from mutating the shared validated snapshot.
    result = frame[(frame.symbol == symbol) & frame.date.between(first, last)].copy()
    if result.empty:
        raise ValueError("No observations in selected date range")
    return result


def calculate(
    snapshot: Snapshot,
    symbol: str,
    start: str,
    end: str,
    metrics: list[str] | tuple[str, ...] = METRICS,
) -> dict:
    """Calculate supported metrics in percent, with provenance and explicit availability.

    Inputs use validated, chronologically sorted observations. This is price-only
    analysis: dividends, FX conversion and missing-session filling are not supplied.
    """
    if not metrics or len(metrics) > 3 or len(set(metrics)) != len(metrics):
        raise ValueError("Request one to three distinct metrics")
    if any(metric not in METRICS for metric in metrics):
        raise ValueError("Unsupported metric")
    frame = selected(snapshot, symbol, start, end)
    prices = frame.close
    changes = returns(prices)
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        # None means insufficient evidence, not zero risk or zero price movement.
        # Sample volatility needs two returns (three prices) and assumes 252 per year.
        values = {
            "price_change": (
                float((prices.iloc[-1] / prices.iloc[0] - 1) * 100) if len(prices) > 1 else None
            ),
            "max_drawdown": float(drawdown(prices).min() * 100) if len(prices) > 1 else None,
            "volatility": (
                float(changes.std(ddof=1) * np.sqrt(252) * 100) if len(changes) > 1 else None
            ),
        }
    if any(value is not None and not np.isfinite(value) for value in values.values()):
        raise ValueError("Calculation exceeds finite numeric range")
    result: dict[str, Any] = {
        "dataset_id": snapshot.dataset_id,
        "symbol": symbol,
        "start": str(frame.date.min().date()),
        "end": str(frame.date.max().date()),
        "observation_count": len(frame),
        "currency": str(frame.currency.iloc[0]),
        "metrics": {key: {"value": values[key], "unit": "%"} for key in metrics},
        "warnings": ["Price returns exclude dividends; 252 observations/year assumed."],
    }
    if any(values[key] is None for key in metrics):
        result["warnings"].append("Insufficient observations for some requested metrics.")
    # A stable content hash lets UI/tool answers identify the exact numeric evidence.
    # It is a reference identifier, not a signature or an access-control mechanism.
    result["evidence_id"] = sha256(
        json.dumps(result, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()[:20]
    return result


def compare(
    snapshot: Snapshot,
    symbols: list[str],
    start: str,
    end: str,
    metrics: list[str] | tuple[str, ...] = METRICS,
) -> dict:
    """Compare bounded instrument selections without inventing aligned observations.

    Each result reports its effective dates; instruments may have different coverage
    inside the same requested window.
    """
    if not symbols or len(symbols) > 8 or len(set(symbols)) != len(symbols):
        raise ValueError("Request one to eight distinct symbols")
    result: dict[str, Any] = {
        "dataset_id": snapshot.dataset_id,
        "results": [calculate(snapshot, symbol, start, end, metrics) for symbol in symbols],
        "warnings": [
            "Each instrument uses its available observations within the selected window; inspect effective dates."
        ],
    }

    result["evidence_id"] = sha256(json.dumps(result, sort_keys=True).encode()).hexdigest()[:20]
    return result
