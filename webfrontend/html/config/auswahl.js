// Bausteinauswahl mit Symbol (Konfigurator): Jede Liste "＋ hinzufügen …" bzw.
// jede Auswahl von Bausteinen wird zu einem Knopf, der eine durchsuchbare Liste
// mit Symbol, Name, Art und Raum oeffnet - wie die Kachelliste. Das <select>
// bleibt (versteckt) die eine Quelle: ein Klick setzt seinen Wert und loest
// "change" aus, die bestehenden Handler arbeiten unveraendert weiter.
// Eintraege mit data-aktion (z. B. "Andere Bausteine anzeigen …") sind keine
// Bausteine: sie stehen in der Liste immer ganz oben und loesen nur "change" aus.

// Lesbare Namen der haeufigsten Loxone-Bausteine
const BAUSTEIN_ART={
  InfoOnlyAnalog:'Messwert', InfoOnlyDigital:'Ein/Aus-Anzeige', InfoOnlyText:'Text', TextState:'Text',
  Meter:'Zähler', EFM:'Energiefluss', EnergyManager2:'Energiemanager', Fronius:'Energiemonitor',
  IRoomControllerV2:'Raumregelung', IRoomController:'Raumregelung', ClimateController:'Klima',
  LightControllerV2:'Lichtsteuerung', CentralLightController:'Zentral-Licht', Dimmer:'Dimmer', ColorPickerV2:'Farbe',
  Switch:'Schalter', Pushbutton:'Taster', TimedSwitch:'Treppenlicht', Jalousie:'Beschattung', CentralJalousie:'Zentral-Beschattung',
  Gate:'Tor', CentralGate:'Zentral-Tor', Window:'Fenster', WindowMonitor:'Fensterüberwachung', Alarm:'Alarmanlage',
  SmokeAlarm:'Brandmelder', PresenceDetector:'Präsenz', AudioZone:'Audio', AudioZoneV2:'Audio', Intercom:'Türsprechanlage',
  IntercomV2:'Türsprechanlage', Webpage:'Webseite', Slider:'Schieberegler', UpDownLeftRight:'Richtung', ValueSelector:'Auswahl',
  Radio:'Radio', Wallbox2:'Wallbox', PoolController:'Pool', Sauna:'Sauna', Ventilation:'Lüftung', Hourcounter:'Betriebsstunden',
  MailBox:'Briefkasten', AalSmartAlarm:'Notruf', Tracker:'Protokoll', LoadManager:'Lastmanager', Daytimer:'Schaltuhr'
};
function bausteinArt(c){ return (BAUSTEIN_ART[c.type] && T(BAUSTEIN_ART[c.type])) || ((META.cats||[]).find(k=>k.uuid===c.cat)||{}).name || c.type || ''; }
function bausteinSymbol(c){ return (c&&c.iconUrl) ? '<span class="tico" style="--u:url(\''+esc(c.iconUrl)+'\')"></span>' : '<span class="tico gen"></span>'; }

(function(){
  let offen=null;   // gerade offene Liste {box, sel, knopf}
  function zu(){ if(offen){ offen.box.remove(); offen=null; } }
  document.addEventListener('mousedown', e=>{ if(offen && !offen.box.contains(e.target) && e.target!==offen.knopf) zu(); });
  document.addEventListener('keydown', e=>{ if(e.key==='Escape') zu(); });

  // Nur Auswahlen von Bausteinen: die meisten Werte sind bekannte UUIDs (oder Grafana "gf:")
  function istBausteinWahl(sel){
    if(sel.dataset.bwOk || sel.multiple) return false;
    const werte=[...sel.options].filter(o=>!o.dataset.aktion).map(o=>o.value).filter(Boolean);
    if(werte.length<6) return false;
    const bek=new Set((META.controls||[]).map(c=>c.uuid));
    return werte.filter(v=>bek.has(v)||v.indexOf('gf:')===0).length >= werte.length*0.8;
  }
  function eintrag(v, text){
    const c=(META.controls||[]).find(x=>x.uuid===v);
    if(c) return {v, c, name:c.name, art:bausteinArt(c), raum:c.roomName||''};
    const g=(typeof grafanaPanels==='function'?grafanaPanels():[]).find(x=>x.uuid===v);
    return {v, c:null, name:g?g.name:text, art:'Grafana', raum:g?(g.roomName||''):''};
  }
  function oeffnen(sel, knopf){
    zu();
    const items=[...sel.options].filter(o=>o.value && !o.disabled && !o.dataset.aktion).map(o=>eintrag(o.value, o.textContent));
    const aktionen=[...sel.options].filter(o=>o.value && !o.disabled && o.dataset.aktion);
    const box=document.createElement('div'); box.className='bwpop';
    box.innerHTML='<input type="text" class="bwpop-such" placeholder="'+esc(T('Suchen: Name, Raum oder Art …'))+'">'+
      '<div class="bwpop-list"></div>';
    document.body.appendChild(box);
    const r=knopf.getBoundingClientRect();
    box.style.left=Math.max(8, Math.min(window.innerWidth-box.offsetWidth-8, r.left+window.scrollX))+'px';
    // Unter dem Knopf, wenn dort Platz ist, sonst darueber; nie aus dem Fenster
    const unten=window.innerHeight-r.bottom-12, oben=r.top-12;
    const nachOben=unten<320 && oben>unten;
    box.style.maxHeight=Math.max(160, Math.min(window.innerHeight*0.6, nachOben?oben:unten))+'px';
    const platz=()=>{ box.style.top=(nachOben ? r.top-box.offsetHeight-4 : r.bottom+4)+window.scrollY+'px'; };
    const list=box.querySelector('.bwpop-list'), su=box.querySelector('.bwpop-such');
    const zeichnen=()=>{
      const q=su.value.trim().toLowerCase();
      const treffer=items.filter(it=>!q || (it.name+' '+it.raum+' '+it.art).toLowerCase().includes(q));
      // nach Raum gruppiert, Bausteine ohne Raum zuletzt
      const gruppen={};
      treffer.forEach(it=>{ (gruppen[it.raum||'—']=gruppen[it.raum||'—']||[]).push(it); });
      const namen=Object.keys(gruppen).sort((a,b)=>(a==='—')-(b==='—')||a.localeCompare(b,'de'));
      list.innerHTML = aktionen.map(o=>'<div class="bwpop-row bwpop-aktion" data-v="'+esc(o.value)+'">'+
          '<span class="bwpop-nm">'+esc(o.textContent)+'</span></div>').join('') +
        (treffer.length ? namen.map(g=>'<div class="bwpop-raum">'+esc(g==='—'?T('Ohne Raum'):g)+'</div>'+
        gruppen[g].sort((a,b)=>a.name.localeCompare(b.name,'de')).map(it=>
          '<div class="bwpop-row" data-v="'+esc(it.v)+'">'+bausteinSymbol(it.c)+
          '<span class="bwpop-nm">'+esc(it.name)+'</span><span class="bwpop-art">'+esc(it.art)+'</span></div>').join('')).join('')
        : '<div class="bwpop-leer">'+T('Nichts gefunden.')+'</div>');
      list.querySelectorAll('.bwpop-row').forEach(row=>row.onclick=()=>{
        sel.value=row.dataset.v; zu(); sel.dispatchEvent(new Event('change', {bubbles:true})); });
    };
    su.oninput=()=>{ zeichnen(); platz(); }; zeichnen(); platz(); su.focus();
    offen={box, sel, knopf};
  }
  function verbessern(root){
    (root||document).querySelectorAll('select').forEach(sel=>{
      if(!istBausteinWahl(sel)) return;
      sel.dataset.bwOk='1';
      const leer=sel.options[0] && !sel.options[0].value ? sel.options[0].textContent : '';
      const knopf=document.createElement('button'); knopf.type='button'; knopf.className='bwknopf';
      const beschriften=()=>{ const o=sel.options[sel.selectedIndex];
        if(!o || !o.value){ knopf.innerHTML='<span class="bwpop-nm">'+esc(leer||T('Baustein wählen …'))+'</span>'; return; }
        const it=eintrag(o.value, o.textContent);
        knopf.innerHTML=bausteinSymbol(it.c)+'<span class="bwpop-nm">'+esc(it.name)+'</span><span class="bwpop-art">'+esc([it.art,it.raum].filter(Boolean).join(' · '))+'</span>'; };
      beschriften();
      sel.addEventListener('change', beschriften);
      knopf.onclick=()=>{ if(offen && offen.sel===sel) zu(); else oeffnen(sel, knopf); };
      sel.style.display='none';
      sel.insertAdjacentElement('afterend', knopf);
    });
  }
  // Der Konfigurator zeichnet seine Bereiche per innerHTML neu: neue Listen gleich mitnehmen
  const beob=new MutationObserver(ms=>{ for(const m of ms) for(const n of m.addedNodes)
    if(n.nodeType===1 && !(offen && offen.box.contains(n))) verbessern(n.tagName==='SELECT'?n.parentNode:n); });
  function start(){ verbessern(document); beob.observe(document.body, {childList:true, subtree:true}); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
