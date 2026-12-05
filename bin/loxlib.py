"""Loxone-Icon-Bibliothek fuer den Kachel-Editor und freie Seiten (/loxlib).

Drei Quellen, in dieser Reihenfolge:

1. Der Ordner des LoxBerry-Plugins "loxoneicons", read-only in den Container
   gemountet (LOXLIB_DIR). Liegen dort SVGs, gilt nur dieser Ordner.
2. Das LoxPanel-Plugin auf dem LoxBerry (Einstellungen -> LoxBerry-Plugins,
   loxberry.py): Ein LoxPanel ohne eigenen Ordner, etwa die App auf dem
   Tablet, holt das Icon dort unter /loxlib. Das LoxoneIcons-Plugin selbst
   liefert nur hinter dem Admin-Login des LoxBerry aus. Die Weiterleitung
   traegt WEITER_KOPF; wer sie erhaelt, leitet nicht noch einmal weiter.
3. Der Miniserver, als Rueckfall. Er liefert unter IconsFilled/<name>.svg jedes Icon seiner
   Bibliothek aus, nicht nur die, die in der Struktur verwendet werden
   (geprueft an einem Miniserver mit Config 16: 200 und echtes SVG auch fuer
   unbenutzte Icons, 404 ohne den Ordner IconsFilled/). Geholt wird ueber
   denselben Weg wie /icon, mit dessen Zwischenspeicher.

Ohne Plugin kennt der Server die Namen aus loxlib_namen.txt (die Liste des
LoxoneIcons-Plugins, nur Dateinamen, keine Grafiken). So gibt es die
Bibliothek auch in der Android-App und im Docker ohne LoxBerry, ohne Internet.
Importiert webvisu nicht."""
from __future__ import annotations

import asyncio
import logging
import os
import re
from pathlib import Path

import aiohttp

log = logging.getLogger("loxpanel.loxlib")

# Ordner des LoxoneIcons-Plugins im Container (docker-compose des Plugins)
LOXLIB_DIR = os.environ.get("LOXPANEL_LOXLIB_DIR", "/app/loxone-icons/filled")

# So heisst der Ordner der Bibliothek auf dem Miniserver
MS_ORDNER = "IconsFilled/"

NAMEN_DATEI = Path(__file__).resolve().parent / "loxlib_namen.txt"

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}\.svg$")

SVG_MAX = 200_000          # Byte: groesser ist kein Icon

WEITER_KOPF = "X-LoxPanel-Weiter"   # Anfrage kommt von einem anderen LoxPanel
LOXBERRY_TIMEOUT = 5       # s: ein Icon vom LoxBerry
LOXBERRY_GLEICHZEITIG = 6  # so viele Abrufe auf einmal (die Bibliothek zeigt bis zu 300 Icons)
SPEICHER_MAX = 600         # Icons vom LoxBerry im Speicher (je 1-5 KB)

_speicher: dict[str, bytes] = {}
_sitzung: aiohttp.ClientSession | None = None
_sperre: asyncio.Semaphore | None = None


def gueltig(name: str) -> bool:
    return isinstance(name, str) and bool(NAME.match(name)) and ".." not in name


def _ordner_namen(ordner) -> list:
    try:
        return sorted(fn for fn in os.listdir(ordner) if gueltig(fn))
    except OSError:
        return []


def _bekannte_namen() -> list:
    try:
        zeilen = NAMEN_DATEI.read_text(encoding="utf-8").split()
    except OSError:
        return []
    return sorted(z for z in zeilen if gueltig(z))


def _loxberry_url() -> str:
    import loxberry   # erst hier: loxberry importiert konfig, und konfig importiert loxlib
    return loxberry.loxpanel_url()


def quelle() -> str:
    """Woher die Bibliothek kommt: "plugin" (LoxoneIcons-Ordner gemountet),
    "loxberry" (LoxPanel-Plugin auf dem LoxBerry), "miniserver" (Namen aus der
    Liste, Grafiken vom Miniserver) oder "" (keine)."""
    if _ordner_namen(LOXLIB_DIR):
        return "plugin"
    if not _bekannte_namen():
        return ""
    return "loxberry" if _loxberry_url() else "miniserver"


def namen() -> list:
    """Dateinamen der Bibliothek, sortiert."""
    return _ordner_namen(LOXLIB_DIR) or _bekannte_namen()


def aus_plugin(name: str) -> bytes | None:
    """Ein Icon aus dem Ordner des LoxoneIcons-Plugins, sonst None."""
    if not gueltig(name):
        return None
    pfad = os.path.join(LOXLIB_DIR, name)
    if os.path.dirname(os.path.abspath(pfad)) != os.path.abspath(LOXLIB_DIR):
        return None
    try:
        with open(pfad, "rb") as f:
            return f.read()
    except OSError:
        return None


def ist_svg(body: bytes | None) -> bool:
    return bool(body) and len(body) <= SVG_MAX and b"<svg" in body[:2000]


async def vom_loxberry(name: str) -> bytes | None:
    """Ein Icon beim LoxPanel-Plugin auf dem LoxBerry, gemerkt im Speicher.
    None, wenn keiner eingetragen ist oder er es nicht liefert."""
    global _sitzung, _sperre
    if name in _speicher:
        return _speicher[name]
    basis = _loxberry_url()
    if not basis or not gueltig(name):
        return None
    if _sitzung is None or _sitzung.closed:
        _sitzung = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=LOXBERRY_TIMEOUT))
        _sperre = asyncio.Semaphore(LOXBERRY_GLEICHZEITIG)
    try:
        async with _sperre:
            async with _sitzung.get(basis + "/loxlib", params={"n": name},
                                    headers={WEITER_KOPF: "1"}) as r:
                body = await r.read() if r.status == 200 else None
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
        log.info("Loxone-Icon %s nicht vom LoxBerry geholt: %s", name, e)
        return None
    if not ist_svg(body):
        return None
    _speicher[name] = body
    while len(_speicher) > SPEICHER_MAX:
        _speicher.pop(next(iter(_speicher)))
    return body


def vergessen() -> None:
    """Nach einer neuen LoxBerry-Adresse: gemerkte Icons verwerfen."""
    _speicher.clear()


async def schliessen() -> None:
    global _sitzung
    if _sitzung is not None and not _sitzung.closed:
        await _sitzung.close()
    _sitzung = None
