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
    """Leerer Ordner des LoxoneIcons-Plugins."""
    monkeypatch.setattr(loxlib, "LOXLIB_DIR", str(tmp_path))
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
