"""Zugangsschutz des Konfigurators: Kennwort, Anmelde-Cookie und der Schluessel
fuer die LoxBerry-Plugin-Seite.

Die Visu und alles, was Displays, Loxone und die App brauchen, bleibt ohne
Anmeldung; geschuetzt sind die Einstellungen (routen/schutz.py entscheidet,
welche Route was braucht).

Dateien im Config-Ordner:
  zugang.json    {"hash": "pbkdf2_sha256$<runden>$<salz>$<hash>", "geheim": <hex>}
                 Nur der Hash des Kennworts. "geheim" unterschreibt die
                 Anmelde-Cookies; ein neues Kennwort zieht ein neues Geheimnis
                 nach sich, alte Cookies gelten dann nicht mehr. Fehlt die Datei,
                 ist noch kein Kennwort festgelegt.
  plugin-token   Zufaelliger Schluessel, mit dem die LoxBerry-Plugin-Seite
                 (Kopf X-LoxPanel-Plugin) Einstellungen lesen und schreiben darf.
                 Lesbar fuer den Benutzer loxberry, der den Ordner bereitstellt.

Beide Dateien gehoeren nicht in die Sicherung (sicherung.BACKUP_FILES nennt sie
nicht)."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import time

from konfig import _CFGDIR, _atomic_write

log = logging.getLogger("loxpanel.zugang")

ZUGANG_FILE = _CFGDIR / "zugang.json"
PLUGIN_TOKEN_FILE = _CFGDIR / "plugin-token"

COOKIE = "loxpanel_zugang"
PLUGIN_KOPF = "X-LoxPanel-Plugin"
SITZUNG_TAGE = 30
MIN_LAENGE = 6
MAX_LAENGE = 200
# PBKDF2 statt scrypt: hashlib.scrypt fehlt je nach OpenSSL (Android). Die
# Runden kosten auf einem alten Tablet gut eine Viertelsekunde je Anmeldung.
RUNDEN = 120_000


def _lesen() -> dict:
    try:
        d = json.loads(ZUGANG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) and isinstance(d.get("hash"), str) and isinstance(d.get("geheim"), str) else {}


def eingerichtet() -> bool:
    """Ist ein Kennwort festgelegt?"""
    return bool(_lesen())


def _hash(kennwort: str, salz: bytes, runden: int) -> str:
    return hashlib.pbkdf2_hmac("sha256", kennwort.encode("utf-8"), salz, runden).hex()


def kennwort_ok(kennwort) -> str | None:
    """Pruefung der Eingabe -> Fehlertext oder None."""
    if not isinstance(kennwort, str) or len(kennwort) < MIN_LAENGE:
        return f"Das Kennwort braucht mindestens {MIN_LAENGE} Zeichen."
    if len(kennwort) > MAX_LAENGE:
        return "Das Kennwort ist zu lang."
    return None


def kennwort_setzen(kennwort: str) -> None:
    """Neues Kennwort speichern. Neues Geheimnis: alle Anmeldungen enden."""
    salz = secrets.token_bytes(16)
    d = {"hash": f"pbkdf2_sha256${RUNDEN}${salz.hex()}${_hash(kennwort, salz, RUNDEN)}",
         "geheim": secrets.token_hex(32)}
    _atomic_write(ZUGANG_FILE, json.dumps(d) + "\n")
    try:
        os.chmod(ZUGANG_FILE, 0o600)
    except OSError:
        pass
    log.info("Kennwort des Konfigurators neu festgelegt")


def kennwort_pruefen(kennwort) -> bool:
    d = _lesen()
    if not d or not isinstance(kennwort, str) or len(kennwort) > MAX_LAENGE:
        return False
    try:
        art, runden, salz, soll = d["hash"].split("$")
        if art != "pbkdf2_sha256":
            return False
        ist = _hash(kennwort, bytes.fromhex(salz), int(runden))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(ist, soll)


def zuruecksetzen() -> None:
    """Kennwort entfernen: der Konfigurator fragt danach wieder nach einem neuen."""
    try:
        ZUGANG_FILE.unlink()
    except FileNotFoundError:
        pass
    log.warning("Kennwort des Konfigurators zurueckgesetzt")


def _unterschrift(geheim: str, ablauf: int) -> str:
    return hmac.new(bytes.fromhex(geheim), str(ablauf).encode(), hashlib.sha256).hexdigest()


def sitzung_neu() -> str:
    """Wert fuer das Anmelde-Cookie: <Ablauf>.<HMAC>. Leer ohne Kennwort."""
    d = _lesen()
    if not d:
        return ""
    ablauf = int(time.time()) + SITZUNG_TAGE * 86400
    return f"{ablauf}.{_unterschrift(d['geheim'], ablauf)}"


def sitzung_gueltig(wert) -> bool:
    d = _lesen()
    if not d or not isinstance(wert, str) or "." not in wert:
        return False
    ablauf, _, sig = wert.partition(".")
    try:
        ablauf_i = int(ablauf)
        soll = _unterschrift(d["geheim"], ablauf_i)
    except (ValueError, TypeError):
        return False
    return ablauf_i > time.time() and hmac.compare_digest(sig, soll)


def plugin_token() -> str:
    """Schluessel der LoxBerry-Plugin-Seite; beim ersten Aufruf angelegt."""
    try:
        t = PLUGIN_TOKEN_FILE.read_text(encoding="utf-8").strip()
        if len(t) >= 32:
            return t
    except OSError:
        pass
    t = secrets.token_hex(32)
    try:
        _atomic_write(PLUGIN_TOKEN_FILE, t + "\n")
        # Die Plugin-Seite laeuft als loxberry, der Container als root
        os.chmod(PLUGIN_TOKEN_FILE, 0o644)
    except OSError as err:
        log.warning("plugin-token nicht geschrieben: %s", err)
    return t


def plugin_token_ok(wert) -> bool:
    return isinstance(wert, str) and len(wert) >= 32 and hmac.compare_digest(wert, plugin_token())


class Bremse:
    """Fehlversuche je Absender: nach FREI Fehlern wartet jeder weitere
    Versuch doppelt so lange (bis SPERRE_MAX Sekunden)."""
    FREI = 5
    SPERRE_MAX = 300

    def __init__(self) -> None:
        self._fehler: dict[str, tuple[int, float]] = {}

    def gesperrt(self, wer: str) -> int:
        """Sekunden bis zum naechsten erlaubten Versuch (0 = jetzt)."""
        n, bis = self._fehler.get(wer, (0, 0.0))
        return max(0, int(bis - time.monotonic() + 0.999))

    def fehler(self, wer: str) -> None:
        n, _ = self._fehler.get(wer, (0, 0.0))
        n += 1
        warte = 0 if n < self.FREI else min(self.SPERRE_MAX, 2 ** (n - self.FREI + 1))
        self._fehler[wer] = (n, time.monotonic() + warte)
        if len(self._fehler) > 1000:   # keine Speicherfalle bei vielen Absendern
            self._fehler.pop(next(iter(self._fehler)))

    def ok(self, wer: str) -> None:
        self._fehler.pop(wer, None)
