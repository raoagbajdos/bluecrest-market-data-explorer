from pathlib import Path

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
