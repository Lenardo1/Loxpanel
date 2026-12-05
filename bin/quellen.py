"""Was LoxPanel an Audio und Kameras vorfindet (Einstellungen -> Audio und
Einstellungen -> Kameras / Türstation, Knopf "erkennen").

Aus der Loxone-Struktur:
- Audio: AudioZone gehoert zu einem Musikserver Gen 1 (Loxone Music Server
  oder dessen Nachbau MS4H), AudioZoneV2 zu einem Audioserver Gen 2 (Loxone
  Audioserver oder AudioServer4Home). Welcher Nachbau dahinter steckt, sagt
  die Struktur nicht; laeuft der Server auf dem eingetragenen LoxBerry, ist es
  AudioServer4Home (bzw. MS4H).
- Kameras: Intercom (Gen 1) und IntercomV2 (Gen 2), dazu Webseiten-Bausteine,
  deren Adresse nach einem Kamerabild aussieht (so binden viele eine
  IP-Kamera in Loxone ein).

Die Plugins auf dem LoxBerry (Sonos4Loxone, AudioServer4Home, motionEye)
fragt loxberry.erkennen() ab. Reine Funktionen ohne Netz; importiert webvisu
nicht."""
from __future__ import annotations

import re

from bausteine.gemeinsam import INTERCOM_TYPES, _clean

_KAMERA_URL = re.compile(r"mjpe?g|snapshot|\.jpe?g|faststream|videostream|/video|/stream|cgi-bin|/cam", re.I)

INTERCOM_ART = {"Intercom": "Intercom (Gen 1)", "IntercomV2": "Intercom (Gen 2)"}


def _raum(rooms: dict, c: dict) -> str:
    r = rooms.get(c.get("room") or "") or {}
    return _clean(r.get("name")) if isinstance(r, dict) else ""


def _hostname(hp: str) -> str:
    return (hp or "").split(":", 1)[0].strip()


def audio_aus_struktur(controls: dict, mediaservers: dict, loxberry_host: str = "") -> list:
    """Musik- und Audioserver mit ihren Zonen, je Server ein Eintrag:
    {"art": "audioserver"|"musikserver", "host", "zonen": [Name, ...], "loxberry": bool}."""
    server: dict[tuple, dict] = {}
    for c in controls.values():
        t = c.get("type") if isinstance(c, dict) else None
        if t not in ("AudioZone", "AudioZoneV2"):
            continue
        art = "audioserver" if t == "AudioZoneV2" else "musikserver"
        host = _hostname(mediaservers.get((c.get("details") or {}).get("server"), ""))
        e = server.setdefault((art, host), {"art": art, "host": host, "zonen": [],
                                            "loxberry": bool(host and host == loxberry_host)})
        e["zonen"].append(_clean(c.get("name")))
    for e in server.values():
        e["zonen"].sort(key=str.lower)
    return sorted(server.values(), key=lambda e: (e["art"], e["host"]))


def kameras_aus_struktur(controls: dict, rooms: dict, eingetragen: dict | None = None,
                         bild: dict | None = None) -> list:
    """Kameras im Miniserver: {"uuid", "name", "raum", "art", "quelle", "bild"}.
    quelle: "loxpanel" (Video-URL in LoxPanel eingetragen), "miniserver" oder
    "webseite" (Webseiten-Baustein); bild: True/False aus der Kamera-Probe,
    None, wenn nicht geprueft."""
    eingetragen = eingetragen or {}
    bild = bild or {}
    out = []
    for u, c in controls.items():
        if not isinstance(c, dict):
            continue
        t = c.get("type")
        if t in INTERCOM_TYPES:
            e = eingetragen.get(u)
            url = e if isinstance(e, str) else (e or {}).get("url") if isinstance(e, dict) else ""
            out.append({"uuid": u, "name": _clean(c.get("name")), "raum": _raum(rooms, c),
                        "art": INTERCOM_ART[t], "quelle": "loxpanel" if str(url or "").strip() else "miniserver",
                        "bild": bild.get(u)})
        elif t == "Webpage":
            d = c.get("details") or {}
            url = str(d.get("urlHd") or d.get("url") or "")
            if _KAMERA_URL.search(url):
                out.append({"uuid": u, "name": _clean(c.get("name")), "raum": _raum(rooms, c),
                            "art": "Webseite (Kamerabild)", "quelle": "webseite", "bild": None})
    return sorted(out, key=lambda k: (k["quelle"] == "webseite", k["name"].lower()))
