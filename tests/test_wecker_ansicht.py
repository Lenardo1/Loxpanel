"""Weckton nur, wo der Wecker in der Ansicht eingefuegt und sichtbar ist.

Start im Repo:  python -m pytest tests/test_wecker_ansicht.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from seiten import Seiten  # noqa: E402

W = "wecker-1"


class _App(Seiten):
    def __init__(self, fav=False):
        self.controls = {W: {"type": "AlarmClock", "room": "r-schlaf", "cat": "c-wecker",
                             "isFavorite": fav}}


def _prof(tabs, picks=(), hide=(), **ov):
    return {"tabs": tabs, "pickTabs": [{"name": "Seite", "picks": list(picks)}],
            "hide": set(hide), "rooms": None, "cats": None, **ov}


def test_nicht_eingefuegt_bleibt_leise():
    assert not _App()._auf_seite(W, _prof(["auswahl"], picks=["anderes"]))


def test_eingefuegt_und_sichtbar_piept():
    assert _App()._auf_seite(W, _prof(["auswahl"], picks=[W]))


def test_eingefuegt_aber_ausgeblendet_bleibt_leise():
    assert not _App()._auf_seite(W, _prof(["auswahl"], picks=[W], hide=[W]))


def test_freie_seite_ohne_tab_zaehlt_nicht():
    assert not _App()._auf_seite(W, _prof(["favoriten"], picks=[W]))


def test_nur_ueber_raeume_und_kategorien_bleibt_leise():
    assert not _App()._auf_seite(W, _prof(["favoriten", "zentral", "raeume", "kategorien"]))


def test_favorit_raum_und_kategorie_tab():
    assert _App(fav=True)._auf_seite(W, _prof(["favoriten"]))
    assert _App()._auf_seite(W, _prof(["room:r-schlaf"]))
    assert _App()._auf_seite(W, _prof(["cat:c-wecker"]))
    assert not _App()._auf_seite(W, _prof(["room:r-ess"]))
    assert not _App()._auf_seite(W, _prof(["room:r-schlaf"], cats={"c-licht"}))


def test_ohne_profil_leise():
    assert not _App()._auf_seite(W, None)
