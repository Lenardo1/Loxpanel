"""Sprache der Visu: Texte, die der Server an die Visu schickt, auf Englisch.

Die Visu spricht die Sprache ihrer Ansicht (Ansicht -> Allgemein -> Sprache,
ui.lang). Deutsch (auch "Standard") laesst alles, wie es ist; jede andere
Sprache bekommt die englischen Texte, Datum, Uhrzeit und Zahlen formatiert
die Visu ohnehin nach der Sprache.

Uebersetzt wird beim Senden (SprachSocket.send_json), nicht in den Bausteinen:
Der Quelltext bleibt deutsch, und eine neue Meldung ohne Eintrag hier
erscheint einfach deutsch, statt zu fehlen. Uebersetzt wird nur, was genau im
Katalog steht oder auf ein Muster passt. Namen aus dem Miniserver (Bausteine,
Raeume, Kategorien) bleiben, wie sie sind, auch wenn ein Name zufaellig wie
ein Katalog-Text lautet (z.B. ein Baustein "Tor").

Texte mit " · " werden in Teilen uebersetzt ("▲ öffnet · 62% zu"), Zahlen mit
Dezimalkomma bekommen einen Punkt."""
from __future__ import annotations

import re

from aiohttp import web

# Schluessel, deren Werte nie Anzeigetext sind (Befehle, Kennungen, Symbole,
# Adressen): dort wird nichts angefasst.
NICHT_TEXT = frozenset({
    "t", "k", "id", "uuid", "cmd", "tmpl", "icon", "nav", "route", "view", "tab", "kind", "img",
    "url", "src", "cover", "iconUrl", "code", "vars", "color", "farbe", "style", "cls", "art",
    "aufbau", "layout", "anchor", "tone", "state", "typ", "type", "key", "stand", "panel",
    "device", "entwurf", "player", "panes", "svPane", "tileSet", "tileLayout", "tileSetAufbau",
    "tileSetLeiste", "lang", "kamera", "stream", "mjpeg", "snapshot", "sip", "ip", "host",
})

# Genaue Texte: deutsch -> englisch. Platzhalter wie {seit} fuellt die Visu.
EN: dict[str, str] = {
    # --- Verbindung, Einrichtung, allgemeine Meldungen ---
    "Miniserver seit {seit} nicht erreichbar": "Miniserver unreachable since {seit}",
    "Keine Verbindung zum LoxPanel-Server seit {seit}": "No connection to the LoxPanel server since {seit}",
    "Letzter bestätigter Stand: {stand}": "Last confirmed state: {stand}",
    "Bedienung gesperrt": "Controls locked",
    "Keine Verbindung zum Miniserver": "No connection to the Miniserver",
    "Konfigurator im Browser eines Computers oder Handys im selben Netz öffnen:":
        "Open the configurator in the browser of a computer or phone on the same network:",
    "Miniserver einrichten": "Set up Miniserver",
    "Noch kein Miniserver eingetragen.": "No Miniserver entered yet.",
    "Dieses Gerät einrichten": "Set up this device",
    "Der Konfigurator meldet dieses Gerät von selbst – dort Namen vergeben und einrichten:":
        "The configurator reports this device by itself – give it a name and set it up there:",
    "Die Adresse dieses Geräts steht in seinen WLAN-Einstellungen.":
        "This device's address is shown in its Wi-Fi settings.",
    "Tippen blendet die Karte bis zum nächsten Laden aus.": "Tap to hide this card until the next reload.",
    "Fehler": "Error",
    "Diese Ansicht konnte nicht geladen werden.": "This view could not be loaded.",
    "Befehl nicht ausgeführt – Miniserver antwortet nicht": "Command not executed – Miniserver does not respond",
    "Typ nicht unterstützt": "Type not supported",
    "Diesen Baustein gibt es nicht mehr.": "This block no longer exists.",
    "Dieser Baustein hat keinen Verlauf.": "This block has no history.",
    "Gerät offline": "Device offline",
    "Gerät nicht online": "Device not online",
    "Einstellungen": "Settings",
    "Speichern": "Save",
    "Löschen": "Delete",
    "Wirklich löschen?": "Really delete?",
    "Name": "Name",
    "Beenden": "End",
    "Start": "Start",
    "Stopp": "Stop",
    "Stop": "Stop",
    "Läuft": "Running",
    "Verlauf": "History",
    "Kategorie": "Category",
    "Kategorien": "Categories",
    "Verlinkte Objekte": "Linked objects",
    "Einschalten?": "Switch on?",
    "Bitte bestätigen": "Please confirm",
    "Manuell": "Manual",
    "Automatik": "Automatic",
    "Automatik an": "Automatic on",
    "Automatik aus": "Automatic off",
    "Gesperrt": "Locked",
    "Aktiv": "Active",
    "Bereit": "Ready",
    "Leer": "Empty",
    "Text": "Text",
    "Modus": "Mode",
    "Programm": "Program",
    "Dauer": "Duration",
    "Timer": "Timer",
    "Gerät": "Device",
    "Zeitraum": "Period",
    "Zeiträume": "Periods",
    "Ungültiger Wert": "Invalid value",
    "Keine Einträge": "No entries",
    # --- Zustaende ---
    "An": "On", "Aus": "Off", "Ein": "On", "Offen": "Open", "Geschlossen": "Closed", "Zu": "Closed",
    "Auf": "Up", "Ab": "Down", "Pause": "Pause", "Spielt": "Playing", "Pausiert": "Paused",
    "Stumm": "Muted", "Heute": "Today", "Morgen": "Tomorrow", "Gestern": "Yesterday",
    "Ein (von der Logik gehalten)": "On (held by the logic)",
    "über die Visualisierung": "via the visualization",
    "durch die Logik": "by the logic",
    "von der Logik vorgegeben": "set by the logic",
    "Alles ok": "All OK",
    "Alle da": "Everyone home",
    "Niemand da": "Nobody home",
    "Kein Termin": "No event",
    "Bewohner": "Residents",
    "Müll": "Waste",
    # --- Wochentage (kurz) ---
    "Mo": "Mon", "Di": "Tue", "Mi": "Wed", "Do": "Thu", "Fr": "Fri", "Sa": "Sat", "So": "Sun",
    # --- Seiten, Tabs, Haus ---
    "Favoriten": "Favorites", "Zentral": "Central", "Räume": "Rooms", "Raum": "Room",
    "Eigene Auswahl": "Own selection", "Auswahl": "Selection", "Kalender": "Calendar", "Wetter": "Weather",
    "Haus": "House", "Hausübersicht": "House overview",
    "Alle Lichter aus": "All lights off", "Alle Zonen aus": "All zones off",
    "Kein Licht an": "No light on", "kein Licht an": "no light on", "Keine Musik": "No music",
    "keine Musik": "no music", "Kein Schalter an": "No switch on", "kein Schalter an": "no switch on",
    "Sauna aus": "Sauna off",
    "Gerade aktiv": "Active now", "Auf einen Blick": "At a glance",
    "Status zuerst": "Status first", "Räume direkt": "Rooms direct", "Spalte links": "Column on the left",
    "24 h": "24 h", "7 Tage": "7 days", "30 Tage": "30 days",
    # --- Licht ---
    "Weitere Stimmungen": "More moods", "Lichtkreise": "Lighting circuits", "Helligkeit": "Brightness",
    "Warm": "Warm", "Neutral": "Neutral", "Kalt": "Cool", "Rot": "Red", "Gelb": "Yellow", "Grün": "Green",
    "Türkis": "Turquoise", "Blau": "Blue", "Violett": "Violet", "Weiß": "White",
    "Viel Licht": "Bright",
    # --- Beschattung, Tor, Fenster ---
    "Beschatten": "Shade", "Ganz Auf": "Fully up", "Ganz Ab": "Fully down",
    "Alle Jalousien": "All blinds", "Einzeln": "Individually",
    "öffnet …": "opening …", "schließt …": "closing …", "öffnet": "opening", "schließt": "closing",
    "Öffnen": "Open", "Schließen": "Close",
    "Automatik aktiv": "Automatic active", "Sonnenstandsautomatik inaktiv": "Sun position automatic inactive",
    "Sicherheitsabschaltung": "Safety shutdown",
    "Auf / Ab": "Up / down", "Taster": "Push button", "Zum Fahren gedrückt halten": "Hold to move",
    # --- Schalten, Zeitschaltuhr ---
    "Timer läuft": "Timer running", "Timer beenden": "End timer",
    "15 min": "15 min", "30 min": "30 min", "60 min": "60 min", "90 min": "90 min",
    # --- Klima ---
    "Komforttemperatur": "Comfort temperature", "Komfort-Toleranz (±)": "Comfort tolerance (±)",
    "Eco nach unten": "Eco below", "Eco-Abweichung (±)": "Eco deviation (±)", "Eco nach oben": "Eco above",
    "Beschatten ab (Heizen)": "Shade from (heating)", "Beschatten ab (Kühlen)": "Shade from (cooling)",
    "Heizung": "Heating", "Heizt": "Heating", "Kühlt": "Cooling", "kühlt": "cooling", "Fenster offen": "Window open",
    "Lüftung": "Ventilation", "Mit Anforderung": "With demand", "Ohne Anforderung": "Without demand",
    "Betriebsart": "Operating mode", "Klima": "Climate", "Komfort": "Comfort",
    "Anlage": "unit", "Anlagen": "units", "Frost": "Frost", "Hitze": "Heat",
    "Eco": "Eco", "Komfort Heizen": "Comfort heating", "Komfort Kühlen": "Comfort cooling",
    "Haus leer": "House empty", "Hitzeschutz": "Heat protection", "Erhöhte Wärme": "Increased warmth",
    "Party": "Party",
    "Automatik Heizen": "Automatic heating", "Automatik Kühlen": "Automatic cooling",
    "Manuell Heizen": "Manual heating", "Manuell Kühlen": "Manual cooling",
    "Automatik Heizen & Kühlen": "Automatic heating & cooling", "Automatik nur Heizen": "Automatic heating only",
    "Automatik nur Kühlen": "Automatic cooling only", "Manuell Heizen & Kühlen": "Manual heating & cooling",
    "Manuell nur Heizen": "Manual heating only", "Manuell nur Kühlen": "Manual cooling only",
    "Fan": "Fan",
    # --- Audio ---
    "Audioserver startet neu": "Audioserver restarting", "Audioserver nicht erreichbar": "Audioserver unreachable",
    "Audioserver offline": "Audioserver offline", "Audioserver startet": "Audioserver starting",
    "Audioserver nicht bereit": "Audioserver not ready", "Lautsprecher startet neu": "Speaker restarting",
    "Lautsprecher offline": "Speaker offline", "Lautsprecher startet": "Speaker starting",
    "Lautsprecher nicht bereit": "Speaker not ready", "Durchsage": "Announcement",
    "Keine Verbindung zum Audioserver": "No connection to the Audioserver", "Zone gesperrt": "Zone locked",
    "Diese Zone gibt es nicht mehr.": "This zone no longer exists.",
    "noch keine – in der Loxone-App anlegen": "none yet – create them in the Loxone app",
    "Musikauswahl": "Music selection", "Sprechen": "Speak", "Radio": "Radio", "Bluetooth": "Bluetooth",
    "Wiedergabe": "Play", "Weiter": "Next", "Zurück": "Back",
    # --- Energie ---
    "Ein bis Mitternacht": "On until midnight", "Aus bis Mitternacht": "Off until midnight",
    "Laden gesperrt": "Charging locked", "gesperrt": "locked", "Bezug": "import", "Einspeisung": "export",
    "Netzbezug": "Grid import", "Speicher entlädt": "Battery discharging", "Speicher lädt": "Battery charging",
    "Speicher": "Battery", "Angesteckt": "Plugged in", "Nicht angesteckt": "Not plugged in",
    "Kein Auto": "No car", "Monat": "Month", "heute": "today", "Lademodus": "Charging mode",
    "Verbrauch": "Consumption", "Heute erzeugt": "Produced today", "Heute eingespeist": "Exported today",
    "Aktueller Zeitraum": "Current period", "Danach": "After that", "Bedarf": "Demand",
    "PV-Anlage": "PV system", "Wallbox": "Wallbox", "Ladeleistung (manuell)": "Charging power (manual)",
    "Energiefluss": "Energy flow", "Energiemanager": "Energy manager", "PV-Prognose": "PV forecast",
    "Aktuelle Erzeugung": "Current production", "Verbraucher und Quellen": "Consumers and sources",
    "Reserve": "Reserve", "Max. Speicherleistung": "Max. battery power", "Verbraucher": "Consumers",
    "Erwartete Erzeugung heute": "Expected production today", "Ausgang ein": "Output on",
    "Ausgang aus": "Output off", "Mindestlaufzeit": "Minimum runtime", "Zyklus starten": "Start cycle",
    "Zyklus abbrechen": "Cancel cycle", "Zyklus wirklich abbrechen?": "Really cancel the cycle?",
    "Zyklus": "Cycle", "Laden erlauben": "Allow charging", "Laden sperren": "Lock charging",
    "PV": "PV", "Netz": "Grid", "Prognose wird geladen …": "Loading forecast …",
    "Prognose nicht abrufbar": "Forecast unavailable", "Keine Prognose": "No forecast",
    "Preis": "Price", "Eingeplant": "Scheduled", "überschuss": "surplus",
    # --- Garten ---
    "Bewässert": "Watering", "Regenpause": "Rain pause", "Alle Zonen": "All zones", "Zonen": "Zones",
    "Bewässerung": "Irrigation", "Laufzeit": "Runtime", "Zone starten": "Start zone",
    "Erzwingen": "Force", "Alles aus": "All off", "Alle Zonen stoppen": "Stop all zones",
    "Zone stoppen": "Stop zone",
    # --- Sicherheit ---
    "Voralarm": "Pre-alarm", "Hauptalarm": "Main alarm", "Still": "Silent", "Akustisch": "Acoustic",
    "Optisch": "Visual", "Intern": "Internal", "Extern": "External", "Fernalarm": "Remote alarm",
    "Rauch": "Smoke", "Wasser": "Water", "Temperatur": "Temperature", "Fehlerlichtbogen": "Arc fault",
    "Alarm ausgelöst": "Alarm triggered", "Probealarm": "Test alarm", "Revisionsmodus": "Service mode",
    "Anwesend": "Present", "Abwesend": "Absent", "Nachlaufzeit": "Overrun time", "Alarm!": "Alarm!",
    "Anlage ist scharf": "System is armed", "Bereit zum Scharfschalten": "Ready to arm",
    "Post und Paket": "Mail and parcel", "Alle geschlossen": "All closed",
    "Revisionsmodus ohne Ende": "Service mode without end", "Alarmsignale aus": "Alarm signals off",
    "Quittieren": "Acknowledge", "Scharf": "Armed", "Unscharf": "Disarmed", "Post da": "Mail arrived",
    "Benachrichtigungen über die Logik ausgesetzt": "Notifications suspended by the logic",
    "Benachrichtigungen": "Notifications", "Benachrichtigungen pausieren": "Pause notifications",
    "Alle Fenster und Türen geschlossen": "All windows and doors closed", "Sirene aus": "Siren off",
    "Verzögert": "Delayed", "Paket da": "Parcel arrived", "Post entnommen": "Mail collected",
    "Paket entnommen": "Parcel collected", "Ohne Ende": "Without end", "Melder aussetzen?": "Suspend sensors?",
    "Alarm auslösen?": "Trigger alarm?", "Bewegungsmelder": "Motion sensor", "Wieder an": "On again",
    "Alarm": "Alarm", "Alarmzentrale": "Alarm central",
    # --- Wecker ---
    "Weckt jetzt": "Ringing now", "Täglich": "Daily", "Weckzeit": "Alarm time", "Schlummerdauer": "Snooze duration",
    "Maximale Weckdauer": "Maximum ringing duration", "Vorweckzeit": "Pre-alarm time", "Weckt!": "Ringing!",
    "Ausgeschaltet": "Switched off", "Einmalig": "Once", "Diese Weckzeit gibt es nicht mehr.": "This alarm time no longer exists.",
    "Diesen Wecker gibt es nicht mehr.": "This alarm clock no longer exists.", "Lautstärke": "Volume",
    "Helligkeit inaktiv": "Brightness inactive", "Helligkeit aktiv": "Brightness active",
    "Keine Weckzeit aktiv": "No alarm time active", "Schlummer": "Snooze", "Wecker aus": "Alarm off",
    "Neue Weckzeit": "New alarm time", "Lauter werdend": "Getting louder", "Signalton": "Beep",
    "Kein Wecker": "No alarm clock", "Wecksound": "Alarm sound",
    # --- Wellness ---
    "Gerät ausgeschaltet": "Device switched off", "Gerätefehler": "Device error", "Gerät schläft": "Device asleep",
    "Tastensperre": "Key lock", "Display an (Akku)": "Display on (battery)", "Display an (Netz)": "Display on (mains)",
    "Tür offen": "Door open", "Betriebstemperatur erreicht": "Operating temperature reached",
    "Trocknung läuft": "Drying", "Feuchte": "Humidity", "Display-Helligkeit": "Display brightness",
    "Alarm quittieren": "Acknowledge alarm", "Timer stoppen": "Stop timer", "Timer starten": "Start timer",
    "Finnisch manuell": "Finnish manual", "Feuchte manuell": "Humidity manual", "Finnische Sauna": "Finnish sauna",
    "Kräutersauna": "Herbal sauna", "Sanftdampfbad": "Soft steam bath", "Warmluftbad": "Warm air bath",
    "Wasser nachfüllen": "Refill water", "Störung": "Fault",
    # --- Werte ---
    "Fenster": "Window", "Lieferung": "Delivery", "Woche": "Week", "Jahr": "Year", "Wartung fällig": "Maintenance due",
    "Webseite": "Web page", "Anlagenschema": "System diagram", "Zählerstand": "Meter reading",
    # --- Intercom ---
    "Kein Video eingerichtet": "No video set up", "Startet neu": "Restarting", "Startet": "Starting",
    "Es klingelt": "Ringing", "Verpasste Klingeln": "Missed rings", "Stummgeschaltet": "Muted",
    "Türsprechanlage": "Intercom", "Klingel abstellen": "Silence bell", "Antwort abspielen": "Play answer",
    "Diese Türsprechstelle gibt es nicht mehr.": "This door station no longer exists.",
    "Keine verpassten Klingeln": "No missed rings",
    # --- Gesten ---
    "diesem Raum": "this room", "Nicht alle Befehle ausgeführt": "Not all commands executed",
    "Licht an": "Light on", "Taster nicht gefunden": "Push button not found",
    "Kein Raum auf dieser Seite": "No room on this page", "Beschattung gestoppt": "Shading stopped",
    "Fährt ab": "Moving down", "Fährt auf": "Moving up", "Licht ist an": "Light is on",
    "aus, was an ist und sich abschalten lässt": "off whatever is on and can be switched off",
    "nicht eingerichtet (Vorgaben → Verhalten)": "not set up (Defaults → Behaviour)",
    "Miniserver hat nicht ausgelöst": "Miniserver did not trigger",
    "„Haus aus“ ist nicht eingerichtet (Vorgaben → Verhalten)": "“House off” is not set up (Defaults → Behaviour)",
    "Beschattung auf": "Shading up", "Beschattung ab": "Shading down",
    "Miniserver hat nicht umgeschaltet": "Miniserver did not switch", "Haus aus": "House off",
    "Taster für „Haus aus“ nicht gefunden": "Push button for “House off” not found",
    "Licht": "Light", "Beschattung": "Shading", "Musik": "Music",
    # --- Front: Wetter, Kalender ---
    "Klar": "Clear", "Überwiegend klar": "Mostly clear", "Teils bewölkt": "Partly cloudy", "Bedeckt": "Overcast",
    "Nebel": "Fog", "Reifnebel": "Rime fog", "Leichter Niesel": "Light drizzle", "Niesel": "Drizzle",
    "Starker Niesel": "Heavy drizzle", "Gefrierender Niesel": "Freezing drizzle", "Leichter Regen": "Light rain",
    "Regen": "Rain", "Starker Regen": "Heavy rain", "Gefrierender Regen": "Freezing rain",
    "Leichter Schnee": "Light snow", "Schnee": "Snow", "Starker Schnee": "Heavy snow",
    "Schneegriesel": "Snow grains", "Regenschauer": "Rain showers", "Starke Regenschauer": "Heavy rain showers",
    "Schneeschauer": "Snow showers", "Starke Schneeschauer": "Heavy snow showers", "Gewitter": "Thunderstorm",
    "Gewitter mit Hagel": "Thunderstorm with hail", "Termin": "Event", "ganztägig": "all day",
    "Feiertage": "Holidays", "Feiertag": "Holiday", "letzter Tag": "last day",
}

# Muster fuer Texte mit Werten. Die Gruppen werden selbst wieder uebersetzt
# (z.B. "Haus aus: " + Zustand), dann in die englische Vorlage gesetzt.
_MUSTER_ROH: list[tuple[str, str]] = [
    # Zeile "Gerade aktiv", wenn nichts an ist (Hausuebersicht, Arten je Ansicht)
    (r"((?:Kein|Keine|Sauna) [^,]+), ((?:kein|keine|Sauna) [^,]+)", "{0}, {1}"),
    (r"(\d+)% offen", "{0}% open"),
    (r"(\d+)% geschlossen", "{0}% closed"),
    (r"(\d+) % geschlossen", "{0} % closed"),
    (r"(\d+)% zu", "{0}% closed"),
    (r"Lädt mit (.+)", "Charging at {0}"),
    (r"Lädt (.+)", "Charging {0}"),
    (r"heute (\S+ kWh)", "today {0}"),
    (r"Dieser Ladevorgang (.+)", "This charging session {0}"),
    (r"Haus (\S+ k?W)", "House {0}"),
    (r"Speicher (.+)", "Battery {0}"),
    (r"Hausverbrauch (.+)", "House consumption {0}"),
    (r"Anlagenleistung (.+)", "System power {0}"),
    (r"Zyklus läuft bis (.+)", "Cycle running until {0}"),
    (r"Eingeplant bis (.+)", "Scheduled until {0}"),
    (r"Nächster Einsatz (.+) bis (.+)", "Next run {0} until {1}"),
    (r"Knoten (\d+)", "Node {0}"),
    (r"(.+) \(von Hand\)", "{0} (manual)"),
    (r"Favorit (\d+)", "Favorite {0}"),
    (r"(.+) · Durchsage", "{0} · Announcement"),
    (r"Anmeldung am Audioserver gescheitert: (.+)", "Login to the Audioserver failed: {0}"),
    (r"Erwarteter Niederschlag (.+)", "Expected precipitation {0}"),
    (r"Grenze (.+)", "Limit {0}"),
    (r"Zone (\d+)", "Zone {0}"),
    (r"Aktive Zone: (.+)", "Active zone: {0}"),
    (r"Regen in den letzten 24 h: (.+)", "Rain in the last 24 h: {0}"),
    (r"morgen (\d\d?:\d\d)", "tomorrow {0}"),
    (r"Heute (\d\d?:\d\d)", "Today {0}"),
    (r"Morgen (\d\d?:\d\d)", "Tomorrow {0}"),
    (r"Gestern (\d\d?:\d\d)", "Yesterday {0}"),
    (r"(Mo|Di|Mi|Do|Fr|Sa|So) (\d\d?:\d\d)", "{0} {1}"),
    (r"noch (\d+:\d\d)", "{0} left"),
    (r"(\d+) verpasste Klingel", "{0} missed ring(s)"),
    (r"Soll (.+)", "Target {0}"),
    (r"Außen (.+)", "Outside {0}"),
    (r"Feuchte (.+)", "Humidity {0}"),
    (r"(\d+)/(\d+) aktiv", "{0}/{1} active"),
    (r"Gebäudeschutz: (.+)", "Building protection: {0}"),
    (r"Frost (-?\d.*)", "Frost {0}"),
    (r"Hitze (-?\d.*)", "Heat {0}"),
    (r"Szene (\d+)", "Scene {0}"),
    (r"Ausgang (\d+)", "Output {0}"),
    (r"Wird scharf um (.+)", "Armed at {0}"),
    (r"nächste Stufe \((.+)\) um (.+)", "next level ({0}) at {1}"),
    (r"Nächste Stufe \((.+)\) in (.+)", "Next level ({0}) in {1}"),
    (r"(\d+) offen", "{0} open"),
    (r"Überwacht: (.+)", "Monitored: {0}"),
    (r"seit (.+)", "since {0}"),
    (r"Gesperrt: (.+)", "Locked: {0}"),
    (r"Fenster (\d+)", "Window {0}"),
    (r"Revisionsmodus noch (.+)", "Service mode {0} left"),
    (r"Benachrichtigungen pausiert bis (.+)", "Notifications paused until {0}"),
    (r"Zuletzt: (.+)", "Last: {0}"),
    (r"Betriebsart (\d+)", "Operating mode {0}"),
    (r"Schlummert noch (.+)", "Snoozing, {0} left"),
    (r"Wecksound: (.+)", "Alarm sound: {0}"),
    (r"Bank (-?\d.*)", "Bench {0}"),
    (r"Sanduhr noch (.+)", "Hourglass {0} left"),
    (r"Sanduhr (.+)", "Hourglass {0}"),
    (r"Akku (\d.*)", "Battery {0}"),
    (r"(.+): nicht eingesteckt", "{0}: not plugged in"),
    (r"Ziel (.+)", "Target {0}"),
    (r"noch (.+)", "{0} left"),
    (r"Fühler (.+)", "Probe {0}"),
    (r"In (\d+) Raum aktiv", "Active in {0} room"),
    (r"In (\d+) Räumen aktiv", "Active in {0} rooms"),
    (r"Spielt in (\d+) Raum", "Playing in {0} room"),
    (r"Spielt in (\d+) Räumen", "Playing in {0} rooms"),
    (r"Taster „(.+)“", "Push button “{0}”"),
    (r"(.+) verlassen: (.+)", "Leave {0}: {1}"),
    (r"(.+) verlassen", "Leave {0}"),
    (r"Haus aus: (.+)", "House off: {0}"),
    (r"Kein dimmbares Licht in (.+)", "No dimmable light in {0}"),
    (r"Keine Musik in (.+)", "No music in {0}"),
    (r"Keine Lamellen in (.+)", "No slats in {0}"),
    (r"Keine Sender in (.+)", "No stations in {0}"),
    (r"Lamellen (.+)", "Slats {0}"),
    (r"Keine Lichtsteuerung in (.+)", "No lighting controller in {0}"),
    (r"Kein Licht in (.+)", "No light in {0}"),
    (r"Keine Beschattung in (.+)", "No shading in {0}"),
    (r"Keine Stimmungen in (.+)", "No moods in {0}"),
    (r"(\d+) von (\d+) Befehlen nicht ausgeführt", "{0} of {1} commands not executed"),
    (r"In (.+) ist nichts an", "Nothing is on in {0}"),
    (r"(.+): (\d+) aus", "{0}: {1} off"),
    (r"Taster für „(.+) verlassen“ nicht gefunden", "Push button for “Leave {0}” not found"),
    (r"Befehl nicht ausgeführt \(Miniserver meldet (.+)\)", "Command not executed (Miniserver reports {0})"),
    (r"Heute: (.+)", "Today: {0}"),
    (r"Morgen: (.+)", "Tomorrow: {0}"),
    (r"(.+) in (\d+) Tagen", "{0} in {1} days"),
    (r"(.+) da", "{0} home"),
    (r"7 Tage · Σ (.+)", "7 days · Σ {0}"),
    (r"7 Tage · max (.+)", "7 days · max {0}"),
    (r"([▲▼=]) (.+) in 24 h", "{0} {1} in 24 h"),
    (r"Ein (\d.*)", "On {0}"),
    (r"Wert (\d+)", "Value {0}"),
    (r"bis (Mo|Di|Mi|Do|Fr|Sa|So) (.+)", "until {0} {1}"),
    (r"Panel (\d+)", "Panel {0}"),
    (r"Grafana · (.+)", "Grafana · {0}"),
]
MUSTER = [(re.compile("^" + m + "$"), v) for m, v in _MUSTER_ROH]

_DEZIMAL = re.compile(r"(?<=\d),(?=\d)")
_ZEICHEN = ("▲ ", "▼ ", "✓ ", "● ", "○ ", "⚠ ", "🔔 ")


def visu_sprache(lang) -> str:
    """Sprache der Texte: "de" fuer Deutsch und ohne Angabe, sonst "en"."""
    lang = (lang or "de").lower() if isinstance(lang, str) else "de"
    return "de" if lang.startswith("de") else "en"


def text(s: str, namen=frozenset(), _tiefe: int = 0) -> str:
    """Einen Anzeigetext uebersetzen; Unbekanntes bleibt deutsch."""
    if not s or s in namen or _tiefe > 4:
        return s
    t = EN.get(s)
    if t is not None:
        return t
    st = s.strip()
    if st != s and st:
        return s.replace(st, text(st, namen, _tiefe + 1))
    for z in _ZEICHEN:
        if s.startswith(z):
            return z + text(s[len(z):], namen, _tiefe + 1)
    if "\n" in s:
        return "\n".join(text(p, namen, _tiefe + 1) for p in s.split("\n"))
    if " · " in s:
        return " · ".join(text(p, namen, _tiefe + 1) for p in s.split(" · "))
    for rx, vorlage in MUSTER:
        m = rx.match(s)
        if m:
            return vorlage.format(*(text(g, namen, _tiefe + 1) for g in m.groups()))
    return _DEZIMAL.sub(".", s)


# Knoepfe, deren Wort im Deutschen auch ein Zustand ist ("Zu", "Auf"): nach Befehl
KNOPF_BEFEHL = {"fullclose": "Close", "fullopen": "Open"}


def uebersetze(obj, namen=frozenset()):
    """Nachricht an die Visu (dict/list/str) uebersetzt kopieren."""
    if isinstance(obj, str):
        return text(obj, namen)
    if isinstance(obj, dict):
        out = {k: (v if k in NICHT_TEXT else uebersetze(v, namen)) for k, v in obj.items()}
        befehl = obj.get("cmd")
        if isinstance(befehl, dict) and befehl.get("cmd") in KNOPF_BEFEHL and isinstance(obj.get("label"), str):
            out["label"] = KNOPF_BEFEHL[befehl["cmd"]]
        return out
    if isinstance(obj, list):
        return [uebersetze(v, namen) for v in obj]
    return obj


def miniserver_namen(app) -> frozenset:
    """Namen aus dem Miniserver (Bausteine, Raeume, Kategorien), roh und
    bereinigt; gemerkt, solange die Struktur dieselbe ist."""
    controls = getattr(app, "controls", None) or {}
    rooms = getattr(app, "rooms", None) or {}
    cats = getattr(app, "cats", None) or {}
    sig = (id(controls), len(controls), id(rooms), len(rooms), id(cats), len(cats))
    gemerkt = getattr(app, "_sprache_namen", None)
    if gemerkt and gemerkt[0] == sig:
        return gemerkt[1]
    from bausteine.gemeinsam import _clean
    namen = set()
    for quelle in (controls, rooms, cats):
        for x in quelle.values():
            n = x.get("name") if isinstance(x, dict) else None
            if isinstance(n, str) and n:
                namen.add(n)
                namen.add(_clean(n))
    fertig = frozenset(namen)
    try:
        app._sprache_namen = (sig, fertig)
    except AttributeError:
        pass
    return fertig


class SprachSocket(web.WebSocketResponse):
    """WebSocket der Visu, der jede Nachricht in der Sprache der Ansicht
    schickt. sprache() liefert den Sprach-Code der Ansicht (ui.lang), namen()
    die Namen aus dem Miniserver; beide setzt ws_handler."""

    sprache = None
    namen = None

    async def send_json(self, data, *args, **kwargs):
        try:
            lang = self.sprache() if self.sprache else "de"
        except Exception:
            lang = "de"
        if visu_sprache(lang) != "de":
            try:
                namen = self.namen() if self.namen else frozenset()
                if isinstance(data, dict) and data.get("t") == "theme":
                    # Titel der Ansicht kommt aus dem Konfigurator: wie eingegeben
                    data = {**uebersetze(data, namen), "title": data.get("title")}
                else:
                    data = uebersetze(data, namen)
            except Exception:
                pass   # lieber deutsch als gar nicht
        return await super().send_json(data, *args, **kwargs)
