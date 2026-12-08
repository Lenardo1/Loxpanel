"""Weckton beim Loxone-Wecker: Vorgabe (Vorgaben -> Verhalten) und je Ansicht
(Ansicht -> Verhalten -> Wecker) speichern und aufloesen.

Start im Repo:  python -m pytest tests/test_weckton.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import konfig  # noqa: E402
from ansicht import Ansicht  # noqa: E402


class _App(Ansicht):
    def __init__(self, panels, theme_ui=None):
        self.panels = panels
        self.theme = {"ui": theme_ui or {}, "states": {}}
        self.rooms = {}
        self.cats = {}
        self.rooms_with = []
        self.cats_with = []


@pytest.mark.parametrize("roh,erwartet", [
    ({"weckTon": False}, {"weckTon": False}),
    ({"weckTon": True}, {}),          # Standard, wird nicht gespeichert
    ({"weckTon": "aus"}, {}),
    ({}, {}),
])
def test_vorgabe_weckton(roh, erwartet):
    assert konfig._sanitize_theme_ui(roh) == erwartet


def test_weckton_in_den_vorgaben_schluesseln():
    assert "weckTon" in konfig.THEME_UI_KEYS


@pytest.mark.parametrize("wert", [True, False])
def test_ansicht_speichert_weckton(wert):
    out = konfig._sanitize_panels({"esszimmer": {"ui": {"weckTon": wert}}})
    assert out["esszimmer"]["ui"]["weckTon"] is wert


def test_ansicht_ohne_weckton_speichert_nichts():
    out = konfig._sanitize_panels({"esszimmer": {"ui": {"weckTon": 0}}})
    assert "weckTon" not in (out["esszimmer"].get("ui") or {})


def test_weckton_aufloesen():
    panels = {"default": {"ui": {}},
              "aus": {"ui": {"weckTon": False}},
              "an": {"ui": {"weckTon": True}}}
    app = _App(panels)
    assert app.resolve_profile("default")["weckTon"] is True     # Standard: an
    assert app.resolve_profile("aus")["weckTon"] is False
    # Vorgabe aus: gilt fuer alle Ansichten ohne eigenen Wert
    app = _App(panels, {"weckTon": False})
    assert app.resolve_profile("default")["weckTon"] is False
    assert app.resolve_profile("an")["weckTon"] is True         # Ansicht geht vor


def test_konfigurator_bekommt_weckton_der_ansicht():
    app = _App({"default": {"ui": {}}})
    assert app._panel_export({"ui": {"weckTon": False}})["ui"]["weckTon"] is False
