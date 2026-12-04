# Changelog

All notable changes to this project will be documented in this file.

## [0.4.0] - 2026-12-04

### Breaking
- `log_scale` removed from `plot_spiral`, `plot_spiral_static` and `SeasonalSpiral` (passing it raises `TypeError`). It swapped the WikiSpiral scheme for a plain `LogNorm` and `YlGnBu` without warning, and the hybrid scheme already log-compresses the upper half. For a different scheme pass `cmap` / `colorscale`, which gives a plain linear scale.
- `kaleido` is no longer a hard dependency. Install `seasonal-spirals[export]` for `fig.write_image()` (kaleido also needs Chrome).
- Spiral years now have 53 week slots instead of 52 (see Fixed), so every ring is drawn slightly differently: arcs are about 2% narrower and the rings sit about 2% closer together. Colours are unchanged.
- `seasonal_spirals.spiral.SeasonalSpiral.cutoff` is now always present (`None` when `cmap` is given). `trim_to_max_years` moved from `_geometry` to `_core` (both private).

### Fixed
- Year-end overwrite: with 52 slots and a clamp, 1 to 7 days at the end of each year were drawn over the previous week. There are now 53 slots and no clamp. No two dates share a tile (tested for every date 1900 to 2100 and every `start_month`).
- Matplotlib `colourbar=True` now labels ticks with data values (for example 2,000 / 10k / 50k) instead of 0.0 to 1.0. The bar itself is unchanged.
- The hybrid colour scheme no longer collapses for negative or zero-crossing data: when the cutoff is zero or below, the upper half uses `log1p` of the distance above the cutoff. Output for positive data is identical to 0.3.1.
- Constant data (`vmin == vmax`) maps every tile to 0.25 (the middle of the linear half) instead of 0, and the colourbar shows a single tick.
- Year labels stay on the right ring when a whole spiral year has no data.
- `import seasonal_spirals` no longer hides real `ImportError`s from the matplotlib backend. `SeasonalSpiral` and `plot_spiral_static` are imported on first use and only a missing matplotlib gives the install message.

### Added
- `plot_spiral(colourbar=True)`: a colourbar labelled in data values, titled by `colourbar_label`, dark-mode aware. Off by default, so the default figure is unchanged.
- `agg` parameter (default `"mean"`) on `plot_spiral`, `plot_spiral_static` and `SeasonalSpiral`. Several rows on one calendar day (sub-daily or repeated dates) are combined with it, with a `UserWarning` giving the number of rows combined. Use `agg="sum"` for counts.
- `UserWarning` when infinite values are dropped (they were previously passed through), and when the median gap between dates is over a day (weekly or monthly data; the chart expects daily data and is not resampled).
- Year labels read as seasons (`2021/22`) when `start_month` is not 1, on both backends. January starts are unchanged.
- `py.typed` marker, so type checkers use the package's annotations.
- `seasonal_spirals._core`: validation, cleaning, tile arrays, label positions and colourbar ticks, shared by both backends and vectorised with numpy (no per-row Python loop).

### Changed
- Plotly hover uses `customdata` and a `hovertemplate` (same visible text) instead of one prebuilt string per tile. The 9-year HTML file shrinks from 567 KB to 316 KB (without plotly.js).
- Wikipedia fetcher: the User-Agent is `seasonal-spirals/<version> (https://github.com/satomlins/seasonal-spirals)`; 4xx errors other than 429 are not retried; a 429 waits for a numeric `Retry-After` (at most 60 s); `fetch_multiple` no longer sleeps after the last article.
- `fetch_pageviews` makes one request for the whole date range. The 730-day chunking is gone; the API returned 4,172 daily rows for a single request on 2026-12-04.
- Development status is now Beta. CI runs Python 3.10 to 3.15 and a job with the lowest allowed dependency versions; the publish workflow runs the tests and checks that the tag matches the version in `pyproject.toml` before uploading.
- README images regenerated with this version from live Wikipedia data (`scripts/make_readme_images.py`), and credit added for the original design and the palette source.
- README documents `dark_mode`, `max_years` (silently keeps only the most recent N spiral years), `agg`, `colourbar` and the `export` extra.

## [0.3.1] - 2026-04-08

### Added
- `dark_mode` parameter on `plot_spiral`, `plot_spiral_static` and `SeasonalSpiral.plot()`: dark background (`#0f1117`) with light labels (`#e6edf3`).

## [0.3.0] - 2026-04-04

### Fixed
- Month labels now move to the outermost ring one week before data reaches them, preventing tiles from overlapping the label text.
- Month label ring selection and radial position are now both derived from the label's actual angular position (the 15th of the month) using ISO-week-aligned week slots, matching `tile_geometry` exactly.
- Regenerated README spiral image with corrected title (plain dash, no em-dash).

### Changed
- Dev/scratch notebooks removed from the repository (kept locally via `.gitignore`).

## [0.2.2] - 2026-03-31

### Changed
- README image switched to the Six Nations spiral with an absolute GitHub URL so it renders on the PyPI project page.

## [0.2.1] - 2026-03-31

### Fixed
- Arc slots are aligned to Monday-to-Sunday weeks (`year_start_weekday` in `tile_geometry`), so dates increase monotonically within each radial sweep even when a spiral year starts mid-week.

### Changed
- Wikipedia fetcher counts human traffic only by default (new `agent` parameter, default `"user"`; `"all-agents"` restores the old behaviour).
- Wikipedia fetcher resolves the article to its canonical title (redirects and capitalisation) before fetching, and names the returned Series after it. Set `resolve_title=False` to skip the extra request.
- `__version__` is read from the installed package metadata instead of being hardcoded.
- Repository tidy: stale notebooks and generated HTML removed.

## [0.2.0] - 2026-03-29

### Changed (breaking)
- Default cutoff method changed from `2 * P75` to the Tukey IQR fence (`Q3 + 1.5 * IQR`). The new default is more robust: extreme outlier days do not pull the cutoff upward, so seasonal variation is consistently visible even when a topic has a handful of viral-spike days.
- `cutoff_n` and `cutoff_percentile` parameters removed from `plot_spiral`, `plot_spiral_static`, and `SeasonalSpiral`. Use `cutoff_fn` for a custom rule or `cutoff` to supply a known value directly.
- `auto_cutoff` in `_colourmap.py` no longer accepts `cutoff_n` / `cutoff_percentile` arguments.

### Added
- `cutoff_fn` parameter on all three entry points. Accepts any callable `(values: np.ndarray) -> float`. The result is clamped to `[vmin + 5%, vmax - 5%]` automatically. See README for ready-to-use examples (MAD/Hampel, log-normal, fixed percentile).

## [0.1.1] - 2026-03-29

### Changed
- British English throughout: `_colormap.py` → `_colourmap.py`, `test_colormap.py` → `test_colourmap.py`, pyproject description/keywords updated
- Public parameter `colorscale` in `plot_spiral()` intentionally kept to match Plotly's naming convention; internal variable renamed `_colourscale`
- Two new TODOS added: colour scale auto-tuning for short datasets; sparse/non-daily data edge cases

## [0.1.0] - 2026-03-29

### Added
- `_geometry.py`: shared spiral coordinate math extracted as single source of truth for both backends (`spiral_year`, `spiral_year_start`, `trim_to_max_years`, `tile_geometry`, `month_label_positions`)
- `tests/test_geometry.py`: 25 direct unit tests for all geometry functions including spiral year boundary cases, tile r_inner < r_outer, week clamping, and month label positions
- `tests/test_colourmap.py`: 20 direct unit tests for `auto_cutoff`, `HybridNorm` (boundary at cutoff, clip behaviour, log_range=0), and `WIKISPIRAL_PLOTLY` structure
- `.github/workflows/ci.yml`: CI matrix running pytest on Python 3.10, 3.11, 3.12 via `uv sync --group dev --extra matplotlib`
- `.github/workflows/publish.yml`: PyPI publish workflow on `v*` tags using OIDC Trusted Publishing (no long-lived tokens)
- `assets/spiral_influenza.png`: generated static spiral for README gallery
- PyPI badge and embedded spiral image in README

### Changed
- Both backends now import from `_geometry.py` instead of duplicating coordinate math
- Month labels in `interactive.py` use calendar-accurate `month_label_positions` instead of evenly-spaced 30° approximation
- Hover text in `interactive.py` now uses adaptive formatting: integer format for whole-number data, 3 significant figures for decimal data
- Timezone-aware `DatetimeIndex` inputs are now accepted in both backends (tz info stripped before date arithmetic - previously crashed with `TypeError`)
- `pyproject.toml`: added `authors`, `license = {file = "LICENSE"}`, `urls`, `classifiers`; widened `requires-python` from `>=3.12` to `>=3.10`; removed duplicate `[project.optional-dependencies].dev`; fixed `[dependency-groups].dev`

### Fixed
- `plot_spiral_static` default `cutoff_n` was `3.0`, inconsistent with `SeasonalSpiral` and `plot_spiral` defaults of `2.0` - now `2.0` across all three entry points
- `interactive.py` had unused `import calendar` and dead `DAY_NAMES` constant after refactor - removed
