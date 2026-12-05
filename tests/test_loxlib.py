"""Loxone-Icon-Bibliothek (bin/loxlib.py, /api/loxicons, /loxlib): Plugin-Ordner,
Zwischenspeicher und Laden bei Loxone.

Start im Repo:  python -m pytest tests/test_loxlib.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

import loxlib  # noqa: E402
from routen import medien as M  # noqa: E402

SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h1v1z"/></svg>'


@pytest.fixture
def ordner(tmp_path, monkeypatch):
    """Leerer Plugin-Ordner und Zwischenspeicher, online erlaubt, kein Fehlerspeicher."""
    plugin, cache = tmp_path / "plugin", tmp_path / "cache"
    plugin.mkdir()
    monkeypatch.setattr(loxlib, "LOXLIB_DIR", str(plugin))
    monkeypatch.setattr(loxlib, "CACHE_DIR", cache)
    monkeypatch.setattr(loxlib, "ONLINE", True)
    monkeypatch.setattr(loxlib, "_fehler", {})
    return plugin, cache


async def _loxone(aiohttp_client, monkeypatch, antworten: dict):
    """Ersatz fuer die Loxone-Ablage; zaehlt die Abrufe je Name."""
    abrufe: dict = {}

    async def icon(request):
        n = request.match_info["name"]
        abrufe[n] = abrufe.get(n, 0) + 1
        if n not in antworten:
            return web.Response(status=404)
        return web.Response(body=antworten[n], content_type="image/svg+xml")

    a = web.Application()
    a.router.add_get("/icons/{name}", icon)
    c = await aiohttp_client(a)
    monkeypatch.setattr(loxlib, "LOXLIB_URL", str(c.make_url("/icons/")))
    return abrufe


async def _visu(aiohttp_client):
    a = web.Application()
    a.router.add_get("/api/loxicons", M.loxicons_handler)
    a.router.add_get("/loxlib", M.loxlib_handler)
    a.on_cleanup.append(lambda _a: loxlib.schliessen())
    return await aiohttp_client(a)


def test_namenliste_liegt_bei():
    namen = loxlib._bekannte_namen()
    assert len(namen) > 500
    assert all(loxlib.gueltig(n) for n in namen)


def test_ohne_plugin_kommen_die_namen_aus_der_liste(ordner):
    assert loxlib.quelle() == "loxone"
    assert len(loxlib.namen()) > 500


def test_mit_plugin_gilt_nur_der_plugin_ordner(ordner):
    plugin, _ = ordner
    (plugin / "eigen.svg").write_bytes(SVG)
    assert loxlib.quelle() == "plugin"
    assert loxlib.namen() == ["eigen.svg"]


def test_offline_nur_der_zwischenspeicher(ordner, monkeypatch):
    _, cache = ordner
    monkeypatch.setattr(loxlib, "ONLINE", False)
    assert loxlib.quelle() == "" and loxlib.namen() == []
    cache.mkdir()
    (cache / "eco-lightbulb.svg").write_bytes(SVG)
    assert loxlib.quelle() == "zwischenspeicher"
    assert loxlib.namen() == ["eco-lightbulb.svg"]


async def test_icon_wird_geladen_und_gemerkt(ordner, aiohttp_client, monkeypatch):
    _, cache = ordner
    abrufe = await _loxone(aiohttp_client, monkeypatch, {"eco-lightbulb.svg": SVG})
    c = await _visu(aiohttp_client)
    for _ in range(2):
        r = await c.get("/loxlib", params={"n": "eco-lightbulb.svg"})
        assert r.status == 200 and r.content_type == "image/svg+xml"
        assert await r.read() == SVG
    assert abrufe == {"eco-lightbulb.svg": 1}          # das zweite Mal aus dem Zwischenspeicher
    assert (cache / "eco-lightbulb.svg").read_bytes() == SVG


async def test_kein_svg_wird_nicht_gemerkt(ordner, aiohttp_client, monkeypatch):
    _, cache = ordner
    abrufe = await _loxone(aiohttp_client, monkeypatch, {"x.svg": b"<html>Fehler</html>"})
    c = await _visu(aiohttp_client)
    assert (await c.get("/loxlib", params={"n": "x.svg"})).status == 404
    assert (await c.get("/loxlib", params={"n": "x.svg"})).status == 404
    assert abrufe == {"x.svg": 1}                   # Fehlschlag wird nicht sofort wiederholt
    assert not (cache / "x.svg").exists()


async def test_offline_wird_nichts_geladen(ordner, aiohttp_client, monkeypatch):
    abrufe = await _loxone(aiohttp_client, monkeypatch, {"eco-lightbulb.svg": SVG})
    monkeypatch.setattr(loxlib, "ONLINE", False)
    c = await _visu(aiohttp_client)
    assert (await c.get("/loxlib", params={"n": "eco-lightbulb.svg"})).status == 404
    assert abrufe == {}


async def test_plugin_ordner_geht_vor(ordner, aiohttp_client, monkeypatch):
    plugin, _ = ordner
    (plugin / "eco-lightbulb.svg").write_bytes(SVG)
    abrufe = await _loxone(aiohttp_client, monkeypatch, {"anderes.svg": SVG})
    c = await _visu(aiohttp_client)
    assert (await c.get("/loxlib", params={"n": "eco-lightbulb.svg"})).status == 200
    assert (await c.get("/loxlib", params={"n": "anderes.svg"})).status == 404   # mit Plugin nichts von Loxone
    assert abrufe == {}


@pytest.mark.parametrize("name", ["../loxpanel.cfg", "a/b.svg", "x.png", "..svg", ".x.svg", ""])
async def test_nur_flache_svg_namen(ordner, aiohttp_client, monkeypatch, name):
    abrufe = await _loxone(aiohttp_client, monkeypatch, {})
    c = await _visu(aiohttp_client)
    assert (await c.get("/loxlib", params={"n": name})).status == 400
    assert abrufe == {}


async def test_api_nennt_namen_und_quelle(ordner, aiohttp_client):
    c = await _visu(aiohttp_client)
    j = await (await c.get("/api/loxicons")).json()
    assert j["quelle"] == "loxone" and "eco-lightbulb.svg" in j["icons"]
