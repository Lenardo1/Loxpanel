"""Englische Visu: Uebersetzung der Server-Nachrichten beim Senden (bin/sprache.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))
import sprache  # noqa: E402


def test_sprache_der_ansicht():
    assert sprache.visu_sprache(None) == "de"
    assert sprache.visu_sprache("") == "de"
    assert sprache.visu_sprache("de") == "de"
    assert sprache.visu_sprache("de-AT") == "de"
    for lang in ("en", "fr", "it", "es", "nl"):
        assert sprache.visu_sprache(lang) == "en"


def test_texte_und_muster():
    t = sprache.text
    assert t("Aus") == "Off"
    assert t("Gerade aktiv") == "Active now"
    assert t("▲ öffnet · 62% geschlossen") == "▲ opening · 62% closed"
    assert t("Lädt 3,5 kW · heute 12,3 kWh") == "Charging 3.5 kW · today 12.3 kWh"
    assert t("noch 2:05") == "2:05 left"
    assert t("Soll 22,0°") == "Target 22.0°"
    assert t("Kein Licht an, keine Musik") == "No light on, no music"
    # Unbekanntes bleibt, wie es ist
    assert t("Restmüll morgen") == "Restmüll morgen"


def test_namen_aus_dem_miniserver_bleiben():
    namen = frozenset({"Tor", "Licht", "Küche"})
    assert sprache.text("Tor", namen) == "Tor"
    assert sprache.text("Licht", namen) == "Licht"
    assert sprache.text("Küche · Einstellungen", namen) == "Küche · Settings"


def test_nachricht_schluessel_und_knoepfe():
    msg = {"t": "view", "title": "Fenster", "route": "Aus", "blocks": [
        {"k": "big", "text": "Offen"},
        {"k": "row", "cells": [
            {"label": "Zu", "cmd": {"uuid": "u", "cmd": "fullclose"}},
            {"label": "Auf", "cmd": {"uuid": "u", "cmd": "fullopen"}}]}]}
    out = sprache.uebersetze(msg)
    assert out["t"] == "view" and out["route"] == "Aus"   # Technisches bleibt
    assert out["blocks"][0]["text"] == "Open"
    assert [c["label"] for c in out["blocks"][1]["cells"]] == ["Close", "Open"]
    assert msg["blocks"][0]["text"] == "Offen"           # Original unveraendert
