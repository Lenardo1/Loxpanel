// LoxPanel-Konfigurator: Anmeldung (vor allen anderen Teilen geladen).
// Die Einstellungen brauchen ein Kennwort (bin/routen/schutz.py). Ohne Anmeldung
// zeigt zugangPruefen() den Dialog, start.js startet den Konfigurator erst danach.
// Laeuft eine Anmeldung waehrend der Arbeit ab (401), kommt der Dialog erneut und
// die Seite laedt danach neu.

(function(){
  const T_ = s => (window.T ? window.T(s) : s);
  // Meldungen des Servers mit Zahl (Wartezeit) ueber ein Muster uebersetzen
  const meldung = s => {
    const m = /^Zu viele Fehlversuche – bitte (\d+) s warten\.$/.exec(s || '');
    return m ? T_('Zu viele Fehlversuche – bitte {n} s warten.').replace('{n}', m[1]) : T_(s || 'Fehler');
  };
  const e_ = s => (s==null?'':String(s)).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let offen = null;   // laufender Dialog (Promise)

  async function post(url, daten){
    const r = await window.__lpFetch(url, {method:'POST', headers:{'Content-Type':'application/json'},
                                          body: JSON.stringify(daten||{})});
    let j = {}; try { j = await r.json(); } catch(_) {}
    return {ok: r.ok && j.ok !== false, status: r.status, j};
  }

  function dialog(einrichten){
    if(offen) return offen;
    offen = new Promise(fertig => {
      const ov = document.createElement('div');
      ov.className = 'wzov'; ov.id = 'zugangDialog';
      ov.innerHTML = '<form class="wzbox" style="max-width:440px" autocomplete="on">' +
        '<div class="wzhd"><b>' + e_(T_(einrichten ? 'Kennwort für den Konfigurator festlegen' : 'Anmelden')) + '</b></div>' +
        '<div class="wzbody">' +
          (einrichten
            ? '<p class="note" style="margin-top:0">' + e_(T_('Die Einstellungen sind ab jetzt durch ein Kennwort geschützt. Die Visu auf den Displays braucht keins.')) + '</p>'
            : '') +
          '<input type="text" name="username" value="loxpanel" autocomplete="username" hidden>' +
          '<div class="field" style="max-width:none"><label class="lbl">' + e_(T_('Kennwort')) + '</label>' +
            '<input type="password" id="zg_pw" required minlength="6" autocomplete="' + (einrichten ? 'new-password' : 'current-password') + '"></div>' +
          (einrichten
            ? '<div class="field" style="max-width:none;margin-top:12px"><label class="lbl">' + e_(T_('Kennwort wiederholen')) + '</label>' +
              '<input type="password" id="zg_pw2" required minlength="6" autocomplete="new-password"></div>'
            : '<p class="note">' + e_(T_('Kennwort vergessen? Auf der LoxBerry-Plugin-Seite zurücksetzen, bei der App am Tablet selbst /config öffnen, sonst die Datei zugang.json im Config-Ordner löschen.')) + '</p>') +
          '<p class="note" id="zg_err" style="color:var(--crit);min-height:1.2em"></p>' +
        '</div>' +
        '<div class="wzft"><span></span><button class="btn" type="submit">' + e_(T_(einrichten ? 'Festlegen' : 'Anmelden')) + '</button></div>' +
        '</form>';
      document.body.appendChild(ov);
      const pw = ov.querySelector('#zg_pw'), err = ov.querySelector('#zg_err');
      setTimeout(() => pw.focus(), 30);
      ov.querySelector('form').onsubmit = async ev => {
        ev.preventDefault(); err.textContent = '';
        if(einrichten && pw.value !== ov.querySelector('#zg_pw2').value){ err.textContent = T_('Die beiden Eingaben sind verschieden.'); return; }
        const r = await post(einrichten ? '/api/zugang/kennwort' : '/api/zugang/anmelden', {kennwort: pw.value});
        if(r.ok){ ov.remove(); offen = null; fertig(); return; }
        if(r.j.anmelden && einrichten){ ov.remove(); offen = null; dialog(false).then(fertig); return; }   // inzwischen festgelegt
        err.textContent = meldung(r.j.error);
      };
    });
    return offen;
  }

  // Jede Antwort 401 einer Einstellungs-Route: neu anmelden, dann neu laden
  // (der Stand der Seite stammt aus der Zeit vor dem Ablauf).
  window.__lpFetch = window.fetch.bind(window);
  window.fetch = async function(input, init){
    const r = await window.__lpFetch(input, init);
    if(r.status === 401){
      const url = typeof input === 'string' ? input : (input && input.url) || '';
      if(url.indexOf('/api/zugang') < 0){
        let j = {}; try { j = await r.clone().json(); } catch(_) {}
        if(j.anmelden){ dialog(!!j.einrichten).then(() => location.reload()); }
      }
    }
    return r;
  };

  window.zugangPruefen = async function(){
    const r = await window.__lpFetch('/api/zugang', {cache:'no-store'});
    const z = await r.json();
    if(!z.angemeldet) await dialog(!z.eingerichtet);
  };

  // Einstellungen -> Zugang
  window.zugangEinstellungen = function(){
    const neu = document.getElementById('zg_neu'), neu2 = document.getElementById('zg_neu2');
    const toast = document.getElementById('zg_toast');
    if(!neu) return;
    const melde = (text, art) => { toast.textContent = meldung(text); toast.className = 'toast show ' + art; };
    document.getElementById('zg_aendern').onclick = async () => {
      if(neu.value !== neu2.value){ melde('Die beiden Eingaben sind verschieden.', 'err'); return; }
      const r = await post('/api/zugang/kennwort', {kennwort: neu.value});
      if(r.ok){ neu.value = neu2.value = ''; melde('Kennwort geändert. Andere Browser müssen sich neu anmelden.', 'ok'); }
      else melde(r.j.error || 'Fehler', 'err');
    };
    document.getElementById('zg_abmelden').onclick = async () => {
      await post('/api/zugang/abmelden'); location.reload();
    };
  };
})();
