"""
Shared spiral geometry utilities.

Both the Plotly (interactive.py) and Matplotlib (spiral.py) backends
use identical coordinate math. This module is the single source of truth.

Coordinate convention
---------------------
Angles are in radians, increasing clockwise from North (12 o'clock = 0).
Radial values increase outward from the centre.
"""
from __future__ import annotations

import calendar

import numpy as np
import pandas as pd

# One spiral year is drawn as 53 Monday-to-Sunday week slots.  A 365 or 366
# day year touches at most 53 Monday-aligned weeks, and the only day that can
# land in slot 53 (a Monday, in a 366-day year that starts on a Sunday) wraps
# round to angle 0 on the next ring, where that weekday band is empty.  So no
# two dates ever share a tile.
N_WEEKS: int = 53
DAYS_PER_WEEK: int = 7
SLOT_RAD: float = 2.0 * np.pi / N_WEEKS
MONTH_ABBREVS: list[str] = list(calendar.month_abbr[1:])


def spiral_year(dt: pd.Timestamp, start_month: int) -> int:
    """Return the spiral year for a date, accounting for non-January starts.

    A spiral year begins on the first day of *start_month*.  Dates that fall
    before *start_month* in a calendar year belong to the preceding spiral year.

    Parameters
    ----------
    dt:
        The date to classify.
    start_month:
        Month number (1-12) at which each spiral year begins.

    Examples
    --------
    >>> spiral_year(pd.Timestamp("2022-09-15"), start_month=10)
    2021
    >>> spiral_year(pd.Timestamp("2022-10-01"), start_month=10)
    2022
    >>> spiral_year(pd.Timestamp("2022-06-01"), start_month=1)
    2022
    """
    if start_month == 1 or dt.month >= start_month:
        return dt.year
    return dt.year - 1


def spiral_year_start(sy: int, start_month: int) -> pd.Timestamp:
    """Return the first date of a spiral year.

    Parameters
    ----------
    sy:
        The spiral year number.
    start_month:
        Month number (1-12) at which the year begins.
    """
    return pd.Timestamp(year=sy, month=start_month, day=1)


def tile_geometry(
    day_offset: int,
    year_idx: int,
    weekday: int,
    inner_radius: float,
    ring_width: float,
    week_gap: float,
    year_gap: float,
    year_start_weekday: int = 0,
) -> tuple[float, float, float, float]:
    """Compute the geometry for a single day tile on the spiral.

    Parameters
    ----------
    day_offset:
        Days elapsed since the start of the tile's spiral year.
    year_idx:
        Zero-based index of this spiral year (0 = oldest visible year).
    weekday:
        Day of week, 0 = Monday (innermost band) to 6 = Sunday (outermost).
    inner_radius:
        Radius of the central hole.
    ring_width:
        Radial width of one full spiral revolution (one year).
    week_gap:
        Fraction of each weekly angular slot left as a gap between segments.
    year_gap:
        Extra radial space inserted between year boundaries.
    year_start_weekday:
        Weekday (0=Monday … 6=Sunday) of the first day of this spiral year.
        Used to align arc slots to ISO weeks so that all seven days of the
        same Mon–Sun week share one arc slot and dates increase monotonically
        within each radial sweep.  Default ``0`` (year starts on Monday).

    Returns
    -------
    (arc_start_rad, arc_width_rad, r_inner, r_outer)
        *arc_start_rad* and *arc_width_rad* are in radians, clockwise from
        North.  *r_inner* and *r_outer* are the inner and outer radii of the
        tile's day-of-week band.
    """
    arc_start, arc_width, r_inner, r_outer = tile_geometry_arrays(
        day_offset, year_idx, weekday, inner_radius, ring_width,
        week_gap, year_gap, year_start_weekday,
    )
    return float(arc_start), float(arc_width), float(r_inner), float(r_outer)


def tile_geometry_arrays(
    day_offset,
    year_idx,
    weekday,
    inner_radius: float,
    ring_width: float,
    week_gap: float,
    year_gap: float,
    year_start_weekday=0,
):
    """Vectorised :func:`tile_geometry`: the same formula on numpy arrays.

    All of ``day_offset``, ``year_idx``, ``weekday`` and ``year_start_weekday``
    may be scalars or arrays of one shape.  This is the single implementation;
    :func:`tile_geometry` calls it with scalars.  Returns
    ``(arc_start, arc_width, r_inner, r_outer)``.
    """
    week_increment = (ring_width + year_gap) / N_WEEKS
    day_band = ring_width / DAYS_PER_WEEK

    week_num = (day_offset + year_start_weekday) // DAYS_PER_WEEK
    arc_start = week_num * SLOT_RAD
    arc_width = np.full_like(arc_start, SLOT_RAD * (1.0 - week_gap), dtype=float)

    total_weeks = year_idx * N_WEEKS + week_num
    r_inner = inner_radius + total_weeks * week_increment + weekday * day_band
    r_outer = r_inner + day_band
    return arc_start, arc_width, r_inner, r_outer


def month_label_positions(
    sy: int,
    year_start_ts: pd.Timestamp,
    start_month: int,
    inner_radius: float,
    ring_width: float,
    year_gap: float,
    last_year_idx: int,
    last_day_offset: int,
    year_start_weekday: int = 0,
) -> list[tuple[float, str, int, float]]:
    """Compute label positions for each month in a spiral year.

    Uses actual first-of-month calendar dates so that label angles are
    accurate regardless of *start_month* and irregularities in month length.

    Parameters
    ----------
    sy:
        The spiral year being labelled.
    year_start_ts:
        First date of this spiral year.
    start_month:
        Month number (1-12) at which each spiral year begins.
    inner_radius, ring_width, year_gap:
        Spiral geometry parameters (same as :func:`tile_geometry`).
    last_year_idx:
        Zero-based index of the last (most recent) spiral year visible.
    last_day_offset:
        Days elapsed from the start of the most recent spiral year to the
        last data point.  Used to decide whether each month label sits at
        the outermost ring or one ring inward.
    year_start_weekday:
        Weekday (0=Monday ... 6=Sunday) of the first day of this spiral
        year, for ISO-week alignment matching :func:`tile_geometry`.

    Returns
    -------
    list of (angle_rad, abbrev, week_num, r_label)
        *angle_rad* is clockwise from North.  *abbrev* is the uppercase
        3-letter month name.  *week_num* is the week slot (0-52).
        *r_label* is the radial distance at which to place the label.
    """
    _week_increment = (ring_width + year_gap) / N_WEEKS
    last_week = (last_day_offset + year_start_weekday) // DAYS_PER_WEEK
    results: list[tuple[float, str, int, float]] = []

    for m in range(12):
        month_num = (start_month - 1 + m) % 12 + 1
        cal_year = sy if month_num >= start_month else sy + 1
        ts = pd.Timestamp(year=cal_year, month=month_num, day=1)
        if ts >= year_start_ts + pd.DateOffset(years=1):
            continue

        # Use the 15th of the month as the label anchor (midpoint of the month)
        ts_mid = pd.Timestamp(year=cal_year, month=month_num, day=15)
        day_off = (ts_mid - year_start_ts).days
        week_num = (day_off + year_start_weekday) // DAYS_PER_WEEK
        angle = (day_off + year_start_weekday) / (N_WEEKS * DAYS_PER_WEEK) * 2.0 * np.pi

        if week_num <= last_week + 1:
            outermost_total = last_year_idx * N_WEEKS + week_num
        else:
            outermost_total = max(last_year_idx - 1, 0) * N_WEEKS + week_num
        r_label = inner_radius + outermost_total * _week_increment + ring_width + 0.25

        results.append((angle, MONTH_ABBREVS[month_num - 1].upper(), week_num, r_label))

    return results
