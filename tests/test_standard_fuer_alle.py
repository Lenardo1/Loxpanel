"""Standard fuer alle Ansichten (frueher Vorgaben): Kacheln im Standard und
"Wie Standard"/"Eigene" je Ansicht (konfig.ui_mit_standard, ui.kachelEigen).

Start im Repo:  python -m pytest tests/test_standard_fuer_alle.py"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import konfig  # noqa: E402
from ansicht import Ansicht  # noqa: E402

KONFIG = Path(__file__).resolve().parent.parent / "webfrontend" / "html" / "config"


class _App(Ansicht):
    def __init__(self, panels, standard):
        self.panels = panels
        self.theme = {"ui": standard, "states": {}}
        self.rooms = {}
        self.cats = {}


def test_kacheln_stehen_in_den_schluesseln_des_standards():
    for k in ("tileSet", "tileHue", "tileActive", "tileAufbau", "tileLeiste", "tileRadius", "tileBorder"):
        assert k in konfig.THEME_UI_KEYS


def test_kacheln_im_standard_werden_geprueft():
    roh = {"tileSet": "kreide", "tileAufbau": "zeile", "tileLeiste": "links", "tileRadius": 8,
           "tileBorder": 2, "tileHue": 400, "tileActive": "quatsch"}
    aus = konfig._sanitize_theme_ui(roh)
    assert aus["tileSet"] == "kreide" and aus["tileAufbau"] == "zeile" and aus["tileLeiste"] == "links"
    assert aus["tileRadius"] == 8 and aus["tileBorder"] == 2
    assert "tileHue" not in aus and "tileActive" not in aus
    assert konfig._sanitize_theme_ui({"tileSet": "gibtsnicht"}) == {}


def test_ansicht_ohne_eigene_kacheln_nimmt_den_standard():
    app = _App({"a": {"ui": {"font": "Roboto"}}}, {"tileSet": "kreide", "tileRadius": 4})
    p = app.resolve_profile("a")
    assert p["tileSet"] == "kreide"


def test_eigene_kacheln_gelten_als_ganzes():
    std = {"tileSet": "kreide", "tileRadius": 4, "baseColor": "#3e4468"}
    # nur ein eigener Aufbau: das Set des Standards gilt nicht mit
    ui = konfig.ui_mit_standard(std, {"tileAufbau": "lx"})
    assert ui == {"tileAufbau": "lx", "baseColor": "#3e4468"}
    # "Eigene" ohne Aenderung: nichts von den Kacheln des Standards
    ui = konfig.ui_mit_standard(std, {"kachelEigen": True})
    assert "tileSet" not in ui and "tileRadius" not in ui and ui["baseColor"] == "#3e4468"
    app = _App({"a": {"ui": {"kachelEigen": True}}}, std)
    assert app.resolve_profile("a")["tileSet"] == ""


def test_andere_werte_bleiben_schluessel_fuer_schluessel():
    # bestehende Ansichten sehen aus wie vorher: eigene Schrift, Textfarbe vom Standard
    ui = konfig.ui_mit_standard({"font": "Inter", "textColor": "#fff"}, {"font": "Roboto"})
    assert ui == {"font": "Roboto", "textColor": "#fff"}


def test_kachel_eigen_bleibt_beim_speichern():
    roh = {"a": {"ui": {"kachelEigen": True}}, "b": {"ui": {"kachelEigen": "ja"}}}
    aus = konfig._sanitize_panels(roh)
    assert aus["a"]["ui"].get("kachelEigen") is True
    assert "kachelEigen" not in aus["b"].get("ui", {})


def test_kachel_schluessel_wie_im_konfigurator():
    js = (KONFIG / "ansicht-editor.js").read_text(encoding="utf-8")
    m = re.search(r"const KACHEL_KEYS=\[([^\]]*)\]", js)
    assert m
    assert tuple(re.findall(r"'([^']+)'", m.group(1))) == konfig.KACHEL_UI_KEYS


def test_vorgaben_sind_keine_eigene_rubrik_mehr():
    html = (KONFIG.parent / "config.html").read_text(encoding="utf-8")
    assert 'data-rub="vorgaben"' not in html
    kern = (KONFIG / "kern.js").read_text(encoding="utf-8")
    assert "{k:'nacht',label:'Nacht & Gesten'}" in kern
