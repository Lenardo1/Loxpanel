"""Anleitung (/hilfe): ausgeliefert vom Server, jeder Anker, den der Konfigurator
anspringt, und jeder Link innerhalb der Seite fuehrt zu einem Abschnitt.

Start im Repo:  python -m pytest tests/test_hilfe.py"""
from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from routen import oberflaeche as O  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
HILFE = (REPO / "webfrontend" / "html" / "hilfe.html").read_text(encoding="utf-8")
KERN = (REPO / "webfrontend" / "html" / "config" / "kern.js").read_text(encoding="utf-8")
IDS = set(re.findall(r'\bid="([^"]+)"', HILFE))


def _reiter(name: str) -> list[str]:
    """Schluessel der Reiter aus kern.js (PCONF_TABS, VG_TABS, SET_TABS)."""
    m = re.search(name + r"=\[(.*?)\];", KERN, re.S)
    assert m, name
    return re.findall(r"k:'([a-z]+)'", m.group(1))


def test_hilfe_wird_ausgeliefert():
    antwort = asyncio.run(O.hilfe_index(None))
    assert antwort.status == 200
    assert antwort.content_type == "text/html"
    assert "LoxPanel-Anleitung" in antwort.text


def test_jeder_reiter_hat_einen_abschnitt():
    fehlt = []
    for liste, vorsilbe in (("PCONF_TABS", "ansicht-"), ("VG_TABS", "vorgaben-"), ("SET_TABS", "einstellungen-")):
        for k in _reiter(liste):
            if vorsilbe + k not in IDS:
                fehlt.append(vorsilbe + k)
    for fest in ("konfigurator", "geraete"):
        if fest not in IDS:
            fehlt.append(fest)
    assert not fehlt, fehlt


def test_links_in_der_seite_fuehren_zu_einem_abschnitt():
    ziele = set(re.findall(r'href="#([^"]+)"', HILFE))
    assert not (ziele - IDS), sorted(ziele - IDS)


def test_ids_sind_eindeutig():
    alle = re.findall(r'\bid="([^"]+)"', HILFE)
    doppelt = {i for i in alle if alle.count(i) > 1}
    assert not doppelt, doppelt
