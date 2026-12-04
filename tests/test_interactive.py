"""Tests for the Plotly interactive spiral."""

import numpy as np
import pandas as pd
import pytest
import plotly.graph_objects as go

from seasonal_spirals import plot_spiral


class TestPlotSpiralInteractive:
    def test_returns_figure(self, daily_three_years):
        fig = plot_spiral(daily_three_years)
        assert isinstance(fig, go.Figure)

    def test_single_year(self, daily_one_year):
        fig = plot_spiral(daily_one_year)
        assert isinstance(fig, go.Figure)

    def test_has_barpolar_trace(self, daily_three_years):
        fig = plot_spiral(daily_three_years)
        bar_traces = [t for t in fig.data if isinstance(t, go.Barpolar)]
        assert len(bar_traces) == 1

    def test_barpolar_length_matches_data(self, daily_three_years):
        data = daily_three_years.dropna()
        fig = plot_spiral(data)
        trace = next(t for t in fig.data if isinstance(t, go.Barpolar))
        assert len(trace.r) == len(data)

    def test_title_set(self, daily_one_year):
        fig = plot_spiral(daily_one_year, title="My title")
        assert fig.layout.title.text == "My title"

    def test_dimensions(self, daily_one_year):
        fig = plot_spiral(daily_one_year, height=500, width=600)
        assert fig.layout.height == 500
        assert fig.layout.width == 600

    def test_drops_nans(self, daily_with_nans):
        n_valid = daily_with_nans.dropna().shape[0]
        fig = plot_spiral(daily_with_nans)
        trace = next(t for t in fig.data if isinstance(t, go.Barpolar))
        assert len(trace.r) == n_valid

    def test_log_scale_removed(self, daily_three_years):
        with pytest.raises(TypeError):
            plot_spiral(daily_three_years, log_scale=True)

    def test_custom_vmin_vmax(self, daily_three_years):
        fig = plot_spiral(daily_three_years, vmin=20.0, vmax=80.0)
        assert isinstance(fig, go.Figure)

    def test_non_datetime_index_raises(self, non_datetime_index):
        with pytest.raises(TypeError, match="DatetimeIndex"):
            plot_spiral(non_datetime_index)

    def test_invalid_start_month_raises(self, daily_one_year):
        with pytest.raises(ValueError, match="start_month"):
            plot_spiral(daily_one_year, start_month=13)

    def test_start_month_zero_raises(self, daily_one_year):
        with pytest.raises(ValueError, match="start_month"):
            plot_spiral(daily_one_year, start_month=0)

    def test_start_month_valid(self, daily_three_years):
        fig = plot_spiral(daily_three_years, start_month=4)
        assert isinstance(fig, go.Figure)

    def test_has_year_labels(self, daily_three_years):
        fig = plot_spiral(daily_three_years)
        scatter_traces = [t for t in fig.data if isinstance(t, go.Scatterpolar)]
        assert len(scatter_traces) == 1
        assert len(scatter_traces[0].text) == 3  # 2020, 2021, 2022

    def test_season_year_labels(self, daily_three_years):
        fig = plot_spiral(daily_three_years, start_month=10)
        trace = [t for t in fig.data if isinstance(t, go.Scatterpolar)][0]
        assert all("/" in t for t in trace.text)
        assert trace.text[0] == "<b>2019/20</b>"

    def test_january_year_labels_plain(self, daily_three_years):
        fig = plot_spiral(daily_three_years)
        trace = [t for t in fig.data if isinstance(t, go.Scatterpolar)][0]
        assert list(trace.text) == ["<b>2020</b>", "<b>2021</b>", "<b>2022</b>"]

    def test_has_month_annotations(self, daily_three_years):
        fig = plot_spiral(daily_three_years)
        assert len(fig.layout.annotations) == 12

    def test_non_numeric_raises(self, non_numeric_data):
        with pytest.raises(TypeError, match="numeric"):
            plot_spiral(non_numeric_data)

    def test_all_nan_raises(self, all_nan_data):
        with pytest.raises(ValueError, match="empty"):
            plot_spiral(all_nan_data)

    def test_max_years_trims_data(self, daily_twelve_years):
        fig = plot_spiral(daily_twelve_years, max_years=5)
        scatter_traces = [t for t in fig.data if isinstance(t, go.Scatterpolar)]
        assert len(scatter_traces[0].text) == 5

    def test_tz_aware_index_does_not_crash(self):
        dates = pd.date_range("2022-01-01", "2022-12-31", freq="D", tz="UTC")
        rng = np.random.default_rng(42)
        data = pd.Series(rng.uniform(10, 100, len(dates)), index=dates)
        fig = plot_spiral(data)
        assert isinstance(fig, go.Figure)

    def test_start_month_october_boundary(self):
        # Data from Sep 2021 (before Oct start) through Nov 2022
        # Spiral years visible: 2020 (Sep 2021), 2021 (Oct 2021 - Sep 2022), 2022 (Oct 2022+)
        dates = pd.date_range("2021-09-01", "2022-11-30", freq="D")
        rng = np.random.default_rng(42)
        data = pd.Series(rng.uniform(10, 100, len(dates)), index=dates)

        fig = plot_spiral(data, start_month=10)
        scatter_traces = [t for t in fig.data if isinstance(t, go.Scatterpolar)]
        # Should have 3 year labels: 2020, 2021, 2022
        assert len(scatter_traces[0].text) == 3


class TestColourbar:
    def _data(self):
        dates = pd.date_range("2020-01-01", "2022-12-31", freq="D")
        return pd.Series(np.random.default_rng(0).gamma(2, 1000, len(dates)).round(), index=dates)

    def test_default_has_no_colourbar(self):
        fig = plot_spiral(self._data())
        assert fig.data[0].marker.showscale is False

    def test_colourbar_ticks_are_data_values_in_unit_interval(self):
        fig = plot_spiral(self._data(), colourbar=True, colourbar_label="Views")
        marker = fig.data[0].marker
        assert marker.showscale is True
        bar = marker.colorbar
        assert len(bar.tickvals) == len(bar.ticktext) >= 3
        assert all(0.0 <= v <= 1.0 for v in bar.tickvals)
        assert list(bar.tickvals) == sorted(bar.tickvals)
        assert bar.title.text == "Views"
        assert "0.5" not in bar.ticktext

    def test_colourbar_keeps_colourscale(self):
        from seasonal_spirals._colourmap import WIKISPIRAL_PLOTLY
        fig = plot_spiral(self._data(), colourbar=True)
        assert [list(x) for x in fig.data[0].marker.colorscale] == [
            [p, c] for p, c in WIKISPIRAL_PLOTLY
        ]

    def test_colourbar_leaves_label_annotations_alone(self):
        # Month labels sit on the hidden Cartesian axes, whose ranges must not
        # depend on whether the colourbar is shown.
        a = plot_spiral(self._data())
        b = plot_spiral(self._data(), colourbar=True)
        assert a.layout.xaxis.range == b.layout.xaxis.range
        assert a.layout.yaxis.range == b.layout.yaxis.range
        assert [(x.x, x.y) for x in a.layout.annotations] == [(x.x, x.y) for x in b.layout.annotations]

    def test_user_colorscale_colourbar(self):
        fig = plot_spiral(self._data(), colorscale="Viridis", colourbar=True)
        bar = fig.data[0].marker.colorbar
        assert all(0.0 <= v <= 1.0 for v in bar.tickvals)

    def test_constant_data(self):
        dates = pd.date_range("2022-01-01", "2022-03-31", freq="D")
        fig = plot_spiral(pd.Series(4.0, index=dates), colourbar=True)
        assert set(fig.data[0].marker.color) == {0.25}
        assert list(fig.data[0].marker.colorbar.tickvals) == [0.25]
        assert list(fig.data[0].marker.colorbar.ticktext) == ["4"]


class TestHover:
    def test_customdata_and_template(self):
        dates = pd.date_range("2024-01-01", periods=10, freq="D")
        fig = plot_spiral(pd.Series(np.arange(10) * 123.0, index=dates))
        trace = fig.data[0]
        assert trace.customdata[0][0] == "Mon 01 Jan 2024"
        assert trace.customdata[1][1] == 123.0
        assert trace.hovertemplate == (
            "<b>%{customdata[0]}</b><br>Value: %{customdata[1]:,.0f}<extra></extra>"
        )

    def test_decimal_data_uses_three_significant_figures(self):
        dates = pd.date_range("2024-01-01", periods=10, freq="D")
        fig = plot_spiral(pd.Series(np.linspace(0.1, 1.234, 10), index=dates))
        assert ":,.3g" in fig.data[0].hovertemplate


def test_single_day_renders():
    fig = plot_spiral(pd.Series([3.0], index=pd.to_datetime(["2024-05-05"])), colourbar=True)
    assert len(fig.data[0].r) == 1
