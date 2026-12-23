"""Kachel-Sets (theme_colors.KACHEL_SETS): feste Farben nachgerechnet, Aufbau
"zeile" mit eigenem Raster.

Start im Repo:  python -m pytest tests/test_kachel_set.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import theme_colors  # noqa: E402
from ansicht import Ansicht  # noqa: E402
from theme_colors import AA, AAA, GRAFIK, KACHEL_SETS, kontrast  # noqa: E402

AUFBAUTEN = {"lx", "mitte", "kreis", "zeile"}
LEISTEN = {"pille", "oben", "links", "reiter"}


class _App(Ansicht):
    def __init__(self, panels):
        self.panels = panels
        self.theme = {"ui": {}, "states": {}}
        self.rooms = {}
        self.cats = {}


@pytest.mark.parametrize("name", sorted(KACHEL_SETS))
def test_set_ist_vollstaendig(name):
    e = KACHEL_SETS[name]
    assert e["label"] and e["info"]
    assert e["aufbau"] in AUFBAUTEN and e["leiste"] in LEISTEN
    assert theme_colors.kachel_set_art(name) == (e["aufbau"], e["leiste"])
    v = theme_colors.kachel_set(name)
    for rolle in ("--bg", "--screen", "--tile", "--taste", "--tabbar", "--ink", "--muted", "--kachel-an"):
        assert v.get(rolle), rolle
    assert name in [s["key"] for s in theme_colors.kachel_set_liste()]


def test_loxapp_farben_lesbar():
    v = theme_colors.kachel_set("loxapp")
    assert kontrast(v["--ink"], v["--tile"]) >= AAA          # Zustand bzw. Name auf der Zeile
    assert kontrast(v["--muted"], v["--tile"]) >= AA         # Name darunter
    assert kontrast(v["--ink"], v["--taste"]) >= AAA         # Symbol auf der Taste
    assert kontrast(v["--ink"], v["--tabbar"]) >= AAA        # Tab in der Pille
    assert kontrast(v["--tab-an-ink"], v["--tab-an-flaeche"]) >= AAA   # aktiver Tab
    # Symbol in der Zustandsfarbe: die Farben sind die der Loxone-App, sie
    # tragen nur Symbol und Wippe, nie Schrift (Rot erreicht 4,3:1)
    for farbe in ("--glow", "--good", "--warn", "--crit"):
        assert kontrast(v[farbe], v["--tile"]) >= GRAFIK, farbe


def test_loxapp_bringt_zeilenmasse_mit():
    v = theme_colors.kachel_set("loxapp")
    for mass in ("--zeile-h", "--zeile-spalte", "--tabs-hoehe", "--pille-h", "--pille-tab-breite"):
        assert v[mass].endswith("px") and float(v[mass][:-2]) > 0, mass


def test_zeile_rechnet_das_raster_immer_selbst():
    app = _App({"default": {"ui": {}},
                "app": {"ui": {"tileSet": "loxapp"}},
                "appgross": {"ui": {"tileSet": "loxapp", "grid": "auto", "tileSize": 200}},
                "fest": {"ui": {"tileSet": "loxone"}},
                "auto": {"ui": {"tileSet": "loxone", "grid": "auto"}}})
    prof = app.resolve_profile("app")
    assert (prof["tileSetAufbau"], prof["tileSetLeiste"]) == ("zeile", "reiter")
    assert prof["gridAuto"] > 0
    assert app.resolve_profile("appgross")["gridAuto"] == 200
    assert app.resolve_profile("fest")["gridAuto"] == 0
    assert app.resolve_profile("auto")["gridAuto"] > 0
    assert app.resolve_profile("default")["gridAuto"] == 0


def test_vorgaben_gehen_vor_die_groessen_des_sets():
    # Globale Vorgaben bleiben stehen, auch mit Kachel-Set. Das Set fuellt
    # nur die Groessen, die weder Vorgabe noch Ansicht einstellen.
    app = _App({"default": {"ui": {}},
                "app": {"ui": {"tileSet": "loxapp"}},
                "eigen": {"ui": {"tileSet": "loxapp", "nameSize": 22}}})
    app.theme = {"ui": {"iconSize": 38, "nameSize": 18, "subSize": 15, "roomSize": 11}, "states": {}}
    v = app.resolve_profile("app")["vars"]
    assert (v["--ico-size"], v["--name-size"], v["--sub-size"], v["--room-size"]) == \
        ("38px", "18px", "15px", "11px")
    v = app.resolve_profile("eigen")["vars"]
    assert v["--name-size"] == "22px"                    # an der Ansicht eingestellt
    assert v["--sub-size"] == "15px"                     # Vorgabe
    v = app.resolve_profile("default")["vars"]
    assert (v["--ico-size"], v["--name-size"], v["--sub-size"]) == ("38px", "18px", "15px")


def test_ohne_vorgaben_gelten_die_groessen_des_sets():
    app = _App({"app": {"ui": {"tileSet": "loxapp"}}})
    app.theme = {"ui": {}, "states": {}}
    soll = KACHEL_SETS["loxapp"]["groessen"]
    v = app.resolve_profile("app")["vars"]
    for var, key in (("--ico-size", "iconSize"), ("--name-size", "nameSize"), ("--sub-size", "subSize")):
        if key in soll:
            assert v[var] == f"{soll[key]}px"


# ---- Aufbau, Leiste, Ecken und Rahmen unabhaengig vom Farbschema ----------

ARTEN = [a for a in theme_colors.KACHEL_AUFBAUTEN]
LEISTEN_ALLE = [l for l in theme_colors.KACHEL_LEISTEN]


@pytest.mark.parametrize("name", sorted(KACHEL_SETS))
def test_eigene_art_des_sets_aendert_nichts(name):
    e = KACHEL_SETS[name]
    assert theme_colors.kachel_set(name) == theme_colors.kachel_set(name, aufbau=e["aufbau"], leiste=e["leiste"])


def _HEX_OK(h):
    return isinstance(h, str) and h.startswith("#")


def _attr(a):
    return "" if a in ("neu", "classic") else a


@pytest.mark.parametrize("name", sorted(KACHEL_SETS) + ["touch-dunkel"])
@pytest.mark.parametrize("aufbau", ARTEN)
@pytest.mark.parametrize("leiste", LEISTEN_ALLE)
def test_jede_art_mit_jedem_set_lesbar(name, aufbau, leiste):
    aktiv = "dunkel" if name == "touch-dunkel" else None
    v = theme_colors.kachel_set(name.split("-")[0], aktiv=aktiv, aufbau=_attr(aufbau),
                                leiste="" if leiste == "standard" else leiste)
    for rolle in ("--glow", "--good", "--crit", "--muted"):
        assert _HEX_OK(v[rolle]), rolle
    if aufbau == "mitte":
        an_ink = v.get("--kachel-an-ink", v["--ink"])
        assert kontrast(an_ink, v["--kachel-an"]) >= AA
        assert v["--kachel-an"] != v["--tile"]
    else:
        assert kontrast(v["--ink"], v["--kachel-an"]) >= AA
    if leiste in ("pille", "reiter", "links"):
        assert kontrast(v["--ink"], v["--tabbar"]) >= AA


def test_masse_kommen_vom_set_der_art():
    v = theme_colors.kachel_set("loxone", aufbau="kreis", leiste="oben")
    assert v["--kreis-d"] == KACHEL_SETS["kreide"]["masse"]["--kreis-d"]
    assert v["--rahmen-seite"] == KACHEL_SETS["touch"]["masse"]["--rahmen-seite"]
    assert "--pille-h" not in v                      # die Pille des Sets gilt nicht mehr
    assert v["--kachel-radius"] == KACHEL_SETS["loxone"]["masse"]["--kachel-radius"]   # die Form bleibt


def test_profil_waehlt_art_frei():
    app = _App({"default": {"ui": {}},
                "a": {"ui": {"tileSet": "loxone", "tileAufbau": "zeile", "tileLeiste": "links"}},
                "b": {"ui": {"tileSet": "touch", "tileAufbau": "classic"}},
                "c": {"ui": {"baseColor": "#3e4468", "tileAufbau": "mitte", "tileLeiste": "pille"}},
                "d": {"ui": {"tileSet": "kreide", "tileLayout": "classic"}},
                "e": {"ui": {"tileLayout": "classic"}}})
    a = app.resolve_profile("a")
    assert (a["tileSetAufbau"], a["tileSetLeiste"]) == ("zeile", "links")
    assert a["gridAuto"] > 0
    b = app.resolve_profile("b")
    assert (b["tileSetAufbau"], b["tileSetLeiste"], b["tileLayout"]) == ("", "oben", "classic")
    c = app.resolve_profile("c")
    assert (c["tileSet"], c["tileSetAufbau"], c["tileSetLeiste"]) == ("", "mitte", "pille")
    assert c["vars"]["--kachel-an"] and c["vars"]["--pille-h"]
    # alter Schalter: mit Set gilt weiter der Aufbau des Sets, ohne Set "classic"
    d = app.resolve_profile("d")
    assert (d["tileSetAufbau"], d["tileLayout"]) == ("kreis", "")
    assert app.resolve_profile("e")["tileLayout"] == "classic"
    dflt = app.resolve_profile("default")
    assert (dflt["tileSetAufbau"], dflt["tileSetLeiste"]) == ("", "")


def test_ecken_und_rahmen():
    app = _App({"eckig": {"ui": {"tileSet": "loxapp", "tileRadius": 0, "tileBorder": 2}},
                "ohne": {"ui": {"tileBorder": 0}},
                "kaputt": {"ui": {"tileRadius": 99, "tileBorder": "3"}}})
    v = app.resolve_profile("eckig")["vars"]
    assert v["--kachel-radius"] == "0px" and v["--taste-radius"] == "0px" and v["--ecken"] == "0"
    assert v["--tile-bw"] == "2px" and v["--kachel-rand"] != "transparent"
    assert app.resolve_profile("ohne")["vars"]["--kachel-rand"] == "transparent"
    k = app.resolve_profile("kaputt")["vars"]
    assert "--kachel-radius" not in k and "--kachel-rand" not in k


def test_speichern_prueft_die_neuen_felder():
    import konfig
    roh = {"p": {"ui": {"tileAufbau": "kreis", "tileLeiste": "oben", "tileRadius": 0, "tileBorder": 3},
                 "x": {"ui": {}}},
           "q": {"ui": {"tileAufbau": "rund", "tileLeiste": 1, "tileRadius": -1, "tileBorder": 7}}}
    del roh["p"]["x"]
    ui = konfig._sanitize_panels(roh)["p"]["ui"]
    assert ui == {"tileAufbau": "kreis", "tileLeiste": "oben", "tileRadius": 0, "tileBorder": 3}
    q = konfig._sanitize_panels(roh)["q"].get("ui", {})
    assert not {"tileAufbau", "tileLeiste", "tileRadius", "tileBorder"} & set(q)


@pytest.mark.parametrize("grund", [None, "#1c1c1e", "#f7f5ec", "#b0344a", "#3e5240"])
@pytest.mark.parametrize("aufbau", ARTEN)
@pytest.mark.parametrize("leiste", LEISTEN_ALLE)
def test_jede_art_ohne_set(grund, aufbau, leiste):
    ui = {"tileAufbau": aufbau, "tileLeiste": leiste, **({"baseColor": grund} if grund else {})}
    v = _App({"p": {"ui": ui}}).resolve_profile("p")["vars"]
    if aufbau == "mitte":
        assert kontrast(v["--kachel-an-ink"], v["--kachel-an"]) >= AA
