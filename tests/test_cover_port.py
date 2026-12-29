"""Cover von Sonn: Adressen ohne Port (/imgcache/) bekommen den Port des Kanals."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))
from audioserver_events import AudioEventClient  # noqa: E402

SONN = "http://10.0.0.20/imgcache/sig/aHR0cA?viaproxy=abc"
MIT_PORT = "http://10.0.0.20:7091/imgcache/sig/aHR0cA?viaproxy=abc"


def test_favoriten_und_titel_bekommen_port():
    cl = AudioEventClient("10.0.0.20", 7091)
    cl._apply_favs([{"id": 1, "items": [{"id": 2, "slot": 1, "name": "A", "coverurl": SONN}]}])
    cl._apply_event([{"playerid": 1, "coverurl": SONN}])
    assert cl.favs[1][0]["cover"] == MIT_PORT
    assert cl.now[1]["cover"] == MIT_PORT


def test_andere_adressen_bleiben():
    cl = AudioEventClient("10.0.0.20", 7091)
    for url in ("", MIT_PORT, "https://i.scdn.co/image/ab", "http://cdn.example.org/logo.png",
                "http://10.0.0.20:7090/music/a.jpg", "http://[kaputt/imgcache/x"):
        assert cl._cover_url(url) == url
    assert cl._cover_url(None) == ""
