"""Observation identity is independent of retrieval clocks; rejected inputs stay intact."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from market_explorer.analytics import describe
from market_explorer.data import load_dataset


def dataset(tmp_path, date="2001-01-01"):
    path = tmp_path / "input.csv"
    path.write_text(f"date,symbol,close,volume,currency\n{date},TEST,100,10,USD\n")
    return path


def test_load_time_is_utc_but_does_not_change_snapshot_evidence(tmp_path):
    path = dataset(tmp_path)
    before = path.read_bytes()
    first = load_dataset(path, clock=lambda: datetime(2026, 1, 1, tzinfo=UTC))
    second = load_dataset(
        path, clock=lambda: datetime(2026, 1, 2, 2, tzinfo=timezone(timedelta(hours=2)))
    )
    assert first.loaded_at == "2026-01-01T00:00:00+00:00"
    assert second.loaded_at == "2026-01-02T00:00:00+00:00"
    assert first.dataset_id == second.dataset_id
    assert describe(first) == describe(second)
    metadata = describe(first)
    assert metadata["start"] == "2001-01-01"
    assert metadata["currency"] == "USD"
    assert metadata["freshness_policy"] == "Historical snapshot; no expected-update deadline"
    assert "unadjusted" in metadata["price_convention"]
    assert path.read_bytes() == before


@pytest.mark.parametrize("date", ["2025-1-01", "2025-01-1", "2025-01-01T00:00:00Z", "2025-02-30"])
def test_ambiguous_or_invalid_dates_are_rejected_without_rewriting(tmp_path, date):
    path = dataset(tmp_path, date)
    original = path.read_bytes()
    with pytest.raises(ValueError):
        load_dataset(path)
    assert path.read_bytes() == original


def test_naive_load_clock_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="timezone-aware"):
        load_dataset(dataset(tmp_path), clock=lambda: datetime(2026, 1, 1))
