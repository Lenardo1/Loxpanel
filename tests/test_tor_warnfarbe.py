"""Tor offen in der Warnfarbe, solange keine Kategorie-Farbe gesetzt ist.

Start im Repo:  python -m pytest tests/test_tor_warnfarbe.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from seiten import Seiten  # noqa: E402

TOR = {"uuidAction": "ua-tor", "type": "Gate", "cat": "k1"}
FENSTER = {"uuidAction": "ua-f", "type": "Window", "cat": "k1"}


class _App(Seiten):
    def __init__(self, eintrag=None):
        self.eintrag = eintrag

    def _cat_entry(self, cat_uuid):
        return self.eintrag


@pytest.mark.parametrize("an,erwartet", [(True, True), (False, False)])
def test_tor_ohne_kategorie_farbe(an, erwartet):
    it = {"on": an}
    _App()._warn_an("Gate", TOR, it)
    assert it.get("warnAn", False) is erwartet


@pytest.mark.parametrize("eintrag", [{"on": "#e2695f", "off": "#52b881"}, "#3399ff"])
def test_kategorie_farbe_gilt_weiter(eintrag):
    it = {"on": True}
    _App(eintrag)._warn_an("Gate", TOR, it)
    assert "warnAn" not in it


def test_eigener_ton_gewinnt():
    it = {"on": True, "tone": "crit"}
    _App()._warn_an("Gate", TOR, it)
    assert "warnAn" not in it


def test_fenster_unveraendert():
    it = {"on": True}
    _App()._warn_an("Window", FENSTER, it)
    assert "warnAn" not in it
