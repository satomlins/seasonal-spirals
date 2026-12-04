"""
Core seasonal spiral visualisation.

Layout
------
* **Angular**  - one full revolution = one calendar year, divided into 53
  weekly arc segments (~6.8° each).
* **Radial**  - 7 day-of-week sub-bands form 7 continuous spiral arms that
  coil outward together.  The radius increases linearly with each week,
  creating a true Archimedean spiral with no discrete year boundaries.
  Oldest data sits at the centre; most recent at the outside.

Each tile is one *week × day-of-week* cell rendered as a ``Wedge`` patch.
"""

from __future__ import annotations

from typing import Callable, Optional, Union

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from matplotlib.collections import PatchCollection

from seasonal_spirals._colourmap import make_wikispiral_mpl_cmap
from seasonal_spirals._core import (
    Layout,
    colourbar_ticks,
    month_labels,
    outer_radius,
    prepare,
    tile_arrays,
    year_label_text,
    year_labels,
)


class SeasonalSpiral:
    """
    Visualise time series data as a seasonal spiral chart.

    Parameters
    ----------
    data : pd.Series
        Time series with a DatetimeIndex.  Daily frequency recommended.
        NaN and infinite values are dropped (a warning is raised for
        infinite values).  Several rows on one calendar day are combined
        with ``agg``; data with gaps of more than a day raises a warning.
    cmap : str or Colormap, optional
        Colourmap.  Leave unset for the WikiSpiral hybrid linear-log scheme.
        Passing one switches to a plain linear colour scale.
    inner_radius : float, optional
        Inner hole radius.  Default ``0.1``.
    ring_width : float, optional
        Radial growth per full revolution (one year).  Default ``1.0``.
    start_month : int, optional
        Month at 12 o'clock.  Default ``1`` (January).
    title : str, optional
        Figure title.
    vmin, vmax : float, optional
        Colour-scale limits.
    week_gap : float, optional
        Fraction of each weekly slot left as angular gap.  Default ``0.06``.
    year_gap : float, optional
        Extra radial space inserted between year boundaries.  Default ``0.15``.
    max_years : int, optional
        Keep only the most recent *max_years* spiral years; older data is
        dropped silently.  Default ``9``.  ``None`` keeps everything.
    cutoff : float, optional
        Linear-to-log threshold of the hybrid scheme.  Ignored with ``cmap``.
    cutoff_fn : callable, optional
        Function ``(values: np.ndarray) -> float`` that computes the colour
        scale cutoff from the raw data array.  Defaults to the Tukey IQR fence
        (``Q3 + 1.5 * IQR``).  Use this to swap in a different outlier
        detection rule without touching the rest of the colour scheme.
        The result is clamped to ``[vmin + 5%, vmax - 5%]`` automatically.
    agg : str or callable, optional
        How to combine several rows that fall on one calendar day (any pandas
        aggregation name or callable).  Default ``"mean"``; use ``"sum"``
        for counts.

    Attributes
    ----------
    cutoff : float or None
        The cutoff in use, or ``None`` when ``cmap`` was given.
    """

    def __init__(
        self,
        data: pd.Series,
        cmap: Union[str, mcolors.Colormap, None] = None,
        inner_radius: float = 0.1,
        ring_width: float = 1.0,
        start_month: int = 1,
        title: Optional[str] = None,
        vmin: Optional[float] = None,
        vmax: Optional[float] = None,
        week_gap: float = 0.06,
        year_gap: float = 0.15,
        max_years: int = 9,
        cutoff: Optional[float] = None,
        cutoff_fn: Optional[Callable[[np.ndarray], float]] = None,
        agg: Union[str, Callable] = "mean",
    ) -> None:
        self._prep = prepare(
            data,
            start_month=start_month,
            max_years=max_years,
            vmin=vmin,
            vmax=vmax,
            hybrid=cmap is None,
            cutoff=cutoff,
            cutoff_fn=cutoff_fn,
            agg=agg,
        )
        self.data = self._prep.data
        self.vmin = self._prep.vmin
        self.vmax = self._prep.vmax
        self.cutoff = self._prep.cutoff

        self.layout = Layout(inner_radius, ring_width, week_gap, year_gap)
        self.start_month = start_month
        self.title = title
        self.inner_radius = inner_radius
        self.ring_width = ring_width
        self.week_gap = week_gap
        self.year_gap = year_gap

        if cmap is None:
            # Default: WikiSpiral hybrid. Tile colours are pre-normalised to [0, 1].
            self.cmap = make_wikispiral_mpl_cmap()
            self.norm: mcolors.Normalize = mcolors.Normalize(vmin=0.0, vmax=1.0)
        else:
            self.cmap = plt.get_cmap(cmap) if isinstance(cmap, str) else cmap
            self.norm = mcolors.Normalize(vmin=self.vmin, vmax=self.vmax)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_mpl_angle(theta_rad):
        """Clockwise-from-North (rad) → matplotlib CCW-from-East (deg)."""
        return 90.0 - np.degrees(theta_rad)

    @staticmethod
    def _polar_to_xy(r: float, theta_rad: float) -> tuple[float, float]:
        """Clockwise-from-North polar → Cartesian."""
        return r * np.sin(theta_rad), r * np.cos(theta_rad)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def plot(
        self,
        ax: Optional[plt.Axes] = None,
        figsize: tuple[float, float] = (9, 9),
        show_month_labels: bool = True,
        show_year_labels: bool = True,
        month_label_size: float = 9.0,
        year_label_size: float = 7.5,
        colourbar: bool = False,
        colourbar_label: Optional[str] = None,
        dark_mode: bool = False,
    ) -> tuple[plt.Figure, plt.Axes]:
        """Render the seasonal spiral."""
        _bg = "#0f1117" if dark_mode else "white"
        _label_color = "#e6edf3" if dark_mode else "#444444"
        _year_color = "#e6edf3" if dark_mode else "black"

        if ax is None:
            fig, ax = plt.subplots(figsize=figsize)
        else:
            fig = ax.figure

        if dark_mode:
            fig.patch.set_facecolor(_bg)
            ax.set_facecolor(_bg)

        ax.set_aspect("equal")
        ax.axis("off")

        prep = self._prep
        tiles = tile_arrays(prep, self.layout)

        # One Wedge per tile; one colourmap call for all of them.
        theta1 = self._to_mpl_angle(tiles.arc_start + tiles.arc_width)
        theta2 = self._to_mpl_angle(tiles.arc_start)
        patches = [
            mpatches.Wedge((0.0, 0.0), r=ro, theta1=t1, theta2=t2, width=ro - ri)
            for ri, ro, t1, t2 in zip(tiles.r_inner, tiles.r_outer, theta1, theta2)
        ]
        collection = PatchCollection(patches, linewidth=0, antialiased=True)
        collection.set_facecolors(self.cmap(tiles.colour))
        ax.add_collection(collection)

        outer_r = outer_radius(prep, self.layout)

        # Month labels
        if show_month_labels:
            max_label_r = 0.0
            for angle, abbrev, week_num, r_label in month_labels(prep, self.layout):
                max_label_r = max(max_label_r, r_label)

                angle_deg = np.degrees(angle)
                rotation = (-angle_deg) % 360
                if rotation > 180:
                    rotation -= 360
                if rotation > 90:
                    rotation -= 180
                elif rotation < -90:
                    rotation += 180

                x, y = self._polar_to_xy(r_label, angle)
                ax.text(
                    x, y, abbrev,
                    ha="center", va="center",
                    fontsize=month_label_size, color=_label_color,
                    rotation=rotation, rotation_mode="anchor",
                )

        # Year labels
        if show_year_labels:
            label_theta = np.deg2rad(4)
            years, radii = year_labels(prep, self.layout)
            for sy, r_c in zip(years, radii):
                x, y = self._polar_to_xy(r_c, label_theta)
                ax.text(
                    x, y, year_label_text(sy, prep.start_month),
                    ha="left", va="center",
                    fontsize=year_label_size,
                    color=_year_color, fontweight="bold", zorder=5,
                )

        # Axis limits
        lim = (max_label_r if show_month_labels else outer_r) + 0.3
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)

        if self.title:
            fig.suptitle(self.title, fontsize=13, y=0.98, color=_year_color)

        if colourbar:
            sm = plt.cm.ScalarMappable(norm=self.norm, cmap=self.cmap)
            sm.set_array([])
            cbar = fig.colorbar(sm, ax=ax, shrink=0.5, pad=0.05, aspect=25)
            if self.cutoff is not None:
                # The bar runs over normalised positions; label them with data values.
                positions, labels = colourbar_ticks(prep)
                cbar.set_ticks(positions)
                cbar.set_ticklabels(labels)
            if colourbar_label:
                cbar.set_label(colourbar_label)
            if dark_mode:
                cbar.ax.tick_params(colors=_label_color)
                cbar.outline.set_edgecolor(_label_color)
                cbar.ax.yaxis.label.set_color(_label_color)

        fig.tight_layout()
        return fig, ax


def plot_spiral_static(
    data: pd.Series,
    *,
    cmap: Union[str, mcolors.Colormap, None] = None,
    inner_radius: float = 0.1,
    ring_width: float = 1.0,
    start_month: int = 1,
    title: Optional[str] = None,
    vmin: Optional[float] = None,
    vmax: Optional[float] = None,
    week_gap: float = 0.06,
    year_gap: float = 0.15,
    max_years: int = 9,
    cutoff: Optional[float] = None,
    cutoff_fn: Optional[Callable[[np.ndarray], float]] = None,
    agg: Union[str, Callable] = "mean",
    figsize: tuple[float, float] = (9, 9),
    show_month_labels: bool = True,
    show_year_labels: bool = True,
    colourbar: bool = False,
    colourbar_label: Optional[str] = None,
    dark_mode: bool = False,
) -> tuple[plt.Figure, plt.Axes]:
    """Create a seasonal spiral chart in a single call."""
    spiral = SeasonalSpiral(
        data,
        cmap=cmap,
        inner_radius=inner_radius,
        ring_width=ring_width,
        start_month=start_month,
        title=title,
        vmin=vmin,
        vmax=vmax,
        week_gap=week_gap,
        year_gap=year_gap,
        max_years=max_years,
        cutoff=cutoff,
        cutoff_fn=cutoff_fn,
        agg=agg,
    )
    return spiral.plot(
        figsize=figsize,
        show_month_labels=show_month_labels,
        show_year_labels=show_year_labels,
        colourbar=colourbar,
        colourbar_label=colourbar_label,
        dark_mode=dark_mode,
    )
