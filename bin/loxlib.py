"""Loxone-Icon-Bibliothek fuer den Kachel-Editor und freie Seiten (/loxlib).

Drei Quellen, in dieser Reihenfolge:

1. Der Ordner des LoxBerry-Plugins "loxoneicons", read-only in den Container
   gemountet (LOXLIB_DIR). Liegen dort SVGs, gilt nur dieser Ordner.
2. Der Zwischenspeicher im Konfig-Ordner (CACHE_DIR): Icons, die der Server
   schon einmal bei Loxone geholt hat.
3. Die oeffentliche Icon-Ablage von Loxone (LOXLIB_URL), dieselbe, aus der
   auch das LoxoneIcons-Plugin seine Icons laedt. Ein Icon wird erst geholt,
   wenn jemand es ansieht, und danach im Zwischenspeicher abgelegt.

Ohne Plugin kennt der Server die Namen aus loxlib_namen.txt (die Liste des
LoxoneIcons-Plugins, nur Dateinamen, keine Grafiken). So gibt es die
Bibliothek auch in der Android-App und im Docker ohne LoxBerry. Die Grafiken
selbst liegen nicht im Repo, sie gehoeren Loxone.

LOXPANEL_LOXLIB_ONLINE=0 schaltet Quelle 3 ab; dann bleiben Plugin und
Zwischenspeicher. Importiert webvisu nicht."""
from __future__ import annotations

import asyncio
import logging
import os
import re
import time
from pathlib import Path

import aiohttp

log = logging.getLogger("loxpanel.loxlib")

# Ordner des LoxoneIcons-Plugins im Container (docker-compose des Plugins)
LOXLIB_DIR = os.environ.get("LOXPANEL_LOXLIB_DIR", "/app/loxone-icons/filled")

# Oeffentliche Ablage der gefuellten Loxone-Icons (wie im LoxoneIcons-Plugin)
LOXLIB_URL = os.environ.get("LOXPANEL_LOXLIB_URL",
                            "https://configurator.loxone.com/files/translations/IconsFilled/")

ONLINE = os.environ.get("LOXPANEL_LOXLIB_ONLINE", "1").strip().lower() not in ("0", "nein", "no", "false", "aus")

# Zwischenspeicher im Konfig-Ordner (im LoxBerry-Plugin gemountet, ueberlebt
# Updates). Nicht in der Sicherung: die nimmt nur loxpanel.cfg, panels.json
# und theme.json.
CACHE_DIR = Path(os.environ.get("LOXPANEL_LOXLIB_CACHE",
                                str(Path(__file__).resolve().parent.parent / "config" / "loxone-icons")))

NAMEN_DATEI = Path(__file__).resolve().parent / "loxlib_namen.txt"

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}\.svg$")

LADEN_TIMEOUT = 8          # s: ein Icon von Loxone
LADEN_GLEICHZEITIG = 6     # so viele Downloads auf einmal (die Bibliothek zeigt bis zu 300 Icons)
SVG_MAX = 200_000          # Byte: groesser ist kein Icon
FEHLER_PAUSE = 600         # s: ein fehlgeschlagenes Icon so lange nicht neu versuchen

_fehler: dict[str, float] = {}       # Name -> Zeitpunkt des letzten Fehlschlags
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
    return [z for z in zeilen if gueltig(z)]


def quelle() -> str:
    """Woher die Bibliothek kommt: "plugin" (LoxoneIcons-Ordner gemountet),
    "loxone" (Namen aus der Liste, Grafiken von Loxone), "zwischenspeicher"
    (offline, nur schon geholte Icons) oder "" (keine)."""
    if _ordner_namen(LOXLIB_DIR):
        return "plugin"
    if ONLINE and _bekannte_namen():
        return "loxone"
    if _ordner_namen(CACHE_DIR):
        return "zwischenspeicher"
    return ""


def namen() -> list:
    """Dateinamen der Bibliothek, sortiert."""
    im_plugin = _ordner_namen(LOXLIB_DIR)
    if im_plugin:
        return im_plugin
    geholt = _ordner_namen(CACHE_DIR)
    if not ONLINE:
        return geholt
    return sorted(set(_bekannte_namen()) | set(geholt))


def _datei(ordner, name: str) -> bytes | None:
    pfad = os.path.join(ordner, name)
    if os.path.dirname(os.path.abspath(pfad)) != os.path.abspath(ordner):
        return None
    try:
        with open(pfad, "rb") as f:
            return f.read()
    except OSError:
        return None


def _ist_svg(body: bytes) -> bool:
    return 0 < len(body) <= SVG_MAX and b"<svg" in body[:2000]


def _ablegen(name: str, body: bytes) -> None:
    """Icon in den Zwischenspeicher schreiben (erst unter Hilfsnamen, dann
    umbenennen: ein halb geschriebenes Icon sieht nie jemand)."""
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CACHE_DIR / (name + ".tmp")
        tmp.write_bytes(body)
        os.replace(tmp, CACHE_DIR / name)
    except OSError as e:
        log.warning("Loxone-Icon %s nicht zwischengespeichert: %s", name, e)


def _vorbereiten() -> tuple[aiohttp.ClientSession, asyncio.Semaphore]:
    global _sitzung, _sperre
    if _sitzung is None or _sitzung.closed:
        _sitzung = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=LADEN_TIMEOUT))
        _sperre = asyncio.Semaphore(LADEN_GLEICHZEITIG)
    return _sitzung, _sperre


async def _laden(name: str) -> bytes | None:
    pause = _fehler.get(name)
    if pause and time.monotonic() - pause < FEHLER_PAUSE:
        return None
    sitzung, sperre = _vorbereiten()
    async with sperre:
        body = _datei(CACHE_DIR, name)    # inzwischen von einer anderen Anfrage geholt?
        if body:
            return body
        try:
            async with sitzung.get(LOXLIB_URL + name) as r:
                body = await r.read() if r.status == 200 else b""
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
            log.info("Loxone-Icon %s nicht geladen: %s", name, e)
            body = b""
    if not _ist_svg(body):
        _fehler[name] = time.monotonic()
        return None
    _fehler.pop(name, None)
    await asyncio.to_thread(_ablegen, name, body)
    return body


async def svg(name: str) -> bytes | None:
    """Ein Icon der Bibliothek: aus dem Plugin-Ordner, dem Zwischenspeicher
    oder (falls erlaubt) frisch von Loxone. None, wenn es keins gibt."""
    if not gueltig(name):
        return None
    body = _datei(LOXLIB_DIR, name) or _datei(CACHE_DIR, name)
    if body:
        return body
    if not ONLINE or _ordner_namen(LOXLIB_DIR):
        return None
    return await _laden(name)


async def schliessen() -> None:
    global _sitzung
    if _sitzung is not None and not _sitzung.closed:
        await _sitzung.close()
    _sitzung = None
