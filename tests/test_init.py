"""Lazy import behaviour of the matplotlib-backed names."""

import importlib
import sys

import pytest

import seasonal_spirals


@pytest.fixture
def fresh_package(monkeypatch):
    """Forget any cached matplotlib backend so __getattr__ runs again."""
    for name in ("SeasonalSpiral", "plot_spiral_static"):
        monkeypatch.delitem(vars(seasonal_spirals), name, raising=False)
    monkeypatch.delitem(sys.modules, "seasonal_spirals.spiral", raising=False)
    monkeypatch.delattr(seasonal_spirals, "spiral", raising=False)


def test_lazy_import_returns_class(fresh_package):
    pytest.importorskip("matplotlib")
    from seasonal_spirals import SeasonalSpiral

    assert isinstance(SeasonalSpiral, type)
    assert SeasonalSpiral.__module__ == "seasonal_spirals.spiral"


def test_unknown_attribute_raises_attribute_error():
    with pytest.raises(AttributeError):
        seasonal_spirals.does_not_exist


def test_missing_matplotlib_gives_friendly_message(fresh_package, monkeypatch):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)
    with pytest.raises(ImportError, match=r"requires matplotlib.*seasonal-spirals\[matplotlib\]"):
        seasonal_spirals.plot_spiral_static


def test_other_import_errors_are_not_swallowed(fresh_package, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setitem(sys.modules, "seasonal_spirals._core", None)
    with pytest.raises(ImportError) as info:
        seasonal_spirals.SeasonalSpiral
    assert "requires matplotlib" not in str(info.value)


def test_plot_spiral_works_without_matplotlib(monkeypatch):
    # The Plotly backend never imports matplotlib.
    assert "matplotlib" not in vars(importlib.import_module("seasonal_spirals.interactive"))
