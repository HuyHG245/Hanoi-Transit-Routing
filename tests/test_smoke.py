"""Verify that the initial project modules can be imported."""
import importlib


def test_core_modules_import():
    for name in ("src.data_prep", "src.graph", "src.search", "src.route", "app"):
        assert importlib.import_module(name) is not None
