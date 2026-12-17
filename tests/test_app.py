from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


def test_dashboard_renders_and_reruns():
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    assert not app.exception
    assert len(app.metric) == 6
    app.sidebar.slider[0].set_value(10).run()
    assert not app.exception
    assert "answer" not in app.session_state


def test_submit_only_and_filter_scoping(monkeypatch):
    calls = []

    async def investigate(question, snapshot, symbols, start, end):
        calls.append(question)
        return {
            "explanation": "Verified",
            "evidence": [],
            "trace": [],
            "mode": "test",
            "status": "completed",
        }

    monkeypatch.setattr("market_explorer.agent.investigate", investigate)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    assert calls == []
    app.button[0].click().run(timeout=30)
    assert calls == ["Compare the selected instruments"]
    app.sidebar.slider[0].set_value(10).run(timeout=30)
    assert len(calls) == 1
    app.sidebar.multiselect[0].set_value(["CREST_A"]).run(timeout=30)
    assert len(calls) == 1
    assert any("Filters or dataset changed" in item.value for item in app.info)


def test_selection_and_short_window():
    from datetime import date

    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.sidebar.multiselect[0].set_value(["CREST_A"])
    app.sidebar.date_input[0].set_value((date(2025, 1, 2), date(2025, 1, 3))).run()
    assert not app.exception
    assert len(app.metric) == 3
    assert app.metric[0].value == "0.52%"
    assert app.metric[1].value == "0.00%"
    assert app.metric[2].value == "Unavailable"
    rows = app.dataframe[0].value
    assert rows.symbol.tolist() == ["CREST_A", "CREST_A"]
    assert rows.close.tolist() == [100.8827, 101.4085]
    assert len(app.get("plotly_chart")) == 2


def test_empty_selection_and_no_observations():
    from datetime import date

    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.sidebar.multiselect[0].set_value([]).run()
    assert not app.exception
    assert any("Choose at least one instrument" in item.value for item in app.info)
    assert not app.metric
    app.sidebar.multiselect[0].set_value(["CREST_A"])
    app.sidebar.date_input[0].set_value((date(2025, 1, 4), date(2025, 1, 5))).run()
    assert not app.exception
    assert any("no observations" in item.value for item in app.warning)
    assert not app.metric


def test_scripted_investigation_with_real_mcp(monkeypatch):
    monkeypatch.setenv("MARKET_AGENT_MODE", "scripted")
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.button[0].click().run(timeout=40)
    assert not app.exception
    assert not app.error
    answer = app.session_state["answer"][1]
    assert answer["status"] == "completed"
    assert answer["mode"] == "Scripted demonstration — no LLM used."
    assert answer["tool_calls"] == 1
    assert answer["evidence"][0]["dataset_id"] == answer["dataset_id"]
    assert answer["trace"][0]["tool"] == "compare_symbols"
    app.sidebar.slider[0].set_value(10).run()
    assert app.session_state["answer"][1] == answer


def test_provider_failure_preserves_dashboard(monkeypatch):
    async def fail(*args):
        raise RuntimeError("Provider unavailable; sk-seeded-private-customer-order")

    monkeypatch.setattr("market_explorer.agent.investigate", fail)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.button[0].click().run(timeout=30)
    assert not app.exception
    assert len(app.metric) == 6
    assert any("Investigation failed: Provider unavailable" in item.value for item in app.error)
    assert not any("sk-seeded-private" in item.value for item in app.error)


def test_operational_navigation_is_available_without_monitoring(monkeypatch):
    monkeypatch.delenv("OPS_GATEWAY_URL", raising=False)
    monkeypatch.delenv("OPS_GATEWAY_TOKEN", raising=False)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    for page in [
        "Kubernetes",
        "Performance",
        "Investigate",
        "Architecture and Runbooks",
        "Markets",
    ]:
        app.sidebar.radio[0].set_value(page).run(timeout=30)
        assert not app.exception
    assert len(app.metric) == 6


def test_incident_submit_only_and_scope(monkeypatch):
    calls = []

    async def investigate(question, workload_id):
        calls.append(workload_id)
        return {
            "summary": "Observed workload evidence",
            "mode": "Scripted demonstration",
            "facts": [],
            "termination_reason": "completed",
        }

    monkeypatch.setattr("market_explorer.ops_agent.investigate", investigate)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.sidebar.radio[0].set_value("Investigate").run(timeout=30)
    assert calls == []
    app.button[0].click().run(timeout=30)
    assert calls == ["market-explorer"]
    app.selectbox[0].set_value("incident-demo").run(timeout=30)
    assert calls == ["market-explorer"]
    assert any("Workload changed" in item.value for item in app.info)


@pytest.mark.parametrize("operations", [False, True])
def test_failed_replacement_does_not_show_previous_answer(monkeypatch, operations):
    calls = 0

    async def investigate(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls > 1:
            raise RuntimeError("Provider unavailable")
        return {"summary": "Earlier result", "explanation": "Earlier result", "status": "completed"}

    module = "ops_agent" if operations else "agent"
    monkeypatch.setattr(f"market_explorer.{module}.investigate", investigate)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    if operations:
        app.sidebar.radio[0].set_value("Investigate").run(timeout=30)
    app.button[0].click().run(timeout=30)
    assert any("Earlier result" in item.value for item in app.markdown)
    app.button[0].click().run(timeout=30)
    assert not app.exception
    assert any("Provider unavailable" in item.value for item in app.error)
    assert not any("Earlier result" in item.value for item in app.markdown)
    assert ("ops_answer" if operations else "answer") not in app.session_state


def test_numeric_overflow_is_visible_without_crashing_ui(monkeypatch, tmp_path):
    path = tmp_path / "extreme.csv"
    path.write_text(
        "date,symbol,close,volume,currency\n"
        "2025-01-01,TEST,1e-308,1,USD\n2025-01-02,TEST,1e308,1,USD\n"
    )
    monkeypatch.setenv("MARKET_DATA_PATH", str(path))
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    assert not app.exception
    assert any("finite numeric range" in item.value for item in app.warning)
    assert not app.get("plotly_chart")
    assert not app.metric


def test_market_rerenders_do_not_depend_on_operations_gateway(monkeypatch):
    calls = []

    def call(operation, arguments=None):
        calls.append(operation)
        return {"state": "unavailable", "data": None}

    monkeypatch.setattr("market_explorer.ops_views.call", call)
    app = AppTest.from_file(Path("src/market_explorer/app.py").resolve()).run(timeout=30)
    app.sidebar.slider[0].set_value(2).run(timeout=30)
    assert not app.exception
    assert len(app.metric) == 6
    assert len(app.get("plotly_chart")) == 2
    assert calls == []
    assert not any("Monitoring: connected" in item.value for item in app.caption)
    app.sidebar.radio[0].set_value("Performance").run(timeout=30)
    assert not app.exception
    assert calls
    assert any("Unavailable" in item.value for item in app.info)
