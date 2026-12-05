"""Loxone-Icon-Bibliothek fuer den Kachel-Editor und freie Seiten (/loxlib).

Zwei Quellen, in dieser Reihenfolge:

1. Der Ordner des LoxBerry-Plugins "loxoneicons", read-only in den Container
   gemountet (LOXLIB_DIR). Liegen dort SVGs, gilt nur dieser Ordner.
2. Der Miniserver. Er liefert unter IconsFilled/<name>.svg jedes Icon seiner
   Bibliothek aus, nicht nur die, die in der Struktur verwendet werden
   (geprueft an einem Miniserver mit Config 16: 200 und echtes SVG auch fuer
   unbenutzte Icons, 404 ohne den Ordner IconsFilled/). Geholt wird ueber
   denselben Weg wie /icon, mit dessen Zwischenspeicher.

Ohne Plugin kennt der Server die Namen aus loxlib_namen.txt (die Liste des
LoxoneIcons-Plugins, nur Dateinamen, keine Grafiken). So gibt es die
Bibliothek auch in der Android-App und im Docker ohne LoxBerry, ohne Internet.
Importiert webvisu nicht."""
from __future__ import annotations

import os
import re
from pathlib import Path

# Ordner des LoxoneIcons-Plugins im Container (docker-compose des Plugins)
LOXLIB_DIR = os.environ.get("LOXPANEL_LOXLIB_DIR", "/app/loxone-icons/filled")

# So heisst der Ordner der Bibliothek auf dem Miniserver
MS_ORDNER = "IconsFilled/"

NAMEN_DATEI = Path(__file__).resolve().parent / "loxlib_namen.txt"

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}\.svg$")

SVG_MAX = 200_000          # Byte: groesser ist kein Icon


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


def quelle() -> str:
    """Woher die Bibliothek kommt: "plugin" (LoxoneIcons-Ordner gemountet),
    "miniserver" (Namen aus der Liste, Grafiken vom Miniserver) oder "" (keine)."""
    if _ordner_namen(LOXLIB_DIR):
        return "plugin"
    if _bekannte_namen():
        return "miniserver"
    return ""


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
