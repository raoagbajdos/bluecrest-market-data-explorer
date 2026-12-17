"""Plotly construction separate from Streamlit state."""

import pandas as pd
import plotly.graph_objects as go

from market_explorer.analytics import moving_average, rebased
from market_explorer.design import CHART_COLOURS, TEXT


def price_chart(frame: pd.DataFrame, normalise: bool, window: int) -> go.Figure:
    figure = go.Figure()
    for index, (symbol, rows) in enumerate(frame.groupby("symbol", sort=True)):
        colour = CHART_COLOURS[index % len(CHART_COLOURS)]
        values = rebased(rows.close) if normalise else rows.close
        figure.add_scatter(
            x=rows.date,
            y=values,
            mode="lines",
            name=str(symbol),
            line={"color": colour},
            hovertemplate="%{x|%d %b %Y}<br>%{y:.2f}<extra>%{fullData.name}</extra>",
        )
        if not normalise and window > 1:
            figure.add_scatter(
                x=rows.date,
                y=moving_average(rows.close, window),
                mode="lines",
                name=f"{symbol} {window}-observation mean",
                line={"dash": "dot", "color": colour},
            )
    figure.update_layout(
        template="plotly_white",
        font={"color": TEXT},
        paper_bgcolor="white",
        plot_bgcolor="white",
        height=430,
        yaxis_title=(
            "Index (first observation = 100)" if normalise else f"Price ({frame.currency.iloc[0]})"
        ),
        xaxis_title="Observation date",
        legend={"orientation": "h"},
        margin={"t": 15, "b": 35},
    )
    return figure
