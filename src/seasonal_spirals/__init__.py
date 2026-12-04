"""
seasonal-spirals
================

Visualise time series data as seasonal spiral charts.

A seasonal spiral arranges daily data in a clockwise spiral where each
ring represents one year. Colour encodes the data values, making
year-on-year seasonal patterns immediately visible.

Basic usage
-----------
>>> import pandas as pd
>>> import numpy as np
>>> from seasonal_spirals import plot_spiral
>>>
>>> dates = pd.date_range("2018-01-01", "2023-12-31", freq="D")
>>> data = pd.Series(np.random.default_rng(0).uniform(0, 100, len(dates)), index=dates)
>>> fig = plot_spiral(data, title="Six years of daily data")
>>> fig.show()                          # interactive in notebook
>>> fig.write_image("spiral.png")       # static export (needs seasonal-spirals[export])
>>> fig.write_html("spiral.html")       # standalone HTML

Static matplotlib output (requires ``pip install seasonal-spirals[matplotlib]``)
-----------
>>> from seasonal_spirals import plot_spiral_static
>>> fig, ax = plot_spiral_static(data, title="Six years of daily data", cmap="plasma")
>>> fig.savefig("spiral.png", dpi=150, bbox_inches="tight")
"""

from importlib.metadata import PackageNotFoundError, version as _version

try:
    __version__ = _version("seasonal-spirals")
except PackageNotFoundError:
    __version__ = "unknown"

from seasonal_spirals.wikipedia import fetch_pageviews, fetch_multiple
from seasonal_spirals.interactive import plot_spiral

_MATPLOTLIB_NAMES = ("SeasonalSpiral", "plot_spiral_static")


def __getattr__(name: str):
    """Import the matplotlib backend on first use (``SeasonalSpiral`` etc.)."""
    if name not in _MATPLOTLIB_NAMES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    try:
        from seasonal_spirals import spiral
    except ModuleNotFoundError as exc:
        if exc.name is not None and exc.name.startswith("matplotlib"):
            raise ImportError(
                f"{name} requires matplotlib. "
                "Install it with: pip install seasonal-spirals[matplotlib]"
            ) from exc
        raise
    value = getattr(spiral, name)
    globals()[name] = value
    return value


__all__ = [
    "SeasonalSpiral",
    "plot_spiral",
    "plot_spiral_static",
    "fetch_pageviews",
    "fetch_multiple",
]
