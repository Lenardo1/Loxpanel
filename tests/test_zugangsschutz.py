"""Zugangsschutz: Kennwort des Konfigurators, Herkunftspruefung, Plugin-Schluessel
(bin/zugang.py, bin/routen/schutz.py) und die Pruefungen fuer Befehle, Icons,
Cover und gespeicherte Kennwoerter.

Start im Repo:  python -m pytest tests/test_zugangsschutz.py
Braucht aiohttp, pytest und pytest-aiohttp."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import zugang  # noqa: E402
from miniserver import befehl_ok, icon_pfad_ok  # noqa: E402
from routen import schutz as S  # noqa: E402
from routen.einstellungen import _grafana_eingabe  # noqa: E402
import medien  # noqa: E402
from medien import cover_ziel_ok as _cover_ziel_ok  # noqa: E402
from routen import medien as RM  # noqa: E402

UUID = "0b734138-037d-034e-ffff403fb0c34b9e"


@pytest.fixture
def ordner(tmp_path, monkeypatch):
    monkeypatch.setattr(zugang, "ZUGANG_FILE", tmp_path / "zugang.json")
    monkeypatch.setattr(zugang, "PLUGIN_TOKEN_FILE", tmp_path / "plugin-token")
    monkeypatch.setattr(zugang, "RUNDEN", 1000)   # Tests schnell
    monkeypatch.delenv("LOXPANEL_LOKAL_VERTRAUEN", raising=False)
    monkeypatch.delenv("LOXPANEL_HOSTNAMEN", raising=False)
    monkeypatch.setattr(S, "_bremse", zugang.Bremse())
    return tmp_path


async def _ok(request):
    return web.json_response({"ok": True})


async def _ws(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    await ws.close()
    return ws


@pytest.fixture
async def client(aiohttp_client, ordner):
    app = web.Application(middlewares=[S.schutz])
    app.router.add_get("/", _ok)
    app.router.add_get("/api/meta", _ok)             # Einstellung
    app.router.add_post("/api/settings/grafana", _ok)
    app.router.add_post("/api/intercom/geraete", _ok)
    app.router.add_get("/api/mode/{mode}", _ok)      # Loxone, offen
    app.router.add_post("/api/notify", _ok)
    app.router.add_get("/api/health", _ok)
    app.router.add_get("/api/neue/einstellung", _ok)   # kuenftige Route: geschuetzt ohne Eintrag
    app.router.add_get("/ws", _ws)
    app.router.add_get("/api/zugang", S.api_zugang)
    app.router.add_post("/api/zugang/anmelden", S.api_zugang_anmelden)
    app.router.add_post("/api/zugang/kennwort", S.api_zugang_kennwort)
    app.router.add_post("/api/zugang/abmelden", S.api_zugang_abmelden)
    app.router.add_post("/api/zugang/zuruecksetzen", S.api_zugang_zuruecksetzen)
    return await aiohttp_client(app)


# ---- Anmeldung ----

async def test_einstellungen_brauchen_anmeldung_visu_und_loxone_nicht(client):
    r = await client.get("/api/meta")
    assert r.status == 401
    j = await r.json()
    assert j["anmelden"] and j["einrichten"]
    assert (await client.post("/api/intercom/geraete", json={})).status == 401
    assert (await client.post("/api/settings/grafana", json={})).status == 401
    assert (await client.get("/api/neue/einstellung")).status == 401
    for pfad in ("/", "/api/mode/gaeste", "/api/health"):
        assert (await client.get(pfad)).status == 200
    assert (await client.post("/api/notify", data="text=x")).status == 200


async def test_einrichten_anmelden_abmelden(client):
    assert (await client.post("/api/zugang/kennwort", json={"kennwort": "kurz"})).status == 400
    r = await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"})
    assert r.status == 200 and zugang.COOKIE in r.cookies
    assert "geheim123" not in zugang.ZUGANG_FILE.read_text()
    assert (await client.get("/api/meta")).status == 200
    # Ein zweites Festlegen ohne Anmeldung geht nicht mehr
    await client.post("/api/zugang/abmelden")
    client.session.cookie_jar.clear()
    assert (await client.get("/api/meta")).status == 401
    assert (await client.post("/api/zugang/kennwort", json={"kennwort": "fremd1234"})).status == 401
    assert (await client.post("/api/zugang/anmelden", json={"kennwort": "falsch!!"})).status == 403
    r = await client.post("/api/zugang/anmelden", json={"kennwort": "geheim123"})
    assert r.status == 200
    assert (await client.get("/api/meta")).status == 200
    assert (await (await client.get("/api/zugang")).json())["angemeldet"]


async def test_neues_kennwort_beendet_alte_anmeldungen(client):
    await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"})
    alt = zugang.sitzung_neu()
    assert zugang.sitzung_gueltig(alt)
    r = await client.post("/api/zugang/kennwort", json={"kennwort": "anderes123"})
    assert r.status == 200
    assert not zugang.sitzung_gueltig(alt)
    assert (await client.get("/api/meta")).status == 200   # dieser Browser hat das neue Cookie


async def test_gefaelschtes_cookie_gilt_nicht(client):
    await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"})
    client.session.cookie_jar.clear()
    client.session.cookie_jar.update_cookies({zugang.COOKIE: "99999999999.abc"})
    assert (await client.get("/api/meta")).status == 401


async def test_fehlversuche_werden_gebremst(client):
    await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"})
    for _ in range(zugang.Bremse.FREI):
        await client.post("/api/zugang/anmelden", json={"kennwort": "falsch!!"})
    r = await client.post("/api/zugang/anmelden", json={"kennwort": "geheim123"})
    assert r.status == 429


async def test_plugin_schluessel(client):
    t = zugang.plugin_token()
    assert len(t) == 64 and (zugang.PLUGIN_TOKEN_FILE.stat().st_mode & 0o777) == 0o644
    assert (await client.get("/api/meta", headers={zugang.PLUGIN_KOPF: "x" * 64})).status == 401
    assert (await client.get("/api/meta", headers={zugang.PLUGIN_KOPF: t})).status == 200
    # Plugin-Seite setzt und loescht das Kennwort, der Browser darf nur setzen
    r = await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"}, headers={zugang.PLUGIN_KOPF: t})
    assert r.status == 200 and zugang.eingerichtet()
    client.session.cookie_jar.clear()
    assert (await client.post("/api/zugang/zuruecksetzen")).status == 403
    assert (await client.post("/api/zugang/zuruecksetzen", headers={zugang.PLUGIN_KOPF: t})).status == 200
    assert not zugang.eingerichtet()


async def test_lokal_vertraut_nur_mit_schalter(client, monkeypatch):
    await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"})
    client.session.cookie_jar.clear()
    assert (await client.get("/api/meta")).status == 401          # Test-Client kommt von 127.0.0.1
    monkeypatch.setenv("LOXPANEL_LOKAL_VERTRAUEN", "1")
    assert (await client.get("/api/meta")).status == 200


# ---- Herkunft ----

async def test_fremde_webseite_wird_abgewiesen(client):
    eigen = f"http://{client.host}:{client.port}"
    assert (await client.post("/api/notify", data="{}", headers={"Origin": "http://evil.example"})).status == 403
    assert (await client.get("/api/mode/x", headers={"Sec-Fetch-Site": "cross-site"})).status == 403
    assert (await client.post("/api/notify", data="{}", headers={"Origin": eigen})).status == 200
    assert (await client.get("/api/mode/x", headers={"Sec-Fetch-Site": "same-origin"})).status == 200
    # Login ueber eine fremde Seite ebenso
    r = await client.post("/api/zugang/kennwort", json={"kennwort": "geheim123"}, headers={"Origin": "http://evil.example"})
    assert r.status == 403 and not zugang.eingerichtet()


async def test_websocket_von_fremder_seite(client):
    eigen = f"http://{client.host}:{client.port}"
    with pytest.raises(Exception):
        await client.ws_connect("/ws", headers={"Origin": "http://evil.example"})
    ws = await client.ws_connect("/ws", headers={"Origin": eigen})
    await ws.close()


async def test_dns_rebinding_host(client, monkeypatch):
    assert (await client.get("/api/mode/x", headers={"Host": "evil.example:8099"})).status == 403
    for host in ("10.0.0.55:8099", "loxberry:8099", "loxberry.fritz.box", "panel.local", "[::1]:8099"):
        assert (await client.get("/api/mode/x", headers={"Host": host})).status == 200, host
    monkeypatch.setenv("LOXPANEL_HOSTNAMEN", "lox.example.de, x.y")
    assert (await client.get("/api/mode/x", headers={"Host": "lox.example.de:8099"})).status == 200
    # Seiten unter fremdem Namen: Erklaerung im Browser statt stummer Visu
    r = await client.get("/", headers={"Host": "evil.example"})
    assert r.status == 403 and "LOXPANEL_HOSTNAMEN" in await r.text()
    assert "&lt;b&gt;" in await (await client.get("/", headers={"Host": "<b>.example"})).text()
    assert (await client.get("/", headers={"Host": "lox.example.de"})).status == 200
    # .box ist eine oeffentliche Endung, .fritz.box bleibt Heimnetz
    assert not S.zulaessiger_host("angreifer.box") and S.zulaessiger_host("loxberry.fritz.box")


async def test_rebinding_hinter_proxy(client):
    """Proxy schreibt Host um, der Name aus dem Browser steht in X-Forwarded-Host."""
    kopf = {"Host": "127.0.0.1:8099", "X-Forwarded-Host": "evil.example", "Origin": "http://evil.example"}
    assert (await client.get("/api/mode/x", headers=kopf)).status == 403
    kopf = {"Host": "127.0.0.1:8099", "X-Forwarded-Host": "panel.lan", "Origin": "http://panel.lan"}
    assert (await client.get("/api/mode/x", headers=kopf)).status == 200


def test_gleiche_herkunft_hinter_proxy():
    assert S._gleiche_herkunft("https://lox.example.de", "lox.example.de")
    assert S._gleiche_herkunft("http://10.0.0.5:8099", "10.0.0.5:8099")
    assert not S._gleiche_herkunft("http://10.0.0.5:8098", "10.0.0.5:8099")
    assert not S._gleiche_herkunft("null", "10.0.0.5:8099")


# ---- gespeicherte Kennwoerter ----

def test_grafana_token_nur_fuer_dieselbe_adresse():
    alt = {"url": "http://10.0.0.55:3000", "user": "", "token": "TOK", "pass": ""}
    assert _grafana_eingabe({"url": "10.0.0.55:3000"}, alt)["token"] == "TOK"
    assert _grafana_eingabe({"url": "http://evil.example:3000"}, alt)["token"] == ""
    alt = {"url": "http://10.0.0.55:3000", "user": "admin", "token": "", "pass": "PW"}
    assert _grafana_eingabe({"url": "10.0.0.55:3000", "user": "admin"}, alt)["pass"] == "PW"
    assert _grafana_eingabe({"url": "10.0.0.55:3000", "user": "anderer"}, alt)["pass"] == ""
    assert _grafana_eingabe({"url": "10.0.0.66:3000", "user": "admin"}, alt)["pass"] == ""


async def test_kamera_passwort_nur_fuer_dieselbe_kamera(monkeypatch):
    from routen import intercom as R
    speicher = {"intercom": {UUID: {"url": "http://10.0.0.9/mjpg", "user": "u", "pass": "PW"}}}
    monkeypatch.setattr(R, "_load_cfg", lambda: __import__("copy").deepcopy(speicher))
    monkeypatch.setattr(R, "_write_cfg", lambda c: (speicher.clear(), speicher.update(c)))
    monkeypatch.setattr(R, "_intercom_config", lambda: {})

    class _Req:
        app = {"app": type("A", (), {})()}

        def __init__(self, d):
            self._d = d

        async def json(self):
            return self._d

    await R.api_settings_intercom(_Req({"intercoms": {UUID: {"url": "http://10.0.0.9/mjpg", "user": "u"}}}))
    assert speicher["intercom"][UUID]["pass"] == "PW"
    await R.api_settings_intercom(_Req({"intercoms": {UUID: {"url": "http://evil.example/x", "user": "u"}}}))
    assert "pass" not in speicher["intercom"][UUID]


# ---- Befehle, Icons, Cover ----

@pytest.mark.parametrize("uuid,cmd", [
    (UUID, "on"), (UUID, "pulse"), (UUID, "manualPosition/42.5"), (UUID, "roomfav/play/3"),
    (UUID + "/AQ1", "off"), (UUID, "hsv(120,100,50)"), (UUID, "Hallo%20Welt%3F"), (UUID, "-3"),
])
def test_befehl_erlaubt(uuid, cmd):
    assert befehl_ok(uuid, cmd)


@pytest.mark.parametrize("uuid,cmd", [
    ("../../dev/cfg", "x"), (UUID + "/../../dev", "x"), ("abc", "on"), (UUID, "on?x=1"),
    (UUID, "../../dev/sys/reboot"), (UUID, "%2e%2e/x"), (UUID, "on#x"), (UUID, "a b"), (None, "on"),
])
def test_befehl_abgewiesen(uuid, cmd):
    assert not befehl_ok(uuid, cmd)


def test_icon_pfade():
    assert icon_pfad_ok("IconsFilled/lightbulb.svg")
    assert icon_pfad_ok("00000000-0000-0020-2000000000000000.svg")
    assert icon_pfad_ok("101f3ece-0005-7ffa-ffffaba260ecd863.png")
    for p in ("jdev/cfg/version?x=.png",   # Beispiel aus der Meldung (/icon?p=jdev%2Fcfg%2Fversion%3Fx%3D.png)
              "IconsFilled/x.svg?x=.png", "jdev/sps/io/" + UUID + "/pulse?.svg", "jdev/sps/io/x/On.svg", "dev/fsget/x.png",
              "a/../jdev/x.svg", "x.svg?y", "x%3F.svg", "/jdev/x.svg", "x.txt"):
        assert not icon_pfad_ok(p), p


def test_cover_ziele():
    assert _cover_ziel_ok("http://10.0.0.20:7091/cover.jpg")
    assert _cover_ziel_ok("https://i.scdn.co/image/abc")
    for u in ("http://127.0.0.1:8099/api/settings", "http://localhost/x", "http://169.254.169.254/latest",
              "http://[::1]/x", "http://0.0.0.0/x"):
        assert not _cover_ziel_ok(u), u


def test_cover_typen():
    assert medien.cover_typ_ok("image/jpeg") and medien.cover_typ_ok("image/png; charset=x")
    for t in ("text/html", "image/svg+xml", "application/octet-stream", "", "text/html; image/png"):
        assert not medien.cover_typ_ok(t), t


@pytest.fixture
async def cover(aiohttp_client, aiohttp_server):
    """Ein fremder Server mit Bild, HTML und Weiterleitung, davor /cover."""
    async def bild(r):
        return web.Response(body=b"\xff\xd8jpeg", content_type="image/jpeg")

    async def gross(r):
        # 1 MB in kleinen Teilen mit Pausen, wie ein langsamer Audioserver
        resp = web.StreamResponse(headers={"Content-Type": "image/jpeg"})
        await resp.prepare(r)
        for _ in range(64):
            await resp.write(b"\xab" * 16384)
            await asyncio.sleep(0.002)
        await resp.write_eof()
        return resp

    async def zu_gross(r):
        return web.Response(body=b"\0" * (medien.COVER_MAX_BYTES + 1), content_type="image/png")

    async def html(r):
        return web.Response(text="<script>alert(1)</script>", content_type="text/html")

    async def weiter(r):
        raise web.HTTPFound(r.query["zu"])

    quelle = web.Application()
    quelle.router.add_get("/bild.jpg", bild)
    quelle.router.add_get("/gross.jpg", gross)
    quelle.router.add_get("/zu-gross.png", zu_gross)
    quelle.router.add_get("/seite", html)
    quelle.router.add_get("/weiter", weiter)
    q = await aiohttp_server(quelle, host="127.0.0.1")
    # Die Quelle steht im Test auf 127.0.0.1; unter "lan-host" sieht der Server sie als Heimnetz
    basis = f"http://lan-host:{q.port}"

    class _App(medien.Medien):
        icon_session = None

    app_obj = _App()
    resolver = type("R", (), {})

    async def _resolve(self, host, port=0, family=0):
        return [{"hostname": host, "host": "127.0.0.1", "port": port, "family": 2, "proto": 0, "flags": 0}]

    async def _close(self):
        pass
    resolver.resolve, resolver.close = _resolve, _close
    import aiohttp
    app_obj.icon_session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(resolver=resolver()))
    a = web.Application()
    a["app"] = app_obj
    a.router.add_get("/cover", RM.cover_handler)
    c = await aiohttp_client(a)
    yield c, basis
    await app_obj.icon_session.close()


async def test_cover_nur_ausgegebene_bilder(cover):
    from urllib.parse import quote
    c, basis = cover
    url = basis + "/bild.jpg"
    assert (await c.get("/cover?u=" + quote(url, safe=""))).status == 400      # nie ausgegeben
    link = medien.cover_link(url)
    r = await c.get(link)
    assert r.status == 200 and r.content_type == "image/jpeg"
    assert r.headers["X-Content-Type-Options"] == "nosniff" and "sandbox" in r.headers["Content-Security-Policy"]
    # HTML liefert /cover nicht aus, auch wenn die Adresse ausgegeben wurde
    assert (await c.get(medien.cover_link(basis + "/seite"))).status == 404
    # Weiterleitung auf den Server selbst wird nicht verfolgt
    zu = quote("http://127.0.0.1:1/api/settings", safe="")
    assert (await c.get(medien.cover_link(basis + "/weiter?zu=" + zu))).status == 404
    # Weiterleitung auf ein Bild im Heimnetz schon
    zu = quote(basis + "/bild.jpg", safe="")
    assert (await c.get(medien.cover_link(basis + "/weiter?zu=" + zu))).status == 200


async def test_cover_gross_kommt_ganz_an(cover):
    c, basis = cover
    r = await c.get(medien.cover_link(basis + "/gross.jpg"))
    assert r.status == 200
    assert len(await r.read()) == 64 * 16384
    assert (await c.get(medien.cover_link(basis + "/zu-gross.png"))).status == 404


def test_offene_routen_gibt_es_wirklich():
    """Jede offene Route steht in der Routentabelle von webvisu (Tippfehler
    hiesse: die echte Route ist geschuetzt, die Ausnahme wirkt nirgends)."""
    import re
    quelle = (Path(__file__).resolve().parent.parent / "bin" / "webvisu.py").read_text(encoding="utf-8")
    routen = set(re.findall(r'add_(?:get|post)\("(/api/[^"{]*)', quelle))
    assert S.OFFEN <= routen, S.OFFEN - routen
