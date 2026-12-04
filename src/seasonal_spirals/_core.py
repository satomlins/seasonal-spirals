"""
Backend-independent logic shared by the Plotly and Matplotlib backends.

``prepare`` validates and cleans the input and builds the colour norm.
``tile_arrays`` turns the cleaned series into numpy arrays (one entry per
tile), ``year_labels`` and ``month_labels`` give the label positions, and
``colourbar_ticks`` gives data-value tick labels for the colourbar.  Both
backends only draw what these functions return.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Callable, Optional, Union

import numpy as np
import pandas as pd

from seasonal_spirals._colourmap import HybridNorm, auto_cutoff
from seasonal_spirals._geometry import (
    DAYS_PER_WEEK,
    N_WEEKS,
    month_label_positions,
    tile_geometry_arrays,
)

# Colourbar ticks closer together than this (fraction of the bar) are dropped.
MIN_TICK_GAP = 0.06

# Where constant data lands on a plain linear colour scale (hybrid scheme: 0.25).
_LINEAR_CONSTANT_VALUE = 0.5

_EPOCH_WEEKDAY = 3  # 1970-01-01 was a Thursday (Monday = 0)


# ----------------------------------------------------------------------
# Year arithmetic (vectorised)
# ----------------------------------------------------------------------

def spiral_years(index: pd.DatetimeIndex, start_month: int) -> np.ndarray:
    """Spiral year of every date in *index* (see ``_geometry.spiral_year``)."""
    return index.year.to_numpy() - (index.month.to_numpy() < start_month)


def _year_start_days(years: np.ndarray, start_month: int) -> np.ndarray:
    """First day of each spiral year, as whole days since 1970-01-01."""
    start = (years - 1970).astype("datetime64[Y]").astype("datetime64[M]")
    start = start + (start_month - 1)
    return start.astype("datetime64[D]").astype("int64")


def trim_to_max_years(
    data: pd.Series,
    start_month: int,
    max_years: Optional[int],
) -> pd.Series:
    """Return *data* trimmed to the most recent *max_years* spiral years.

    If the data spans fewer than *max_years* years, it is returned unchanged.
    """
    if max_years is None or max_years <= 0:
        return data
    years = spiral_years(data.index, start_month)
    keep_from = np.unique(years)[-max_years:][0]
    return data[years >= keep_from]


# ----------------------------------------------------------------------
# Layout and prepared data
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class Layout:
    """Spiral geometry parameters shared by every tile and label."""

    inner_radius: float = 0.1
    ring_width: float = 1.0
    week_gap: float = 0.06
    year_gap: float = 0.15

    @property
    def week_increment(self) -> float:
        return (self.ring_width + self.year_gap) / N_WEEKS

    @property
    def day_band(self) -> float:
        return self.ring_width / DAYS_PER_WEEK


@dataclass(frozen=True)
class Prepared:
    """Cleaned series plus everything needed to colour and place its tiles."""

    data: pd.Series
    start_month: int
    years: np.ndarray            # spiral year of every row
    vmin: float
    vmax: float
    cutoff: Optional[float]      # None unless the hybrid scheme is in use
    hybrid: Optional[HybridNorm]
    is_integer: bool             # every value is a whole number

    @property
    def min_year(self) -> int:
        return int(self.years.min())

    @property
    def max_year(self) -> int:
        return int(self.years.max())

    @property
    def n_years(self) -> int:
        """Number of rings drawn (a year with no data still takes a ring)."""
        return self.max_year - self.min_year + 1

    def normalise(self, values) -> np.ndarray:
        """Map data values to colour positions in [0, 1]."""
        vals = np.asarray(values, dtype=float)
        if self.hybrid is not None:
            return self.hybrid(vals)
        if self.vmax <= self.vmin:
            return np.full_like(vals, _LINEAR_CONSTANT_VALUE)
        return np.clip((vals - self.vmin) / (self.vmax - self.vmin), 0.0, 1.0)


def prepare(
    data: pd.Series,
    *,
    start_month: int = 1,
    max_years: Optional[int] = 9,
    vmin: Optional[float] = None,
    vmax: Optional[float] = None,
    hybrid: bool = True,
    cutoff: Optional[float] = None,
    cutoff_fn: Optional[Callable[[np.ndarray], float]] = None,
    agg: Union[str, Callable] = "mean",
) -> Prepared:
    """Validate and clean *data* and build the colour norm.

    Steps: validate, drop NaN and infinite values, strip the timezone, reduce
    to one value per calendar day (``agg``), warn about non-daily data, keep
    the most recent *max_years* spiral years, then choose vmin, vmax and the
    cutoff.  With ``hybrid=False`` there is no cutoff and colours are linear.
    """
    if not isinstance(data.index, pd.DatetimeIndex):
        raise TypeError("data must have a pandas DatetimeIndex")
    if not (1 <= start_month <= 12):
        raise ValueError("start_month must be between 1 and 12")
    try:
        is_numeric = np.issubdtype(data.dtype, np.number)
    except TypeError:
        is_numeric = False
    if not is_numeric:
        raise TypeError("data must contain numeric values")

    data = data.dropna()
    infinite = np.isinf(data.to_numpy(dtype=float))
    if infinite.any():
        warnings.warn(
            f"Dropped {int(infinite.sum())} infinite value(s) from the data.",
            UserWarning,
            stacklevel=3,
        )
        data = data[~infinite]
    if len(data) == 0:
        raise ValueError("data is empty (or all NaN)")

    data = data.sort_index()
    index = data.index
    if index.tz is not None:
        index = index.tz_localize(None)  # daily data: the timezone is irrelevant
    data = pd.Series(data.to_numpy(), index=index.normalize(), name=data.name)

    n_rows = len(data)
    if data.index.has_duplicates:
        data = data.groupby(level=0).agg(agg).dropna()
        warnings.warn(
            f"Combined {n_rows} rows into {len(data)} days with agg={agg!r} "
            "(several rows share a calendar day). Use agg='sum' for counts.",
            UserWarning,
            stacklevel=3,
        )
        if len(data) == 0:
            raise ValueError("data is empty (or all NaN)")

    if len(data) > 1:
        gaps = np.diff(data.index.to_numpy()) / np.timedelta64(1, "D")
        if np.median(gaps) > 1:
            warnings.warn(
                "The median gap between dates is more than one day. The chart "
                "expects daily data, so tiles will be sparse.",
                UserWarning,
                stacklevel=3,
            )

    data = trim_to_max_years(data, start_month, max_years)
    years = spiral_years(data.index, start_month)

    vals = data.to_numpy(dtype=float)
    vmin_ = float(vmin) if vmin is not None else float(vals.min())
    vmax_ = float(vmax) if vmax is not None else float(vals.max())

    cutoff_ = None
    norm = None
    if hybrid:
        if cutoff is not None:
            cutoff_ = float(cutoff)
        elif cutoff_fn is not None:
            eps = (vmax_ - vmin_) * 0.05
            cutoff_ = float(np.clip(float(cutoff_fn(vals)), vmin_ + eps, vmax_ - eps))
        else:
            cutoff_ = auto_cutoff(vals, vmin_, vmax_)
        norm = HybridNorm(vmin_, vmax_, cutoff_)

    return Prepared(
        data=data,
        start_month=start_month,
        years=years,
        vmin=vmin_,
        vmax=vmax_,
        cutoff=cutoff_,
        hybrid=norm,
        is_integer=bool(np.all(vals == np.floor(vals))),
    )


# ----------------------------------------------------------------------
# Tiles and labels
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class Tiles:
    """One entry per data point; angles in radians, clockwise from North."""

    arc_start: np.ndarray
    arc_width: np.ndarray
    r_inner: np.ndarray
    r_outer: np.ndarray
    colour: np.ndarray           # normalised to [0, 1]


def tile_arrays(prep: Prepared, layout: Layout) -> Tiles:
    """Geometry and normalised colour of every tile, as numpy arrays."""
    days = prep.data.index.to_numpy().astype("datetime64[D]").astype("int64")
    start_days = _year_start_days(prep.years, prep.start_month)
    arc_start, arc_width, r_inner, r_outer = tile_geometry_arrays(
        day_offset=days - start_days,
        year_idx=prep.years - prep.min_year,
        weekday=(days + _EPOCH_WEEKDAY) % DAYS_PER_WEEK,
        inner_radius=layout.inner_radius,
        ring_width=layout.ring_width,
        week_gap=layout.week_gap,
        year_gap=layout.year_gap,
        year_start_weekday=(start_days + _EPOCH_WEEKDAY) % DAYS_PER_WEEK,
    )
    return Tiles(
        arc_start=arc_start,
        arc_width=arc_width,
        r_inner=r_inner,
        r_outer=r_outer,
        colour=prep.normalise(prep.data.to_numpy(dtype=float)),
    )


def outer_radius(prep: Prepared, layout: Layout) -> float:
    """Outer edge of the outermost tile band."""
    return (layout.inner_radius
            + prep.n_years * N_WEEKS * layout.week_increment
            + 6 * layout.day_band)


def year_labels(prep: Prepared, layout: Layout) -> tuple[np.ndarray, np.ndarray]:
    """Spiral years drawn and the radius at which each year's label sits."""
    labelled = np.unique(prep.years)
    year_idx = labelled - prep.min_year
    radii = (layout.inner_radius
             + (year_idx * N_WEEKS + N_WEEKS // 2) * layout.week_increment
             + 3 * layout.day_band)
    return labelled, radii


def year_label_text(year: int, start_month: int) -> str:
    """Label for a spiral year: ``"2021"`` for a January start, else ``"2021/22"``.

    A spiral year that starts in *start_month* of *year* ends in the next
    calendar year, so it is written as a season.  The second part is the
    last two digits of ``year + 1`` (``1999/00``, ``2099/00``).
    """
    year = int(year)
    if start_month == 1:
        return str(year)
    return f"{year}/{(year + 1) % 100:02d}"


def month_labels(prep: Prepared, layout: Layout) -> list[tuple[float, str, int, float]]:
    """Month label ``(angle_rad, ABBREV, week_num, radius)`` for the latest year."""
    last_sy = prep.max_year
    last_ys = pd.Timestamp(year=last_sy, month=prep.start_month, day=1)
    last_day_offset = (prep.data.index[-1] - last_ys).days
    return month_label_positions(
        last_sy, last_ys, prep.start_month,
        layout.inner_radius, layout.ring_width, layout.year_gap,
        last_sy - prep.min_year, last_day_offset,
        year_start_weekday=last_ys.weekday(),
    )


# ----------------------------------------------------------------------
# Colourbar ticks
# ----------------------------------------------------------------------

def format_value(v: float, k_from: float = 1e4) -> str:
    """Compact label: 1,200 / 15k / 2.3M (up to 3 significant figures).

    *k_from* is where the "k" suffix starts; colourbar labels lower it to
    1,000 when the bar also shows 10k or more, so one bar never mixes
    "6,000" with "10k".
    """
    if v == 0:
        return "0"
    a = abs(v)
    for threshold, divisor, suffix in ((1e9, 1e9, "B"), (1e6, 1e6, "M"), (k_from, 1e3, "k")):
        if a >= threshold:
            return f"{v / divisor:.3g}{suffix}"
    if a >= 1000:
        return f"{v:,.0f}"
    return f"{v:.3g}"


def _nice_linear(lo: float, hi: float, n: int, integer: bool) -> list[float]:
    """Round values (steps of 1, 2, 2.5, 5 x 10^k) in [lo, hi], about *n* of them."""
    if hi <= lo:
        return []
    raw = (hi - lo) / n
    base = 10.0 ** np.floor(np.log10(raw))
    for m in ((1, 2, 5, 10) if integer else (1, 2, 2.5, 5, 10)):
        if m * base >= raw:
            break
    step = max(m * base, 1.0) if integer else m * base
    first = np.ceil(lo / step - 1e-9) * step
    count = int(np.floor((hi - first) / step + 1e-9)) + 1
    return [round(float(first + i * step), 12) for i in range(max(count, 0))]


def _nice_log(lo: float, hi: float, integer: bool) -> list[float]:
    """1-2-5 values in (lo, hi]; with ``lo <= 0`` also zero and negatives."""
    if hi <= lo:
        return []
    mags = [abs(lo), abs(hi)]
    top = int(np.ceil(np.log10(max(mags))))
    bottom = int(np.floor(np.log10(lo))) if lo > 0 else top - 4
    out = [0.0] if lo <= 0 else []
    for k in range(bottom, top + 1):
        for m in (1, 2, 5):
            out += [round(m * 10.0 ** k, 12)]
            if lo <= 0:
                out += [-round(m * 10.0 ** k, 12)]
    return [v for v in out if lo < v <= hi and (not integer or v == round(v))]


def _roundness(v: float) -> int:
    """0 for 1 x 10^k (and 0), 1 for 5, 2 for 2, 3 for anything else."""
    if v == 0:
        return 0
    mantissa = round(abs(v) / 10.0 ** np.floor(np.log10(abs(v))), 6)
    return {1.0: 0, 5.0: 1, 2.0: 2}.get(mantissa, 3)


def colourbar_ticks(prep: Prepared) -> tuple[list[float], list[str]]:
    """Colourbar tick positions (normalised, ascending) and data-value labels.

    On the linear half a few round values between vmin and the cutoff, on the
    log half 1-2-5 values between the cutoff and vmax (round linear values if
    that range holds no 1-2-5 value).  Powers of ten are
    placed first; any tick within ``MIN_TICK_GAP`` of one already placed is
    dropped.  Constant data gets a single tick at its colour position.
    """
    if prep.vmax <= prep.vmin:
        return [float(prep.normalise([prep.vmin])[0])], [format_value(prep.vmin)]

    if prep.cutoff is None:
        values = _nice_linear(prep.vmin, prep.vmax, 5, prep.is_integer)
    else:
        lin_top = min(prep.cutoff, prep.vmax)
        values = _nice_linear(prep.vmin, lin_top, 4, prep.is_integer)
        upper = _nice_log(prep.cutoff, prep.vmax, prep.is_integer)
        if not upper:
            # Narrow log half with no 1-2-5 value in it: use round linear values.
            upper = [v for v in _nice_linear(prep.cutoff, prep.vmax, 2, prep.is_integer)
                     if v > prep.cutoff]
        values += upper

    positions = prep.normalise(values)
    order = sorted(range(len(values)), key=lambda i: (_roundness(values[i]), positions[i]))
    kept: list[int] = []
    for i in order:
        if all(abs(positions[i] - positions[j]) >= MIN_TICK_GAP for j in kept):
            kept.append(i)
    kept.sort(key=lambda i: positions[i])
    k_from = 1e3 if max(abs(values[i]) for i in kept) >= 1e4 else 1e4
    return ([float(positions[i]) for i in kept],
            [format_value(values[i], k_from) for i in kept])
