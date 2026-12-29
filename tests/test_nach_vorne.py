"""LoxPanel-App nach vorne holen: Einstellung „Zurück nach vorne nach“ am Gerät
(devices[name].nachVorne) und der Knopf „Nach vorne“ (/api/front).

Start im Repo:  python -m pytest tests/test_nach_vorne.py"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import geraete  # noqa: E402
from konfig import _sanitize_devices  # noqa: E402
from routen import schutz as S  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
GERAETE_JS = (REPO / "webfrontend" / "html" / "config" / "geraete.js").read_text(encoding="utf-8")
VERBINDUNG_JS = (REPO / "webfrontend" / "html" / "panel" / "verbindung.js").read_text(encoding="utf-8")
KIOSK = (REPO / "android" / "app" / "src" / "main" / "java" / "com" / "loxpanel" / "spike"
         / "KioskActivity.kt").read_text(encoding="utf-8")


def test_geraet_nur_mit_nach_vorne_bleibt():
    out = _sanitize_devices({"Jenna": {"nachVorne": 120}}, set())
    assert out["Jenna"]["nachVorne"] == 120


def test_nach_vorne_wird_begrenzt_und_null_faellt_weg():
    out = _sanitize_devices({"a": {"nachVorne": 99999}, "b": {"nachVorne": 0},
                             "c": {"nachVorne": True}, "d": {"nachVorne": "60"}}, set())
    assert out["a"]["nachVorne"] == 3600
    assert "b" not in out and "c" not in out and "d" not in out


def test_geraet_nach_vorne():
    app = SimpleNamespace(devices={"Jenna": {"nachVorne": 90}, "X": {"nachVorne": False}})
    f = geraete.Geraete.geraet_nach_vorne
    assert f(app, "Jenna") == 90
    assert f(app, "X") == 0
    assert f(app, "unbekannt") == 0
    assert f(app, "") == 0


def test_front_braucht_anmeldung():
    assert S.braucht_anmeldung("/api/front")


def test_konfigurator_und_seite_sprechen_dieselbe_nachricht():
    assert "'/api/front'" in GERAETE_JS
    assert "msg.t==='holen'" in VERBINDUNG_JS
    assert "msg.t==='nachVorne'" in VERBINDUNG_JS
    # die Fassade der lokalen Seite reicht beide Funktionen durch
    assert "nachVorne: function() { return n.nachVorne(); }" in KIOSK
    assert "setNachVorne: function(s) { return n.setNachVorne(s); }" in KIOSK
