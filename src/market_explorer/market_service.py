"""Bounded cached operation boundary around the pure analytics module."""

import copy
from dataclasses import dataclass, field
from functools import lru_cache
from threading import RLock

from market_explorer import analytics
from market_explorer.data import Snapshot
from market_explorer.metrics import METRICS


@dataclass(frozen=True)
class _Input:
    dataset_id: str
    snapshot: Snapshot = field(compare=False, hash=False)


_lock = RLock()


@lru_cache(maxsize=128)
def _calculate(source: _Input, symbol: str, start: str, end: str, metrics: tuple[str, ...]):
    with METRICS.calculation.labels("calculate").time():
        return analytics.calculate(source.snapshot, symbol, start, end, metrics)


@lru_cache(maxsize=128)
def _compare(
    source: _Input, symbols: tuple[str, ...], start: str, end: str, metrics: tuple[str, ...]
):
    with METRICS.calculation.labels("compare").time():
        return analytics.compare(source.snapshot, list(symbols), start, end, metrics)


def calculate(snapshot, symbol, start, end, metrics=analytics.METRICS):
    # Serialize cache misses so concurrent sessions compute a key only once.
    # Return copies: UI consumers must not mutate another session's cached evidence.
    with _lock:
        result = _calculate(
            _Input(snapshot.dataset_id, snapshot), symbol, start, end, tuple(metrics)
        )
        return copy.deepcopy(result)


def compare(snapshot, symbols, start, end, metrics=analytics.METRICS):
    with _lock:
        result = _compare(
            _Input(snapshot.dataset_id, snapshot), tuple(symbols), start, end, tuple(metrics)
        )
        return copy.deepcopy(result)
