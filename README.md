# LoxPanel

**Eine konfigurierbare Touch-Visu für Loxone** – verwandelt jedes Display
(Wandpanel, Tablet oder Handy) in eine aufgeräumte, frei gestaltbare
Bedienoberfläche für den Loxone Miniserver. Eingerichtet und gestaltet wird alles
im Browser – ganz ohne Programmierung und ohne die Loxone-App.

**Drei Wege zur Wahl – dieselbe Visu:**

- **LoxBerry-Plugin (Docker):** Plug&Play; **ein** zentraler Server versorgt
  beliebig viele Displays und Panel-Profile an einer Stelle.
- **Android-App (APK):** installiert sich direkt aufs Tablet/Wandpanel, der
  Server ist eingebaut – **läuft autonom, ohne LoxBerry oder Docker**.
- **Beides zusammen:** Plugin und App installieren und in der App „Im Netz“
  mit der Adresse des LoxBerry wählen. Der LoxBerry ist dann der Server, die
  App steuert das Tablet (Display ein/aus, Präsenzmelder, Vollbild, Autostart)
  wie der Agent ein Linux-Wandpanel. Lohnt sich bei mehreren Displays und für
  Tablets in einem getrennten Netz (nur Port 8099 zum LoxBerry nötig).

> Status: **lauffähig & produktiv einsetzbar.** Verbindet sich per WebSocket mit
> dem Miniserver (Token-Auth), liest die Struktur automatisch ein und steuert live.

> **Anleitung:** Die ausführliche Anleitung mit Suche steht im Konfigurator unter
> **„Anleitung“**; „Hilfe“ in der Seitenleiste springt zum Abschnitt des Bereichs, in
> dem man gerade ist. Als eigene Seite liefert sie jeder Server unter
> `http://<server>:8099/hilfe` aus.

## Inhalt

- [Funktionen](#funktionen)
- [Unterstützte Bausteine](#unterstützte-bausteine)
- [Der Panel-Agent (Wandpanel-Kiosk)](#der-panel-agent-wandpanel-kiosk)
- [Voraussetzungen](#voraussetzungen)
- [Installation als LoxBerry-Plugin](#installation-als-loxberry-plugin)
- [Konfiguration](#konfiguration)
- [Updates](#updates)
- [Sicherung (Backup & Wiederherstellung)](#sicherung-backup--wiederherstellung)
- [Datenschutz](#datenschutz)
- [Sicherheit](#sicherheit)
- [Weitere Installationsarten](#weitere-installationsarten-ohne-loxberry)
- [Architektur](#architektur)
- [Roadmap](#roadmap)
- [Changelog](#changelog)

## Screenshots

**Am Gerät** — 4-Zoll-Touchpanel (hier im 3D-gedruckten Tischständer) mit der Favoriten-Ansicht:

![LoxPanel am Gerät](docs/screenshots/panel-stand.jpg)

**Visu am Panel** — PIN-Tür, Intercom-Livebild, Garage/Favoriten, Screensaver-Uhr, Musik (Zentral & Raum-Player):

![Visu am Panel](docs/screenshots/visu-panel.png)

**Konfigurator – Übersicht** — Panels anlegen, Titel, untere Tab-Leiste und sichtbare Räume je Panel:

![Konfigurator](docs/screenshots/config-overview.png)

**Name & Tabs** — bis zu 4 Buttons (Standard-Tabs und/oder Kategorie-Abkürzungen), erster aktiver = Startseite:

![Name & Tabs](docs/screenshots/name-tabs.png)

**Räume & Kategorien** — Whitelist pro Panel: welche Räume/Kategorien das Gerät zeigt:

![Räume & Kategorien](docs/screenshots/rooms-categories.png)

**Kacheln gestalten & ausblenden** — pro Kachel Farben, Schrift und Icon (eingebaut / Loxone / Google / Upload); einzelne Kacheln ausblenden:

![Kacheln gestalten](docs/screenshots/tiles-style-hide.png)

**Globale Darstellung & Kategorie-Ampel** — Schrift/Größen systemweit; pro Kategorie Aktiv-/OK-Farbe (Zustands-Ampel):

![Globale Darstellung](docs/screenshots/global-appearance.png)

**Panel-Darstellung (optional) & Aktiv-Overlay** — je Panel Overrides, Display-Abschaltzeit, Auto-Neustart, Kacheln pro Zeile, Overlay-Transparenz:

![Panel-Darstellung](docs/screenshots/panel-display-options.png)

**Einstellungen – verwaltete Panels** — Panels mit [Agent](#der-panel-agent-wandpanel-kiosk) melden sich automatisch; Ansicht wählen, Kiosk Start/Reload/Stop:

![Einstellungen – Panels](docs/screenshots/settings-panels.png)

## Funktionen

- **Automatische Struktur-Erkennung:** verbindet sich mit dem Miniserver und liest
  Räume, Kategorien und Bausteine automatisch ein – kein manuelles Anlegen von
  Bedienelementen.
- **Navigation wie die Loxone-App:** untere Tab-Leiste **Favoriten / Zentral /
  Räume / Kategorien**, scrollbare Kachelseiten, Detailseiten je Baustein.
- **Übersicht mit Farben & Werten:** aktive Kacheln farbig hervorgehoben, Alarm
  grün „Ok", Zentral-Bausteine mit Zähltext („Licht in X Räumen", „Musik in X
  Räumen"), Energie/Temperatur/Statustexte mit Einheiten-Skalierung.
- **Frei gestaltbare Panels (Profile):** beliebig viele Ansichten – z. B.
  „Wohnzimmer", „Poolhaus", „Handy". Pro Panel wählbar, **welche** Räume,
  Kategorien und Tabs sichtbar sind; einzelne Kacheln gezielt ausblenden.
- **Pro-Kachel-Styling:** je Kachel Hintergrund, Rahmen, Icon- und Textfarbe,
  Schrift und Icon (eingebaute Icons, Loxone-Icons, eigene). Konfigurierbares
  Aktiv-Overlay (Farbe/Transparenz von Füllung und Rahmen), global oder pro Kachel.
- **Kacheln direkt schalten (pro Ansicht):** Lichtsteuerung schaltet per Tipp
  aus bzw. in eine gewählte Stimmung (langer Druck öffnet weiter das Menü), Tore
  fahren per Tipp auf/zu/stopp statt Detailseite, und auf Wunsch schaltet eine
  Kachel nur nach 1 s gedrückt halten (Schutz z. B. für „Abwesend“).
  Einstellbar unter *Ansicht → Aussehen → Kacheln gestalten*, Kachel anklicken.
- **Weitere Kachel-Optionen** (unter *Ansicht → Aussehen → Kacheln gestalten*,
  Kachel anklicken): **Warnen** färbt eine Kachel rot, wenn etwas an bzw. aus
  ist (z. B. Fenster offen), **Grenzwerte** tun das für Messwerte (z. B. pH am
  Pool). Dazu **Kurzname**, **nur zeigen, wenn an** (z. B. Müll heute/morgen),
  **Sammelkachel** (mehrere Ja/Nein-Bausteine in einer Kachel: „Anna, Ben da“,
  „Alle da“; bei Abfall-Texten die nächste Abholung) und **Bewohner** an einem
  Schalter wie „Abwesend“. Warnen und Grenzwerte gelten in allen Ansichten.
- **Kachel-Set „Loxone-App (Zeilen)“ und Anzeige** (unter *Ansicht →
  Aussehen*): flache Zeilen und Tab-Leiste wie in der Loxone-App, eigene
  Akzentfarbe je Ansicht. In der Gruppe *Anzeige*: ohne Raumnamen, Uhr-Seite
  schwarz (Sparmodus), Kopfzeile ohne Kästen und Schirm-Hinweis bei Regen.
- **Kachelgestaltung unabhängig vom Farbschema** (unter *Ansicht → Aussehen →
  Kachelgestaltung*): Kachel-Aufbau (Status oben, unten, mittig oder seitlich,
  dazu flach und mit Symbol im Kreis), Tab-Leiste oben, unten oder seitlich,
  Ecken von rund bis eckig und ein Rahmen
  mit 1–6 px Strichstärke gehen mit jedem Kachel-Set und jeder Grundfarbe.
- **Schieber und Tasten auf Kacheln** (je Ansicht, *Ansicht → Aussehen →
  Anzeige*): Schalter zeigen oben rechts einen Schieber mit ihrem Zustand,
  Taster einen runden Knopf, die Lichtsteuerung ‹ › für die vorige und nächste
  Stimmung. Ohne Haken bleibt jede Kachel wie bisher.
- **Hausübersicht je Ansicht** (*Ansicht → Aussehen → Hausübersicht*): welche
  Arten unter „Gerade aktiv“ zählen (Licht, Musik, Schalter, Sauna) und welcher
  Energiefluss bzw. Energiemanager oben steht (automatisch, keiner oder ein
  bestimmter). „Auf einen Blick“ bleibt beim Scrollen stehen.
- **Kopfzeile:** eine schmale Zeile über den Kacheln mit Uhr, Wetter und frei
  gewählten Werten, statt eines Widgets daneben. Einstellbar unter *Ansicht →
  Inhalt → Widget, Kopfzeile, Werteleiste*, für eigene Seiten im Seiten-Editor.
- **Nacht mit mehreren Auslösern:** unter *Einstellungen → Nacht & Gesten*. Es ist
  Nacht, sobald einer der gewählten Bausteine an ist, ohne Auslöser entscheidet
  der Sonnenuntergang.
- **Gesten ausprobieren** (*Einstellungen → Nacht & Gesten*): die echte Visu in
  Gerätegröße im Konfigurator, die Maus spielt zwei Finger. Im Probelauf stehen
  die Befehle unter dem Bild und an den Miniserver geht keiner, mit „Wirklich
  schalten“ reagiert die Anlage wie am Gerät.
- **Begleit-Tablet und BLE-Scanner** (Android-App): Beim Einrichten der App
  „Nur im Hintergrund (Begleit-Tablet)“ wählen. Vorn bleibt eine andere App,
  z. B. die Loxone-App, LoxPanel blendet das Wetter ein, schaltet das Display
  über den Bewegungsmelder und meldet sich beim Plugin „BLE Presence“ als
  Scanner. Den Zustand zeigt der Konfigurator unter *Geräte*. Braucht
  zusätzliche Android-Rechte (Standort, Bluetooth, Bedienungshilfe). Weckdienst
  und die Meldung des Begleit-Tablets sind im Heimnetz ohne Anmeldung
  erreichbar, sobald man sie nutzt.
- **Ein Design für alle Geräte:** dieselbe Oberfläche skaliert auf Wandpanel,
  Tablet und Smartphone.
- **Display nach Anwesenheit:** auf Android-Panels (LoxPanel-App, Fully Kiosk,
  WallPanel) hält ein Loxone-Präsenzmelder das Display hell, solange jemand im
  Raum ist, und schaltet es aus, wenn der Raum leer wird – je Gerät einstellbar
  unter *Geräte → Display*. Die Auswahl zeigt zuerst nur die Präsenzmelder,
  andere Ein/Aus-Bausteine gibt es über „Andere Bausteine anzeigen …“, zurück
  über „Nur Präsenzmelder anzeigen …“.
- **Betriebsmodi aus Loxone:** Der Betriebsmodus-Assistent und der Editor
  *Betriebsmodi* auf der Gerätekarte bieten die in Loxone Config angelegten
  Betriebsmodi zur Auswahl an, ein eigener Name geht weiterhin.
- **App nach vorne holen** (LoxPanel-App): Knopf „Nach vorne“ auf der
  Gerätekarte und auf Wunsch „Zurück nach vorne nach (Sek.)“, wenn eine andere
  App wie die Shelly-Oberfläche die Visu verdeckt.
- **Musik** (Loxone AudioZone): Zonen-Liste mit Mini-Player (◀ ⏯ ▶) und voller
  Raum-Player mit Cover (über den Miniserver). Das ⋮ im Spieler der
  Hausübersicht, im Split-Player und auf der Detailseite öffnet die
  Musikauswahl mit Sendern und Favoriten.
- **Intercom** (z. B. Mobotix T25): Live-Bild (MJPEG mit Auth), Tür öffnen &
  Außenlicht, Klingel-Popup (der Server erkennt den `bell`-State und schiebt die
  Ansicht aufs Panel). Gegensprechen (SIP, Intercom Gen-1) in der Android-App –
  mit eigenem Server auf dem Gerät oder mit einem Server im Netz (LoxBerry,
  Docker): Das Display meldet sich beim ersten „Sprechen“ und wird im
  Konfigurator unter Einstellungen → SIP → „Displays im Netz“ freigegeben. Den
  Ton tauschen Türstation und Display direkt aus, der Server baut nur die
  Verbindung auf.
  Auf Wunsch spielt das Display dazu einen Klingelton (zweimal Ding-Dong),
  einstellbar unter *Einstellungen → Kameras / Türstation → Klingelton*: aus, nur in der
  LoxPanel-App oder auf allen Displays.
- **Verläufe aus Grafana:** neben der Loxone-Statistik auch Panels aus einer
  Grafana-Installation (z. B. der von Stats4Lox) als Verlauf zeigen – im selben
  Stil, mit 24 h / 7 Tage / 30 Tage. Zugang unter *Einstellungen → LoxBerry-Plugins*
  (IP:Port und Service-Account-Token mit Rolle „Viewer“), danach stehen die
  Panels überall zur Wahl, wo es „Verlauf“ gibt. LoxPanel lässt Grafana die
  Abfragen des Panels ausführen (`/api/ds/query`), funktioniert also mit jeder
  Datenquelle (InfluxDB, Prometheus, SQL …).
- **Theming:** Kategorie-Farben, Zustandsfarben, Icon-/Schriftgrößen, sichtbare
  Tabs und Schrift zentral einstellbar.
- **Sicherung an Bord:** Backup & Wiederherstellung der kompletten Konfiguration
  direkt im Plugin – überlebt auch Updates.

## Unterstützte Bausteine

LoxPanel erkennt die Bausteine automatisch aus der Miniserver-Struktur (kein manuelles Anlegen von Bedienelementen). Aktueller Stand: **52 voll unterstützt**, **5 teilweise**, **13 geplant** (zusammen 57 Typen, die LoxPanel als Kachel zeigt). Welche Typen in der eigenen Anlage vorkommen und wie sie unterstützt werden, zeigt `/api/types?format=text`.

**Legende:** ✅ unterstützt · 🟡 teilweise · ⬜ geplant

<table>
<thead><tr><th align="left">Loxone-Typ</th><th align="left">Baustein</th><th>Status</th><th align="left">Anmerkung</th></tr></thead>
<tbody>
<tr><th colspan="4" align="left">Audio / Multimedia</th></tr>
<tr><td><code>CentralAudioZone</code></td><td>Zentral Audio</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Radio</code></td><td>Radio / Auswahlschalter</td><td align="center">✅</td><td></td></tr>
<tr><td><code>AudioZone</code></td><td>Audiozone (Music Server)</td><td align="center">🟡</td><td>Play/Pause/Skip; Musikauswahl Platzhalter</td></tr>
<tr><td><code>AudioZoneV2</code></td><td>Audiozone (Audioserver Gen 2)</td><td align="center">✅</td><td>Play/Pause/Skip, Lautstärke, Titel, Sender, Cover und Radio-Favoriten; beim gekoppelten Loxone-Audioserver meldet sich LoxPanel dafür wie die App an (RSA/AES mit dem Miniserver-Token)</td></tr>
<tr><td><code>MediaClient</code></td><td>Media Client</td><td align="center">⬜</td><td></td></tr>
<tr><th colspan="4" align="left">Bedienelemente</th></tr>
<tr><td><code>Pushbutton</code></td><td>Virtueller Taster</td><td align="center">✅</td><td>Puls</td></tr>
<tr><td><code>Slider</code></td><td>Schieberegler / Analogwert</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Switch</code></td><td>Schalter</td><td align="center">✅</td><td>Ein/Aus</td></tr>
<tr><td><code>ColorPicker</code></td><td>Farbauswahl (alt)</td><td align="center">⬜</td><td>als eigene Kachel; in der Lichtsteuerung Gen 1 nur über deren Szenen</td></tr>
<tr><td><code>MoodSwitch</code></td><td>Stimmungsschalter</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>Remote</code></td><td>Fernbedienung</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>TextInput</code></td><td>Texteingabe</td><td align="center">🟡</td><td></td></tr>
<tr><td><code>UpDownAnalog</code></td><td>Auf/Ab (analog)</td><td align="center">✅</td><td>Wert, −/+ und Schieber</td></tr>
<tr><td><code>UpDownDigital</code></td><td>Auf/Ab-Taster (digital)</td><td align="center">✅</td><td></td></tr>
<tr><td><code>ValueSelector</code></td><td>Wertselektor</td><td align="center">✅</td><td></td></tr>
<tr><th colspan="4" align="left">Beleuchtung</th></tr>
<tr><td><code>CentralLightController</code></td><td>Zentral Beleuchtung</td><td align="center">✅</td><td>Sammelsteuerung</td></tr>
<tr><td><code>LightController</code></td><td>Beleuchtung (Generation 1)</td><td align="center">✅</td><td></td></tr>
<tr><td><code>LightControllerV2</code></td><td>Beleuchtung (Lichtsteuerung)</td><td align="center">✅</td><td>Szenen/Stimmungen als Liste</td></tr>
<tr><td><code>ColorPickerV2</code></td><td>Farbauswahl RGB/Lumitech</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Dimmer</code></td><td>Dimmer</td><td align="center">✅</td><td></td></tr>
<tr><td><code>EIBDimmer</code></td><td>KNX-Dimmer</td><td align="center">✅</td><td>wie Dimmer</td></tr>
<tr><td><code>LightsceneRGB</code></td><td>RGB-Lichtszene</td><td align="center">⬜</td><td></td></tr>
<tr><th colspan="4" align="left">Beschattung</th></tr>
<tr><td><code>CentralJalousie</code></td><td>Zentral Beschattung</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Jalousie</code></td><td>Beschattung / Jalousie</td><td align="center">✅</td><td>Auf/Ab/Stop, Position</td></tr>
<tr><td><code>WindowMonitor</code></td><td>Fenster-Monitor</td><td align="center">✅</td><td>offen/gekippt-Uebersicht</td></tr>
<tr><td><code>CentralWindow</code></td><td>Zentral Fenster</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Window</code></td><td>Fenster (Motor)</td><td align="center">✅</td><td></td></tr>
<tr><th colspan="4" align="left">Energie</th></tr>
<tr><td><code>EFM</code></td><td>Energieflussmonitor</td><td align="center">✅</td><td>Erzeugung, Netz, Speicher, Knoten; nur Anzeige</td></tr>
<tr><td><code>EnergyManager2</code></td><td>Energiemanager</td><td align="center">✅</td><td>Erzeugung, Netz, Speicher, Verbraucherliste; nur Anzeige</td></tr>
<tr><td><code>PvProductionForecast</code></td><td>PV-Produktionsvorhersage</td><td align="center">✅</td><td>Heute / Morgen / Zeitraum</td></tr>
<tr><td><code>Fronius</code></td><td>Fronius Wechselrichter</td><td align="center">✅</td><td></td></tr>
<tr><td><code>LoadManager</code></td><td>Lastmanager</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>SolarPumpController</code></td><td>Solarpumpen-Steuerung</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>SpotPriceOptimizer</code></td><td>Strompreis-Optimierer</td><td align="center">✅</td><td>Preis, Prognose, eingeplante Zeiten; Zyklus starten/abbrechen</td></tr>
<tr><td><code>Wallbox</code></td><td>Wallbox / Ladestation</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>Wallbox2</code></td><td>Wallbox (Gen. 2)</td><td align="center">✅</td><td>Kachel und Detailseite</td></tr>
<tr><th colspan="4" align="left">Klima / Heizung</th></tr>
<tr><td><code>AcControl</code></td><td>Klimaanlage / AC</td><td align="center">✅</td><td>Modus/Fan/Soll</td></tr>
<tr><td><code>ClimateControllerUS</code></td><td>Klimaregelung (US)</td><td align="center">✅</td><td></td></tr>
<tr><td><code>IRoomControllerV2</code></td><td>Intelligente Raumregelung</td><td align="center">✅</td><td>Ist/Soll, Modi, Betriebsart</td></tr>
<tr><td><code>ClimateController</code></td><td>Klimaregelung (EU)</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>Heatmixer</code></td><td>Heizungsmischer</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>IRoomController</code></td><td>Raumregelung (alt)</td><td align="center">✅</td><td>Ist/Soll, aktive Temperatur, Komfort ±, Eco/Komfort für 1 h, Automatik, Betriebsart</td></tr>
<tr><td><code>Sauna</code></td><td>Sauna-Steuerung</td><td align="center">✅</td><td>Ist/Soll/Bank, Betriebsart, Feuchte, Lüftung, Trocknung, Tür, Timer; Ein/Aus, Solltemperatur & Programm setzen</td></tr>
<tr><td><code>Ventilation</code></td><td>Lueftung</td><td align="center">🟡</td><td></td></tr>
<tr><th colspan="4" align="left">Sensorik / Anzeige</th></tr>
<tr><td><code>Hourcounter</code></td><td>Betriebsstundenzaehler</td><td align="center">✅</td><td>inkl. Wartung faellig</td></tr>
<tr><td><code>InfoOnlyAnalog</code></td><td>Statusanzeige (analog)</td><td align="center">✅</td><td>Wert + Format</td></tr>
<tr><td><code>InfoOnlyDigital</code></td><td>Statusanzeige (digital)</td><td align="center">✅</td><td>Ein/Aus-Text</td></tr>
<tr><td><code>InfoOnlyText</code></td><td>Textanzeige</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Meter</code></td><td>Verbrauchszaehler</td><td align="center">✅</td><td></td></tr>
<tr><td><code>SystemScheme</code></td><td>Anlagenschema</td><td align="center">✅</td><td>Schemabild + Live-Werte als Overlay, Zoom/Pan</td></tr>
<tr><td><code>TextState</code></td><td>Zustandstext</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Tracker</code></td><td>Ereignis-Logger</td><td align="center">✅</td><td>Verlaufszeilen</td></tr>
<tr><th colspan="4" align="left">Sicherheit</th></tr>
<tr><td><code>Alarm</code></td><td>Alarmanlage</td><td align="center">✅</td><td>scharf/unscharf, quittieren</td></tr>
<tr><td><code>CentralAlarm</code></td><td>Zentral Alarm</td><td align="center">✅</td><td></td></tr>
<tr><td><code>PresenceDetector</code></td><td>Praesenzmelder</td><td align="center">✅</td><td></td></tr>
<tr><td><code>SmokeAlarm</code></td><td>Brandmelder / Rauchmelder</td><td align="center">✅</td><td></td></tr>
<tr><th colspan="4" align="left">Sonstiges</th></tr>
<tr><td><code>PoolController</code></td><td>Pool-Steuerung</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>Sequential</code></td><td>Sequenzer</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>Webpage</code></td><td>Webseite (eingebettet)</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Irrigation</code></td><td>Bewässerung</td><td align="center">✅</td><td>Zustand, Zonen, Niederschlag; Start/Stopp/Erzwingen, alle Zonen an/aus, Einzelzonen mit Laufzeit</td></tr>
<tr><td><code>MailBox</code></td><td>Briefkasten</td><td align="center">✅</td><td>Post / Paket da</td></tr>
<tr><td><code>SteakThermo</code></td><td>Grillthermometer (Touch &amp; Grill)</td><td align="center">✅</td><td>Fühler, Zielwerte, Akku; nur Anzeige</td></tr>
<tr><th colspan="4" align="left">Tor / Zutritt</th></tr>
<tr><td><code>CentralGate</code></td><td>Zentral Tor</td><td align="center">✅</td><td></td></tr>
<tr><td><code>Gate</code></td><td>Tor / Garagentor</td><td align="center">✅</td><td>Position, Auf/Zu</td></tr>
<tr><td><code>Intercom</code></td><td>Tuersprechanlage</td><td align="center">🟡</td><td>Kamera, Live-Klingelanzeige, Tür/Ausgänge öffnen, Gegensprechen per SIP</td></tr>
<tr><td><code>NfcCodeTouch</code></td><td>NFC Code Touch</td><td align="center">⬜</td><td></td></tr>
<tr><td><code>IntercomV2</code></td><td>Intercom (Gen 2)</td><td align="center">🟡</td><td>Kamera, Klingelanzeige, Tür/Ausgänge öffnen, Antworten abspielen, stumm; Gegensprechen nur Gen 1</td></tr>
<tr><th colspan="4" align="left">Zeit / Automatik</th></tr>
<tr><td><code>TimedSwitch</code></td><td>Treppenhaus-/Zeitschalter</td><td align="center">✅</td><td>Restzeit, pulse/off</td></tr>
<tr><td><code>AlarmClock</code></td><td>Wecker</td><td align="center">✅</td><td>Anzeige + Weckton, Schlummer/Aus beim Klingeln, Weckzeiten anlegen und bearbeiten</td></tr>
<tr><td><code>Daytimer</code></td><td>Wochenuhr / Zeitplan</td><td align="center">✅</td><td></td></tr>
</tbody>
</table>

## Der Panel-Agent (Wandpanel-Kiosk)

Für ein **dediziertes Linux-Wandpanel** (z. B. ein 4-Zoll-PX30-Panel im
Chromium-Kiosk) gibt es einen kleinen, **optionalen** Helfer: den **Panel-Agent**.

> **Wichtig zum Verständnis:** Der Agent ist **nicht** Teil des LoxBerry-Containers.
> Er läuft **direkt auf dem Wandpanel**. Tablets, Handys oder ein normaler Browser
> brauchen ihn **nicht** – die rufen einfach die Visu-URL des LoxBerry auf. Der
> Agent lohnt sich nur, wenn ein Panel als fest verbauter Kiosk laufen soll.

**Warum getrennt?** Der LoxPanel-Server (im LoxBerry-Container) liefert die Visu.
Die **lokale Hardware des Panels** – Bildschirm, Hintergrundbeleuchtung, der
Chromium-Kiosk – kann ein Container auf dem LoxBerry aber nicht steuern. Genau das
übernimmt der Agent auf dem Gerät.

**Was der Agent macht:**

- **Kiosk-Autostart:** startet Chromium im Vollbild mit der richtigen Panel-URL
  (`?panel=<id>`) automatisch beim Booten.
- **Auto-Discovery:** meldet das Panel selbstständig beim Server – es erscheint in
  **Einstellungen → Panels**. Von dort lässt sich die Ansicht wählen und der Kiosk
  **fernstarten / neu laden**.
- **Echte Display-Abschaltung:** schaltet nach Inaktivität nicht nur das Bildsignal,
  sondern die **Hintergrundbeleuchtung** ab (alle Backlight-Devices) → das Panel
  wird wirklich dunkel **und kühl**. Antippen weckt es sofort.
- **Stromspar-Pause:** friert den Chromium-Kiosk bei dunklem Display ein und setzt
  ihn beim Aufwachen fort → deutlich weniger CPU-Last und Wärme im Ruhezustand.
- **Auto-Neustart gegen Einfrieren:** startet den Kiosk optional periodisch neu,
  falls der Browser mal hängt.
- **Robuster Neustart:** bereinigt nach einem Stromausfall den „Wiederherstellen?"-
  Dialog von Chromium, damit der Kiosk ohne Eingriff wieder hochkommt.
- **Neustart nach Absturz:** Endet Chromium, ohne dass es jemand über **Stop**
  beendet hat, startet der Agent es nach einer kurzen Pause mit derselben Ansicht
  neu. Stürzt es immer wieder ab, wartet er jedes Mal doppelt so lange.
- **Ansicht merken:** Die unter **Displays** gewählte Ansicht und die eines
  Betriebsmodus merkt sich der Agent, bei „Ansicht wechseln“ und beim
  Betriebsmodus ohne Neustart des Browsers. Sie übersteht einen Neustart des
  Panels. Sie liegt beim Login-Benutzer in
  `~/.local/state/loxpanel/agent-state.json`; Datei löschen oder `PANEL` in der
  kiosk.conf ändern, dann gilt wieder `PANEL`.

**Installation (per SSH auf dem Panel):** ein Skript richtet Agent + Autostart ein:

```bash
SERVER=<loxberry-ip>:8099 bash deploy/install-agent.sh
```

Einstellungen danach in `/etc/loxpanel/kiosk.conf` – u. a.:

| Schlüssel | Bedeutung |
|---|---|
| `SERVER` | IP:Port des LoxPanel-Servers (LoxBerry) |
| `PANEL` | Panel-Profil / Startansicht (leer = Standard) |
| `DPMS_OFF` | Sekunden bis zur Display-Abschaltung (0 = nie) |
| `BL_ON` | Helligkeit im Ein-Zustand (0…max; leer = voll) |
| `PAUSE_ON_BLANK` | Chromium bei dunklem Display einfrieren (Standard 0 = aus; 1 spart CPU/Wärme, verzögert aber das Reagieren nach dem Aufwachen um ~30 s) |
| `AUTOSTART` | Kiosk beim Booten starten (1) oder nur auf Fernstart warten (0) |
| `KIOSK_RESTART_SECS` | Pause vor dem Neustart nach einem Chromium-Absturz (Standard 5 s, 0 = kein Neustart) |
| `KIOSK_RESTART_MAX_SECS` | Obergrenze, bis zu der sich die Pause bei wiederholten Abstürzen verdoppelt (Standard 300 s; über `DPMS_OFF` lassen, sonst bleibt das Display an) |
| `STATE_FILE` | Ablage der gewählten Ansicht (Standard `$XDG_STATE_HOME/loxpanel/agent-state.json`, sonst `~/.local/state/…`) |

Details: [`deploy/DEPLOY.md`](deploy/DEPLOY.md).

## Voraussetzungen

- **LoxBerry 3.0** oder neuer.
- Architektur **aarch64 / x86_64 / armhf** (Raspberry Pi 3/4/5 und x86).
- **Docker** – wird vom Plugin bei Bedarf automatisch installiert.
- Erreichbarer **Loxone Miniserver** (Gen1 oder Gen2).

## Installation als LoxBerry-Plugin

1. LoxBerry → **Plugin-Verwaltung**.
2. Plugin per ZIP-URL installieren:
   `https://github.com/Lenardo1/Loxpanel/releases/latest/download/loxpanel-plugin.zip`
3. Das Plugin installiert bei Bedarf Docker und startet den LoxPanel-Container
   automatisch. Danach erreichst du alles über das Plugin-Widget in LoxBerry.

LoxPanel übernimmt die Zeitzone des LoxBerry. Änderst du sie dort, LoxPanel
danach neu starten (Widget: **„Jetzt updaten / Neu starten"**, ein Neustart des
LoxBerry tut es auch).

## Konfiguration

**1. Miniserver verbinden** – im Plugin-Widget IP, Benutzer, Passwort und Port
eintragen, oder mit einem Klick **„Aus LoxBerry übernehmen"**: LoxPanel holt sich
den Zugang aus der **zentralen LoxBerry-Miniserver-Konfiguration**. Anschließend
lädt es die Struktur automatisch.

**2. Kennwort festlegen** – beim ersten Öffnen fragt der Konfigurator nach einem
Kennwort (auf dem LoxBerry geht das auch im Plugin-Widget unter **„Kennwort für
den Konfigurator"**). Die Displays brauchen keins, siehe [Sicherheit](#sicherheit).

**3. Panels & Kacheln gestalten** – über **„Panels & Kacheln öffnen"** landest du
im Konfigurator: Ansichten anlegen, Räume/Kategorien/Tabs je Panel wählen, Kacheln
ein-/ausblenden, Farben, Icons und Schrift pro Kachel einstellen.

**4. Panels verwalten** – unter **„Settings öffnen"** siehst du alle Wandpanels mit
[installiertem Agent](#der-panel-agent-wandpanel-kiosk), wählst deren Ansicht und
startest/aktualisierst den Kiosk aus der Ferne.

**Panel-Profile im Detail:** Ein Server versorgt beliebig viele Panels; jedes Gerät
kann eine eigene Visu zeigen. Der Kiosk ruft die Seite mit `?panel=<id>` auf; der
Server lädt das passende Profil. Pro Profil einstellbar: sichtbare Tabs, Whitelist
der Räume/Kategorien (UUID oder Name, Teilstring genügt), Theme-Override und
Zustandsfarben. Ohne Profil verhält sich ein Panel wie `default` (alles sichtbar).

## Updates

- **App-Updates** (neue LoxPanel-Version) holst du im Plugin-Widget per Button
  **„Jetzt updaten / Neu starten"** – zieht das aktuelle Image und startet neu.
- Der Fortschritt wird live im **Log-Fenster** angezeigt.
- Deine Panels und Einstellungen bleiben dabei **immer erhalten** (eigenes
  Daten-Volume; zusätzlich werden sie bei Plugin-Updates gesichert).

## Sicherung (Backup & Wiederherstellung)

Im Plugin-Widget unter **„Panels sichern & wiederherstellen"** legst du jederzeit
ein Backup der kompletten Konfiguration (Panels, Kacheln, Theme, Miniserver-Zugang)
an. Die Archive liegen auf dem LoxBerry unter
`data/plugins/loxpanel/backups/`; Plugin-Updates nehmen sie mit (gelingt das
nicht, meldet LoxBerry es beim Update, die Konfiguration selbst bleibt erhalten).
Ältere Archive räumt das Plugin selbst weg, wie viele es behält, steht im
Widget. Aus der Liste lässt sich ein Stand mit einem Klick wiederherstellen (der
aktuelle Stand wird vorher automatisch gesichert). Ein beschädigtes oder fremdes
Archiv lehnt die Wiederherstellung ab, ohne etwas zu ändern.

Ohne LoxBerry (Docker, Android-App) geht es im Konfigurator unter
**Settings → Sicherung**, auf dem LoxBerry ebenso: **„Einstellungen
herunterladen"** liefert eine ZIP-Datei mit Miniserver-Zugang, Kamera, Kalender,
Panels, Geräten und Design – ohne Kennwörter, damit die Datei gefahrlos
weitergegeben werden kann. **„ZIP-Datei wählen und einspielen"** spielt sie wieder ein, auch auf
einem anderen Gerät: erst wird alles geprüft, dann geschrieben (der bisherige
Stand bleibt als `.bak` daneben), ohne Neustart. Kennwörter, die dort schon
eingetragen sind, bleiben, solange ihr Ziel gleich bleibt (Miniserver: Host und
Benutzer, Kamera: Adresse und Benutzer, Display: Host und Treiber); fehlende
nennt das Ergebnis.

## Datenschutz

LoxPanel läuft **vollständig lokal**: Die Verbindung besteht nur zwischen LoxBerry
und dem Miniserver in deinem Netz. Es gibt **keine Cloud**, kein Konto und keine
Telemetrie. Zugangsdaten liegen ausschließlich lokal im Daten-Volume.

## Sicherheit

**Kennwort für den Konfigurator.** Der Konfigurator und alle Einstellungen sind
durch ein Kennwort geschützt. Es wird beim ersten Öffnen festgelegt, bis dahin
sind die Einstellungen gesperrt. Die Anmeldung gilt 30 Tage je Browser; ändern
und abmelden unter *Einstellungen → Zugang*. Gespeichert wird nur ein Hash des
Kennworts (`zugang.json` im Config-Ordner).

**Ohne Kennwort** bleiben alles, was Displays und Loxone brauchen: die Visu, die
Kamerabilder, die Anleitung, die Schnittstellen für Loxone
(`/api/mode`, `/api/goto`, `/api/notify`, `/api/display`, `/api/reload`),
`/api/health`, der Panel-Agent und die App. Nach einem Update laufen die Displays
also ohne Änderung weiter.

**Kennwort vergessen:**

| Installation | So geht's |
|---|---|
| LoxBerry-Plugin | im Plugin-Widget unter „Kennwort für den Konfigurator“ neu festlegen oder zurücksetzen (dort schützt die LoxBerry-Anmeldung) |
| Android-App (eingebauter Server) | am Tablet selbst `http://localhost:8099/config` öffnen, dort geht es ohne Kennwort |
| Docker, Linux | die Datei `zugang.json` im Config-Ordner löschen, danach fragt der Konfigurator nach einem neuen |

**Aufrufe fremder Webseiten:** Einstellungen, Kennwörter und die Verbindung der
Visu (`/ws`) erreicht ein Browser nur von einer Seite von LoxPanel selbst aus.
Die offenen Schnittstellen für Loxone (`/api/mode`, `/api/goto`, `/api/notify`,
`/api/display`, `/api/reload`) sind einfache Adressaufrufe ohne Kennwort. Bei
`http://` mit IP-Adresse schicken Browser nicht immer mit, von welcher Seite
ein Aufruf kommt. Eine fremde Webseite, die jemand im Heimnetz öffnet, kann
diese Adressen deshalb mitunter aufrufen, also etwa den Modus umschalten oder
eine Meldung einblenden. An Einstellungen und Kennwörter kommt sie so nicht.

**Host-Namen:** LoxPanel antwortet nur unter IP-Adressen, Namen ohne Punkt
(`loxberry`) und üblichen Heimnetz-Namen (`.local`, `.lan`, `.home`, `.fritz.box`,
`.home.arpa` u. a.). Wer LoxPanel über einen eigenen DNS-Namen aufruft (z. B.
`lox.meinedomain.de`, auch hinter einem Reverse Proxy), gibt ihn frei: auf dem
LoxBerry im Plugin-Widget unter „Eigene Host-Namen“, bei Docker in der
Umgebungsvariable `LOXPANEL_HOSTNAMEN`, mehrere durch Komma getrennt. Unter einem
nicht freigegebenen Namen zeigt der Browser eine Seite, die das erklärt.

**Heimnetz.** LoxPanel gehört in ein vertrautes Heimnetz. Bitte keine
Portfreigabe ins Internet; für den Zugriff von unterwegs ein VPN nutzen.

**Sicherheitslücken melden:** bitte nicht als öffentliches Issue, sondern privat,
siehe [SECURITY.md](SECURITY.md).

## Weitere Installationsarten (ohne LoxBerry)

Für ein **einzelnes, eigenständiges Panel** gibt es LoxPanel als fertiges
Gerätepaket – mit eingebautem Server, **ohne LoxBerry und ohne Docker**. Alle
Artefakte hängen am
[jeweils neuesten Release](https://github.com/Lenardo1/Loxpanel/releases/latest).

**Android (App / APK):** die `LoxPanel-Server.apk` herunterladen und auf Tablet
oder Wandpanel installieren. Der Server läuft **in der App** (Autostart nach dem
Booten, Vollbild-Kiosk, eigener Bildschirmschoner mit Display-Abschaltung),
inklusive 32-bit-Geräte (armeabi-v7a). Danach `http://<geräte-ip>:8099/config`
im Browser öffnen und den Miniserver eintragen.

**Linux-Panel (.deb):** das Paket `loxpanel-server_*_all.deb` herunterladen und
mit `sudo apt install ./loxpanel-server_*_all.deb` installieren – richtet den
Server als **systemd-Dienst** samt Kiosk-Autostart (Chromium/Cog) ein.
Architektur-unabhängig (das Python-venv wird beim Installieren per uv eingerichtet).

**Docker (Portainer / compose):** LoxPanel ist auch ein normaler Docker-Dienst –
gleiche Server-Basis, gleiches Image `ghcr.io/lenardo1/loxpanel:latest`
(multi-arch: amd64 / arm64 / **armv7**).

```yaml
services:
  loxpanel:
    image: ghcr.io/lenardo1/loxpanel:latest
    container_name: loxpanel
    restart: unless-stopped
    ports:
      - "8099:8099"
    environment:
      LOXPANEL_MS_HOST: "192.168.1.50"     # Miniserver-IP
      LOXPANEL_MS_USER: "LoxoneUser"
      LOXPANEL_MS_PASS: "dein-passwort"
      LOXPANEL_MS_PORT: "443"
      LOXPANEL_MS_VERIFY_TLS: "false"       # Gen2 selbstsigniert -> false
    volumes:
      - loxpanel_config:/app/config          # panels.json / theme.json / loxpanel.cfg persistent
volumes:
  loxpanel_config:
```

Danach: Visu `http://<host>:8099`, Konfig `…/config`, Einstellungen `…/settings`.
Zugangsdaten per Env **oder** leer lassen und in `/settings` eintragen; ein unter
*Settings → Miniserver* gespeicherter Zugang hat Vorrang vor den Env-Variablen.
`LOXPANEL_MS_VERIFY_TLS: "true"` prüft das Zertifikat des Miniservers gegen die
CAs des Systems; das klappt nur, wenn der Host ein Name ist, den das Zertifikat
nennt, nicht die IP-Adresse.
Bis der Server zum ersten Mal mit dem Miniserver verbunden ist, zeigt jedes
Panel, unter welcher Adresse der Konfigurator zu öffnen ist – auf einem Panel
mit der Android-App dessen WLAN-Adresse. Der Konfigurator öffnet dann direkt
*Settings → Miniserver*; die übrigen Bereiche sind gesperrt, bis die Verbindung
steht.

**Für Entwickler (Standalone):**

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python bin/webvisu.py   # -> http://localhost:8099
```

Den Miniserver-Zugang unter *Settings → Miniserver* eintragen (der Server legt
`config/loxpanel.cfg` dann selbst an) oder vor dem Start per
`LOXPANEL_MS_HOST/USER/PASS` setzen.

Details: [`deploy/DOCKER.md`](deploy/DOCKER.md) / [`deploy/DEPLOY.md`](deploy/DEPLOY.md).

## Architektur

```
Loxone Miniserver ──WebSocket(Token)──►  webvisu.py (aiohttp)   ─┐
        ▲  (Befehle via loxone-api / jdev)      │  WebSocket+HTTP │ Docker-Container
        └───────────────────────────────────────┘                │ (LoxBerry-Plugin)
                                                 ▼               ─┘
                                       Browser-Panel (Kacheln, Tabs, Detailseiten)
                                       ├─ Wandpanel: Chromium-Kiosk + Panel-Agent
                                       └─ Tablet / Handy: einfach die URL öffnen
```

- **loxone-api** (PyPI): Token-Auth (getkey2/getjwt), Struktur, Befehle.
- **loxone_ws.py**: WebSocket-Client für Live-Werte (binäre State-Tabellen).
- **adapters.py**: pro Control-Typ ein Adapter (Zustand → Kachel, Aktion → Befehl).
- **webvisu.py**: Server – baut Views/Blocks, streamt sie per WebSocket, proxyt
  Icons/Cover/MJPEG, sendet das Theme.
- **panel.html**: die Single-Page-Visu (Kacheln, Detail-Panels, Tabs, Theme).
- **agent/loxpanel-agent.py**: der [Panel-Agent](#der-panel-agent-wandpanel-kiosk)
  auf dem Wandpanel.

Dasselbe `webvisu.py` steckt gebündelt in der **Android-App** (eingebetteter
Python-Server) und im **.deb** – dort läuft es direkt auf dem Gerät, ohne Docker
und ohne LoxBerry.

## Roadmap

- Intercom Teil 2: **Gegensprechen** (SIP-Client auf dem Panel).
- Weitere Bausteine (u. a. Remote) und Heizung-Modus-Umschaltung.
- Musiksteuerung mit austauschbarem Audio-Backend (MS4H/LMS).

## Changelog

Vollständige Release-Notes: [GitHub Releases](https://github.com/Lenardo1/Loxpanel/releases).

- **Nächste Version** (noch nicht veröffentlicht) – **Schieber und Tasten auf Kacheln** als Einstellung je Ansicht (Schalter, Taster, ‹ › für Lichtstimmungen). **Hausübersicht:** je Ansicht wählbar, was unter „Gerade aktiv“ zählt und welche Energie oben steht; „Auf einen Blick“ springt beim Scrollen nicht mehr nach oben. **Gesten ausprobieren** im Konfigurator mit der Maus, mit Probelauf ohne Befehle an den Miniserver. Der **Split-Player** bekommt ⋮ zur Musikauswahl. **Betriebsmodi aus Loxone** zur Auswahl im Assistenten und auf der Gerätekarte. Die Auswahl des **Präsenzmelders** zeigt zuerst nur echte Präsenzmelder. **LoxPanel-App nach vorne holen** aus dem Konfigurator, auf Wunsch automatisch nach einstellbarer Zeit (z. B. am Shelly Wall Display). Korrekturen: Cover der Audio-Favoriten vom Audioserver sonn erscheinen wieder, Kopieren im Konfigurator geht auch über `http://` im Heimnetz, die Knöpfe unter *Geräte* bleiben nach der ersten Abfrage bedienbar, Kapitel „Geräte“ der Anleitung ist im Konfigurator nicht mehr leer, und die Verteil-Schleife bleibt nach einem abgebrochenen Senden nicht mehr stehen (von DuettM). Mehreres davon stammt aus dem Fork von CHief-Wiggum1203. **Konfigurator aufgeräumt:** Die Rubrik „Vorgaben“ heißt jetzt **Standard für alle Ansichten** und steht oben in der Liste der Ansichten, mit Kachel-Set und Kachelgestaltung. Jede Ansicht zeigt bei Kacheln, Grundfarbe, Schrift und Größen zuerst „Wie Standard“, die Felder erst bei „Eigene“; gespeicherte Ansichten sehen aus wie vorher. Nacht-Auslöser und die Taster für die Gesten stehen unter *Einstellungen → Nacht & Gesten*, der Klingelton unter *Kameras / Türstation*.
- **1.0.4** – **Sicherheitsupdate, bitte einspielen.** Der Konfigurator ist jetzt durch ein **Kennwort** geschützt, das beim ersten Öffnen festgelegt wird (auf dem LoxBerry auch im Plugin-Widget). Displays, Loxone-Schnittstellen und App brauchen keins und laufen ohne Änderung weiter. LoxPanel nimmt keine Aufrufe fremder Webseiten mehr an, gespeicherte Kennwörter gehen nur noch an die Adresse, für die sie eingetragen wurden, und Bilder und Befehle an den Miniserver werden strenger geprüft. Wer LoxPanel über einen eigenen DNS-Namen aufruft, gibt ihn frei (LoxBerry: Plugin-Widget „Eigene Host-Namen“, Docker: `LOXPANEL_HOSTNAMEN`). Details unter [Sicherheit](#sicherheit). Neu außerdem: **Kachelgestaltung** unabhängig vom Farbschema (Aufbau, Tab-Leiste, Ecken, Rahmen unter *Ansicht → Aussehen*). Die **Loxone-Icon-Bibliothek** steht auf jedem Server bereit, und die neue Rubrik **LoxBerry-Plugins** erkennt Audio-Plugins, Kameras und Grafana selbst. **Konfigurator** und **Anleitung** lassen sich auf **Englisch** umstellen, und die **Plugin-Seite am LoxBerry** folgt der Sprache des LoxBerry (Deutsch oder Englisch). Der **Energiefluss** zeigt den Ladestand am Speicher, und Gruppen lassen sich antippen (von kriga88). Die Anleitung ist querverlinkt und erklärt, warum ein Display beim Loxone-Wecker mitpiept.
- **1.0.3** – Neue **Anleitung** mit Suche und Gliederung im Konfigurator (erster Reiter, an Stelle der Übersicht, mit den Gerätegrafiken) und als eigene Seite unter `/hilfe`; „Hilfe“ in der Seitenleiste springt zum Abschnitt des aktuellen Bereichs, „＋ Gerät einrichten“ steht dort statt „＋ Neue Ansicht“. **Kacheln direkt schalten** (von DuettM): Licht per Tipp in eine Stimmung, Tor direkt auf/zu, Schutz durch 1 s Halten. Aus der Sammlung von DuettM außerdem **Loxone-App-Optik**, **Begleit-Tablet**, **BLE-Scanner**, **Standby**, **Kopfzeile** und neue Kachel-Optionen (Warnen, Grenzwerte, Kurzname, nur An, frei, Sammelkachel, Bewohner, Zentral-Licht direkt), alle im Konfigurator einstellbar. Der Konfigurator zeigt bei jeder Bausteinauswahl **Symbol, Art und Raum** mit Suche, das Widget **„Werte“** ist wieder im Seiten-Editor wählbar, und der Seiten-Editor ist unter Inhalt → Eigene Auswahl über einen großen Knopf erreichbar. Jede Kachelseite lässt sich über das Widget groß ziehen. Kameras beenden ihren Strom beim Entfernen wirklich und wählen beim Einrichten die Intercom mit Bild vor. Die Einrichtungskarte erscheint nicht mehr beim nächtlichen Neustart.
- **1.0.2** – **Widget groß ziehen:** Doppeltipp aufs Widget oder der Pfeil am Rand zieht es im Split über die Kacheln, ein Anlagenschema oder die Türsprechanlage zieht der Gegenpfeil über das Widget; nach einstellbarer Zeit (Konfigurator „Widget groß“, Standard 30 s) geht es von selbst zurück. Klingelt es, wird die **Türsprechanlage automatisch groß**, auf Wunsch mit **Klingelton** (Vorgaben → Verhalten). **Gegensprechen** auch mit einem Server im Netz (LoxBerry/Docker), Displays werden unter Einstellungen → SIP freigegeben. Gestapelte Kameras teilen sich wieder die Höhe des Widgets.
- **1.0.1** – **Grafana-Sammel-Panels** mit vielen Datenpunkten zeigen bis zu 12 Linien (vorher 6), mit eigenen Farben und knapper Legende. Die **Verlaufs-Pane** zeichnet Diagramme in der echten Pane-Größe, Linien und Schrift werden nicht mehr in die Höhe gezogen oder gestaucht.
- **1.0.0** – Erste stabile Version. **Verläufe aus Grafana** (z. B. Stats4Lox-Daten) als Verlauf-Widget mit 24 h / 7 Tage / 30 Tage, eingerichtet unter Einstellungen → Grafana. **Klimaregler** zeigt, welche Räume Heiz- oder Kühlanforderung haben (mit Ist-/Soll-Temperatur, Tipp öffnet den Raum). **Mehrere Kameras pro Widget**, gestapelt in voller Höhe oder zum Blättern; **Widget-Pager** mit blätterbaren Seiten je Widget. **Strompreis-Optimierer** (Preis, Prognose, Zyklus starten/abbrechen), **Energiefluss** mit Hausverbrauch in der Mitte, **aktive zuerst** bei Zentralen und Fensterüberwachung. Kameras: ein Strom je Kamera für alle Zuschauer mit selbständigem Neuverbinden, Bild passt in flache Felder. Wecker zeigt die nächste Weckzeit in Ortszeit. Android-App hält WLAN und CPU wach, solange der Server läuft. LoxBerry-Plugin startet nach einem Update nicht mehr neu.
- **0.9.9** – Letzter Schritt vor 1.0.0. **Natives SIP-Gegensprechen** an der Loxone-Intercom (Gen1), **alle Bausteine bedienbar** (Jalousien/Beschattung, Rauchmelder, Alarm, Sauna/Wellness, Energiemanager, Briefkasten u. a.), neuer **Kachel-Aufbau** mit drei Kachel-Sets (Loxone/Touch/Kreide), **Hausübersicht**, überarbeitete **Einrichtung**, Gesten, Verbindungszustand und Diagnose (`/api/health`, `/api/diagnose`). Miniserver erkennt **HTTP/HTTPS am Port** selbst (behebt `WRONG_VERSION_NUMBER`), LoxBerry-**Port frei einstellbar**. Intern: großer Modul-Refactor (Server und Oberfläche in Module zerlegt), ohne Verhaltensänderung. Hinweis: Release liefert nur noch **Plugin-ZIP** und **Android-APK** (kein `.deb` mehr).
- **0.7.0** – Direkt aufs Gerät: **Android-App (APK, inkl. 32-bit/armeabi-v7a)** und **Linux-.deb** mit eingebautem Server (ohne LoxBerry/Docker). Verlauf-Widget stapelbar, Neu-Laden gegen Einfrieren, Version/Commit/Bauzeit sichtbar; diverse Detailkorrekturen.
- **0.6.0** – Einheitliches **Widget-Konzept** (Pane 2 / Screensaver / eigener Tab), freie Tab-Inhalte, **Panel-Assistent**, Displays-Reiter + Betriebsmodus-Automatik, Verlaufs-Diagramme, Anzeige-Skalierung.
- **0.5.0** – **Raum-Panel**, Theme aus einer **Panel-Farbe** + Nachtmodus, Pane-2-Flächen (Energiefluss/Anlagenschema/Kamera), Wetter vom Loxone-Wetterserver, Positionsring, volle Loxone-Icon-Bibliothek.
- **0.4.0** – Zusammenführung mit dem Fork von CHief-Wiggum1203: `/api/types`, sieben neue Bausteine (u. a. Sauna, EFM, Irrigation), Android ohne Agent, Audioserver-Anmeldung (AudioZoneV2), Docker für armv7; dazu Split-Panes, Wetter & Kalender.
- **0.3.x** – Betriebsmodus-Umschaltung, mehrsprachige Oberfläche (DE/EN), ARMv7-Unterstützung.
- **0.2.x** – erstes öffentliches LoxBerry-Plugin (Docker, automatische Installation), Backup & Wiederherstellung.

## Lizenz

LoxPanel steht unter der [PolyForm Noncommercial License 1.0.0](LICENSE.md).

Kurz gesagt: Jede **nicht-kommerzielle** Nutzung ist frei erlaubt – privat,
Hobby, Bildung, gemeinnützige Organisationen –, einschließlich Ändern und
Weitergeben. **Kommerzielle Nutzung ist nur mit vorheriger Zustimmung** möglich;
dafür bitte über ein [GitHub-Issue](https://github.com/Lenardo1/Loxpanel/issues)
oder [@Lenardo1](https://github.com/Lenardo1) Kontakt aufnehmen.

## Support & Quellcode

Fragen, Ideen und Fehlerberichte gerne als GitHub-Issue:
<https://github.com/Lenardo1/Loxpanel>
