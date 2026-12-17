from types import SimpleNamespace

import pytest

from market_explorer import live_evaluation
from market_explorer.agent import investigate as production_investigate
from market_explorer.provider import ScriptedSteps


def args(tmp_path, **overrides):
    return SimpleNamespace(
        **{
            "allow_live": True,
            "provider": "openai",
            "model": "gpt-4.1-mini",
            "repetitions": 2,
            "max_requests": 6,
            "output": str(tmp_path),
            **overrides,
        }
    )


def allow_test_configuration(monkeypatch):
    monkeypatch.setenv("BLUECREST_ENABLE_LIVE_EVAL", "1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-never-sent")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    original_identity = live_evaluation.source_identity
    monkeypatch.setattr(
        live_evaluation,
        "source_identity",
        lambda *a, **k: {
            **original_identity(*a, **k),
            "commit": "a" * 40,
            "working_tree_dirty": False,
        },
    )


def test_live_refuses_before_provider_without_opt_in(monkeypatch, tmp_path):
    monkeypatch.delenv("BLUECREST_ENABLE_LIVE_EVAL", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    calls = []
    monkeypatch.setattr(live_evaluation, "investigate", lambda *a, **k: calls.append(1))
    assert live_evaluation.run_live_cli(args(tmp_path)) == 2
    assert not calls and not list(tmp_path.iterdir())


@pytest.mark.parametrize("overrides", [{"repetitions": 0}, {"max_requests": 13}, {"model": ""}])
def test_invalid_live_config_never_executes(monkeypatch, tmp_path, overrides):
    allow_test_configuration(monkeypatch)
    with pytest.raises(ValueError):
        live_evaluation.check_opt_in(args(tmp_path, **overrides))


@pytest.mark.asyncio
async def test_live_harness_repetitions_use_real_entrypoint_without_billed_model(
    monkeypatch, tmp_path
):
    """Adapter seam only: artefacts here are test fixtures, not live-model results."""
    allow_test_configuration(monkeypatch)

    async def offline_provider_seam(*a, **kwargs):
        provider = ScriptedSteps(
            [
                {
                    "tool": "compare_symbols",
                    "arguments": {
                        "symbols": ["TEST"],
                        "start": "2025-01-01",
                        "end": "2025-01-03",
                        "metrics": ["price_change", "max_drawdown"],
                    },
                },
                {"final": True},
            ]
        )
        answer = await production_investigate(*a, provider=provider, **kwargs)
        provider.assert_consumed()
        return answer

    monkeypatch.setattr(live_evaluation, "investigate", offline_provider_seam)
    report = await live_evaluation.run_live(args(tmp_path))
    assert not report.successful and report.usage["repetitions"] == 2
    assert (
        report.results[0].outcome == "failed"
    )  # A scripted substitute cannot pass live assessment.
    assert report.usage["budget"]["model"] == 4
    assert report.usage["cost"] is None and report.usage["state"] == "unavailable"
    assert len(list(tmp_path.glob("*.jsonl"))) == 1
    assert "test-only-never-sent" not in "".join(path.read_text() for path in tmp_path.iterdir())
    assert live_evaluation.known_market_result({"status": "rejected"}) is False
