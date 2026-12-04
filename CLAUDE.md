# seasonal-spirals

Public Python library (PyPI) that draws seasonal spiral charts from daily time series. Code facts only.

Project context, decisions and what is in flight live in the owner's brain repo at `notes/projects/seasonal-spirals.md`.

## Layout

- `src/seasonal_spirals/_core.py` - shared by both backends: `prepare` (validate, clean, aggregate, colour norm), `tile_arrays`, `year_labels`, `month_labels`, `colourbar_ticks`. Vectorised numpy, no per-row loops.
- `_geometry.py` - constants (`N_WEEKS = 53`), `tile_geometry` / `tile_geometry_arrays` (one formula), `month_label_positions`, scalar `spiral_year`.
- `_colourmap.py` - the WikiSpiral palette, `HybridNorm`, `auto_cutoff`. The look is tuned by hand: do not change the stops, the 50/50 linear/log split or the positive-data norm output.
- `interactive.py` - `plot_spiral` (Plotly). `spiral.py` - `SeasonalSpiral`, `plot_spiral_static` (matplotlib, loaded lazily by `__init__.__getattr__`).
- `wikipedia.py` - pageview fetcher (stdlib `urllib`; tests mock it).
- Public parameter `colorscale` keeps Plotly's spelling; everything else is British English.

## Test

```bash
uv sync --group dev --extra matplotlib
uv run python -m pytest -q
# lowest supported dependency versions
uv run -p 3.10 --resolution lowest-direct --isolated --extra matplotlib --with pytest --with kaleido python -m pytest -q
```

kaleido is only in the `dev` group and the `export` extra; it needs Chrome (set `BROWSER_PATH` if it cannot find one).

## Release

1. Bump `version` in `pyproject.toml`, update `CHANGELOG.md`, run `uv lock`.
2. Push to `main`, then push a `v*` tag (for example `git tag v0.4.0 && git push origin v0.4.0`).
3. GitHub Actions (`publish.yml`) builds and publishes via PyPI Trusted Publishing. Never run `uv publish` locally.
