# Offene Punkte

Stand: 5. Dezember 2026 (Version 1.0.3). Erledigtes wird gestrichen oder
entfernt, Neues kommt in den passenden Abschnitt.

## Sprache

Es gibt zwei Auswahlen: die Sprache des Konfigurators (Deutsch/Englisch, je
Browser, `webfrontend/html/i18n.js`) und die Sprache einer Ansicht (Ansicht →
Allgemein, sechs Sprachen). Die zweite wirkt bisher nur auf Datum, Uhr und
Zahlen; alle Texte der Visu bleiben deutsch.

- [ ] Fehlende englische Texte im Konfigurator ergänzen (grob ein Drittel fehlt,
      vor allem Geräte, Seiten-Editor, Ansicht-Editor, Kacheln, Begleit-Tablet,
      Bausteinauswahl). Dazu ein Test, der neue `T('…')`-Texte ohne Eintrag meldet.
- [ ] Entscheiden: Texte der Visu übersetzbar machen (Katalog wie `i18n.js`,
      Sprache aus der Ansicht) oder die Ansichts-Sprache „Datums- und
      Zahlenformat“ nennen.
- [ ] Französisch, Italienisch, Spanisch und Niederländisch erst anbieten, wenn es
      Texte gibt, oder als „nur Datum“ kennzeichnen.
- [ ] Konfigurator-Sprache optional an die Ansicht oder die LoxBerry-Sprache koppeln.
- [ ] LoxBerry-Plugin-Seite (`index.cgi`) über LoxBerry-Sprachdateien zweisprachig.
- [ ] Texte der Android-Bildschirme (Einrichtung, Begleit-Tablet, Display,
      Gegensprechen) aus dem Kotlin-Code in `strings.xml` holen.
- [ ] Anleitung auf Englisch (später).

## Anleitung

Fehlende oder nur erwähnte Funktionen:

- [ ] Sprache: beide Auswahlen und was sie (noch) nicht tun.
- [ ] Klimaregler mit Heiz-/Kühlanforderung je Raum.
- [ ] Strompreis-Optimierer (Preis, Prognose, Zyklus).
- [ ] Widget-Pager (blätterbare Seiten je Widget).
- [ ] „Aktive zuerst“ bei Zentralen und Fensterüberwachung.
- [ ] Standby.
- [ ] Positionsring, Panel-Farbe und Nachtmodus des Aussehens.
- [ ] Raum-Panel.
- [ ] `/api/diagnose` neben `/api/health`.

Einstellfelder ohne Erklärung:

- [ ] Einstellungen → Audio: Audioserver (Cover / Titel / Favoriten), Host/IP.
- [ ] Einstellungen → Kalender & Wetter: Breitengrad, Feiertags-iCal,
      Wetter-Vorschau (Tage), Termine der nächsten … Tage, Termine auf der
      Uhr-Seite (max.).
- [ ] Grafana: Service-Account-Token anlegen.
- [ ] Vorgaben: Kategorie-Farben (Ampel), Überschrift in der Visu, Geräte ohne
      Namen, Zielgerät.
- [ ] Ansicht → Aussehen: Rahmenbreite, Schriftstärke, Strichstärke, Bogen,
      Spur, Horiz. Versatz.
- [ ] Widget: Zweite Fläche (quer rechts, hochkant unten).

- [ ] Test: Jede Feldbeschriftung des Konfigurators (`label.lbl`) kommt in der
      Anleitung vor oder steht auf einer Ausnahmeliste.

## Icons

- [x] Loxone-Bibliothek auf jedem Server: ohne eigenes LoxoneIcons holt ein
      LoxPanel die Icons beim LoxPanel-Plugin auf dem LoxBerry, sonst vom
      Miniserver (`bin/loxlib.py`).
- [x] Hinweis im Kachel-Editor, wenn keine Bibliothek da ist.
- [x] LoxBerry-Plugin bindet LoxoneIcons nur ein, wenn es installiert ist.
- [ ] Reiter „Google · Upload“ im Kachel-Editor (seit Langem ausgegraut):
      umsetzen oder entfernen.
- [ ] Raum- und Kategorie-Symbole im Konfigurator ebenfalls aus der Bibliothek
      wählbar machen.

## LoxBerry-Plugins

Rubrik unter Einstellungen mit LoxBerry-Adresse und „Plugins erkennen“
(`bin/loxberry.py`). Heute nutzt sie nur die Icon-Bibliothek. Die Punkte Audio und
Kameras / Türstation fragen mit derselben Adresse ihre Plugins ab (`bin/quellen.py`).

- [x] Audio ist ein eigener Punkt und erkennt Audioserver, Musikserver (MS4H) und die Plugins Sonos4Loxone und AudioServer4Home.
- [x] Kameras / Türstation erkennt Intercoms, Webseiten-Bausteine mit Kamerabild und motionEye.
- [x] LoxBerry-Plugins erkennt nur noch die übrigen Plugins; Grafana steht dort.
- [ ] Grafana: Adresse aus dem LoxBerry vorbelegen.
- [ ] motionEye und Webseiten-Bausteine mit Kamerabild als Quelle im Kamera-Widget.
- [ ] Weitere Plugins, die mehrere LoxPanel gemeinsam nutzen könnten.

## Sonos (Sonos4Loxone)

Idee: Sonos-Zonen aus dem LoxBerry-Plugin Sonos4Loxone als zusätzliche Zonen im
Audio-Baustein, eingerichtet unter Einstellungen → Audio. Die Loxone-Zonen und
der Audioserver bleiben unverändert.

- [ ] Einstellungen: LoxBerry-Adresse, Zonen laden, eigener Block `sonos` in
      `loxpanel.cfg`.
- [ ] Virtuelle Zonen (`sonos:<Zone>`) in Bausteinauswahl, Audio-Widget und
      „Musikzone je Tab“.
- [ ] `SonosBackend` neben `LoxoneAudioServerBackend`: Befehle über
      `/plugins/sonos4lox/index.php/?zone=…&action=…`.
- [ ] Status direkt von den Sonos-Playern (UPnP, Port 1400), MQTT des Plugins
      als zweite Quelle.
- [ ] Offen: Gruppen als eine Zone oder jeder Player einzeln? Gesten auch für
      Sonos-Zonen?
