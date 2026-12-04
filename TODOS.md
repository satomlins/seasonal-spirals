# TODOS

## Phase 2 - Gallery + Docs Site

- **Priority:** P1
  Set up MkDocs Material site with `mkdocstrings[python]` for API reference auto-generation.

- **Priority:** P1
  Add 5 real-world example spirals: Wikipedia pageviews (flu, COVID, Christmas), CDC/WHO ILI data, NOAA/Berkeley Earth climate anomalies.

- **Priority:** P2
  Add conda-forge recipe after PyPI is stable and there is user demand.

## Colour Scale Tuning

- **Priority:** P1
  Auto-tune `cutoff_n` / `cutoff_percentile` based on number of years (or total data points). With only 2-3 years of data the default cutoff tends to fall too high, leaving most tiles in the muted linear range and the spike colours barely visible. Need to profile across 1, 3, 5, 10-year datasets and find a formula (or lookup table) that keeps visual contrast consistent. Could be as simple as scaling `cutoff_n` inversely with `n_years`, or computing the cutoff from a quantile of the full distribution regardless of span.

## Sparse and Non-Daily Data

- **Priority:** P2
  Large gaps (e.g. months of missing data) leave visually empty arcs in the spiral. Decide whether that is fine or needs a note in the docs.

## Known Limitations

- **Priority:** P3
  `tile_geometry` is exported but has no input validation - negative `day_offset` produces negative angles with no error. Add precondition assertion or document.

## Completed

