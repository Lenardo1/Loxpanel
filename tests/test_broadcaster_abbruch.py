"""Verteil-Schleife: ein CancelledError aus dem Tick darf sie nicht beenden,
ein Abbruch der Aufgabe selbst (Herunterfahren) schon."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bin"))

from verteilung import Verteilung  # noqa: E402


class FakeApp(Verteilung):
    def __init__(self):
        self.ticks = 0

    async def _broadcast_tick(self):
        self.ticks += 1
        if self.ticks == 2:
            raise asyncio.CancelledError()     # wie aus einem abbrechenden send
        if self.ticks == 3:
            raise RuntimeError("kaputt")


def test_tick_abbruch_beendet_schleife_nicht():
    async def lauf():
        app = FakeApp()
        t = asyncio.create_task(app.broadcaster())
        await asyncio.sleep(1.5)                   # Takt 0,3 s -> mehrere Ticks
        assert not t.done() and app.ticks >= 4
        t.cancel()
        try:
            await t
        except asyncio.CancelledError:
            pass
        assert t.cancelled()
    asyncio.run(lauf())
