"""Tests for the shared core: cleaning, aggregation, norms and colourbar ticks."""

import warnings

import numpy as np
import pandas as pd
import pytest

from seasonal_spirals._colourmap import HybridNorm
from seasonal_spirals._core import (
    Layout,
    colourbar_ticks,
    format_value,
    prepare,
    tile_arrays,
    year_label_text,
)


def _daily(values, start="2022-01-01"):
    idx = pd.date_range(start, periods=len(values), freq="D")
    return pd.Series(values, index=idx, dtype=float)


class TestHybridNormRegression:
    # Fixed numbers from 0.3.1 for positive data (log10 branch unchanged).
    def test_positive_data_fixed_values(self):
        norm = HybridNorm(vmin=100.0, vmax=100000.0, cutoff=1000.0)
        out = norm(np.array([100.0, 550.0, 1000.0, 10000.0, 100000.0]))
        assert out == pytest.approx([0.0, 0.25, 0.5, 0.75, 1.0], abs=1e-12)

    def test_positive_data_irregular_values(self):
        norm = HybridNorm(vmin=0.0, vmax=1000.0, cutoff=100.0)
        out = norm(np.array([25.0, 100.0, 300.0, 1000.0]))
        expected_300 = 0.5 + 0.5 * (np.log10(300.0) - 2.0) / (3.0 - 2.0)
        assert out == pytest.approx([0.125, 0.5, expected_300, 1.0])


class TestSignSafeNorm:
    @pytest.mark.parametrize("vmin,vmax,cutoff", [
        (-100.0, 50.0, -20.0),     # negative cutoff
        (-50.0, 100.0, 0.0),       # cutoff exactly zero
        (-300.0, -10.0, -100.0),   # all negative
        (0.0, 100.0, 0.0),         # cutoff == vmin
    ])
    def test_monotonic_and_in_unit_interval(self, vmin, vmax, cutoff):
        norm = HybridNorm(vmin, vmax, cutoff)
        vals = np.linspace(vmin - 10, vmax + 10, 500)
        out = norm(vals)
        assert np.all(out >= 0.0) and np.all(out <= 1.0)
        assert np.all(np.diff(out) >= 0.0)
        assert norm(np.array([vmin]))[0] == pytest.approx(0.0)
        assert norm(np.array([vmax]))[0] == pytest.approx(1.0)

    def test_values_above_cutoff_do_not_jump_to_top(self):
        norm = HybridNorm(-100.0, 100.0, -20.0)
        out = norm(np.array([-20.0, -10.0, 0.0, 50.0, 100.0]))
        assert out[0] == pytest.approx(0.5)
        assert 0.5 < out[1] < out[2] < out[3] < out[4] == pytest.approx(1.0)

    def test_constant_maps_to_quarter(self):
        out = HybridNorm(5.0, 5.0, 5.0)(np.array([5.0, 5.0]))
        assert list(out) == [0.25, 0.25]


class TestPrepare:
    def test_constant_data_maps_to_quarter(self):
        prep = prepare(_daily([3.0] * 30))
        assert set(tile_arrays(prep, Layout()).colour) == {0.25}

    def test_cutoff_none_with_plain_linear(self):
        assert prepare(_daily(range(30)), hybrid=False).cutoff is None

    def test_inf_dropped_with_warning(self):
        values = np.arange(1.0, 61.0)
        values[5], values[40] = np.inf, -np.inf
        with pytest.warns(UserWarning, match="2 infinite") as record:
            prep = prepare(_daily(values))
        assert len(record) == 1  # no gap warning: dropping 2 of 60 leaves a daily median
        assert len(prep.data) == 58
        assert np.isfinite(prep.data.to_numpy()).all()
        assert prep.vmax == 60.0

    def test_nan_dropped_silently(self):
        values = np.arange(1.0, 61.0)
        values[::10] = np.nan
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert len(prepare(_daily(values)).data) == 54

    def test_duplicates_mean(self):
        idx = pd.to_datetime(["2022-01-01 06:00", "2022-01-01 18:00", "2022-01-02 12:00"])
        s = pd.Series([10.0, 20.0, 5.0], index=idx)
        with pytest.warns(UserWarning, match="Combined 3 rows into 2 days.*sum"):
            prep = prepare(s)
        assert list(prep.data.index) == list(pd.to_datetime(["2022-01-01", "2022-01-02"]))
        assert list(prep.data.values) == [15.0, 5.0]

    def test_duplicates_sum(self):
        idx = pd.to_datetime(["2022-01-01", "2022-01-01", "2022-01-02"])
        s = pd.Series([10.0, 20.0, 5.0], index=idx)
        with pytest.warns(UserWarning, match="Combined"):
            prep = prepare(s, agg="sum")
        assert list(prep.data.values) == [30.0, 5.0]

    def test_duplicates_callable(self):
        idx = pd.to_datetime(["2022-01-01", "2022-01-01", "2022-01-02"])
        s = pd.Series([10.0, 20.0, 5.0], index=idx)
        with pytest.warns(UserWarning):
            prep = prepare(s, agg=lambda x: x.max())
        assert list(prep.data.values) == [20.0, 5.0]

    def test_no_warning_for_clean_daily_data(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            prepare(_daily(np.arange(60.0)))

    def test_weekly_data_warns_and_is_not_resampled(self):
        idx = pd.date_range("2022-01-02", periods=30, freq="7D")
        s = pd.Series(np.arange(30.0), index=idx)
        with pytest.warns(UserWarning, match="daily"):
            prep = prepare(s)
        assert len(prep.data) == 30

    def test_trim_keeps_most_recent_years(self):
        s = _daily(np.arange(365 * 4.0), start="2019-01-01")
        prep = prepare(s, max_years=2)
        assert sorted(set(prep.years)) == [2021, 2022]


class TestColourbarTicks:
    def _prep(self, values, **kw):
        return prepare(_daily(values), **kw)

    def test_positions_ascending_in_unit_interval_and_spaced(self):
        rng = np.random.default_rng(3)
        prep = self._prep(rng.gamma(2, 1000, 800).round())
        positions, labels = colourbar_ticks(prep)
        assert len(positions) == len(labels) >= 3
        assert positions == sorted(positions)
        assert all(0.0 <= p <= 1.0 for p in positions)
        assert all(b - a >= 0.06 - 1e-9 for a, b in zip(positions, positions[1:]))

    def test_log_half_uses_one_two_five(self):
        values = np.concatenate([np.linspace(100, 900, 700), [50_000.0, 1_000_000.0]])
        prep = self._prep(values, cutoff=1000.0)
        positions, labels = colourbar_ticks(prep)
        upper = [l for p, l in zip(positions, labels) if p > 0.5]
        assert upper and set(upper) <= {"2k", "5k", "10k", "20k", "50k", "100k",
                                        "200k", "500k", "1M", "2,000", "5,000"}
        assert "1M" in upper or "500k" in upper

    def test_integer_data_gets_integer_labels(self):
        prep = self._prep(np.arange(0, 12.0))
        _, labels = colourbar_ticks(prep)
        assert all("." not in l for l in labels)

    def test_negative_data_has_ticks_in_range(self):
        rng = np.random.default_rng(4)
        prep = self._prep(rng.normal(0, 10, 600))
        positions, labels = colourbar_ticks(prep)
        assert len(positions) >= 3
        assert all(0.0 <= p <= 1.0 for p in positions)
        assert any(l.startswith("-") for l in labels)

    def test_constant_data_single_tick(self):
        positions, labels = colourbar_ticks(self._prep([8.0] * 20))
        assert positions == [0.25]
        assert labels == ["8"]

    def test_plain_linear_ticks(self):
        prep = self._prep(np.arange(0.0, 100.0), hybrid=False)
        positions, labels = colourbar_ticks(prep)
        assert all(0.0 <= p <= 1.0 for p in positions)
        assert labels[0] == "0" or float(labels[0]) >= 0

    @pytest.mark.parametrize("value,text", [
        (0, "0"), (1200, "1,200"), (15000, "15k"), (2_300_000, "2.3M"),
        (2.5, "2.5"), (-1500, "-1,500"), (3e9, "3B"),
    ])
    def test_format_value(self, value, text):
        assert format_value(value) == text

    def test_format_value_k_from(self):
        assert format_value(6000, k_from=1e3) == "6k"
        assert format_value(500, k_from=1e3) == "500"
        assert format_value(6000) == "6,000"


class TestShortRanges:
    @pytest.mark.parametrize("n_days", [1, 3, 6, 20])
    def test_very_short_series_prepare_and_tile(self, n_days):
        prep = prepare(_daily(np.arange(n_days, dtype=float) + 1))
        tiles = tile_arrays(prep, Layout())
        assert len(tiles.colour) == n_days
        assert np.all((tiles.colour >= 0) & (tiles.colour <= 1))
        positions, labels = colourbar_ticks(prep)
        assert len(positions) == len(labels) >= 1


def test_colourbar_labels_use_one_thousands_style():
    """A bar that reaches 10k labels its thousands as "k" too, never "6,000"."""
    import numpy as np
    import pandas as pd
    from seasonal_spirals._core import prepare, colourbar_ticks

    idx = pd.date_range("2016-01-01", "2023-12-31")
    rng = np.random.default_rng(42)
    vals = 2000 + rng.gamma(2, 800, len(idx))
    vals[rng.random(len(idx)) < 0.01] *= 20
    prep = prepare(pd.Series(vals.round(), index=idx))
    _, labels = colourbar_ticks(prep)
    assert any(lab.endswith("k") for lab in labels)
    assert not any("," in lab for lab in labels)


class TestYearLabelText:
    def test_january_start_unchanged(self):
        assert year_label_text(2021, 1) == "2021"

    @pytest.mark.parametrize("start_month", [7, 10])
    def test_season_label(self, start_month):
        assert year_label_text(2021, start_month) == "2021/22"

    def test_century_rollover(self):
        assert year_label_text(1999, 7) == "1999/00"
        assert year_label_text(2099, 10) == "2099/00"

    def test_numpy_int(self):
        assert year_label_text(np.int64(2021), 10) == "2021/22"
