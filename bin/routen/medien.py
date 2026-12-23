"""Bilder fuer Visu und Konfigurator: Loxone-Icons (/icon), die Liste der Icons
(/api/loxicons), eigene Symbole (/loxlib), Klingelbilder (/bellimg) und
Cover ueber den Proxy (/cover). Holen und Zwischenspeichern macht das
Mixin Medien (medien.py).

Die Handler holen die App aus request.app["app"]; main() in webvisu.py traegt
sie in die Routentabelle ein. Importiert webvisu nicht (App nur als Typangabe)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from aiohttp import web

from bausteine.intercom import _BELL_TS
import loxlib
from medien import cover_bekannt, cover_ziel_ok
from miniserver import icon_pfad_ok

# Bilder (auch SVG) direkt aufgerufen: kein Skript, kein Erraten des Typs.
# In <img> und CSS wirkt das nicht, dort laufen Skripte in SVG ohnehin nicht.
BILD_KOPF = {"X-Content-Type-Options": "nosniff",
             "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox"}

if TYPE_CHECKING:   # nur fuer die Typangabe, kein Import zur Laufzeit (webvisu importiert hierher)
    from webvisu import App


async def icon_handler(request: web.Request) -> web.Response:
    app: App = request.app["app"]
    p = request.query.get("p", "")
    if not icon_pfad_ok(p):   # nur Icon-Pfade, keine Befehle an den Miniserver
        return web.Response(status=400, text="bad icon")
    res = await app.fetch_icon(p)
    if not res:
        return web.Response(status=404)
    body, ctype = res
    return web.Response(body=body, content_type=ctype.split(";")[0],
                        headers={"Cache-Control": "max-age=86400", **BILD_KOPF})


async def loxicons_handler(request: web.Request) -> web.Response:
    """Namen der Loxone-Bibliothek (fuer den Kachel-Editor, lazy geladen) und
    woher sie kommt (loxlib.quelle), damit der Editor einen Hinweis zeigen kann."""
    return web.json_response({"icons": loxlib.namen(), "quelle": loxlib.quelle()})


async def loxlib_handler(request: web.Request) -> web.Response:
    """Ein SVG der Loxone-Bibliothek: aus dem LoxoneIcons-Plugin, sonst vom
    LoxPanel-Plugin auf dem LoxBerry, sonst vom Miniserver (IconsFilled/<name>,
    ueber fetch_icon wie /icon). Eine Anfrage eines anderen LoxPanel
    (loxlib.WEITER_KOPF) wird nicht weitergeleitet, nur der Miniserver gefragt.
    Nur flache, validierte Dateinamen - kein Pfad-Ausbruch."""
    app: App = request.app["app"]
    n = request.query.get("n", "")
    if not loxlib.gueltig(n):
        return web.Response(status=400, text="bad")
    body = loxlib.aus_plugin(n)
    q = loxlib.quelle()
    if body is None and q == "loxberry" and not request.headers.get(loxlib.WEITER_KOPF):
        body = await loxlib.vom_loxberry(n)
    if not loxlib.ist_svg(body) and q in ("loxberry", "miniserver"):
        res = await app.fetch_icon(loxlib.MS_ORDNER + n)
        body = res[0] if res else None
    if not loxlib.ist_svg(body):
        return web.Response(status=404)
    return web.Response(body=body, content_type="image/svg+xml",
                        headers={"Cache-Control": "max-age=86400", **BILD_KOPF})


async def bellimg_handler(request: web.Request) -> web.Response:
    """Bild einer verpassten Klingel (/bellimg?id=<Intercom>&ts=JJJJMMTTHHMMSS),
    vom Miniserver geholt (fetch_bell_image)."""
    app: App = request.app["app"]
    c = app.controls.get(request.query.get("id", ""))
    ts = request.query.get("ts", "")
    if not c or c.get("type") != "Intercom" or not _BELL_TS.fullmatch(ts):
        return web.Response(status=400, text="bad bell image")
    res = await app.fetch_bell_image(c.get("uuidAction") or "", ts)
    if not res:
        return web.Response(status=404)
    body, ctype = res
    return web.Response(body=body, content_type=ctype.split(";")[0],
                        headers={"Cache-Control": "max-age=86400", **BILD_KOPF})


async def cover_handler(request: web.Request) -> web.Response:
    app: App = request.app["app"]
    u = request.query.get("u", "")
    # Nur was der Server selbst als Cover ausgegeben hat (medien.cover_link)
    if not cover_bekannt(u) or not cover_ziel_ok(u):
        return web.Response(status=400, text="bad cover")
    res = await app.fetch_cover(u)
    if not res:
        return web.Response(status=404)
    body, ctype = res
    return web.Response(body=body, content_type=ctype.split(";")[0].strip().lower(),
                        headers={"Cache-Control": "max-age=60", **BILD_KOPF})


