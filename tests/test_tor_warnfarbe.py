"""Tuer, Tor und Fenster: offen in der Warnfarbe, geschlossen OK (gruen), solange
keine Kategorie-Farbe gesetzt ist.

Start im Repo:  python -m pytest tests/test_tor_warnfarbe.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from seiten import Seiten  # noqa: E402


class _App(Seiten):
    def __init__(self, eintrag=None):
        self.eintrag = eintrag

    def _cat_entry(self, cat_uuid):
        return self.eintrag


@pytest.mark.parametrize("typ", ["Gate", "Window", "WindowMonitor"])
def test_offen_warnfarbe(typ):
    it = {"on": True}
    _App()._warn_an(typ, {"type": typ, "cat": "k1"}, it)
    assert it == {"on": True, "warnAn": True}


@pytest.mark.parametrize("typ", ["Gate", "Window", "WindowMonitor"])
def test_geschlossen_ok(typ):
    it = {"on": False}
    _App()._warn_an(typ, {"type": typ, "cat": "k1"}, it)
    assert it == {"on": False, "tone": "good"}


@pytest.mark.parametrize("an", [True, False])
@pytest.mark.parametrize("eintrag", [{"on": "#e2695f", "off": "#52b881"}, "#3399ff"])
def test_kategorie_farbe_gilt_weiter(eintrag, an):
    it = {"on": an}
    _App(eintrag)._warn_an("Gate", {"type": "Gate", "cat": "k1"}, it)
    assert it == {"on": an}


def test_eigener_ton_gewinnt():
    it = {"on": True, "tone": "crit"}
    _App()._warn_an("Gate", {"type": "Gate"}, it)
    assert it == {"on": True, "tone": "crit"}


@pytest.mark.parametrize("typ", ["InfoOnlyDigital", "CentralGate", "LightControllerV2"])
def test_andere_unveraendert(typ):
    for an in (True, False):
        it = {"on": an}
        _App()._warn_an(typ, {"type": typ}, it)
        assert it == {"on": an}


def test_offen_farbe_wird_gespeichert_und_gesendet():
    import konfig
    from ansicht import Ansicht

    roh = {"p": {"states": {"open": "#3399ff", "kaputt": "#000000"}}}
    assert konfig._sanitize_panels(roh)["p"]["states"] == {"open": "#3399ff"}
    v = Ansicht._theme_vars({"open": "#3399ff"}, {})
    assert v["--offen"] == "#3399ff"
    assert v["--offen-rgb"] == "51,153,255"
