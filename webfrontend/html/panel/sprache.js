/* Sprache der Visu im Browser: die Texte, die die Visu selbst schreibt.
 *
 * Die Texte vom Server kommen schon in der Sprache der Ansicht (bin/sprache.py).
 * Hier geht es um das, was die Seiten-Skripte selbst einsetzen (Ueberschriften,
 * Leertexte, Knoepfe). Gilt die Ansicht deutsch (LANG aus dem theme), tut
 * dieses Skript nichts; jede andere Sprache bekommt Englisch.
 *
 * Drei Wege, ohne die Seiten-Skripte anzufassen:
 *  - feste Tabellen der Skripte (Tab-Namen, Titel der Gesten ...) einmal umschreiben,
 *  - ganze Saetze im Katalog (SATZ) ueberall uebersetzen, wo sie als Text stehen,
 *  - einzelne Woerter (WORT) nur in Ueberschriften und Beschriftungen der Visu
 *    (CHROME), denn ein Baustein darf "Licht" oder "Wetter" heissen und bleibt so.
 * Muster (MUSTER) decken Texte mit Zahlen ab ("3 Geräte an").
 */
(function () {
  var SATZ = {
    'Abbrechen': 'Cancel',
    'PIN / Passwort': 'PIN / password',
    'PIN falsch – nochmal': 'Wrong PIN – try again',
    'Miniserver antwortet nicht – nochmal': 'Miniserver does not respond – try again',
    'Nächste Termine': 'Upcoming events',
    'Werte werden geladen …': 'Loading values …',
    'Keine Werte gewählt.': 'No values selected.',
    'Wird geladen …': 'Loading …',
    'Nichts gewählt oder keine Wiedergabe.': 'Nothing selected or nothing playing.',
    'Alle ›': 'All ›',
    'Keine Termine an diesem Tag.': 'No events on this day.',
    'Keine Termine.': 'No events.',
    'Energiefluss lädt …': 'Energy flow loading …',
    'Kamera lädt …': 'Camera loading …',
    'Kein Wetter konfiguriert.': 'No weather configured.',
    'Kein Wetter eingerichtet (Konfigurator → Einstellungen → Kalender & Wetter).':
      'No weather set up (configurator → Settings → Calendar & weather).',
    'Loslassen: ganz auf': 'Release: fully up',
    'Loslassen: ganz ab': 'Release: fully down',
    'Loslassen: nächster Sender': 'Release: next station',
    'Loslassen: voriger Sender': 'Release: previous station',
    'Loslassen: nächste Stimmung': 'Release: next mood',
    'Loslassen: vorige Stimmung': 'Release: previous mood',
    'Auf einen Blick': 'At a glance',
    'Alles in Ordnung': 'All in order',
    'Alles ruhig': 'All quiet',
    'Kein Licht an, keine Musik': 'No light on, no music',
    'Gerade aktiv': 'Active now',
    'Zum Schalten 1 Sekunde gedrückt halten': 'Hold for 1 second to switch',
    'Verlauf wird geladen …': 'Loading history …',
    'Verlauf nicht abrufbar': 'History unavailable',
    'Keine Aufzeichnung in diesem Zeitraum': 'No recording in this period',
    'Kein Baustein mit Aufzeichnung gewählt.': 'No block with recording selected.',
    'Keine Weckzeiten angelegt': 'No alarm times set',
    'Verbindung wird aufgebaut …': 'Connecting …',
    'Gespräch verbunden': 'Call connected',
    'Gespräch wird beendet …': 'Ending call …',
    'Gegensprechen ist derzeit nicht verfügbar': 'Intercom talk is currently unavailable',
    'Gespräch an anderer Türstation': 'Call at another door station',
    'Gespräch konnte nicht beendet werden': 'Call could not be ended',
    '🔊 Test-Ton empfangen — Web Audio nicht verfügbar': '🔊 Test tone received — Web Audio not available',
    '🔊 Test-Ton — Audio läuft': '🔊 Test tone — audio is playing',
    'Entwurf – nicht gespeichert': 'Draft – not saved',
    'Entwurf abgelaufen – gespeicherte Ansicht': 'Draft expired – saved view',
    'Schirm mitnehmen': 'Take an umbrella',
    'Ziehen · 2 Finger zoomen': 'Drag · zoom with 2 fingers',
    'Zum Öffnen tippen': 'Tap to open',
    'Größer / zurück': 'Larger / back',
    'Raum verlassen': 'Leave room',
    'Hoch: auf · Runter: ab · Fährt sie, hält sie an · Quer: Lamellen · Tipp: beschatten':
      'Up: raise · Down: lower · While moving: stop · Sideways: slats · Tap: shade',
    'Hoch/runter: dimmen, ganz unten aus · Quer: vorige/nächste Stimmung · Tipp: an bzw. nächste Stimmung':
      'Up/down: dim, bottom is off · Sideways: previous/next mood · Tap: on or next mood',
    'Hoch: lauter · Runter: leiser · Quer: voriger/nächster Sender · Tipp: Play/Pause':
      'Up: louder · Down: quieter · Sideways: previous/next station · Tap: play/pause',
    'Wiedergabe': 'Play',
    'Pausiert': 'Paused',
    'Auflegen': 'Hang up',
    'Sprechen': 'Speak',
    'nichts hier': 'nothing here'
  };
  // Einzelne Woerter: nur in Beschriftungen der Visu (CHROME)
  var WORT = {
    'Favoriten': 'Favorites', 'Zentral': 'Central', 'Räume': 'Rooms', 'Kategorien': 'Categories',
    'Kalender': 'Calendar', 'Wetter': 'Weather', 'Haus': 'House', 'Werte': 'Values', 'Audio': 'Audio',
    'Termine': 'Events', 'Feiertag': 'Holiday', 'Luftfeuchte': 'Humidity', 'Wind': 'Wind', 'Sonne': 'Sun',
    'UV-Index': 'UV index', 'Niederschlag': 'Precipitation', 'Luftdruck': 'Pressure', 'Energie': 'Energy',
    'Produktion': 'Production', 'Verbrauch': 'Consumption', 'Status': 'Status', 'Zonen': 'Zones',
    'Hinweise': 'Notices', 'Energiefluss': 'Energy flow', 'Regen': 'Rain', 'Alle': 'All', 'Spielt': 'Playing',
    'Aus': 'Off', 'Zurück': 'Back', 'Weiter': 'Next', 'Pause': 'Pause', 'Licht': 'Light', 'Musik': 'Music',
    'Beschattung': 'Shading', 'Lamellen': 'Slats', 'Haus aus': 'House off'
  };
  var CHROME = '.lbl, .fp-h, .fp-det span, .tm.all, .kopf b, .wt .w, .hs-zeile h2, .hs-blick h2, .tx .w, ' +
    '.hs-alle, .ettl, .ehl, .kz-wx .c, .intercom-talk-button, .tnm, .geste-titel, .geste .t, .tabback, .camwait span';
  var MUSTER = [
    [/^Heute (.+) \/ (.+)$/, 'Today $1 / $2'],
    [/^Gefühlt (.+?)( · Wind (.+))?$/, function (m, a, b, c) { return 'Feels like ' + a + (b ? ' · Wind ' + c : ''); }],
    [/^ · Wind (.+)$/, ' · Wind $1'],
    [/^Regen ab (\d+) Uhr$/, 'Rain from $1:00'],
    [/^1 Gerät$/, '1 device'],
    [/^(\d+) Geräte$/, '$1 devices'],
    [/^1 Gerät an$/, '1 device on'],
    [/^(\d+) Geräte an$/, '$1 devices on'],
    [/^\+(\d+) weitere$/, '+$1 more'],
    [/^(\d+) an$/, '$1 on'],
    [/^1 Baustein$/, '1 block'],
    [/^(\d+) Bausteine$/, '$1 blocks'],
    [/^Raum (.+) öffnen$/, 'Open room $1'],
    [/^Zone wechseln, jetzt (.+), weiter zu (.+)$/, 'Switch zone, now $1, next $2'],
    [/^Alle (\d+) aktiven Geräte zeigen$/, 'Show all $1 active devices'],
    [/^Kamera (\d+) lädt …$/, 'Camera $1 loading …'],
    [/^Musikauswahl (.+)$/, 'Music selection $1'],
    [/^Alle Sender und Favoriten, (.+)$/, 'All stations and favorites, $1'],
    [/^Verbrauch · PV (.+)$/, 'Consumption · PV $1'],
    [/^Spielt · (.+)$/, 'Playing · $1'],
    [/^(\d+) Hinweise?$/, function (m, n) { return n + (n === '1' ? ' notice' : ' notices'); }]
  ];

  function deutsch() {
    try { return !LANG || /^de/i.test(LANG); } catch (e) { return true; }   // LANG aus verbindung.js
  }
  function satz(s) { return Object.prototype.hasOwnProperty.call(SATZ, s) ? SATZ[s] : null; }
  function wort(s) { return Object.prototype.hasOwnProperty.call(WORT, s) ? WORT[s] : null; }
  function muster(s) {
    for (var i = 0; i < MUSTER.length; i++) {
      if (MUSTER[i][0].test(s)) return s.replace(MUSTER[i][0], MUSTER[i][1]);
    }
    return null;
  }
  // Fuer Skripte, die einen Text selbst uebersetzen wollen
  function LT(s) {
    if (s == null || deutsch()) return s;
    return satz(s) || wort(s) || muster(s) || s;
  }

  function textKnoten(n) {
    var v = n.nodeValue, k = v.trim();
    if (!k) return;
    var t = satz(k);
    if (t == null) {
      var el = n.parentElement;
      if (wort(k) != null && el && el.closest(CHROME)) t = wort(k);
    }
    if (t == null) t = muster(k);
    if (t != null && t !== k) n.nodeValue = v.replace(k, t);
  }
  function attrs(el) {
    ['aria-label', 'title', 'placeholder'].forEach(function (a) {
      var v = el.getAttribute(a); if (!v) return;
      var t = satz(v) || muster(v) || ((wort(v) && el.closest(CHROME)) ? wort(v) : null);
      if (t && t !== v) el.setAttribute(a, t);
    });
  }
  function baum(root) {
    if (!root) return;
    if (root.nodeType === 3) { textKnoten(root); return; }
    if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
    if (root.nodeType === 1) {
      if (root.tagName === 'SCRIPT' || root.tagName === 'STYLE') return;
      attrs(root);
    }
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) textKnoten(n);
    if (root.querySelectorAll) root.querySelectorAll('[aria-label],[title],[placeholder]').forEach(attrs);
  }

  // Feste Tabellen der Seiten-Skripte einmal umschreiben
  var tabellenFertig = false;
  function tabellen() {
    if (tabellenFertig) return; tabellenFertig = true;
    function obj(o) { if (!o) return; Object.keys(o).forEach(function (k) { if (typeof o[k] === 'string') o[k] = LT(o[k]); }); }
    try { TABS.forEach(function (t) { if (typeof t.label === 'string') t.label = LT(t.label); }); } catch (e) {}
    try { obj(GESTE_TITEL); } catch (e) {}
    try { GESTE_ARTEN.forEach(function (a) { if (a.hilfe) a.hilfe = LT(a.hilfe); }); } catch (e) {}
    try { obj(HS_TASTE); } catch (e) {}
    try { obj(INTERCOM_TEXT); } catch (e) {}
  }

  var aktiv = false;
  function pruefen(muts) {
    if (deutsch()) return;
    if (!aktiv) { aktiv = true; tabellen(); baum(document.body); return; }
    for (var i = 0; i < muts.length; i++) {
      var m = muts[i];
      if (m.type === 'characterData') textKnoten(m.target);
      else if (m.type === 'attributes') attrs(m.target);
      else for (var j = 0; j < m.addedNodes.length; j++) baum(m.addedNodes[j]);
    }
  }

  window.LT = LT;
  function start() {
    try {
      new MutationObserver(pruefen).observe(document.body, {
        childList: true, subtree: true, characterData: true,
        attributes: true, attributeFilter: ['aria-label', 'title', 'placeholder']
      });
    } catch (e) {}
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
