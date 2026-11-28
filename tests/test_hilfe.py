"""Anleitung (/hilfe, /hilfe/inhalt.html, Reiter "Anleitung" im Konfigurator):
ausgeliefert vom Server, jeder Anker, den der Konfigurator anspringt, und jeder
Link innerhalb der Anleitung fuehrt zu einem Abschnitt.

Start im Repo:  python -m pytest tests/test_hilfe.py"""
from __future__ import annotations

import asyncio
import re
import sys
from pathlib import Path

import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from routen import oberflaeche as O  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
HILFE = (REPO / "webfrontend" / "html" / "hilfe" / "inhalt.html").read_text(encoding="utf-8")
CONFIG = (REPO / "webfrontend" / "html" / "config.html").read_text(encoding="utf-8")
HILFE_JS = (REPO / "webfrontend" / "html" / "hilfe" / "hilfe.js").read_text(encoding="utf-8")
KERN = (REPO / "webfrontend" / "html" / "config" / "kern.js").read_text(encoding="utf-8")
IDS = set(re.findall(r'\bid="([^"]+)"', HILFE))


def _reiter(name: str) -> list[str]:
    """Schluessel der Reiter aus kern.js (PCONF_TABS, VG_TABS, SET_TABS)."""
    m = re.search(name + r"=\[(.*?)\];", KERN, re.S)
    assert m, name
    return re.findall(r"k:'([a-z]+)'", m.group(1))


class _Anfrage:
    def __init__(self, name):
        self.match_info = {"name": name}


def test_hilfe_wird_ausgeliefert():
    antwort = asyncio.run(O.hilfe_index(None))
    assert antwort.status == 200
    assert antwort.content_type == "text/html"
    assert "/hilfe/hilfe.js" in antwort.text


@pytest.mark.parametrize("name,typ", [("inhalt.html", "text/html"), ("hilfe.js", "application/javascript")])
def test_hilfe_teile(name, typ):
    antwort = asyncio.run(O.hilfe_teil(_Anfrage(name)))
    assert antwort.status == 200
    assert antwort.content_type == typ


@pytest.mark.parametrize("name", ["../config.html", "gibtsnicht.html", "inhalt.css", "a.b.js"])
def test_hilfe_teile_nur_eigene(name):
    try:
        antwort = asyncio.run(O.hilfe_teil(_Anfrage(name)))
    except web.HTTPNotFound:
        return
    assert antwort.status == 404


def test_kaesten_fuehren_zu_abschnitten():
    """Jeder Kasten der Anleitung hat auf /hilfe (ohne Konfigurator) einen Abschnitt."""
    fehlt = []
    for g in set(re.findall(r'data-goto="([^"]+)"', HILFE)):
        r, _, sub = g.partition(":")
        vorsilbe = {"pconf": "ansicht-", "vorgaben": "vorgaben-", "settings": "einstellungen-"}.get(r)
        ziel = vorsilbe + sub if vorsilbe and sub else {"displays": "geraete", "wizard": "geraet-einrichten",
                                                       "verbinden": "geraet-verbinden"}.get(r)
        if ziel not in IDS:
            fehlt.append(g)
    assert not fehlt, fehlt


def test_verweise_im_konfigurator():
    ziele = set(re.findall(r'data-hilfe="([^"]+)"', CONFIG))
    assert ziele and not (ziele - IDS), sorted(ziele - IDS)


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


def test_jede_ueberschrift_steht_in_der_gliederung():
    """Die Gliederung nimmt h3 und h4 direkt im Kapitel auf, wenn sie einen Anker haben;
    ohne Anker fehlte die Ueberschrift dort und waere nicht verlinkbar."""
    assert ":scope > h3[id], :scope > h4[id]" in HILFE_JS
    for kap in re.findall(r'<section class="kap".*?</section>', HILFE, re.S):
        # Grafiken (.ovw) bringen eigene Zwischentitel mit, die gehoeren nicht dazu
        ohne_grafik = re.sub(r'<div class="ovw[^"]*">.*?\n      </div>', "", kap, flags=re.S)
        for tag, attrs, titel in re.findall(r"\n      <(h[34])([^>]*)>(.*?)</h[34]>", ohne_grafik):
            assert 'id="' in attrs, f"{tag} ohne Anker: {titel}"


@pytest.mark.parametrize("ziel", ["betriebsmodus", "praesenz", "display-steuerung", "visu-uhr", "visu-klingel"])
def test_themen_sind_querverlinkt(ziel):
    """Haeufig erwaehnte Themen werden von mehreren Stellen aus verlinkt."""
    assert HILFE.count(f'href="#{ziel}"') >= 2, ziel
