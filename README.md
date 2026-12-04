# seasonal-spirals

[![PyPI](https://img.shields.io/pypi/v/seasonal-spirals)](https://pypi.org/project/seasonal-spirals/)

Turn any daily time series into a seasonal spiral chart.

![Six Nations Championship Wikipedia pageviews spiral](https://raw.githubusercontent.com/satomlins/seasonal-spirals/main/assets/spiral_six_nations.png)

Each ring is one year. The angle is the time of year. The colour is the value. If your data has a seasonal pattern, it jumps out immediately. You can see it coiling around year after year.

The design comes from Yuri Vishnevsky's [Seasonal spirals](https://observablehq.com/@yurivish/seasonal-spirals) notebook on Observable. The colour palette was sampled from the legend on [Wikipulse](https://wikipulse.toolforge.org/), which draws the same kind of chart for Wikipedia pageviews.

## Installation

```bash
uv add seasonal-spirals        # or: pip install seasonal-spirals
```

Optional extras:

```bash
pip install "seasonal-spirals[matplotlib]"   # static charts with plot_spiral_static
pip install "seasonal-spirals[export]"       # PNG/SVG export with fig.write_image
```

`fig.write_image` uses [kaleido](https://github.com/plotly/Kaleido), which also needs Chrome or Chromium installed on the machine. Interactive figures and `fig.write_html` need neither extra.

## Quick start

```python
from seasonal_spirals import plot_spiral

fig = plot_spiral(data, title="My data")
fig.show()          # interactive in a notebook
fig.write_html("spiral.html")   # standalone HTML file
fig.write_image("spiral.png")   # static image (needs the [export] extra and Chrome)
```

### Fetch Wikipedia pageview data

The library includes a fetcher for Wikipedia traffic (no API key needed):

```python
from seasonal_spirals import fetch_pageviews, plot_spiral

data = fetch_pageviews("Influenza", start="2015-01-01", end="2023-12-31")
fig = plot_spiral(data, title="Influenza Wikipedia pageviews")
fig.show()
```

### Static charts with matplotlib

If you want a static output for saving or publication:

Needs the `[matplotlib]` extra (see Installation).

```python
from seasonal_spirals import plot_spiral_static

fig, ax = plot_spiral_static(data, title="My data", cmap="plasma")
fig.savefig("spiral.png", dpi=150, bbox_inches="tight")
```

## API

### `plot_spiral(data, **kwargs)`

Returns a Plotly `Figure` with hover tooltips. Call `.show()`, `.write_html()`, or `.write_image()` on it.

| Parameter | Default | Description |
|---|---|---|
| `colorscale` | auto | Plotly colorscale (string or list). Leave unset to use the default hybrid colour scheme; set it for a plain linear scale |
| `inner_radius` | `0.1` | Size of the centre hole |
| `ring_width` | `1.0` | Radial growth per year |
| `start_month` | `1` | Month at 12 o'clock (1 = January). Any other value labels the rings as seasons, such as 2021/22 |
| `vmin`, `vmax` | auto | Colour scale limits |
| `height`, `width` | `700` | Figure dimensions in pixels |
| `colourbar` | `False` | Draw a colourbar beside the spiral, labelled in data values |
| `colourbar_label` | `None` | Title of the colourbar (needs `colourbar=True`) |
| `dark_mode` | `False` | Dark background with light labels |
| `max_years` | `9` | Keep only the most recent N spiral years. Older data is dropped silently; pass `None` to keep everything |
| `agg` | `"mean"` | How to combine several rows on one calendar day: any pandas aggregation name or callable. Use `"sum"` for counts |
| `cutoff` | auto | Override the cutoff directly with a known value |
| `cutoff_fn` | auto | Custom cutoff rule as a callable (see below) |

### `plot_spiral_static(data, **kwargs)` (requires `[matplotlib]`)

Returns a `(fig, ax)` tuple.

| Parameter | Default | Description |
|---|---|---|
| `cmap` | auto | Matplotlib colourmap. Leave unset to use the default hybrid colour scheme; set it for a plain linear scale |
| `inner_radius` | `0.1` | Size of the centre hole |
| `ring_width` | `1.0` | Radial growth per year |
| `start_month` | `1` | Month at 12 o'clock. Any other value labels the rings as seasons, such as 2021/22 |
| `vmin`, `vmax` | auto | Colour scale limits |
| `show_month_labels` | `True` | Show month names around the edge |
| `show_year_labels` | `True` | Show year numbers in the spiral |
| `colourbar` | `False` | Draw a colourbar labelled in data values (with `cmap`, matplotlib's normal ticks) |
| `colourbar_label` | `None` | Title of the colourbar |
| `dark_mode` | `False` | Dark background with light labels |
| `max_years` | `9` | Keep only the most recent N spiral years. Older data is dropped silently; pass `None` to keep everything |
| `agg` | `"mean"` | How to combine several rows on one calendar day: any pandas aggregation name or callable. Use `"sum"` for counts |
| `cutoff` | auto | Override the cutoff directly with a known value |
| `cutoff_fn` | auto | Custom cutoff rule as a callable (see below) |

### Your data

The chart expects one value per day. NaN values are dropped. Infinite values are dropped with a warning. Rows that share a calendar day (hourly data, repeated dates) are combined with `agg`, with a warning saying how many. If the median gap between dates is over a day (weekly or monthly data), a warning says tiles will be sparse; the data is not resampled. A timezone on the index is ignored.

The hybrid colour scheme also works for negative and zero-crossing data. Constant data is drawn in a single colour.

### `SeasonalSpiral(data, **kwargs)` (requires `[matplotlib]`)

Lower-level class if you want more control. Call `.plot()` to render.

### `fetch_pageviews(article, start, end)`

Fetches daily Wikipedia pageview counts for one article. Returns a `pd.Series` with a `DatetimeIndex`.

### `fetch_multiple(articles, start, end)`

Same, but for a list of articles. Returns a `dict` of `pd.Series`.

## Colour scheme and the cutoff

The default colour scheme uses a hybrid linear-log scale. The data range is split at a threshold called the **cutoff**:

- **Below the cutoff** (ordinary days): linear scale, light green to dark navy. This is where most days sit, and the linear mapping preserves the relative differences between them.
- **Above the cutoff** (extraordinary spikes): log scale, deep blue through magenta to coral red. The log mapping spreads out the spikes so they don't all collapse to the same colour.

Both halves get equal visual weight regardless of where the cutoff falls numerically, so the choice of cutoff controls how much of the colour range is "spent" on ordinary variation versus spikes.

### Default cutoff: Tukey IQR fence

The cutoff is computed automatically using the **Tukey IQR fence**:

```
cutoff = Q3 + 1.5 * IQR
```

This is the same rule used by standard boxplots to identify outliers. Its key property is robustness: a handful of extreme spike days have no effect on Q1, Q3, or the IQR, so the cutoff stays anchored to the bulk of the distribution regardless of how wild the outliers are.

### Overriding the cutoff

If the default does not suit your data, there are two escape hatches:

```python
# Supply a known value directly
plot_spiral(data, cutoff=50_000)

# Supply a custom rule as a callable that receives the raw value array
plot_spiral(data, cutoff_fn=lambda v: np.percentile(v, 90))
```

The `cutoff_fn` receives a 1-D NumPy array of all finite values in the data slice and must return a single float. The result is automatically clamped so that both colour segments always have some extent.

Some ready-to-use alternatives:

```python
import numpy as np

# Hampel identifier (very robust, good when outliers are extreme but rare)
def mad_cutoff(values):
    median = np.median(values)
    mad = np.median(np.abs(values - median))
    return median + 3 * 1.4826 * mad

fig = plot_spiral(data, cutoff_fn=mad_cutoff)

# Log-normal fit (appropriate for web traffic and count data)
def lognormal_cutoff(values):
    log_v = np.log(np.maximum(values, 1.0))
    return float(np.exp(np.mean(log_v) + 2 * np.std(log_v)))

fig = plot_spiral(data, cutoff_fn=lognormal_cutoff)

# Fixed percentile (simple, predictable: top 5% of days always get spike colours)
fig = plot_spiral(data, cutoff_fn=lambda v: np.percentile(v, 95))
```

Pass `cmap` / `colorscale` to use a completely different colour scheme: a plain linear scale that bypasses the cutoff logic entirely (`SeasonalSpiral.cutoff` is then `None`). There is no `log_scale` option; the upper half of the hybrid scheme is already logarithmic.

## Licence

MIT
