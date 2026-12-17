"""Plotly construction separate from Streamlit state."""

import pandas as pd
import plotly.graph_objects as go

from market_explorer.analytics import moving_average, rebased


def price_chart(frame: pd.DataFrame, normalise: bool, window: int) -> go.Figure:
    figure = go.Figure()
    for symbol, rows in frame.groupby("symbol", sort=True):
        values = rebased(rows.close) if normalise else rows.close
        figure.add_scatter(x=rows.date, y=values, mode="lines", name=str(symbol))
        if not normalise and window > 1:
            figure.add_scatter(
                x=rows.date,
                y=moving_average(rows.close, window),
                mode="lines",
                name=f"{symbol} {window}-observation mean",
                line={"dash": "dot"},
            )
    figure.update_layout(
        template="plotly_dark",
        height=430,
        yaxis_title="Index (first observation = 100)" if normalise else "Price (GBP pounds)",
        xaxis_title="Observation date",
        legend={"orientation": "h"},
        margin={"t": 15, "b": 35},
    )
    return figure
