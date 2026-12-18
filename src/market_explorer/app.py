"""Interactive synthetic market dashboard with an optional, explicitly submitted agent.

Streamlit reruns this module when widgets change. Keep market calculations separate
from agent execution so browsing the page never starts another model request.
"""

import asyncio
import json
import os

import streamlit as st

from market_explorer.analytics import METRICS, describe
from market_explorer.charts import price_chart
from market_explorer.data import load_dataset
from market_explorer.design import header
from market_explorer.market_service import calculate
from market_explorer.metrics import ensure_server
from market_explorer.ops_views import global_context, render

st.set_page_config(page_title="BlueCrest Market Explorer", page_icon="📈", layout="wide")
header(st)
# Metrics are useful operationally, but a bind failure must not hide the market data.
try:
    ensure_server(port=int(os.environ.get("MARKET_METRICS_PORT", "9100")))
except (OSError, ValueError, RuntimeError) as exc:
    st.warning(f"Metrics endpoint unavailable: {exc}")
with st.sidebar:
    page = st.radio(
        "Navigation",
        [
            "Markets",
            "Kubernetes",
            "Performance",
            "Investigate",
            "Quality & Evals",
            "Architecture and Runbooks",
        ],
    )
global_context()
# Stop after rendering another page so its controls do not trigger the market workflow.
if page == "Quality & Evals":
    from market_explorer.quality import render as render_quality

    render_quality()
    st.stop()
if page != "Markets":
    render(page)
    st.stop()
try:
    # Reload and hash actual bytes on each rerun: never serve an unnoticed old file.
    snapshot = load_dataset()
except (OSError, ValueError, RuntimeError) as exc:
    st.error(f"Required dataset is invalid: {exc}")
    st.stop()
info = describe(snapshot)
frame = snapshot.frame
with st.sidebar:
    st.header("Explore the market")
    symbols = st.multiselect("Instruments", info["symbols"], default=info["symbols"])
    dates = st.date_input(
        "Observation window",
        value=(frame.date.min().date(), frame.date.max().date()),
        min_value=frame.date.min().date(),
        max_value=frame.date.max().date(),
    )
    window = st.slider("Moving average (observations)", 1, 60, 20)
    st.caption(f"Selected moving average: {window} observations")
    st.caption(f"Prices in {info['currency']} currency units. Daily fictional observations.")
if not symbols or len(dates) != 2:
    st.info("Choose at least one instrument and a complete date range.")
    st.stop()
start, end = (str(date) for date in dates)
selection = frame[frame.symbol.isin(symbols) & frame.date.between(start, end)]
if selection.empty:
    st.warning("There are no observations in this window.")
    st.stop()
market, provenance, agent = st.tabs(
    ["Market dashboard", "Data quality & provenance", "Ask about this dataset"]
)
with market:
    for symbol in symbols:
        try:
            # The shared service keeps dashboard numbers consistent with tool evidence.
            result = calculate(snapshot, symbol, start, end)
        except ValueError as exc:
            st.warning(f"{symbol}: {exc}")
            continue
        st.subheader(symbol)
        columns = st.columns(3)
        for column, metric in zip(columns, METRICS, strict=True):
            value = result["metrics"][metric]["value"]
            column.metric(
                metric.replace("_", " ").title(),
                "Unavailable" if value is None else f"{value:.2f}%",
            )
        st.caption(
            f"{result['observation_count']} observations · {result['start']} to {result['end']} · Volatility: sample standard deviation, √252 annualisation"
        )
    try:
        prices_figure = price_chart(selection, False, window)
        normalised_figure = price_chart(selection, True, window)
    except ValueError as exc:
        st.warning(f"Charts unavailable: {exc}")
    else:
        st.plotly_chart(prices_figure, width="stretch", key="prices")
        st.subheader("Normalised comparison")
        st.plotly_chart(normalised_figure, width="stretch", key="normalised")
    st.caption(
        "Each instrument starts at 100 on its first available selected observation. Price changes exclude dividends. No missing-price filling."
    )
    st.dataframe(selection, hide_index=True, width="stretch")
    st.download_button(
        "Download selected CSV",
        selection.to_csv(index=False).encode(),
        "selected-market-data.csv",
        "text/csv",
        # The bytes already reflect the current filters. Downloading must not
        # race a tab click by starting another server rerun.
        on_click="ignore",
    )
with provenance:
    st.success(
        "CSV schema, finite positive prices, dates, unique instrument/date pairs, non-negative integer volumes and currency consistency validated."
    )
    st.json(info)
    st.caption(
        f"Dataset loaded at {snapshot.loaded_at} · Historical session dates; no replay clock or expected-update freshness policy."
    )
    st.caption(
        "Dataset ID is SHA-256 of the CSV bytes. Data sorted by symbol then observation date. Source: deterministic fictional generation, seed 20261217. All calculations use only the selected window."
    )
with agent:
    st.caption(
        "Live OpenAI model — separate API billing applies."
        if os.environ.get("MARKET_AGENT_MODE") == "live"
        else "Scripted demonstration — no LLM used."
    )
    with st.form("investigate"):
        question = st.text_area("Question", "Compare the selected instruments", max_chars=1000)
        submit = st.form_submit_button("Investigate")
    # Bind a saved answer to source bytes and filters, not just the visible instrument.
    state_key = json.dumps([snapshot.dataset_id, symbols, start, end])
    if submit:
        # This form submission is the only path that starts an investigation.
        # A failed replacement must not display an earlier success as this answer.
        st.session_state.pop("answer", None)
        from market_explorer.agent import investigate

        try:
            with st.spinner("Collecting validated evidence…"):
                answer = asyncio.run(investigate(question, snapshot, symbols, start, end))
            st.session_state["answer"] = (state_key, answer)
        except Exception:  # noqa: BLE001 - isolate optional provider failures from dashboard
            st.error(
                "Investigation failed: Provider unavailable or request rejected; raw diagnostics withheld."
            )
    saved = st.session_state.get("answer")
    if saved and saved[0] == state_key:
        answer = saved[1]
        from market_explorer.quality import render_runtime_provenance

        render_runtime_provenance(answer)
        st.write(answer.get("explanation", ""))
        st.caption(f"Mode: {answer.get('mode')} · Status: {answer.get('status')}")
        st.subheader("Validated evidence")
        st.json(answer.get("evidence", []))
        with st.expander("Execution trace (no hidden model reasoning)"):
            st.json(answer.get("trace", []))
    elif saved:
        st.info("Filters or dataset changed. Submit again for evidence matching this selection.")
