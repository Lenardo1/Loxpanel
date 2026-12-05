"""Einstellungen -> Audio und Kameras: was die Loxone-Struktur hergibt (bin/quellen.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bin"))

import quellen  # noqa: E402

CONTROLS = {
    "z1": {"type": "AudioZoneV2", "name": "Küche", "details": {"server": "s1", "playerid": 1}},
    "z2": {"type": "AudioZoneV2", "name": "Bad", "details": {"server": "s1", "playerid": 2}},
    "z3": {"type": "AudioZone", "name": "Keller", "details": {"server": "s2", "playerid": 1}},
    "i1": {"type": "Intercom", "name": "Haustür", "room": "r1"},
    "i2": {"type": "IntercomV2", "name": "Garage"},
    "w1": {"type": "Webpage", "name": "Garten-Kamera", "details": {"url": "http://10.0.0.9/cgi-bin/snapshot.cgi"}},
    "w2": {"type": "Webpage", "name": "Wetterseite", "details": {"url": "https://wetter.example/"}},
    "l1": {"type": "LightControllerV2", "name": "Licht"},
}
MEDIA = {"s1": "10.0.0.55:7091", "s2": "10.0.2.2:7091"}


def test_audio_aus_struktur():
    srv = quellen.audio_aus_struktur(CONTROLS, MEDIA, loxberry_host="10.0.0.55")
    assert srv == [
        {"art": "audioserver", "host": "10.0.0.55", "zonen": ["Bad", "Küche"], "loxberry": True},
        {"art": "musikserver", "host": "10.0.2.2", "zonen": ["Keller"], "loxberry": False},
    ]


def test_audio_ohne_zonen():
    assert quellen.audio_aus_struktur({"l1": CONTROLS["l1"]}, {}) == []


def test_kameras_aus_struktur():
    kam = quellen.kameras_aus_struktur(CONTROLS, {"r1": {"name": "Eingang"}},
                                       eingetragen={"i2": {"url": "http://cam/mjpg"}}, bild={"i1": True})
    assert [(k["uuid"], k["art"], k["quelle"], k["bild"]) for k in kam] == [
        ("i2", "Intercom (Gen 2)", "loxpanel", None),
        ("i1", "Intercom (Gen 1)", "miniserver", True),
        ("w1", "Webseite (Kamerabild)", "webseite", None),
    ]
    assert kam[1]["raum"] == "Eingang"
