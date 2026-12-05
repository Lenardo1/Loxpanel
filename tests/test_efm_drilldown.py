"""Energiefluss (EFM): Ladestand am Speicherknoten und Kinder der Gruppen
(Drill-down wie in der Loxone-App).

Start im Repo:  python -m pytest tests/test_efm_drilldown.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from bausteine.energie import EnergieHelfer  # noqa: E402
from bausteine.helfer import Grundhelfer  # noqa: E402

EFM = "efm00000-0000-0000-ffff000000000000"


def _st(name):
    return f"st-{name}"


def _meter(uuid, mtype="unidirectional", fmt="%.3fkW", **det):
    return {"type": "Meter", "name": uuid,
            "details": {"type": mtype, "actualFormat": fmt, **det},
            "states": {"actual": _st(uuid + "-actual"), "storage": _st(uuid + "-storage")}}


class _App(EnergieHelfer, Grundhelfer):
    def __init__(self, nodes, states, meters):
        self.controls = {EFM: {"type": "EFM", "name": "Energieflussmonitor",
                               "details": {"actualFormat": "%.3fkW", "storageFormat": "%.0f%%",
                                           "nodes": nodes},
                               "states": {f"actual{i}": _st(f"a{i}") for i in range(6)}},
                         **meters}
        self.states = states

    def _node_icon_url(self, nd):
        return None


def _knoten():
    return [
        {"uuid": "n-netz", "title": "Netz", "nodeType": "Grid", "ctrlUuid": "m-netz"},
        {"uuid": "n-bat", "title": "Batterie", "nodeType": "Storage", "ctrlUuid": "m-bat"},
        {"uuid": "n-verb", "title": "Verbraucher", "nodeType": "Group", "nodes": [
            {"uuid": "n-wm", "title": "Waschmaschine", "nodeType": "Load", "ctrlUuid": "m-wm"},
            {"uuid": "n-boiler", "title": "Boiler", "nodeType": "Load",
             "actualEfmState": _st("boiler")},
            {"uuid": "n-licht", "title": "Beleuchtung", "nodeType": "Group", "nodes": [
                {"uuid": "n-l1", "title": "Licht Essen", "nodeType": "Load", "ctrlUuid": "m-l1"},
                {"uuid": "n-l2", "title": "Licht Wohnen", "nodeType": "Load", "ctrlUuid": "m-l2"},
            ]},
            {"uuid": "n-tv", "title": "TV", "nodeType": "Load", "ctrlUuid": "m-tv"},   # ohne Wert
        ]},
    ]


def _app(bat_storage=42.4, **extra_states):
    meters = {"m-netz": _meter("m-netz", "bidirectional"),
              "m-bat": _meter("m-bat", "storage", storageFormat="%.0f%%"),
              "m-wm": _meter("m-wm"), "m-l1": _meter("m-l1", fmt="%.0fW"),
              "m-l2": _meter("m-l2", fmt="%.0fW"), "m-tv": _meter("m-tv")}
    states = {_st("a0"): 1.5, _st("a1"): -0.8, _st("a2"): 2.0,
              _st("m-bat-storage"): bat_storage,
              _st("m-wm-actual"): 0.5, _st("boiler"): 1.2,
              _st("m-l1-actual"): 60.0, _st("m-l2-actual"): 40.0, **extra_states}
    return _App(_knoten(), states, meters)


def _nach_name(nodes):
    return {n["name"]: n for n in nodes}


def test_speicher_zeigt_ladestand_aus_zaehler():
    eb = _app().energy_blocks(EFM)
    bat = _nach_name(eb["nodes"])["Batterie"]
    assert round(bat["soc"]) == 42
    assert "soc" not in _nach_name(eb["nodes"])["Netz"]


def test_ladestand_ueber_storage_max_ohne_prozentformat():
    app = _app(bat_storage=5.0)
    app.controls["m-bat"]["details"].update(storageFormat="%.1f kWh", storageMax=10)
    bat = _nach_name(app.energy_blocks(EFM)["nodes"])["Batterie"]
    assert bat["soc"] == 50.0


def test_ohne_ladestand_kein_soc():
    app = _app()
    app.states.pop(_st("m-bat-storage"))
    assert "soc" not in _nach_name(app.energy_blocks(EFM)["nodes"])["Batterie"]


def test_gruppe_hat_kinder_mit_werten_aus_allen_quellen():
    verb = _nach_name(_app().energy_blocks(EFM)["nodes"])["Verbraucher"]
    assert verb["id"] == "n-verb"
    kids = _nach_name(verb["kids"])
    assert kids["Waschmaschine"]["w"] == 500.0          # Zaehler in kW
    assert kids["Boiler"]["w"] == 1200.0                # actualEfmState (Einheit des EFM)
    assert kids["Beleuchtung"]["w"] == 100.0            # Gruppe ohne Zaehler: Summe der Kinder (W)
    assert "TV" not in kids                             # ohne Wert: entfaellt, keine erfundene Null
    assert {k["name"] for k in kids["Beleuchtung"]["kids"]} == {"Licht Essen", "Licht Wohnen"}
    assert all(k["kind"] == "load" for k in verb["kids"])


def test_knoten_ohne_kinder_haben_keine_kids():
    nodes = _nach_name(_app().energy_blocks(EFM)["nodes"])
    assert "kids" not in nodes["Netz"] and "kids" not in nodes["Batterie"]
