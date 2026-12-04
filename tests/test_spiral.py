"""Tests for the matplotlib static spiral."""

import numpy as np
import pandas as pd
import pytest

matplotlib = pytest.importorskip("matplotlib", reason="matplotlib not installed")
import matplotlib.pyplot as plt
import matplotlib.figure

from seasonal_spirals import SeasonalSpiral, plot_spiral_static


class TestSeasonalSpiral:
    def test_construction(self, daily_three_years):
        s = SeasonalSpiral(daily_three_years)
        assert s.vmin < s.vmax

    def test_non_datetime_index_raises(self, non_datetime_index):
        with pytest.raises(TypeError, match="DatetimeIndex"):
            SeasonalSpiral(non_datetime_index)

    def test_invalid_start_month_raises(self, daily_one_year):
        with pytest.raises(ValueError, match="start_month"):
            SeasonalSpiral(daily_one_year, start_month=0)

    def test_vmin_vmax_respected(self, daily_three_years):
        s = SeasonalSpiral(daily_three_years, vmin=20.0, vmax=80.0)
        assert s.vmin == 20.0
        assert s.vmax == 80.0

    def test_drops_nans(self, daily_with_nans):
        s = SeasonalSpiral(daily_with_nans)
        assert s.data.isna().sum() == 0

    def test_plot_returns_fig_ax(self, daily_three_years):
        s = SeasonalSpiral(daily_three_years)
        fig, ax = s.plot()
        assert isinstance(fig, matplotlib.figure.Figure)
        assert isinstance(ax, plt.Axes)
        plt.close(fig)

    def test_log_scale_removed(self, daily_three_years):
        with pytest.raises(TypeError):
            SeasonalSpiral(daily_three_years, log_scale=True)

    def test_cutoff_always_exists(self, daily_three_years):
        assert SeasonalSpiral(daily_three_years).cutoff is not None
        assert SeasonalSpiral(daily_three_years, cmap="plasma").cutoff is None

    def test_custom_figsize(self, daily_one_year):
        s = SeasonalSpiral(daily_one_year)
        fig, ax = s.plot(figsize=(5, 5))
        w, h = fig.get_size_inches()
        assert w == pytest.approx(5.0)
        assert h == pytest.approx(5.0)
        plt.close(fig)

    def test_non_numeric_raises(self, non_numeric_data):
        with pytest.raises(TypeError, match="numeric"):
            SeasonalSpiral(non_numeric_data)

    def test_all_nan_raises(self, all_nan_data):
        with pytest.raises(ValueError, match="empty"):
            SeasonalSpiral(all_nan_data)

    def test_max_years_trims(self, daily_twelve_years):
        s = SeasonalSpiral(daily_twelve_years, max_years=5)
        years = sorted(set(dt.year for dt in s.data.index))
        assert len(years) == 5
        assert years[0] == 2017  # keeps most recent 5


class TestPlotSpiralStatic:
    def test_returns_fig_ax(self, daily_three_years):
        fig, ax = plot_spiral_static(daily_three_years)
        assert isinstance(fig, matplotlib.figure.Figure)
        assert isinstance(ax, plt.Axes)
        plt.close(fig)

    def test_title(self, daily_one_year):
        fig, ax = plot_spiral_static(daily_one_year, title="Test title")
        assert fig.texts[0].get_text() == "Test title"
        plt.close(fig)

    def test_season_year_labels(self, daily_three_years):
        fig, ax = plot_spiral_static(daily_three_years, start_month=10)
        texts = [t.get_text() for t in ax.texts]
        assert [t for t in texts if "/" in t] == ["2019/20", "2020/21", "2021/22", "2022/23"]
        assert "2020" not in texts
        plt.close(fig)

    def test_january_year_labels_plain(self, daily_three_years):
        fig, ax = plot_spiral_static(daily_three_years)
        texts = [t.get_text() for t in ax.texts]
        assert ["2020", "2021", "2022"] == [t for t in texts if t.isdigit()]
        plt.close(fig)

    def test_single_year(self, daily_one_year):
        fig, ax = plot_spiral_static(daily_one_year)
        assert isinstance(fig, matplotlib.figure.Figure)
        plt.close(fig)

    def test_log_scale_removed(self, daily_three_years):
        with pytest.raises(TypeError):
            plot_spiral_static(daily_three_years, log_scale=True)

    def test_no_month_labels(self, daily_one_year):
        fig, ax = plot_spiral_static(daily_one_year, show_month_labels=False, show_year_labels=False)
        assert isinstance(fig, matplotlib.figure.Figure)
        plt.close(fig)

    def test_cutoff_fn_parameter_exists(self):
        import inspect
        sig_static = inspect.signature(plot_spiral_static)
        sig_class = inspect.signature(SeasonalSpiral.__init__)
        assert "cutoff_fn" in sig_static.parameters
        assert "cutoff_fn" in sig_class.parameters

    def test_cutoff_fn_default_is_none(self):
        import inspect
        sig = inspect.signature(plot_spiral_static)
        assert sig.parameters["cutoff_fn"].default is None

    def test_tz_aware_index_does_not_crash(self):
        dates = pd.date_range("2022-01-01", "2022-12-31", freq="D", tz="UTC")
        rng = np.random.default_rng(42)
        data = pd.Series(rng.uniform(10, 100, len(dates)), index=dates)
        s = SeasonalSpiral(data)
        fig, ax = s.plot()
        assert isinstance(fig, matplotlib.figure.Figure)
        plt.close(fig)

    def test_start_month_october_boundary(self):
        # Data from Sep 2021 (before Oct start) through Nov 2022 (after Oct start)
        dates = pd.date_range("2021-09-01", "2022-11-30", freq="D")
        rng = np.random.default_rng(42)
        data = pd.Series(rng.uniform(10, 100, len(dates)), index=dates)

        s = SeasonalSpiral(data, start_month=10)
        # Sep 2021 (month 9 < 10) is in spiral year 2020; Oct 2021+ is in 2021, etc.
        # Verify no error and produces a valid figure
        fig, ax = s.plot()
        assert isinstance(fig, matplotlib.figure.Figure)
        plt.close(fig)


class TestColourbar:
    def _ticks(self, cbar_ax):
        labels = [t.get_text() for t in cbar_ax.get_yticklabels()]
        return list(cbar_ax.get_yticks()), labels

    def test_ticks_are_data_values_within_unit_interval(self):
        dates = pd.date_range("2020-01-01", "2022-12-31", freq="D")
        data = pd.Series(np.random.default_rng(0).gamma(2, 1000, len(dates)).round(), index=dates)
        fig, ax = plot_spiral_static(data, colourbar=True)
        cbar_ax = fig.axes[-1]
        positions, labels = self._ticks(cbar_ax)
        assert len(labels) >= 3
        assert all(0.0 <= p <= 1.0 for p in positions)
        # Labels are data values (not 0.0 ... 1.0) and lie within the data range.
        assert "0.5" not in labels
        assert all(any(c.isdigit() for c in label) for label in labels)
        plt.close(fig)

    def test_bar_still_uses_wikispiral_cmap_and_unit_norm(self):
        dates = pd.date_range("2020-01-01", "2022-12-31", freq="D")
        data = pd.Series(np.random.default_rng(0).gamma(2, 1000, len(dates)), index=dates)
        fig, ax = plot_spiral_static(data, colourbar=True)
        cbar_ax = fig.axes[-1]
        assert cbar_ax.get_ylim() == (0.0, 1.0)
        plt.close(fig)

    def test_user_cmap_keeps_normal_ticks(self, daily_three_years):
        fig, ax = plot_spiral_static(daily_three_years, cmap="plasma", colourbar=True)
        cbar_ax = fig.axes[-1]
        lo, hi = cbar_ax.get_ylim()
        assert lo == pytest.approx(daily_three_years.min())
        assert hi == pytest.approx(daily_three_years.max())
        plt.close(fig)

    def test_dark_mode_colours_ticks(self, daily_three_years):
        fig, ax = plot_spiral_static(daily_three_years, colourbar=True, dark_mode=True)
        cbar_ax = fig.axes[-1]
        assert matplotlib.colors.to_hex(cbar_ax.get_yticklabels()[0].get_color()) == "#e6edf3"
        plt.close(fig)

    def test_constant_data_single_tick(self):
        dates = pd.date_range("2022-01-01", "2022-06-30", freq="D")
        data = pd.Series(7.0, index=dates)
        fig, ax = plot_spiral_static(data, colourbar=True)
        positions, labels = self._ticks(fig.axes[-1])
        assert labels == ["7"]
        assert positions == [0.25]
        plt.close(fig)


class TestColours:
    def test_constant_data_maps_to_quarter(self):
        dates = pd.date_range("2022-01-01", "2022-03-31", freq="D")
        s = SeasonalSpiral(pd.Series(5.0, index=dates))
        fig, ax = s.plot()
        expected = s.cmap(0.25)
        coll = ax.collections[0]
        assert np.allclose(coll.get_facecolors(), expected)
        plt.close(fig)

    def test_negative_data_renders(self):
        dates = pd.date_range("2021-01-01", "2022-12-31", freq="D")
        data = pd.Series(np.random.default_rng(1).normal(0, 5, len(dates)), index=dates)
        fig, ax = plot_spiral_static(data, colourbar=True)
        assert isinstance(fig, matplotlib.figure.Figure)
        plt.close(fig)


def test_single_day_renders():
    fig, ax = plot_spiral_static(pd.Series([3.0], index=pd.to_datetime(["2024-05-05"])), colourbar=True)
    assert isinstance(fig, matplotlib.figure.Figure)
    plt.close(fig)
