"""Loxone-Icon-Bibliothek (bin/loxlib.py, /api/loxicons, /loxlib): Plugin-Ordner
oder Miniserver.

Start im Repo:  python -m pytest tests/test_loxlib.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import loxlib  # noqa: E402
from routen import medien as M  # noqa: E402

SVG = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M0 0h1v1z"/></svg>'


class Miniserver:
    """Ersatz fuer App.fetch_icon: liefert die Icons aus `icons`, zaehlt die Abrufe."""

    def __init__(self, icons: dict):
        self.icons = icons
        self.abrufe: list = []

    async def fetch_icon(self, pfad: str):
        self.abrufe.append(pfad)
        body = self.icons.get(pfad)
        return (body, "image/svg+xml") if body is not None else None


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    """Leerer Ordner des LoxoneIcons-Plugins, kein LoxBerry eingetragen."""
    import loxberry
    monkeypatch.setattr(loxlib, "LOXLIB_DIR", str(tmp_path))
    monkeypatch.setattr(loxberry, "loxpanel_url", lambda: "")
    return tmp_path


async def _visu(aiohttp_client, ms: Miniserver):
    a = web.Application()
    a["app"] = ms
    a.router.add_get("/api/loxicons", M.loxicons_handler)
    a.router.add_get("/loxlib", M.loxlib_handler)
    return await aiohttp_client(a)


def test_namenliste_liegt_bei():
    namen = loxlib._bekannte_namen()
    assert len(namen) > 500
    assert all(loxlib.gueltig(n) for n in namen)


def test_ohne_plugin_kommen_die_namen_aus_der_liste(plugin):
    assert loxlib.quelle() == "miniserver"
    assert len(loxlib.namen()) > 500


def test_mit_plugin_gilt_nur_der_plugin_ordner(plugin):
    (plugin / "eigen.svg").write_bytes(SVG)
    assert loxlib.quelle() == "plugin"
    assert loxlib.namen() == ["eigen.svg"]


async def test_icon_vom_miniserver(plugin, aiohttp_client):
    ms = Miniserver({"IconsFilled/eco-lightbulb.svg": SVG})
    c = await _visu(aiohttp_client, ms)
    r = await c.get("/loxlib", params={"n": "eco-lightbulb.svg"})
    assert r.status == 200 and r.content_type == "image/svg+xml"
    assert await r.read() == SVG
    assert ms.abrufe == ["IconsFilled/eco-lightbulb.svg"]


async def test_kein_svg_vom_miniserver_ist_404(plugin, aiohttp_client):
    ms = Miniserver({"IconsFilled/x.svg": b"<html>Fehler</html>"})
    c = await _visu(aiohttp_client, ms)
    assert (await c.get("/loxlib", params={"n": "x.svg"})).status == 404
    assert (await c.get("/loxlib", params={"n": "fehlt.svg"})).status == 404


async def test_plugin_ordner_geht_vor(plugin, aiohttp_client):
    (plugin / "eco-lightbulb.svg").write_bytes(SVG)
    ms = Miniserver({"IconsFilled/anderes.svg": SVG})
    c = await _visu(aiohttp_client, ms)
    assert (await c.get("/loxlib", params={"n": "eco-lightbulb.svg"})).status == 200
    assert (await c.get("/loxlib", params={"n": "anderes.svg"})).status == 404   # mit Plugin nur dessen Icons
    assert ms.abrufe == []


@pytest.mark.parametrize("name", ["../loxpanel.cfg", "a/b.svg", "x.png", "..svg", ".x.svg", ""])
async def test_nur_flache_svg_namen(plugin, aiohttp_client, name):
    ms = Miniserver({})
    c = await _visu(aiohttp_client, ms)
    assert (await c.get("/loxlib", params={"n": name})).status == 400
    assert ms.abrufe == []


async def test_api_nennt_namen_und_quelle(plugin, aiohttp_client):
    c = await _visu(aiohttp_client, Miniserver({}))
    j = await (await c.get("/api/loxicons")).json()
    assert j["quelle"] == "miniserver" and "eco-lightbulb.svg" in j["icons"]


# ---- LoxBerry (Einstellungen -> LoxBerry-Plugins) ----

import loxberry  # noqa: E402


@pytest.fixture
def lb_aus(monkeypatch):
    monkeypatch.setattr(loxlib, "_speicher", {})
    monkeypatch.setattr(loxberry, "loxpanel_url", lambda: "")


async def _loxberry(aiohttp_client, monkeypatch, icons: dict):
    """Ersatz fuer das LoxPanel-Plugin auf dem LoxBerry; merkt sich die Anfragen."""
    anfragen: list = []

    async def lib(request):
        anfragen.append((request.query.get("n"), request.headers.get(loxlib.WEITER_KOPF)))
        body = icons.get(request.query.get("n", ""))
        return web.Response(body=body, content_type="image/svg+xml") if body else web.Response(status=404)

    a = web.Application()
    a.router.add_get("/loxlib", lib)
    c = await aiohttp_client(a)
    url = str(c.make_url("")).rstrip("/")
    monkeypatch.setattr(loxlib, "_speicher", {})
    monkeypatch.setattr(loxberry, "loxpanel_url", lambda: url)
    return anfragen


async def test_icon_vom_loxberry_und_gemerkt(plugin, aiohttp_client, monkeypatch):
    anfragen = await _loxberry(aiohttp_client, monkeypatch, {"eco-lightbulb.svg": SVG})
    ms = Miniserver({})
    c = await _visu(aiohttp_client, ms)
    assert loxlib.quelle() == "loxberry"
    for _ in range(2):
        r = await c.get("/loxlib", params={"n": "eco-lightbulb.svg"})
        assert r.status == 200 and await r.read() == SVG
    assert anfragen == [("eco-lightbulb.svg", "1")]     # einmal, mit Weiterleitungs-Kopf
    assert ms.abrufe == []
    await loxlib.schliessen()


async def test_loxberry_ohne_icon_dann_miniserver(plugin, aiohttp_client, monkeypatch):
    await _loxberry(aiohttp_client, monkeypatch, {})
    ms = Miniserver({"IconsFilled/8-ball.svg": SVG})
    c = await _visu(aiohttp_client, ms)
    assert (await c.get("/loxlib", params={"n": "8-ball.svg"})).status == 200
    assert ms.abrufe == ["IconsFilled/8-ball.svg"]
    await loxlib.schliessen()


async def test_weitergeleitete_anfrage_wird_nicht_nochmal_weitergeleitet(plugin, aiohttp_client, monkeypatch):
    anfragen = await _loxberry(aiohttp_client, monkeypatch, {"8-ball.svg": SVG})
    ms = Miniserver({"IconsFilled/8-ball.svg": SVG})
    c = await _visu(aiohttp_client, ms)
    r = await c.get("/loxlib", params={"n": "8-ball.svg"}, headers={loxlib.WEITER_KOPF: "1"})
    assert r.status == 200
    assert anfragen == [] and ms.abrufe == ["IconsFilled/8-ball.svg"]


def test_ohne_loxberry_miniserver(plugin, lb_aus):
    assert loxlib.quelle() == "miniserver"


@pytest.mark.parametrize("roh,host", [("10.0.0.55", "10.0.0.55"), ("http://10.0.0.55:8099/", "10.0.0.55"),
                                      ("loxberry.local", "loxberry.local"), ("a b", ""), ("", ""),
                                      ("http://u:p@x/", "")])
def test_host_pruefen(roh, host):
    assert loxberry.host_pruefen(roh) == host


async def test_erkennen(aiohttp_client, monkeypatch):
    async def ok(request):
        return web.Response(text='{"version": "13.1.8"}' if request.path == "/grafana" else '{"icons": ["eco-lightbulb.svg", "8-ball.svg"]}')

    a = web.Application()
    a.router.add_get("/grafana", ok)
    a.router.add_get("/loxpanel", ok)
    c = await aiohttp_client(a)
    port = c.port
    monkeypatch.setattr(loxberry, "PLUGINS", (
        ("loxpanel", "LoxPanel", "http://{h}:{p}/loxpanel", "Icons", "loxberry"),
        ("grafana", "Grafana", "http://{h}:" + str(port) + "/grafana", "Verlauf", "loxberry"),
        ("fehlt", "Fehlt", "http://{h}:{p}/gibtsnicht", "-", "audio"),
    ))
    erg = {e["key"]: e for e in await loxberry.erkennen("127.0.0.1", port)}
    assert erg["loxpanel"]["ok"] and erg["loxpanel"]["detail"] == "2 Icons"
    assert erg["grafana"]["ok"] and erg["grafana"]["detail"] == "Version 13.1.8"
    assert not erg["fehlt"]["ok"] and erg["fehlt"]["detail"] == "HTTP 404"
    # Je Rubrik nur ihre Plugins
    assert [e["key"] for e in await loxberry.erkennen("127.0.0.1", port, "audio")] == ["fehlt"]
    assert {e["key"] for e in await loxberry.erkennen("127.0.0.1", port, "loxberry")} == {"loxpanel", "grafana"}


def test_plugins_gruppen():
    gruppe = {k: g for k, _n, _u, _z, g in loxberry.PLUGINS}
    assert gruppe["sonos4lox"] == gruppe["audioserver4home"] == "audio"
    assert gruppe["motioneye"] == "kamera"
    assert {k for k, g in gruppe.items() if g == "loxberry"} == {"loxpanel", "loxoneicons", "stats4lox", "grafana"}


async def test_motioneye_kameras(aiohttp_client, monkeypatch):
    async def wurzel(request):
        return web.Response(text="<html>motionEye</html>")

    async def liste(request):
        return web.json_response({"cameras": [{"id": 1, "name": "Garten"}, {"id": 2, "name": "Einfahrt"}]})

    a = web.Application()
    a.router.add_get("/", wurzel)
    a.router.add_get("/config/list", liste)
    c = await aiohttp_client(a)
    monkeypatch.setattr(loxberry, "PLUGINS", (("motioneye", "motionEye", "http://{h}:" + str(c.port) + "/", "Kameras", "kamera"),))
    (e,) = await loxberry.erkennen("127.0.0.1", 1, "kamera")
    assert e["ok"] and e["detail"] == "2 Kameras" and e["kameras"] == ["Garten", "Einfahrt"]
