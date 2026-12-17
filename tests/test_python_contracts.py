import random

import numpy as np
import pandas as pd
import pytest

from market_explorer.analytics import drawdown, rebased, returns
from market_explorer.data import load_dataset
from market_explorer.ops_service import Operations


def test_csv_limits_and_missing_columns(tmp_path):
    missing = tmp_path / "missing-columns.csv"
    missing.write_text("date,symbol,close\n2025-01-01,TEST,100\n")
    with pytest.raises(ValueError, match="exactly"):
        load_dataset(missing)
    large = tmp_path / "large.csv"
    with large.open("wb") as file:
        file.truncate(5_000_001)
    with pytest.raises(ValueError, match="5 MB"):
        load_dataset(large)
    many = tmp_path / "many.csv"
    many.write_text("date,symbol,close,volume,currency\n" + "2025-01-01,TEST,100,10,GBP\n" * 50_001)
    with pytest.raises(ValueError, match="50,000"):
        load_dataset(many)


def test_independent_analytic_invariants():
    generator = random.Random(20261217)
    values = pd.Series([generator.uniform(10, 1000) for _ in range(100)])
    assert rebased(values).iloc[0] == pytest.approx(100, abs=1e-12)
    assert np.allclose(returns(values), returns(values * 7.25), atol=1e-12, rtol=1e-12)
    assert drawdown(pd.Series([1.0, 2.0, 3.0, 10.0])).tolist() == [0.0] * 4


def test_denied_operation_has_no_downstream_request(monkeypatch):
    service = Operations()
    calls = []
    monkeypatch.setattr(service, "connect", lambda: calls.append("forbidden downstream API"))
    with pytest.raises(ValueError, match="scope"):
        service.get_deployment_details("unapproved")
    with pytest.raises(ValueError, match="Unsupported"):
        service.call("read_secrets")
    with pytest.raises(TypeError):
        service.call("get_workload_health", {"namespace": "kube-system"})
    with pytest.raises(ValueError, match="PromQL"):
        service.get_metric_series("raw promql", "market-explorer", "2025-01-01", "2025-01-02")
    assert calls == []
