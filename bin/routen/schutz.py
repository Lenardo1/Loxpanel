"""Schutz der Routen: Herkunftspruefung fuer alle Aufrufe unter /api und /ws,
Anmeldung fuer die Einstellungen, dazu die Routen zum Anmelden (/api/zugang).

Drei Arten von Routen:
- offen: Visu, Bilder, Anleitung (nicht unter /api) und die Routen in OFFEN:
  was Displays, Loxone (virtuelle Ausgaenge), Panel-Agent und App aufrufen.
- mit Anmeldung: alles andere unter /api (Einstellungen lesen oder aendern,
  Geraete freigeben, Kennwoerter benutzen), auch kuenftige Routen. Erlaubt mit Anmelde-Cookie, mit dem Schluessel der
  LoxBerry-Plugin-Seite (zugang.PLUGIN_KOPF) oder, wo LOXPANEL_LOKAL_VERTRAUEN
  gesetzt ist (eingebauter Server der Android-App), vom Geraet selbst.
- Herkunft (alle unter /api und /ws): ein Browser darf sie nur von einer Seite
  dieses Servers aus aufrufen. Abgewiesen wird, was eine fremde Webseite
  ausloest (Origin eines anderen Hosts, Sec-Fetch-Site: cross-site), und ein
  Host-Name, der nach DNS-Rebinding aussieht (zulaessige_hosts).

Die Middleware haengt main() in webvisu.py an."""
from __future__ import annotations

import html
import ipaddress
import logging
import os
from urllib.parse import urlsplit

from aiohttp import web

import zugang

log = logging.getLogger("loxpanel.webvisu")

# Routen unter /api, die OHNE Anmeldung gehen. Alles andere unter /api braucht
# eine: so ist eine neue Einstellungs-Route geschuetzt, ohne dass man daran denkt.
# Offen bleibt, was Displays, Loxone (virtuelle Ausgaenge), Agent und App aufrufen.
OFFEN = frozenset({
    "/api/health",
    "/api/mode", "/api/goto", "/api/notify", "/api/display", "/api/reload",   # Loxone, Kiosk-Apps
    "/api/agent/announce",                                                     # Panel-Agent
    "/api/geraet/ble", "/api/begleiter/melden",                                # LoxPanel-App
    "/api/intercom/talk/start", "/api/intercom/talk/status", "/api/intercom/talk/stop",  # eigener Schluessel
    "/api/zugang", "/api/zugang/anmelden", "/api/zugang/kennwort",             # prueft selbst
    "/api/zugang/abmelden", "/api/zugang/zuruecksetzen",
})
OFFEN_PRAEFIX = ("/api/mode/",)

# Host-Namen, die im Heimnetz ueblich sind. Andere Namen sieht der Server bei
# DNS-Rebinding (eine fremde Seite loest ihren Namen auf die LAN-Adresse auf);
# eigene Namen traegt LOXPANEL_HOSTNAMEN ein (durch Komma getrennt).
# Nicht ".box": das ist eine oeffentliche Endung, ".fritz.box" reicht.
HEIM_ENDUNGEN = (".local", ".lan", ".home", ".internal", ".intranet", ".localdomain",
                 ".home.arpa", ".fritz.box", ".router", ".corp", ".private")

_gewarnt: set[str] = set()


def braucht_anmeldung(pfad: str) -> bool:
    return pfad.startswith("/api/") and pfad not in OFFEN and not pfad.startswith(OFFEN_PRAEFIX)


def _hostname(host: str) -> str:
    """'name:8099' / '[::1]:8099' / '10.0.0.5' -> Name ohne Port, klein."""
    host = (host or "").strip().lower()
    if host.startswith("["):
        return host[1:].split("]", 1)[0]
    if host.count(":") == 1:
        host = host.split(":", 1)[0]
    return host.rstrip(".")


def zulaessiger_host(host: str) -> bool:
    name = _hostname(host)
    if not name:
        return True                     # HTTP/1.0 ohne Host-Kopf (kein Browser)
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        pass
    if name == "localhost" or "." not in name or name.endswith(HEIM_ENDUNGEN):
        return True
    eigene = {_hostname(h) for h in os.environ.get("LOXPANEL_HOSTNAMEN", "").split(",") if h.strip()}
    return name in eigene


def _gleiche_herkunft(origin: str, host: str) -> bool:
    try:
        o = urlsplit(origin)
    except ValueError:
        return False
    if not o.hostname:
        return False
    # Hinter einem Proxy mit TLS kommt https:// an, der Server spricht http:
    # verglichen werden nur Name und Port (Standardport je Schema).
    port = o.port or (443 if o.scheme == "https" else 80)
    h = (host or "").strip().lower()
    hname = _hostname(h)
    try:
        hport = int(h.rsplit(":", 1)[1]) if (h.count(":") == 1 or "]:" in h) else None
    except ValueError:
        return False
    if hport is None:
        hport = port if o.scheme in ("http", "https") else 80
    return o.hostname.lower() == hname and port == hport


def host_fehler(request: web.Request) -> str | None:
    """Host-Name nicht freigegeben -> der Name, sonst None. Hinter einem Reverse
    Proxy steht der Name aus dem Browser in X-Forwarded-Host: der muss auch passen."""
    for host in (request.headers.get("Host", ""),
                 request.headers.get("X-Forwarded-Host", "").split(",")[0]):
        if host and not zulaessiger_host(host):
            name = _hostname(host)
            if name not in _gewarnt:
                _gewarnt.add(name)
                log.warning("Aufruf mit Host-Namen %r abgewiesen (moegliches DNS-Rebinding). "
                            "Eigene Namen in LOXPANEL_HOSTNAMEN eintragen.", name)
            return name
    return None


def herkunft_fehler(request: web.Request) -> str | None:
    """Warum dieser Aufruf von woanders kommt -> Text, sonst None."""
    host = request.headers.get("Host", "")
    name = host_fehler(request)
    if name is not None:
        return f"Host-Name {name!r} ist nicht freigegeben (LOXPANEL_HOSTNAMEN)"
    if request.headers.get("Sec-Fetch-Site", "").lower() == "cross-site":
        return "Aufruf von einer fremden Webseite"
    origin = request.headers.get("Origin")
    # Ein Reverse Proxy setzt den Host oft auf sein Ziel und nennt den Namen
    # aus dem Browser in X-Forwarded-Host (den kann eine fremde Seite nicht setzen)
    if origin is not None and not any(_gleiche_herkunft(origin, h) for h in
                                      (host, request.headers.get("X-Forwarded-Host", "").split(",")[0]) if h):
        return "Aufruf von einer fremden Webseite"
    return None


def lokal_vertraut(request: web.Request) -> bool:
    """Eingebauter Server der App: Aufrufe vom Tablet selbst brauchen keine
    Anmeldung (Kennwort vergessen -> am Tablet /config oeffnen)."""
    if os.environ.get("LOXPANEL_LOKAL_VERTRAUEN") != "1":
        return False
    try:
        return ipaddress.ip_address(request.remote or "").is_loopback
    except ValueError:
        return False


def angemeldet(request: web.Request) -> bool:
    if lokal_vertraut(request):
        return True
    if zugang.plugin_token_ok(request.headers.get(zugang.PLUGIN_KOPF)):
        return True
    return zugang.sitzung_gueltig(request.cookies.get(zugang.COOKIE))


def _abgewiesen(status: int, text: str, **mehr) -> web.Response:
    return web.json_response({"ok": False, "error": text, **mehr}, status=status)


def _host_seite(name: str) -> web.Response:
    """Erklaerung im Browser statt einer Visu, die sich nie verbindet."""
    n = html.escape(name)
    text = (
        "<!DOCTYPE html><html lang='de'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>LoxPanel: Host-Name nicht freigegeben</title></head>"
        "<body style='font-family:system-ui,sans-serif;max-width:40em;margin:3em auto;padding:0 1em;line-height:1.5'>"
        f"<h1>Host-Name „{n}“ ist nicht freigegeben</h1>"
        "<p>LoxPanel antwortet nur unter IP-Adressen, Namen ohne Punkt, Heimnetz-Namen "
        "(z.&nbsp;B. <code>.local</code>, <code>.lan</code>, <code>.fritz.box</code>) und eigens "
        "freigegebenen Namen. Das schützt vor Webseiten, die ihren Namen auf die Adresse im "
        "Heimnetz umbiegen (DNS-Rebinding).</p>"
        f"<p>Um LoxPanel unter <code>{n}</code> zu öffnen, den Namen freigeben:</p><ul>"
        "<li>LoxBerry: im Plugin LoxPanel unter „Eigene Host-Namen“ eintragen.</li>"
        "<li>Docker: Umgebungsvariable <code>LOXPANEL_HOSTNAMEN</code> setzen (mehrere durch Komma) "
        "und den Container neu starten.</li></ul>"
        "<p>Oder LoxPanel über die IP-Adresse öffnen.</p></body></html>")
    return web.Response(status=403, text=text, content_type="text/html",
                        headers={"Cache-Control": "no-store"})


@web.middleware
async def schutz(request: web.Request, handler):
    pfad = request.path
    if not (pfad.startswith("/api/") or pfad == "/ws"):
        # Seiten und Bilder: bei fremdem Host-Namen gleich erklaeren, woran es liegt
        name = host_fehler(request)
        if name is not None:
            return _host_seite(name)
    else:
        grund = herkunft_fehler(request)
        if grund:
            return _abgewiesen(403, grund)
        if braucht_anmeldung(pfad) and not angemeldet(request):
            return _abgewiesen(401, "Anmeldung nötig", anmelden=True, einrichten=not zugang.eingerichtet())
    return await handler(request)


# ---- /api/zugang ----

_bremse = zugang.Bremse()


def _cookie_setzen(request: web.Request, resp: web.Response) -> None:
    wert = zugang.sitzung_neu()
    if wert:
        resp.set_cookie(zugang.COOKIE, wert, max_age=zugang.SITZUNG_TAGE * 86400, path="/",
                        httponly=True, samesite="Strict",
                        secure=request.headers.get("X-Forwarded-Proto", request.scheme) == "https")


async def _json(request: web.Request) -> dict:
    try:
        d = await request.json()
    except ValueError:
        d = None
    return d if isinstance(d, dict) else {}


async def api_zugang(request: web.Request) -> web.Response:
    """GET: {eingerichtet, angemeldet} fuer den Konfigurator."""
    return web.json_response({"ok": True, "eingerichtet": zugang.eingerichtet(),
                              "angemeldet": angemeldet(request)},
                             headers={"Cache-Control": "no-store"})


async def api_zugang_anmelden(request: web.Request) -> web.Response:
    """POST {kennwort}: richtig -> Anmelde-Cookie."""
    wer = request.remote or "?"
    warte = _bremse.gesperrt(wer)
    if warte:
        return _abgewiesen(429, f"Zu viele Fehlversuche – bitte {warte} s warten.")
    if not zugang.eingerichtet():
        return _abgewiesen(409, "Noch kein Kennwort festgelegt.", einrichten=True)
    d = await _json(request)
    if not zugang.kennwort_pruefen(d.get("kennwort")):
        _bremse.fehler(wer)
        log.warning("Anmeldung am Konfigurator fehlgeschlagen (%s)", wer)
        return _abgewiesen(403, "Kennwort falsch.")
    _bremse.ok(wer)
    resp = web.json_response({"ok": True})
    _cookie_setzen(request, resp)
    return resp


async def api_zugang_kennwort(request: web.Request) -> web.Response:
    """POST {kennwort}: Kennwort festlegen (noch keines: jeder, sonst nur
    angemeldet). Danach gilt nur noch die Anmeldung dieses Aufrufs."""
    if zugang.eingerichtet() and not angemeldet(request):
        return _abgewiesen(401, "Anmeldung nötig", anmelden=True, einrichten=False)
    d = await _json(request)
    fehler = zugang.kennwort_ok(d.get("kennwort"))
    if fehler:
        return _abgewiesen(400, fehler)
    try:
        zugang.kennwort_setzen(d["kennwort"])
    except OSError as err:
        return _abgewiesen(500, f"Kennwort nicht gespeichert: {err}")
    resp = web.json_response({"ok": True})
    if not zugang.plugin_token_ok(request.headers.get(zugang.PLUGIN_KOPF)):
        _cookie_setzen(request, resp)   # die Plugin-Seite braucht kein Cookie
    return resp


async def api_zugang_abmelden(request: web.Request) -> web.Response:
    resp = web.json_response({"ok": True})
    resp.del_cookie(zugang.COOKIE, path="/")
    return resp


async def api_zugang_zuruecksetzen(request: web.Request) -> web.Response:
    """POST: Kennwort entfernen. Nur die LoxBerry-Plugin-Seite und das Geraet
    selbst (LOXPANEL_LOKAL_VERTRAUEN), nicht der Browser: wer das Kennwort
    vergessen hat, hat kein Cookie mehr."""
    if not (lokal_vertraut(request) or zugang.plugin_token_ok(request.headers.get(zugang.PLUGIN_KOPF))):
        return _abgewiesen(403, "Zurücksetzen nur über die LoxBerry-Plugin-Seite oder am Gerät selbst.")
    try:
        zugang.zuruecksetzen()
    except OSError as err:
        return _abgewiesen(500, str(err))
    return web.json_response({"ok": True})
