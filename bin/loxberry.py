"""LoxBerry und seine Plugins (Einstellungen -> LoxBerry-Plugins).

In loxpanel.cfg steht unter "loxberry" die Adresse des LoxBerry und der Port,
auf dem dort das LoxPanel-Plugin laeuft:
    {"loxberry": {"host": "10.0.0.55", "loxpanel_port": 8099}}

Genutzt wird das heute fuer die Loxone-Icon-Bibliothek (loxlib.py): Ein
LoxPanel ohne eigenen LoxoneIcons-Ordner (App auf dem Tablet, Docker ohne
LoxBerry) holt die Icons beim LoxPanel-Plugin auf dem LoxBerry. Das
LoxoneIcons-Plugin selbst gibt sie nur hinter dem Admin-Login des LoxBerry
heraus; das LoxPanel-Plugin blendet seinen Ordner ein und liefert sie ohne.

erkennen() fragt die bekannten Adressen weiterer Plugins ab und meldet, welche
antworten. Eingebunden wird dadurch noch nichts.

Importiert webvisu nicht."""
from __future__ import annotations

import asyncio
import json
import re

import aiohttp

from konfig import _load_cfg

LOXPANEL_PORT = 8099
ERKENNEN_TIMEOUT = 4      # s je Abfrage; alle laufen gleichzeitig

_HOST = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")

# Plugins, die "Erkennen" kennt: Schluessel, Name, Pfad bzw. Port, wofuer LoxPanel es nutzt
PLUGINS = (
    ("loxpanel", "LoxPanel", "http://{h}:{p}/api/loxicons", "Quelle der Loxone-Icon-Bibliothek"),
    ("loxoneicons", "LoxoneIcons", "http://{h}/plugins/loxoneicons/", "Icons, geliefert über das LoxPanel-Plugin"),
    ("stats4lox", "Stats4Lox", "http://{h}/plugins/stats4lox/", "Verläufe über Grafana"),
    ("grafana", "Grafana", "http://{h}:3000/api/health", "Abschnitt Grafana weiter unten"),
    ("sonos4lox", "Sonos4Loxone", "http://{h}/plugins/sonos4lox/", "Sonos im Audio-Baustein (geplant)"),
    ("audioserver4home", "AudioServer4Home", "http://{h}/plugins/audioserver4home/", "Musik wie mit dem Loxone-Audioserver (geplant)"),
    ("motioneye", "motionEye", "http://{h}:8765/", "Kameras im Kamera-Widget (geplant)"),
)


def host_pruefen(raw) -> str:
    """Eingabe -> Hostname oder IP ohne Schema, Port und Pfad; ungueltig -> ""."""
    s = str(raw or "").strip()
    if "@" in s:          # keine Zugangsdaten in der Adresse
        return ""
    s = re.sub(r"^https?://", "", s).split("/", 1)[0].split(":", 1)[0]
    return s if _HOST.match(s) and ".." not in s else ""


def port_pruefen(raw) -> int:
    try:
        p = int(raw)
    except (TypeError, ValueError):
        return LOXPANEL_PORT
    return p if 1 <= p <= 65535 else LOXPANEL_PORT


def einstellung(cfg: dict | None = None) -> dict:
    """{"host", "loxpanel_port"} aus loxpanel.cfg; ohne gueltigen Host host=""."""
    cfg = _load_cfg() if cfg is None else cfg
    lb = cfg.get("loxberry") if isinstance(cfg.get("loxberry"), dict) else {}
    return {"host": host_pruefen(lb.get("host")), "loxpanel_port": port_pruefen(lb.get("loxpanel_port"))}


def loxpanel_url() -> str:
    """Adresse des LoxPanel-Plugins auf dem LoxBerry, "" wenn keiner eingetragen ist."""
    e = einstellung()
    return f"http://{e['host']}:{e['loxpanel_port']}" if e["host"] else ""


async def _abfragen(sitzung: aiohttp.ClientSession, schluessel: str, url: str) -> dict:
    try:
        async with sitzung.get(url, allow_redirects=False) as r:
            text = (await r.text(errors="replace"))[:20000] if r.status == 200 else ""
            status = r.status
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
        return {"ok": False, "detail": "keine Antwort"}
    if status != 200:
        return {"ok": False, "detail": f"HTTP {status}"}
    detail = ""
    if schluessel == "loxpanel":
        try:
            detail = f"{len(json.loads(text).get('icons') or [])} Icons"
        except (ValueError, AttributeError):
            return {"ok": False, "detail": "kein LoxPanel"}
    elif schluessel == "grafana":
        m = re.search(r'"version"\s*:\s*"([^"]+)"', text)
        detail = f"Version {m.group(1)}" if m else ""
    return {"ok": True, "detail": detail}


async def erkennen(host: str, loxpanel_port: int) -> list:
    """Welche bekannten Plugins auf dem LoxBerry antworten (alle gleichzeitig)."""
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=ERKENNEN_TIMEOUT)) as s:
        ergebnisse = await asyncio.gather(*(
            _abfragen(s, k, url.format(h=host, p=loxpanel_port)) for k, _n, url, _z in PLUGINS))
    return [{"key": k, "name": n, "zweck": z, **e} for (k, n, _u, z), e in zip(PLUGINS, ergebnisse)]
