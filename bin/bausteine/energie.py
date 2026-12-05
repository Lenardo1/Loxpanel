"""Bausteine der Visu, Familie Energie: Fronius, Energiefluss (EFM), Energiemanager, PV-Prognose.

Kachel (@kachel) und Detailseite (@detail) je Typ, siehe bausteine/__init__.py.
Die Helfer (app._state, app._fmt_num ...) sind Mixins: die allgemeinen in helfer.py,
die dieser Familie in der Klasse unten; App erbt sie ueber bausteine.BausteinHelfer."""
from __future__ import annotations

import json
import math
import time
from datetime import datetime

from bausteine import detail, kachel
from bausteine.gemeinsam import _clean, LOX_EPOCH_UTC, PROZENT_SCHRITT, _uhrzeit_text

# Energiemanager (EnergyManager2, Strukturdoku): Schritt fuer MaxSpwr (kW) und
# die Befehle je Verbraucher ({uuid}/activate bzw. deactivate gelten bis
# Mitternacht, automatic gibt ihn zurueck an den Manager)
EM_LEISTUNG_SCHRITT = 0.5
EM_VERBRAUCHER_BEFEHLE = (("Ein bis Mitternacht", "activate"), ("Aus bis Mitternacht", "deactivate"),
                          ("Automatik", "automatic"))
# Strompreis-Optimierer (SpotPriceOptimizer, Strukturdoku 16.0): start/{Bedarf}/
# {Zeitraum} startet einen Zyklus, der den Ausgang im Zeitraum so lange wie der
# Bedarf in den guenstigsten Intervallen einschaltet; gibt die Logik den Bedarf
# vor, steht dort 0. cancel bricht ihn ab. Bedarf, Zeitraum und Mindestlaufzeit
# zaehlen Stunden (Loxone-Wissensdatenbank); der Bedarf geht in Viertelstunden
# wie die kuerzesten Marktintervalle (mindestens eine, 0 ist der Platzhalter der
# Logik), der Zeitraum in ganzen Stunden.
SPOT_BEDARF_SCHRITT = 0.25
SPOT_ZEITRAUM_SCHRITT = 1


@kachel("Fronius")
def kachel_fronius(app, uuid, c, it):
    prod = app._state(c, "prodCurr")
    it.update(icon="central", nav={"view": "control", "id": uuid},
              sublabel=(app._fmt_num(prod, "%.2fkW") if prod is not None else "PV-Anlage"))
    if prod is None:
        it["subInfo"] = True


@kachel("Wallbox2")
def kachel_wallbox2(app, uuid, c, it):
    """Wallbox (Baustein Wallbox, neue Generation; eigene Version): laedt / angesteckt /
    frei, dazu Leistung und die Energie dieses Ladevorgangs bzw. heute."""
    laedt = bool(app._state(c, "active"))
    dran = bool(app._state(c, "connected"))
    frei = app._state(c, "enabled")
    kw = app._state(c, "actual") or 0
    try:
        kw = float(kw)
    except (TypeError, ValueError):
        kw = 0.0
    heute = app._state(c, "totalDay")
    teile = []
    if laedt:
        teile.append("Lädt " + f"{kw:.1f}".replace(".", ",") + " kW")
    elif dran:
        teile.append("Angesteckt")
    else:
        teile.append("Kein Auto")
    if frei is not None and not frei:
        # in die Namenszeile: die Zustandszeile hat neben den Schnellknoepfen nur eine Zeile
        it["label"] = (it.get("label") or "Wallbox") + " · gesperrt"
    if isinstance(heute, (int, float)) and heute > 0:
        teile.append("heute " + f"{heute:.1f}".replace(".", ",") + " kWh")
    it.update(on=laedt, sublabel=" · ".join(teile),   # Icon kommt aus Loxone (iconUrl)
              nav={"view": "control", "id": uuid})
    # Schnellknoepfe (eigene Version): Voll laden und Nur Sonne, gefunden ueber die
    # Namen der Lademodi in Loxone; der aktive Modus ist markiert
    modus = app._state(c, "mode")
    ua = c.get("uuidAction")
    knoepfe = []
    for symbol, worte in (("blitz", ("max", "sofort", "voll", "schnell")),
                          ("sonne", ("pv", "sonne", "solar", "überschuss", "ueberschuss"))):
        m = next((m for m in _wallbox_modi((c.get("details") or {}).get("modes"), app._state(c, "modes"))
                  if any(w in str(m.get("name", "")).lower() for w in worte)), None)
        if m:
            knoepfe.append({"icon": symbol, "cmd": {"uuid": ua, "cmd": f"setmode/{m['id']}"},
                            "on": modus == m["id"]})
    if len(knoepfe) == 2:
        it["controls"] = knoepfe
        # neben den Knoepfen nur eine Zustandszeile: die Tagesenergie steht auf der Wallbox-Seite
        it["sublabel"] = it["sublabel"].split(" · heute ")[0]


def _kw(v):
    try:
        return f"{float(v):.1f}".replace(".", ",") + " kW"
    except (TypeError, ValueError):
        return "–"


def _wallbox_modi(det_modi, state_modi) -> list:
    """Lademodi 1-5 mit Namen. Die Details nennen nur die IDs (ohne Namen,
    setByLogic), Namen und Leistung stehen im State "modes" (JSON-Text).
    Ohne Namen kein Knopf; 99 (Manuell) haengt der Aufrufer selbst an."""
    if isinstance(state_modi, str):
        try:
            state_modi = json.loads(state_modi)
        except ValueError:
            state_modi = None
    if isinstance(state_modi, dict):
        state_modi = state_modi.get("modes") or list(state_modi.values())
    namen = {m.get("id"): m for m in (state_modi or []) if isinstance(m, dict)}
    ids = [m.get("id") for m in (det_modi or []) if isinstance(m, dict)] or list(namen)
    raus = []
    for i in ids:
        m = {**next((d for d in (det_modi or []) if isinstance(d, dict) and d.get("id") == i), {}),
             **namen.get(i, {})}
        if i != 99 and i is not None and m.get("name"):
            raus.append(m)
    return raus


@detail("Wallbox2")
def detail_wallbox2(app, uuid, c, route):
    """Wallbox (neue Generation; eigene Version): Laden erlauben/sperren, Lademodus,
    manuelle Leistungsgrenze. Befehle laut Strukturdoku 17.0: allow/on|off,
    setmode/<1-5|99>, manualLimit/<kW>."""
    ua = c.get("uuidAction")
    det = c.get("details") or {}
    laedt = bool(app._state(c, "active"))
    dran = bool(app._state(c, "connected"))
    frei = bool(app._state(c, "enabled"))
    status = ("Lädt mit " + _kw(app._state(c, "actual"))) if laedt else ("Angesteckt" if dran else "Nicht angesteckt")
    if not frei:
        status += " · Laden gesperrt"
    blocks = [{"k": "hero", "icon": "central"}, {"k": "status", "text": status}]
    werte = []
    sitzung = app._state(c, "session")
    if isinstance(sitzung, str):
        try:
            import json as _j
            sitzung = _j.loads(sitzung)
        except ValueError:
            sitzung = None
    if isinstance(sitzung, dict) and isinstance(sitzung.get("energy"), (int, float)):
        werte.append("Dieser Ladevorgang " + f"{sitzung['energy']:.1f}".replace(".", ",") + " kWh")
    for name, st in (("heute", "totalDay"), ("Monat", "totalMonth")):
        v = app._state(c, st)
        if isinstance(v, (int, float)):
            werte.append(f"{name} " + f"{v:.1f}".replace(".", ",") + " kWh")
    if werte:
        blocks.append({"k": "value", "text": " · ".join(werte)})
    blocks.append({"k": "row", "cells": [
        {"label": "Laden erlauben", "on": frei, "cmd": {"uuid": ua, "cmd": "allow/on"}},
        {"label": "Laden sperren", "on": not frei, "cmd": {"uuid": ua, "cmd": "allow/off"}}]})
    modus = app._state(c, "mode")
    zellen = []
    for m in _wallbox_modi(det.get("modes"), app._state(c, "modes")):
        wert = m.get("value")
        label = _clean(m["name"]) + (f" ({_kw(wert)})" if isinstance(wert, (int, float)) and wert else "")
        zellen.append({"label": label, "on": modus == m["id"], "cmd": {"uuid": ua, "cmd": f"setmode/{m['id']}"}})
    zellen.append({"label": "Manuell", "on": modus == 99, "cmd": {"uuid": ua, "cmd": "setmode/99"}})
    blocks.append({"k": "head", "text": "Lademodus"})
    blocks.append({"k": "row", "wrap": True, "cells": zellen})
    lim = app._state(c, "limit")
    if isinstance(lim, (int, float)):
        mn, mx = det.get("min"), det.get("max")
        blocks.append({"k": "stepper", "label": "Ladeleistung (manuell)", "value": lim, "unit": "kW",
                       "step": 0.5, **({"min": mn} if isinstance(mn, (int, float)) else {}),
                       **({"max": mx} if isinstance(mx, (int, float)) else {}),
                       "cmd": {"uuid": ua, "tmpl": "manualLimit/{v}"}})
    return {"t": "view", "title": _clean(c.get("name")), "route": route, "blocks": blocks}


@kachel("EFM")
def kachel_energiefluss(app, uuid, c, it):
    # Energieflussmonitor: Ppwr Erzeugung, Gpwr Netz (+Bezug/-Einspeisung),
    # Spwr Speicher (+Entladen/-Laden), actual0..5 = Knoten aus details.nodes
    fmt = (c.get("details") or {}).get("actualFormat") or "%.2f kW"
    bits = []
    p = app._endlich(c, "Ppwr")
    if p is not None:
        bits.append("PV " + app._fmt_num(p, fmt))
    g = app._flow_text(app._state(c, "Gpwr"), fmt, "Bezug", "Einspeisung")
    if g:
        bits.append(g)
    it.update(icon="central", nav={"view": "control", "id": uuid},
              sublabel=" · ".join(bits) or "Energiefluss")
    if not bits:
        it["subInfo"] = True


@kachel("EnergyManager2")
def kachel_energiemanager(app, uuid, c, it):
    bits = []
    p = app._endlich(c, "Ppwr")
    if p is not None:
        bits.append("PV " + app._fmt_num(p, "%.2f kW"))
    haus = app._em_hausverbrauch(uuid)
    if haus is not None:
        bits.append("Haus " + app._fmt_num(haus, "%.2f kW"))
    soc = app._endlich(c, "Ssoc")
    if soc is not None and (c.get("details") or {}).get("HasSsoc", True):
        bits.append("Speicher " + app._fmt_num(soc, "%.0f") + " %")
    it.update(icon="central", nav={"view": "control", "id": uuid},
              sublabel=" · ".join(bits) or "Energiemanager")
    if not bits:
        it["subInfo"] = True


@kachel("PvProductionForecast")
def kachel_pv_prognose(app, uuid, c, it):
    bits = [f"{lbl} {app._fmt_num(v, '%.1f kWh')}"
            for lbl, v in (("Heute", app._state(c, "today")), ("Morgen", app._state(c, "tomorrow")))
            if v is not None]
    it.update(icon="central", nav={"view": "control", "id": uuid},
              sublabel=" · ".join(bits) or "PV-Prognose")
    if not bits:
        it["subInfo"] = True


@kachel("SpotPriceOptimizer")
def kachel_strompreis_optimierer(app, uuid, c, it):
    an = bool(app._state(c, "active"))
    preis = app._fmt_num(app._endlich(c, "current"), (c.get("details") or {}).get("format"))
    it.update(icon="central", on=an, nav={"view": "control", "id": uuid},
              sublabel=" · ".join(t for t in ("Ein" if an else "", preis) if t) or "Aus")


@detail("Fronius")
def detail_fronius(app, uuid, c, route):
    prod = app._state(c, "prodCurr")
    rows = []
    for nm, lbl, unit in (("consCurr", "Verbrauch", "%.2fkW"),
                          ("prodCurrDay", "Heute erzeugt", "%.1fkWh"),
                          ("deliveryDay", "Heute eingespeist", "%.1fkWh")):
        v = app._state(c, nm)
        if v is not None:
            rows.append({"k": "status", "text": f"{lbl}: {app._fmt_num(v, unit)}"})
    return {"t": "view", "title": _clean(c.get("name")), "route": route, "blocks": [
        {"k": "hero", "icon": "central"},
        {"k": "big", "text": (app._fmt_num(prod, "%.2fkW") if prod is not None else "–")},
        {"k": "status", "text": "Aktuelle Erzeugung"},
        *rows,
    ]}


@detail("EFM")
def detail_energiefluss(app, uuid, c, route):
    det = c.get("details") or {}
    fmt = det.get("actualFormat") or "%.2f kW"
    p = app._endlich(c, "Ppwr")
    rows = []
    g = app._flow_text(app._state(c, "Gpwr"), fmt, "Netzbezug", "Einspeisung")
    if g:
        rows.append({"k": "status", "text": g})
    sp = app._flow_text(app._state(c, "Spwr"), det.get("storageFormat") or fmt,
                         "Speicher entlädt", "Speicher lädt", "Speicher")
    if sp:
        rows.append({"k": "status", "text": sp})
    nodes = app._named_items(det.get("nodes"))
    vals = [(label, app._endlich(c, f"actual{i}")) for i, (label, _n) in enumerate(nodes[:6])]
    vals = [(label, v) for label, v in vals if v is not None]
    if vals:
        rows.append({"k": "head", "text": "Verbraucher und Quellen"})
        rows += [{"k": "status", "text": f"{label}: {app._fmt_num(v, fmt)}"} for label, v in vals]
    eb = app.energy_blocks(uuid)   # Radial auch beim Antippen (4"-Panel ohne Split)
    if eb:
        blocks = [{"k": "eflow", "e": eb}]   # zeigt PV/Netz/Speicher + Verbraucher live, wie in der Loxone-App
    else:
        blocks = [{"k": "hero", "icon": "central"},
                  {"k": "big", "text": (app._fmt_num(p, fmt) if p is not None else "–")},
                  {"k": "status", "text": "Aktuelle Erzeugung"}, *rows]
    return {"t": "view", "title": _clean(c.get("name")), "route": route, "blocks": blocks}


@detail("EnergyManager2")
def detail_energiemanager(app, uuid, c, route):
    det = c.get("details") or {}
    p = app._endlich(c, "Ppwr")
    rows = []
    haus = app._em_hausverbrauch(uuid)
    if haus is not None:
        rows.append({"k": "status", "text": f"Hausverbrauch {app._fmt_num(haus, '%.2f kW')}"})
    g = app._flow_text(app._state(c, "Gpwr"), "%.2f kW", "Netzbezug", "Einspeisung")
    if g:
        rows.append({"k": "status", "text": g})
    if det.get("HasSpwr", True):
        sp = app._flow_text(app._state(c, "Spwr"), "%.2f kW", "Speicher entlädt", "Speicher lädt", "Speicher")
        if sp:
            rows.append({"k": "status", "text": sp})
    ua = c.get("uuidAction")
    soc = app._endlich(c, "Ssoc")
    if soc is not None and det.get("HasSsoc", True):
        rows.append({"k": "status", "text": f"Speicher {app._fmt_num(soc, '%.0f')} %"})
    # Speicher-Parameter (setMinSoc, setMaxSpwr); gesperrt, wenn am Eingang
    # des Bausteins etwas haengt (MinSocLocked, MaxSpwrLocked)
    mn = app._endlich(c, "MinSoc")
    if mn is not None and det.get("HasSsoc", True):
        rows.append({"k": "stepper", "label": "Reserve", "value": mn, "fmt": "prozent",
                     **({"sub": "von der Logik vorgegeben"} if det.get("MinSocLocked") else
                        {"step": PROZENT_SCHRITT, "min": 0, "max": 100,
                         "cmd": {"uuid": ua, "tmpl": "setMinSoc/{v}"}})})
    mx = app._endlich(c, "MaxSpwr")
    if mx is not None and det.get("HasSpwr", True):
        rows.append({"k": "stepper", "label": "Max. Speicherleistung", "value": mx, "unit": "kW",
                     **({"sub": "von der Logik vorgegeben"} if det.get("MaxSpwrLocked") else
                        {"step": EM_LEISTUNG_SCHRITT, "min": 0,
                         "cmd": {"uuid": ua, "tmpl": "setMaxSpwr/{v}"}})})
    loads = app._em_verbraucher(c)
    if loads:
        rows.append({"k": "head", "text": "Verbraucher"})
        rows.append({"k": "row", "wrap": True, "cells": [
            {"label": f"{v['name']}: {v['zustand']}", "on": v["an"], "menu": [
                {"label": text, "cmd": {"uuid": ua, "cmd": f"{v['uuid']}/{befehl}"}}
                for text, befehl in EM_VERBRAUCHER_BEFEHLE]} if v["uuid"] else
            {"label": f"{v['name']}: {v['zustand']}", "on": v["an"]}
            for v in loads]})
    eb = app.energy_blocks(uuid)   # Radial auch beim Antippen (4"-Panel ohne Split)
    head = ([{"k": "eflow", "e": eb}] if eb else
            [{"k": "hero", "icon": "central"},
             {"k": "big", "text": (app._fmt_num(p, "%.2f kW") if p is not None else "–")},
             {"k": "status", "text": "Aktuelle Erzeugung"}])
    return {"t": "view", "title": _clean(c.get("name")), "route": route,
            "blocks": [*head, *rows]}


@detail("PvProductionForecast")
def detail_pv_prognose(app, uuid, c, route):
    det = c.get("details") or {}
    today = app._state(c, "today")
    rows = []
    for nm, lbl in (("tomorrow", "Morgen"), ("period", "Aktueller Zeitraum"), ("after", "Danach")):
        v = app._state(c, nm)
        if v is not None:
            rows.append({"k": "status", "text": f"{lbl}: {app._fmt_num(v, '%.1f kWh')}"})
    mp = det.get("maxPower")
    if mp is not None:
        rows.append({"k": "status", "text": f"Anlagenleistung {app._fmt_num(mp, '%.1f kW')}"})
    err = app._text(c, "errorInfo")
    if err:
        rows.append({"k": "status", "text": err})
    return {"t": "view", "title": _clean(c.get("name")), "route": route, "blocks": [
        {"k": "hero", "icon": "central"},
        {"k": "big", "text": (app._fmt_num(today, "%.1f kWh") if today is not None else "–")},
        {"k": "status", "text": "Erwartete Erzeugung heute"},
        *rows,
    ]}


@detail("SpotPriceOptimizer")
def detail_strompreis_optimierer(app, uuid, c, route):
    """Strompreis-Optimierer (Strukturdoku SpotPriceOptimizer): aktueller Preis,
    Ausgang, laufender Zyklus, naechster Einsatz und die Prognose (Preis und
    eingeplante Zeiten, App.prognose_bloecke), dazu einen Zyklus starten -
    Bedarf und Zeitraum waehlbar, ausser die Logik gibt sie vor - und
    abbrechen. Die Mindestlaufzeit hat keinen Befehl und steht nur da."""
    ua = c.get("uuidAction")
    det = c.get("details") or {}
    an = bool(app._state(c, "active"))
    preis = app._fmt_num(app._endlich(c, "current"), det.get("format"))
    blocks = [{"k": "hero", "icon": "central"},
              {"k": "big", "text": preis or "–", **({"tone": "good"} if an else {})},
              {"k": "status", "text": "Ausgang ein" if an else "Ausgang aus"}]
    bis = app._spot_zyklus_bis(c)
    if bis:
        blocks.append({"k": "status", "text": f"Zyklus läuft bis {_uhrzeit_text(bis)}"})
    einsatz = app._spot_naechster_einsatz(uuid, c)
    if einsatz:
        blocks.append({"k": "status", "text": einsatz})
    blocks += app.prognose_bloecke(uuid, c)
    # Bedarf und Zeitraum fuellen die Vorlage von "Zyklus starten" (Formular);
    # gibt die Logik einen vor, steht sein Wert fest darin (beim Bedarf 0)
    stufen, vorlage = [], {}
    for name, label, wert, logik, schritt, minimum in (
            ("bedarf", "Bedarf", app._endlich(c, "demand"), det.get("demandByLogic"), SPOT_BEDARF_SCHRITT,
             SPOT_BEDARF_SCHRITT),
            ("zeitraum", "Zeitraum", app._endlich(c, "period"), det.get("periodByLogic"),
             SPOT_ZEITRAUM_SCHRITT, SPOT_ZEITRAUM_SCHRITT)):
        if wert is None:
            continue
        b = {"k": "stepper", "label": label, "value": wert, "unit": "h"}
        if logik:
            b["sub"] = "von der Logik vorgegeben"
            vorlage[name] = "0" if name == "bedarf" else f"{wert:g}"
        else:
            # nie unter dem Minimum: Bedarf 0 hiesse "von der Logik", Zeitraum 0 gaebe es nicht
            b.update(name=name, value=max(wert, minimum), step=schritt, min=minimum)
            vorlage[name] = "{" + name + "}"
        stufen.append(b)
    mrt = app._endlich(c, "minRuntime")
    if mrt is not None:
        stufen.append({"k": "stepper", "label": "Mindestlaufzeit", "value": mrt, "unit": "h",
                       **({"sub": "von der Logik vorgegeben"} if det.get("minRuntimeByLogic") else {})})
    cells = []
    if "bedarf" in vorlage and "zeitraum" in vorlage:
        cells.append({"label": "Zyklus starten",
                      "form": {"uuid": ua, "tmpl": f"start/{vorlage['bedarf']}/{vorlage['zeitraum']}"}})
    if bis:
        cells.append({"label": "Zyklus abbrechen", "confirm": "Zyklus wirklich abbrechen?",
                      "cmd": {"uuid": ua, "cmd": "cancel"}})
    if stufen or cells:
        blocks.append({"k": "head", "text": "Zyklus"})
        blocks += stufen
    if cells:
        blocks.append({"k": "row", "cells": cells})
    return {"t": "view", "title": _clean(c.get("name")), "route": route, "blocks": blocks}


class EnergieHelfer:
    """Helfer der Familie Energie fuer Kachel, Detailseite und Unterseiten. Mixin: App erbt sie
    ueber bausteine.BausteinHelfer, gerufen wird ueber self bzw. app."""

    def _em_verbraucher(self, c: dict) -> list[dict]:
        """Verbraucher des Energiemanagers aus dem State loads (Strukturdoku:
        [{name, uuid, active, activatedManually, deactivatedManually, pwr}])
        -> [{name, uuid, an, zustand}]; zustand nennt die Leistung und, ob
        von Hand geschaltet."""
        out = []
        for label, e in self._named_items(self._json_state(c, "loads")):
            an = bool(e.get("active"))
            zustand = "Ein" if an else "Aus"
            try:
                pwr = float(e.get("pwr"))
            except (TypeError, ValueError):
                pwr = None
            if an and pwr is not None and math.isfinite(pwr):
                zustand += " " + self._fmt_num(pwr, "%.2f kW")
            if e.get("activatedManually") or e.get("deactivatedManually"):
                zustand += " (von Hand)"
            out.append({"name": label, "uuid": e.get("uuid") or "", "an": an, "zustand": zustand})
        return out

    def _em_hausverbrauch(self, uuid: str) -> float | None:
        """Hausverbrauch des Energiemanagers in kW. Der Baustein hat dafuer
        keinen Eingang (nur Gpwr/Ppwr/Spwr/Ssoc); es ist die Bilanz aus dem
        Energiefluss (energy_blocks: Netz + Erzeugung + Speicher). None,
        solange ein Teil davon fehlt - keine erfundene Null."""
        cons = ((self.energy_blocks(uuid) or {}).get("totals") or {}).get("cons")
        if not isinstance(cons, (int, float)) or not math.isfinite(cons):
            return None
        return cons / 1000.0

    def _flow_text(self, value, fmt: str, pos: str, neg: str, zero: str | None = None) -> str:
        """Leistung mit Richtung: Vorzeichen -> Text (z.B. Bezug/Einspeisung).
        Loxone zaehlt aus Sicht des Hauses: positiv = fliesst ins Haus, also
        Netzbezug bzw. Speicher entlaedt; negativ = Einspeisung bzw. Laden.
        zero: Text fuer 0 (ohne Richtung), sonst gilt 0 als positiv."""
        try:
            v = float(value)
        except (TypeError, ValueError):
            return ""
        if not math.isfinite(v):   # NaN/unendlich (gueltige Binaer-Doubles): unbekannt
            return ""
        text = zero if (zero and v == 0) else (pos if v >= 0 else neg)
        return f"{text} {self._fmt_num(abs(v), fmt)}"

    def _efm_speicher_soc(self, nd: dict, efm: dict) -> float | None:
        """Ladestand (0..100 %) eines EFM-Speicherknotens, wie ihn die Loxone-App
        im Knoten unter der Leistung zeigt. Quelle ist der Zaehler am Knoten
        (ctrlUuid, Meter vom Typ storage, State storage): mit Prozent-Format
        (storageFormat "%.0f%%") ist der Wert schon der Ladestand, sonst ist er
        der Inhalt, und storageMax entspricht 100 %. Rueckfall: Ssoc des EFM,
        falls die Firmware ihn liefert. None, solange nichts davon da ist."""
        soc = None
        m = self.controls.get(nd.get("ctrlUuid") or "") if isinstance(nd, dict) else None
        if m and m.get("type") == "Meter":
            mdet = m.get("details") or {}
            v = self._endlich(m, "storage")
            if v is not None:
                sfmt = str(mdet.get("storageFormat") or "")
                try:
                    smax = float(mdet.get("storageMax") or 0)
                except (TypeError, ValueError):
                    smax = 0.0
                if "%%" in sfmt:   # printf-Format: "%%" ist das Prozentzeichen
                    soc = v
                elif smax > 0 and math.isfinite(smax):
                    soc = v / smax * 100.0
        if soc is None:
            soc = self._endlich(efm, "Ssoc")
        return max(0.0, min(100.0, soc)) if soc is not None else None

    def _efm_knoten_watt(self, nd: dict, efm_to_w: float, tiefe: int = 0) -> float | None:
        """Leistung eines EFM-Unterknotens in W, mit dem Vorzeichen von Loxone.
        Unterknoten haben keinen actualN-State am EFM; ihre Werte kommen (in
        dieser Reihenfolge) aus actualEfmState (State-UUID, Einheit des EFM),
        dem Zaehler am Knoten (ctrlUuid, State actual in dessen Format) oder
        als Summe der eigenen Kinder (Gruppe ohne Zaehler). None, solange
        nichts davon einen Wert hat - keine erfundene Null."""
        if not isinstance(nd, dict) or tiefe > 6:
            return None
        su = nd.get("actualEfmState")
        if su:
            try:
                w = float(self.states.get(su)) * efm_to_w
                if math.isfinite(w):
                    return w
            except (TypeError, ValueError):
                pass
        m = self.controls.get(nd.get("ctrlUuid") or "")
        if m:
            v = self._endlich(m, "actual")
            if v is not None:
                mfmt = str((m.get("details") or {}).get("actualFormat") or "").lower()
                to_w = 1000.0 if "kw" in mfmt else (1.0 if "w" in mfmt else efm_to_w)
                return v * to_w
        kids = [self._efm_knoten_watt(k, efm_to_w, tiefe + 1)
                for k in (nd.get("nodes") or []) if isinstance(k, dict)]
        kids = [k for k in kids if k is not None]
        return sum(kids) if kids else None

    def _efm_kinder(self, nd: dict, efm: dict, efm_to_w: float, classify, tiefe: int = 0) -> list[dict]:
        """Kinder eines EFM-Knotens (Gruppe) fuer das Antippen im Radial - wie
        in der Loxone-App, wo eine Gruppe ihre Verbraucher zeigt. Gleiche Form
        wie die Knoten der obersten Ebene (name, iconUrl, w, flow, kind, soc),
        dazu id und rekursiv kids. Hoechstens 9 je Ebene (so viele zeichnet das
        Radial); Kinder ohne Wert entfallen wie oben."""
        out = []
        if not isinstance(nd, dict) or tiefe > 5:
            return out
        for label, kd in self._named_items(nd.get("nodes")):
            v = self._efm_knoten_watt(kd, efm_to_w)
            if v is None:
                continue
            nt = kd.get("nodeType")
            flow, kind = classify(nt, v)
            n = {"id": kd.get("uuid") or "", "name": label, "icon": "load",
                 "iconUrl": self._node_icon_url(kd), "w": abs(v), "flow": flow, "kind": kind}
            if (nt or "").lower() == "storage":
                soc = self._efm_speicher_soc(kd, efm)
                if soc is not None:
                    n["soc"] = soc
            sub = self._efm_kinder(kd, efm, efm_to_w, classify, tiefe + 1)
            if sub:
                n["kids"] = sub
            out.append(n)
        out.sort(key=lambda n: (n["flow"] is None, -n["w"]))   # aktiv zuerst, 0 W ans Ende
        return out[:9]

    def energy_blocks(self, uuid: str, max_cons: int = 6):
        """Energiefluss-Daten (Radial, Loxone-Standard) einer EFM/EnergyManager2-
        Kachel fuers Panel. EFM: genau die in der Loxone-Config angelegten Knoten
        (actual0..5, Name UND Icon vom Miniserver) – das ist wie in der Loxone-App
        die vollstaendige Liste inkl. PV/Netz/Speicher, daher KEINE zusaetzlichen
        Summen-Knoten (sonst Dopplung). EnergyManager2 (oder EFM ohne eigene
        Knoten): Summen-Knoten aus Ppwr/Gpwr/Spwr. 0-W-Knoten werden mitgezeigt
        (grau/inaktiv); nur nicht existierende (kein State) entfallen. Leistung in
        WATT, Flussrichtung fuers Diagramm. None bei ungueltiger Kachel. Reine
        Anzeige, keine Steuerung. max_cons = Loxones Grenze (actual0..5, max. 6).

        Vorzeichen wie bei Loxone aus Sicht des Hauses (siehe _flow_text):
        Gpwr>0 = Netzbezug (rein), <0 = Einspeisung (raus); Spwr>0 = Speicher
        entlaedt (rein), <0 = laedt (raus); Ppwr = Erzeugung (rein). Dasselbe
        gilt fuer EFM-Knoten mit nodeType Storage. flow: "in" = zur Mitte
        (gruen), "out" = nach aussen (orange), None = 0/inaktiv (grau)."""
        c = self.controls.get(uuid or "")
        if not c or c.get("type") not in ("EFM", "EnergyManager2"):
            return None
        det = c.get("details") or {}
        fmt = det.get("actualFormat") or "%.2f kW"
        to_w = 1000.0 if "kw" in fmt.lower() else 1.0   # States meist in kW -> Watt

        def watt(key):
            """Leistung in W; None, solange sie fehlt - auch bei NaN/unendlich, die als
            Binaer-Double gueltig sind: unbekannt, nicht 0 und nicht in Summen."""
            v = self._state(c, key)
            try:
                w = float(v) * to_w
            except (TypeError, ValueError):
                return None
            return w if math.isfinite(w) else None

        def classify(nt, v):
            """Richtung (flow: in/out/None) UND Farbe/Rolle (kind) je Knoten aus
            Loxone-nodeType + Vorzeichen:
              kind "prod" = Quelle, gruen  (PV/Production; Netz-Einspeisung; Speicher entladen)
              kind "grid" = Netzbezug, ROT (Netz liefert Strom ins Haus)
              kind "load" = Verbraucher, orange (Load/Group; Speicher laden)
              kind "idle" = 0 W, grau
            PV/Production ist immer Quelle (kann nie beziehen). Netz: Bezug (v>0)
            rein/rot, Einspeisung (v<0) raus/gruen. Speicher wie das Netz aus
            Sicht des Hauses: entladen (v>0) rein/gruen, laden (v<0) raus/orange."""
            ntl = (nt or "").lower()
            if not v:
                return (None, "idle")
            if ntl == "production":
                return ("in", "prod")
            if ntl == "grid":
                return ("in", "grid") if v > 0 else ("out", "prod")
            if ntl in ("storage", "battery"):
                return ("in", "prod") if v > 0 else ("out", "load")
            return ("out", "load") if v > 0 else ("in", "prod")

        pv = watt("Ppwr")                       # Erzeugung
        g = watt("Gpwr")                        # Netz: >0 Bezug (rein), <0 Einspeisung (raus)
        sp = watt("Spwr")                       # Speicher: >0 entlaedt (rein), <0 laedt (raus)
        try:
            soc = float(self._state(c, "Ssoc"))
        except (TypeError, ValueError):
            soc = None
        if soc is not None and not math.isfinite(soc):
            soc = None

        def agg_nodes():
            """Feste Summen-Knoten (PV/Netz/Speicher) aus Ppwr/Gpwr/Spwr – fuer
            EnergyManager2 und als Rueckfall, wenn ein EFM keine eigenen Knoten hat."""
            def mk(name, icon, val, nt, extra=None):
                fl, kd = classify(nt, val)
                n = {"name": name, "icon": icon, "w": abs(val) if val else 0.0,
                     "flow": fl, "kind": kd}
                if extra:
                    n.update(extra)
                return n
            ns = [mk("PV", "pv", pv, "production"),
                  mk("Netz", "grid", g, "grid")]
            if soc is not None or (sp not in (None, 0.0)):
                ns.append(mk("Speicher", "battery", sp, "storage",
                             {"soc": max(0.0, min(100.0, soc))} if soc is not None else None))
            return ns

        # EFM: die actual0..5-Knoten SIND – wie in der Loxone-App – die vollstaendige
        # Liste (inkl. PV/Netz/Speicher, falls dort angelegt). Daher KEINE
        # zusaetzlichen Summen-Knoten oben drauf (sonst Dopplung). Name, Icon UND
        # Rolle (nodeType) kommen vom Miniserver; 0-W-Knoten bleiben (grau).
        def bilanz():
            """Hausverbrauch aus der Energiebilanz (Sicht des Hauses: was
            hereinkommt, wird verbraucht) = Erzeugung + Netz + Speicher. Ohne
            Netzwert unbekannt (None), ebenso solange PV oder Speicher angelegt
            sind, aber noch keinen Wert haben. Fehlt der State ganz (beim EM2
            auch HasSpwr false), hat die Anlage keinen: Beitrag 0."""
            if g is None:
                return None
            summe = g
            for key, val, da in (("Ppwr", pv, True), ("Spwr", sp, det.get("HasSpwr", True))):
                if not da or key not in (c.get("states") or {}):
                    continue
                if val is None:
                    return None
                summe += val
            return max(0.0, summe)

        cons = []
        prod_sum = cons_sum = 0.0
        hat_verbraucher = prod_knoten = prod_fehlt = False
        if c.get("type") == "EFM":
            for i, (label, nd) in enumerate(self._named_items(det.get("nodes"))[:max_cons]):
                v = watt(f"actual{i}")
                nt = nd.get("nodeType") if isinstance(nd, dict) else None
                if v is None:
                    if (nt or "").lower() == "production":
                        prod_fehlt = True
                    continue
                flow, kind = classify(nt, v)
                knoten = {"name": label or f"Knoten {i + 1}", "icon": "load",
                          "iconUrl": self._node_icon_url(nd),
                          "w": abs(v), "flow": flow, "kind": kind}
                if isinstance(nd, dict):
                    knoten["id"] = nd.get("uuid") or ""
                    # Speicher: Ladestand wie in der Loxone-App unter der Leistung
                    if (nt or "").lower() == "storage":
                        soc_k = self._efm_speicher_soc(nd, c)
                        if soc_k is not None:
                            knoten["soc"] = soc_k
                    # Gruppe: Kinder zum Antippen (Drill-down wie in der Loxone-App)
                    kids = self._efm_kinder(nd, c, to_w, classify)
                    if kids:
                        knoten["kids"] = kids
                cons.append(knoten)
                ntl = (nt or "").lower()
                if ntl == "production":
                    prod_knoten = True
                    prod_sum += abs(v)
                elif ntl in ("load", "group"):
                    hat_verbraucher = True
                    if v > 0:
                        cons_sum += abs(v)
        def erzeugung():
            """Erzeugung in W: die Erzeugungs-Knoten, sonst Ppwr. None, wenn eine
            Erzeugung angelegt ist, aber keinen Wert hat - keine erfundene Null."""
            if prod_sum:
                return prod_sum
            if pv is not None:
                return abs(pv)
            if prod_knoten:
                return 0.0
            if prod_fehlt or "Ppwr" in (c.get("states") or {}):
                return None
            return 0.0

        if cons:
            cons.sort(key=lambda n: (n["flow"] is None, -n["w"]))   # aktiv zuerst, 0 W ans Ende
            nodes = cons
            prod_total = erzeugung()
            # gemessene Verbraucher-Knoten, sonst die Bilanz
            cons_total = cons_sum if hat_verbraucher else bilanz()
        else:
            nodes = agg_nodes()   # EM2 oder EFM ohne eigene Knoten
            prod_total = erzeugung()
            cons_total = bilanz()
        return {"control": uuid, "name": _clean(c.get("name")) or "Energiefluss",
                "nodes": nodes,
                "totals": {"prod": prod_total, "cons": cons_total, "grid": g or 0.0}}

    def _spot_zyklus_bis(self, c: dict) -> datetime | None:
        """Bis wann der laufende Zyklus eines Strompreis-Optimierers geht (State
        cycleUntil: Sekunden seit 2009 in UTC, auf Stunden gerundet) in
        Ortszeit; None ohne laufenden Zyklus."""
        ts = self._endlich(c, "cycleUntil")
        if ts is None or ts <= 0 or LOX_EPOCH_UTC + ts <= time.time():
            return None
        try:
            return datetime.fromtimestamp(LOX_EPOCH_UTC + ts)
        except (OverflowError, OSError, ValueError):   # ausserhalb dessen, was die Uhr kennt
            return None

    def _spot_naechster_einsatz(self, uuid: str, c: dict) -> str:
        """Naechster eingeplanter Einsatz aus der Prognose (App.strompreis_prognose):
        aneinander anschliessende eingeplante Intervalle zaehlen als einer.
        Laeuft er schon, "Eingeplant bis 05:00", sonst "Nächster Einsatz 02:00
        bis 05:00"; leer ohne eingeplante Zeit, die noch nicht vorbei ist."""
        jetzt = time.time()
        von = bis = None
        for s, e, _, geplant in self.strompreis_prognose(uuid, c)[0] or []:
            if von is None:
                if geplant and e > jetzt:
                    von, bis = s, e
            elif geplant and s <= bis:
                bis = max(bis, e)
            else:
                break
        if von is None:
            return ""
        a, z = datetime.fromtimestamp(von), datetime.fromtimestamp(bis)
        if von <= jetzt:
            return f"Eingeplant bis {_uhrzeit_text(z)}"
        return f"Nächster Einsatz {_uhrzeit_text(a)} bis " + (z.strftime("%H:%M") if z.date() == a.date()
                                                             else _uhrzeit_text(z))
