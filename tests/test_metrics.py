import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pytest
from prometheus_client import generate_latest

from market_explorer import agent, data, market_service
from market_explorer.metrics import Instruments


def test_registry_http_server_survives_repeated_and_concurrent_start():
    metrics = Instruments()
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            servers = list(pool.map(lambda _: metrics.ensure_server(0), range(8)))
        assert all(server is servers[0] for server in servers)
        metrics.rows.set(520)
        url = f"http://127.0.0.1:{servers[0].server_address[1]}/metrics"
        with urllib.request.urlopen(url, timeout=3) as response:
            body = response.read().decode()
        assert "market_dataset_rows 520.0" in body
        with pytest.raises(RuntimeError, match="different port"):
            metrics.ensure_server(9999)
    finally:
        metrics.close()


def test_real_load_and_failed_load_have_honest_metrics(monkeypatch, tmp_path):
    metrics = Instruments()
    monkeypatch.setattr(data, "METRICS", metrics)
    snapshot = data.load_dataset()
    assert metrics.registry.get_sample_value("market_csv_load_total", {"status": "success"}) == 1
    assert metrics.registry.get_sample_value("market_dataset_rows") == len(snapshot.frame) == 520
    with pytest.raises(FileNotFoundError):
        data.load_dataset(tmp_path / "missing.csv")
    assert metrics.registry.get_sample_value("market_csv_load_total", {"status": "error"}) == 1
    assert metrics.registry.get_sample_value("market_dataset_rows") == 520


def test_new_calculation_counted_once_cache_and_redraw_not_counted(monkeypatch):
    metrics = Instruments()
    monkeypatch.setattr(market_service, "METRICS", metrics)
    market_service._calculate.cache_clear()
    snapshot = data.load_dataset()
    first = market_service.calculate(snapshot, "CREST_A", "2025-01-02", "2025-12-31")
    first["metrics"]["price_change"]["value"] = 999
    repeated = market_service.calculate(snapshot, "CREST_A", "2025-01-02", "2025-12-31")
    assert repeated["metrics"]["price_change"]["value"] != 999
    assert (
        metrics.registry.get_sample_value(
            "market_calculation_duration_seconds_count", {"operation": "calculate"}
        )
        == 1
    )
    market_service.calculate(snapshot, "CREST_A", "2025-01-02", "2025-01-03")
    assert (
        metrics.registry.get_sample_value(
            "market_calculation_duration_seconds_count", {"operation": "calculate"}
        )
        == 2
    )
    market_service._calculate.cache_clear()


@pytest.mark.asyncio
async def test_submitted_agent_run_count_and_failures(monkeypatch):
    metrics = Instruments()
    monkeypatch.setenv("MARKET_AGENT_MODE", "scripted")
    monkeypatch.setattr(agent, "agent_run", metrics.agent_run)

    async def completed(*args):
        return {"status": "completed"}

    monkeypatch.setattr(agent, "_investigate", completed)
    answer = await agent.investigate("Compare", None, [], "2025-01-01", "2025-01-02")
    assert answer["status"] == "completed"
    assert (
        metrics.registry.get_sample_value(
            "market_agent_runs_total", {"mode": "market_scripted", "status": "completed"}
        )
        == 1
    )

    async def failed(*args):
        raise TimeoutError()

    monkeypatch.setattr(agent, "_investigate", failed)
    with pytest.raises(TimeoutError):
        await agent.investigate("Compare", None, [], "2025-01-01", "2025-01-02")
    assert (
        metrics.registry.get_sample_value(
            "market_agent_runs_total", {"mode": "market_scripted", "status": "timeout"}
        )
        == 1
    )


def test_untrusted_values_never_become_metric_labels():
    metrics = Instruments()
    metrics.record_tool("read /etc/passwd", "exception containing a user question")
    metrics.record_gateway("https://example.com/secret", "token", 0.1)
    body = generate_latest(metrics.registry).decode()
    assert "passwd" not in body and "example.com" not in body and "token" not in body
    assert 'tool="other",status="other"' in body or 'status="other",tool="other"' in body
