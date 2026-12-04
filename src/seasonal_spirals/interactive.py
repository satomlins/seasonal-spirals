"""
Interactive seasonal spiral using Plotly.

Provides the same Archimedean spiral layout as the matplotlib version
but with hover tooltips showing date, value, and day of week.
"""

from __future__ import annotations

from typing import Callable, Optional, Union

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from seasonal_spirals._colourmap import WIKISPIRAL_PLOTLY
from seasonal_spirals._core import (
    Layout,
    colourbar_ticks,
    month_labels,
    prepare,
    tile_arrays,
    year_label_text,
    year_labels,
)


def plot_spiral(
    data: pd.Series,
    *,
    colorscale: Union[str, list, None] = None,
    inner_radius: float = 0.1,
    ring_width: float = 1.0,
    start_month: int = 1,
    title: Optional[str] = None,
    vmin: Optional[float] = None,
    vmax: Optional[float] = None,
    week_gap: float = 0.06,
    year_gap: float = 0.15,
    height: int = 700,
    width: int = 700,
    colourbar: bool = False,
    colourbar_label: Optional[str] = None,
    max_years: int = 9,
    cutoff: Optional[float] = None,
    cutoff_fn: Optional[Callable[[np.ndarray], float]] = None,
    agg: Union[str, Callable] = "mean",
    dark_mode: bool = False,
) -> go.Figure:
    """Create an interactive seasonal spiral chart with hover tooltips.

    Leave ``colorscale`` unset for the WikiSpiral hybrid linear-log scheme;
    passing one switches to a plain linear colour scale.  With
    ``colourbar=True`` a colour bar labelled in data values is drawn beside
    the spiral (title from ``colourbar_label``).  Several rows on one calendar
    day are combined with ``agg`` (``"sum"`` suits counts).
    """
    prep = prepare(
        data,
        start_month=start_month,
        max_years=max_years,
        vmin=vmin,
        vmax=vmax,
        hybrid=colorscale is None,
        cutoff=cutoff,
        cutoff_fn=cutoff_fn,
        agg=agg,
    )
    layout = Layout(inner_radius, ring_width, week_gap, year_gap)
    tiles = tile_arrays(prep, layout)
    dates = prep.data.index
    vals = prep.data.to_numpy(dtype=float)

    colourscale = WIKISPIRAL_PLOTLY if colorscale is None else colorscale

    # Hover: date and value travel as customdata; the template formats them.
    # Whole numbers show as integers, otherwise 3 significant figures.
    val_fmt = ",.0f" if prep.is_integer else ",.3g"
    customdata = np.empty((len(vals), 2), dtype=object)
    customdata[:, 0] = dates.strftime("%a %d %b %Y")
    customdata[:, 1] = vals

    marker = dict(
        color=tiles.colour,
        colorscale=colourscale,
        cmin=0.0,
        cmax=1.0,
        showscale=colourbar,
        line=dict(width=0),
    )

    _bg = "#0f1117" if dark_mode else "white"
    _label_color = "#e6edf3" if dark_mode else "#444"
    _year_color = "#e6edf3" if dark_mode else "#999"

    if colourbar:
        positions, labels = colourbar_ticks(prep)
        marker["colorbar"] = dict(
            thickness=12,
            len=0.5,
            x=1.0,
            xanchor="left",
            xpad=10,
            y=0.5,
            yanchor="middle",
            outlinewidth=0,
            tickmode="array",
            tickvals=positions,
            ticktext=labels,
            ticks="outside",
            ticklen=3,
            tickcolor=_label_color,
            tickfont=dict(size=10, color=_label_color),
            title=dict(
                text=colourbar_label or "",
                side="top",
                font=dict(size=11, color=_label_color),
            ),
        )

    fig = go.Figure()

    fig.add_trace(go.Barpolar(
        r=tiles.r_outer - tiles.r_inner,
        base=tiles.r_inner,
        theta=np.degrees(tiles.arc_start) + np.degrees(tiles.arc_width) / 2.0,
        width=np.degrees(tiles.arc_width),
        marker=marker,
        customdata=customdata,
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            f"Value: %{{customdata[1]:{val_fmt}}}"
            "<extra></extra>"
        ),
    ))

    # Per-angle month label positions (calendar-accurate, matching matplotlib)
    label_tuples = month_labels(prep, layout)
    month_label_rs = [r for _, _, _, r in label_tuples]
    month_label_angles = [np.degrees(angle) for angle, _, _, _ in label_tuples]
    month_label_texts = [abbrev for _, abbrev, _, _ in label_tuples]

    r_max = max(month_label_rs) + 0.3

    fig.update_layout(
        polar=dict(
            angularaxis=dict(
                direction="clockwise",
                rotation=90,
                showticklabels=False,
                showgrid=False,
                showline=False,
            ),
            radialaxis=dict(
                visible=False,
                range=[0, r_max],
            ),
            bgcolor=_bg,
        ),
        # Hidden Cartesian axes overlaid on the polar area for label positioning.
        # This avoids the fragile paper-coordinate conversion.
        xaxis=dict(range=[-r_max, r_max], visible=False),
        yaxis=dict(range=[-r_max, r_max], visible=False, scaleanchor="x"),
        showlegend=False,
        title=dict(text=title or "", font=dict(size=14, color=_label_color)),
        height=height,
        width=width,
        margin=dict(l=60, r=60, t=60, b=60),
        paper_bgcolor=_bg,
        plot_bgcolor=_bg,
    )

    # Month labels as annotations in Cartesian coords (tangentially rotated)
    for i in range(len(label_tuples)):
        angle_rad = np.radians(month_label_angles[i])
        x_cart = month_label_rs[i] * np.sin(angle_rad)
        y_cart = month_label_rs[i] * np.cos(angle_rad)

        # Tangential: perpendicular to radial, flipped for readability.
        # Plotly textangle is CW-positive (opposite of matplotlib rotation).
        textangle = month_label_angles[i] % 360
        if textangle > 180:
            textangle -= 360
        if textangle > 90:
            textangle -= 180
        elif textangle < -90:
            textangle += 180

        fig.add_annotation(
            text=month_label_texts[i],
            x=x_cart, y=y_cart,
            xref="x", yref="y",
            showarrow=False,
            font=dict(size=10, color=_label_color),
            textangle=textangle,
        )

    # Year labels - bold grey, positioned just right of Jan
    years, label_rs = year_labels(prep, layout)
    fig.add_trace(go.Scatterpolar(
        r=label_rs,
        theta=[4.0] * len(label_rs),
        mode="text",
        text=[f"<b>{year_label_text(sy, prep.start_month)}</b>" for sy in years],
        textfont=dict(size=8, color=_year_color),
        textposition="middle right",
        hoverinfo="skip",
        showlegend=False,
    ))

    return fig
