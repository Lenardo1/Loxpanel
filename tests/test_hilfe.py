"""Anleitung (/hilfe, /hilfe/inhalt.html, Reiter "Anleitung" im Konfigurator):
ausgeliefert vom Server, jeder Anker, den der Konfigurator anspringt, und jeder
Link innerhalb der Anleitung fuehrt zu einem Abschnitt. Die englische Fassung
(inhalt-en.html) hat denselben Aufbau und dieselben Anker.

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
HILFE_EN = (REPO / "webfrontend" / "html" / "hilfe" / "inhalt-en.html").read_text(encoding="utf-8")
HILFE_SEITE = (REPO / "webfrontend" / "html" / "hilfe.html").read_text(encoding="utf-8")
I18N = (REPO / "webfrontend" / "html" / "i18n.js").read_text(encoding="utf-8")
CGI = (REPO / "loxberry-plugin" / "webfrontend" / "htmlauth" / "index.cgi").read_text(encoding="utf-8")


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


@pytest.mark.parametrize("name,typ", [("inhalt.html", "text/html"), ("inhalt-en.html", "text/html"),
                                      ("hilfe.js", "application/javascript")])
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


# ---- Englische Fassung ----

def test_englisch_hat_dieselben_anker_in_derselben_reihenfolge():
    assert re.findall(r'\bid="([^"]+)"', HILFE_EN) == re.findall(r'\bid="([^"]+)"', HILFE)


@pytest.mark.parametrize("muster", [r'href="#([^"]+)"', r'data-goto="([^"]+)"', r'href="(/[^"]*)"'])
def test_englisch_hat_dieselben_links(muster):
    assert set(re.findall(muster, HILFE_EN)) == set(re.findall(muster, HILFE))


@pytest.mark.parametrize("tag", ["section", "div", "h2", "h3", "h4", "p", "ul", "ol", "li", "dl", "dt", "dd",
                                 "table", "tr", "td", "th", "figure", "pre", "code", "a", "b"])
def test_englisch_hat_dasselbe_geruest(tag):
    def zahl(t):
        return len(re.findall("<" + tag + r"[\s>]", t)), len(re.findall("</" + tag + ">", t))
    assert zahl(HILFE_EN) == zahl(HILFE)


def test_englisch_ohne_deutsche_reste():
    """Umlaute und ß stehen in der englischen Fassung nur in Code (z. B. Ansichts-Kennungen)."""
    ohne_code = re.sub(r"<code>.*?</code>", "", HILFE_EN)
    reste = [z.strip()[:80] for z in ohne_code.splitlines() if re.search("[äöüÄÖÜß]", z)]
    assert not reste, reste


def test_hilfe_js_waehlt_die_sprache():
    assert "/hilfe/inhalt-en.html" in HILFE_JS and "/hilfe/inhalt.html" in HILFE_JS
    assert "I18N.lang" in HILFE_JS
    # Englisch nicht erreichbar: zurueck auf die deutsche Fassung
    assert "holen(EN).catch(function(){ return holen(DE); })" in HILFE_JS


def test_hilfe_seite_laedt_i18n_vor_hilfe_js_und_hat_sprachwahl():
    assert HILFE_SEITE.index('src="/i18n.js"') < HILFE_SEITE.index('src="/hilfe/hilfe.js"')
    assert "data-langsel" in HILFE_SEITE


def _katalog_en():
    return set(re.findall(r"^\s*['\"](.+?)['\"]\s*:", I18N, re.M))


def test_texte_der_anleitung_stehen_im_katalog():
    kat = _katalog_en()
    texte = set(re.findall(r"tr\('([^']+)'\)", HILFE_JS))
    texte |= {t.strip() for t in re.findall(r"data-i18n>([^<]+)<", HILFE_SEITE)}
    texte |= set(re.findall(r'placeholder="([^"]+)"[^>]*data-i18n-ph', HILFE_SEITE))
    texte |= set(re.findall(r"I18N\.t\('([^']+)'\)", HILFE_SEITE))
    texte |= set(re.findall(r'aria-label="([^"]+)"', HILFE_SEITE)) | set(re.findall(r'title="([^"]+)"', HILFE_SEITE))
    assert len(texte) >= 12
    assert not (texte - kat), sorted(texte - kat)


def test_plugin_seite_oeffnet_die_anleitung_in_ihrer_sprache():
    assert "/hilfe?lang=$hilfe_lang" in CGI
