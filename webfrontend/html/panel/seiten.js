// LoxPanel-Visu, Teil 4 von 12: Tabs, Seiten blaettern, Kategorien, Split-Pane, Kopfzeile, Werteleiste, applyPane.
// Die Teile laden nacheinander aus panel.html (script src), alle Funktionen sind global;
// was beim Laden ausgefuehrt wird, darf nur Funktionen frueherer Teile rufen.

function activeTab(){ const b=stack[0]; return b && b.view==='tab' ? b.tab : null; }
// Anker-Kontext: der (einzige) Profil-Tab traegt eine Seite, deren untere
// Leiste Sprungmarken statt Seiten zeigt - ein Raum (Kategorien des Raums) oder
// die freie Auswahl (Raeume der Auswahl). Dann bleiben in ALLEN Ansichten (auch
// Detail) diese Tabs + mittiger Zurueck-Button unten stehen. roomCatTabs merkt
// sie sich fuer Ansichten ohne eigene catTabs. Der Name bleibt roomCatTabs bzw.
// isRoomPanel, damit sich kuenftige Upstream-Merges nicht daran reiben.
function isRoomPanel(){ const t = String(tabsCfg[0]||'');
  return tabsCfg.length===1 && (t.indexOf('room:')===0 || isPick(t)); }
let roomCatTabs=null, pendingCatScroll=null;
// Sprungmarken im Filter-Modus (Profil ui.catFilter): ein Tipp zeigt nur die
// Kacheln dieser Gruppe (Kategorie im Raum-Panel, Raum in der freien Auswahl),
// ein zweiter Tipp wieder alle. katFilter = aktive Gruppe oder null.
let themeCatFilter=false, katFilter=null;

function renderTabs(){
  // Raum-Panel: die untere Leiste zeigt die im Raum vorkommenden Kategorien
  // (vom Server als view.catTabs) als SCROLL-Tabs - ein Tipp scrollt zur Gruppe,
  // statt die Seite zu wechseln. Design bleibt: 4 Tabs + Zurueck-Button mittig.
  // In Detailansichten (kein view.catTabs) die gemerkten Tabs weiterzeigen.
  // Sprungmarken ERSETZEN die ganze Leiste. Das darf nur geschehen, wenn das
  // Panel ueberhaupt nur diese eine Seite hat: sonst waeren die uebrigen Tabs
  // nicht mehr antippbar, und der Zurueck-Knopf hilft nicht, weil die Seite
  // die unterste im Stapel ist. Frueher hing das daran, dass nur die
  // room:-Ansicht catTabs lieferte - steht ein room:-Tab in einer klassischen
  // Leiste, greift dieselbe Falle auch ohne die freie Auswahl.
  const anker = isRoomPanel();
  const ct = !anker ? null
           : (view && Array.isArray(view.catTabs))
             ? (view.catTabs.length ? view.catTabs : null)
             : (roomCatTabs && roomCatTabs.length ? roomCatTabs : null);
  // Seitenleiste (Kachel-Set "links"): Symbol und Name, Zurueck steht unten.
  // Mit Kachel-Set ist Zurueck ein Symbol wie die Tabs, ohne den Kreis.
  // Leiste "reiter": Symbol und Name nebeneinander in der Pille, Zurueck als
  // runder Knopf ohne Namen rechts daneben - er zaehlt nicht zur Pille.
  const links = kachelLeiste==='links', reiter = kachelLeiste==='reiter';
  const nm = t => (links || reiter) ? '<span class="tnm">'+esc(t||'')+'</span>' : '';
  const backHtml = '<div class="tabback'+(stack.length>1?' on':'')+'" id="tabback">'+
    (kachelLeiste ? svg('<path d="M15 5l-7 7 7 7"/>')+(links ? nm('Zurück') : '') : '‹')+'</div>';
  let items;
  if(ct){
    const tabsHtml = ct.map(c => {
      // Ohne Bild den NAMEN zeigen, nicht den Kategorie-Wuerfel: sonst sehen
      // mehrere Sprungmarken identisch aus und man kann nichts treffen.
      // Kategorien aus Loxone bringen fast immer ein Bild mit, Raeume selten.
      const ico = c.iconUrl
        ? '<span class="tico" style="--u:url(\''+esc(c.iconUrl)+'\')"></span>'
        : '<span class="tlbl">'+esc(c.label||'')+'</span>';
      // "reiter" ohne Bild: der Name steht schon als .tlbl da, nicht doppelt.
      return '<div class="tab'+(katFilter===c.key?' active':'')+'" data-cat="'+esc(c.key)+'" title="'+esc(c.label||'')+'">'+ico+((reiter && !c.iconUrl) ? '' : nm(c.label))+'</div>';
    });
    // Zurueck-Button IMMER mittig: links ceil(N/2), rechts floor(N/2) Tabs; die
    // fehlende Zelle rechts mit einem leeren Spacer auffuellen, damit beide
    // Seiten gleich breit sind (1->links, 2->je einer, 3->2+1, 4->symmetrisch).
    const N=tabsHtml.length, leftN=Math.ceil(N/2), pad=leftN-(N-leftN);
    if(links || reiter) items = tabsHtml.concat([backHtml]);
    else {
      items = tabsHtml.slice(0,leftN).concat([backHtml]).concat(tabsHtml.slice(leftN));
      for(let s=0;s<pad;s++) items.push('<div class="tabspacer" aria-hidden="true"></div>');
    }
  } else {
    const at = activeTab();
    items = tabsCfg.map(tk => {
      const cls = 'tab'+(tk===at?' active':'');
      const t = TABS.find(x => x.tab===tk);
      if(t) return '<div class="'+cls+'" data-tab="'+esc(tk)+'" title="'+esc(t.label)+'">'+svg(t.icon)+nm(t.label)+'</div>';
      const m = tabMeta[tk]; if(!m) return '';   // dynamischer Tab (Kategorie/Raum)
      // Ohne Bild aus Loxone: Raum bekommt das Raum-Symbol, Kategorie den Wuerfel -
      // sonst sehen ein Raum- und ein Kategorie-Tab identisch aus.
      const fallback = m.haus
        // freie Seite mit der Hausuebersicht: dasselbe Haus wie der Tab "haus"
        ? TABS.find(x => x.tab==='haus').icon
        : isPick(tk)
        // Checkliste: klar unterscheidbar von Favoriten-Stern, Haus, Raum und
        // Kategorie-Wuerfel. Die freie Auswahl hat kein Bild aus Loxone, weil
        // sie weder Raum noch Kategorie ist - dieses Symbol gilt immer.
        ? '<path d="M9 6h11"/><path d="M9 12h11"/><path d="M9 18h11"/>'
          +'<path d="m3 6 1.4 1.4L7 4.9"/><path d="m3 12 1.4 1.4L7 10.9"/>'
          +'<path d="m3 18 1.4 1.4L7 16.9"/>'
        : tk.indexOf('room:')===0
        ? '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M14 4v16"/>'
        : '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9z"/>';
      const ico = m.iconUrl
        ? '<span class="tico" style="--u:url(\''+esc(m.iconUrl)+'\')"></span>'
        : svg(fallback);
      return '<div class="'+cls+'" data-tab="'+esc(tk)+'" title="'+esc(m.label||'')+'">'+ico+nm(m.label)+'</div>';
    }).filter(Boolean);
    items.splice((links || reiter) ? items.length : Math.floor(items.length/2), 0, backHtml);
  }
  el('tabs').innerHTML = items.join('');
  el('tabs').style.setProperty('--tab-n', items.length-(reiter?1:0));   // Pille so breit wie ihre Eintraege (--pille-tab-breite)
  if(ct) el('tabs').querySelectorAll('.tab[data-cat]').forEach(n => n.onclick=()=>katTipp(n.dataset.cat));
  else   el('tabs').querySelectorAll('.tab').forEach(n => n.onclick=()=>goTab(n.dataset.tab));
  const tb = el('tabs').querySelector('#tabback'); if(tb) tb.onclick = back;
  applyPane();
}
// Waagerechte Seiten (Tablet) oder senkrechtes Einrasten (4"-Panel)? Auf
// einem Tablet mit Split wischt man Seiten wie in der Loxone-App zur Seite,
// mit Punkten darunter; das quadratische 4"-Panel und ein Profil mit Split
// "aus" blaettern weiter senkrecht. Listen (layout "list") bleiben immer
// senkrecht. Quadratisch: Breite und Hoehe weniger als ein Zehntel auseinander.
function quadratisch(){ const {w,h}=vpSize(); return LoxRaster.quadratisch(w, h); }
function seitenQuer(v){
  v=v||view;
  return !!(v && themeSplit && !v.widget && !v.front && v.layout!=='list' && !quadratisch());
}
function seiteAktuell(){ const g=el('grid'); return g.clientWidth>0 ? Math.round(g.scrollLeft/g.clientWidth) : 0; }
function seiteZu(k){ const g=el('grid'); g.scrollTo({left:Math.max(0,k)*g.clientWidth, behavior:'smooth'}); }
function punkteNachziehen(){
  const g=el('grid'), s=seiteAktuell();
  g.querySelectorAll('.punkte i').forEach((d,k)=>d.classList.toggle('on', k===s));
}
// Zur SEITE springen, auf der die Kachel steht. Die Kachelflaeche rastet
// seitenweise ein (scroll-snap mandatory, Rastpunkt = erste Kachel jeder
// Seite). Ein Sprung direkt auf eine Kachel im unteren Teil einer Seite
// landete am naechstgelegenen Rastpunkt - oft schon auf der FOLGENDEN Seite,
// und die Zielkachel verschwand oben (gemessen 2x2 und 2x3: 199 bzw. 210 px
// ueber dem sichtbaren Bereich). Waagerechte Seiten: zur Seite der Kachel.
function springeZu(d){
  const g=el('grid'), tiles=[...g.querySelectorAll('.tile[data-id]')];
  if(g.classList.contains('hpages')){
    const p=d.closest('.page'); if(p) seiteZu([...g.querySelectorAll('.page')].indexOf(p));
    return;
  }
  const i=tiles.indexOf(d);
  let ziel=d;
  if(i>=0 && g.classList.contains('snapy')){
    if(view && view.layout==='list') ziel=tiles[Math.floor(i/4)*4];
    else {   // erste Kachel in der ersten Zeile der Seite (Lage aus rasterLage, breite Kacheln mitgerechnet)
      const z=g._zeile||[], start=Math.floor((z[i]||0)/gridRows)*gridRows, j=z.findIndex(r=>r===start);
      if(j>=0) ziel=tiles[j]; }
  }
  ziel.scrollIntoView({behavior:'smooth', block:'start'});
}
// Kacheln der Gruppe kurz hervorheben: auch wenn nichts scrollt (die Gruppe
// steht schon im Bild), sieht man so, welche Bausteine gemeint sind.
let _leuchtTimer=null;
function leuchte(key){
  // Die vorige Gruppe zuerst abraeumen: bei schnellem Tippen loescht der neue
  // Timer den alten, dessen Kacheln behielten sonst die Klasse.
  el('grid').querySelectorAll('.tile.katleucht').forEach(n=>n.classList.remove('katleucht'));
  const ns=[...el('grid').querySelectorAll('.tile[data-id]')].filter(n=>n._it && n._it.grp===key);
  ns.forEach(n=>{ n.classList.remove('katleucht'); void n.offsetWidth; n.classList.add('katleucht'); });
  clearTimeout(_leuchtTimer);
  _leuchtTimer=setTimeout(()=>ns.forEach(n=>n.classList.remove('katleucht')), 1600);
}
// Tipp auf eine Sprungmarke: springen (Standard) oder filtern (ui.catFilter).
function katTipp(key){
  if(!themeCatFilter){ scrollToCat(key); return; }
  katFilter=(katFilter===key) ? null : key;   // zweiter Tipp auf dieselbe Marke: wieder alle
  // Auf der Seite mit den Marken neu zeichnen; aus einer Detailansicht zurueck
  // in den Raum - dort greift der Filter beim Rendern.
  if(view && Array.isArray(view.catTabs)){ render(); el('grid').scrollTop=0; el('grid').scrollLeft=0; }
  else { const rt=tabsCfg[0]; if(rt) goTab(rt); }
}
// Kacheln, die im Filter-Modus sichtbar sind. Nur auf der Seite mit den Marken
// (view.catTabs), nicht in Detailansichten. Gibt es die Gruppe nicht mehr
// (Konfiguration geaendert), faellt der Filter weg, statt eine leere Seite zu zeigen.
function katSichtbar(items){
  if(!katFilter || !view || !Array.isArray(view.catTabs)) return items;
  const f=items.filter(it=>it.grp===katFilter);
  if(!f.length){ katFilter=null; return items; }
  return f;
}
// Raum-Panel: zur ersten Kachel einer Kategorie scrollen. Sind wir in einer
// Detailansicht (die Kachel ist gerade nicht da), erst zurueck in den Raum und
// nach dem Rendern dorthin scrollen (pendingCatScroll, s. render()).
function scrollToCat(key){
  const d = el('grid').querySelector('.tile[data-cat="'+key+'"]');
  if(d){ springeZu(d); leuchte(key); return; }
  pendingCatScroll = key;
  const rt = tabsCfg[0]; if(rt) goTab(rt);
}
// ---- Split-Pane pro Tab: entscheidet je aktuellem Tab, was in Pane 2 steht (quer rechts, hochkant unten) ----
// Wert je Tab: "weather" | "calendar" | "player:<zone>" | "energy:<uuid>" | "camera:<uuid>" | "chart:<uuid>" | "status:<uuid>,...".
function paneForTab(tk){ return tk ? (panesCfg[tk]||null) : null; }
// Split hochkant (Widget unter den Kacheln) oder quer (daneben). Im automatischen Raster
// entscheidet raster.js nach der Flaeche des Rasters, ohne Seitenleiste und Rahmen eines
// Kachel-Sets; das CSS muss dieselbe Achse nehmen (900 x 750 mit Seitenleiste ist ein Raster
// von 692 x 750, also hochkant). Sonst nach dem Fenster, wie festesRaster().
function splitHoch(){
  if(gridAuto) return autoRaster(_lastWidget).hoch;
  const vp=vpSize(); return vp.h > vp.w;
}
// Split im Hochformat: Visu und Pane 2 uebereinander (CSS .screen.split.hoch).
// Eigene Funktion, weil sie auch beim Drehen laufen muss - dort wird nicht in
// jedem Fall neu gerendert (z.B. Anlagenschema, Screensaver oben).
function applyHoch(){
  const sc=document.querySelector('.screen'); if(!sc) return;
  sc.classList.toggle('hoch', sc.classList.contains('split') && splitHoch());
}
// Der aktuell gezeigte Pane-Wert: eine Widget-Seite (Vollbild-Tab, view.widget)
// ODER die Pane 2 des aktiven Tabs (nur im 2-Pane-Betrieb). Damit finden die
// Push-Handler (energy/camera/chart/status) auch das Widget eines Widget-Tabs.
function paneRawNow(){ if(view && view.widget) return view.widget;
  // Die Hausuebersicht bringt Kopf und Spieler selbst mit: keine Pane, keine Kopfzeile
  if(view && view.layout==='haus') return null;
  const v=paneForTab(activeTab());
  // Die Kopfzeile ist keine Pane: sie gilt auch mit Split "Aus" (4"-Panel),
  // ein Widget daneben nur im 2-Pane-Betrieb.
  return (themeSplit || paneKind(v)==='header') ? v : null; }
function paneKind(v){ if(!v) return null;
  for(const k of ['player','energy','camera','chart','status','header']) if(v.indexOf(k+':')===0) return k;
  return v; }
// ---- Seiten-Indikator / Blaettern (Pager) ----
// Blaetterbare Widgets bestehen aus mehreren .fp-page-Seiten im scroll-snap-
// Container (#frontpane). syncPager() zeigt dafuer unten eine Punkt-Reihe,
// haelt den aktiven Punkt per IntersectionObserver nach und laesst Tippen auf
// einen Punkt zur Seite springen. onPage(idx) meldet jeden Seitenwechsel
// (ohne Angabe bei der Kamera-Pane camPageTo).
// Verborgene Seiten (etwa die Wetter-Details, solange sie auf Seite 1 passen)
// zaehlen nicht.
let _pagerObs=null, _pagerOnPage=null, _pagerIdx=-1;
function pagerContainer(){
  const sc=document.querySelector('.screen'); if(!sc) return null;
  const fp=el('frontpane'); if(!fp || fp.hidden) return null;
  return (sc.classList.contains('split')||sc.classList.contains('widgettab')) ? fp : null;
}
function pagerPages(c){ return c ? [...c.children].filter(x=>x.classList&&x.classList.contains('fp-page')&&!x.hidden) : []; }
function clearPager(){
  if(_pagerObs){ _pagerObs.disconnect(); _pagerObs=null; }
  _pagerOnPage=null; _pagerIdx=-1;
  const d=el('paneDots'); if(d){ d.hidden=true; d.innerHTML=''; }
}
function setPagerPage(idx){
  const c=pagerContainer(); if(!c) return;
  const pg=pagerPages(c)[idx]; if(pg) pg.scrollIntoView({behavior:'smooth',block:'start'});
}
function positionDots(c,d){
  const sc=document.querySelector('.screen'); if(!sc) return;
  const r=c.getBoundingClientRect(), sr=sc.getBoundingClientRect();
  if(!r.width){ d.hidden=true; return; }
  d.hidden=false;
  d.style.left=(r.left-sr.left)+'px';
  d.style.width=r.width+'px';
  d.style.top=(r.bottom-sr.top-26)+'px';
}
function syncPager(onPage){
  const d=el('paneDots'); if(!d) return;
  const c=pagerContainer();
  const pages=pagerPages(c);
  if(!c || pages.length<2 || svSideOn()){ clearPager(); return; }
  // ohne Angabe: die Kamera-Pane meldet den Seitenwechsel (sichtbare Kamera)
  _pagerOnPage = (onPage!==undefined) ? (onPage||null)
               : ((paneKind(paneRawNow())==='camera' && typeof camPageTo==='function' && camBlaettern()) ? camPageTo : null);
  if(d.children.length!==pages.length){
    d.innerHTML=pages.map((_,i)=>'<i data-pg="'+i+'"></i>').join('');
    d.querySelectorAll('[data-pg]').forEach(dot=>dot.addEventListener('pointerdown',ev=>{
      ev.preventDefault(); setPagerPage(parseInt(dot.dataset.pg)||0); }));
    _pagerIdx=-1;
  }
  positionDots(c,d);
  if(_pagerObs) _pagerObs.disconnect();
  _pagerObs=new IntersectionObserver(ents=>{
    let best=null,bestR=0;
    ents.forEach(e=>{ if(e.intersectionRatio>bestR){ bestR=e.intersectionRatio; best=e.target; } });
    if(!best) return;
    const idx=pages.indexOf(best); if(idx<0||idx===_pagerIdx) return;
    _pagerIdx=idx;
    d.querySelectorAll('i').forEach((dot,i)=>dot.classList.toggle('on',i===idx));
    if(_pagerOnPage) try{ _pagerOnPage(idx); }catch(e){}
  },{root:c,threshold:[.5,.6]});
  pages.forEach(p=>_pagerObs.observe(p));
  if(_pagerIdx<0){ _pagerIdx=0; d.querySelectorAll('i').forEach((dot,i)=>dot.classList.toggle('on',i===0)); }
}
// ---- Kopfzeile (Widget "header") ----
// Uhr, Wetter kurz und bis zu SV_STATUS_MAX Werte in einer Zeile ueber dem
// Kachelraster. Kein Split: der Kasten bekommt nur eine Zeile mehr. Die Werte
// kommen wie bei "status" per {t:'svstatus'} (setsvstatus in applyPane), das
// Wetter aus {t:'front'}, die Uhr tickt mit tickClock().
function kopfAktiv(){ return paneKind(paneRawNow())==='header'; }
function kopfHoehe(ks){ return kopfAktiv() ? Math.round(KOPF_H*(ks||kachelFaktor)) : 0; }
// Ein Wert als Chip (Symbol, Wert, Name) - Kopfzeile und Werteleiste; attrs:
// weitere Attribute (data-i, data-id der Werteleiste). Als Wert der Messwert, den
// die Kachel gross zeigt (big, etwa die Ist-Temperatur der Raumregelung), sonst
// die Zweitzeile: "21,0°" passt in die Zeile, "21,0° → 22,5° · heizt" oft nicht.
// Abfall-Symbole (eigene Version): Tonne bzw. Container in der Farbe der Abfallart
// Farbe je Abfallart; [Koerper, Deckel], wo sie verschieden sind (gelbe Tonne: schwarz mit gelbem Deckel)
const TONNE_FARBE={rest:'#2b2b2b', bio:'#8a5a2e', papier:'#2f6fd0', gelb:['#2b2b2b','#e8c23a'], container:'#3f8f4f', 'container-papier':'#2f6fd0'};
function tonneSvg(k){
  const fa=TONNE_FARBE[k]||'#8f959b', f=Array.isArray(fa)?fa[0]:fa, fd=Array.isArray(fa)?fa[1]:fa, c=String(k).startsWith('container');
  // Stil an jedem Teil: die Kopfzeile setzt fuer Symbole sonst "keine Fuellung"
  const sti=x=>' style="fill:'+x+';stroke:rgba(255,255,255,.6);stroke-width:.8;stroke-linejoin:round"';
  const st=sti(f), std=sti(fd);
  const rad=' style="fill:#1c1c1c;stroke:rgba(255,255,255,.6);stroke-width:.8"';
  // Gewerbe: 1100-l-Container schraeg von vorn, Deckel nach hinten gewoelbt
  if(c){ const ton=(h,m)=>{ const n=parseInt(h.slice(1),16), k=v=>Math.max(0,Math.min(255,Math.round(v*m)));
      return '#'+[n>>16,(n>>8)&255,n&255].map(v=>k(v).toString(16).padStart(2,'0')).join(''); };
    const sts=sti(ton(f,.75)), stl=sti(ton(fd,1.18)), str=sti(ton(fd,.97));
    // Reihenfolge = Tiefe: Hinterrad zuerst (die Seitenwand verdeckt seine obere Haelfte),
    // dann Seite, Front, Deckel mit Randstreifen an der Seite und Kante vorn
    return '<svg viewBox="0.5 4.5 23 19" class="tonne">'+
    '<circle'+rad+' cx="19.6" cy="18.6" r="1.4"/>'+
    '<path'+sts+' d="M17 10 Q17.6 6.4 21.5 7 L21 17.6 L16.4 20.5Z"/>'+
    '<path'+st+' d="M2 10 L17 10 L16.4 20.5 L2.6 20.5Z"/>'+
    '<path'+stl+' d="M2 10 Q2.6 6.4 6.5 7 L21.5 7 Q17.6 6.4 17 10Z"/>'+
    '<path'+str+' d="M17 10 Q17.6 6.4 21.5 7 L21.5 8.1 Q17.6 7.5 17 11.1Z"/>'+
    '<path'+str+' d="M2 10 L17 10 L17 11.1 L2 11.1Z"/>'+
    '<rect'+st+' x="7" y="12.6" width="5" height="1.2" rx=".4"/>'+
    '<circle'+rad+' cx="4.6" cy="21.6" r="1.4"/><circle'+rad+' cx="14.6" cy="21.6" r="1.4"/></svg>'; }
  // Tonne beim Rausfahren: auf das Rad gekippt (14 Grad), Deckel vorn ca. 45-50 Grad offen
  return '<svg viewBox="5.8 -5 18 29" class="tonne">'+
    '<path'+std+' d="M14.3 -4.2 L21.8 4.1 L20.4 5.4 L12.9 -2.9Z"/>'+
    '<path'+st+' d="M10.1 3.2 L20.3 5.8 L15.7 20.5 L7.3 18.4Z"/>'+
    '<path'+st+' d="M20.3 6.0 L22.4 6.5 L22.1 7.9 L19.9 7.3Z"/>'+
    '<circle'+rad+' cx="15.2" cy="20.9" r="2"/></svg>'; }
function kopfWertHtml(it, attrs){
  const ton=(it.tone==='good')?' good':((it.tone==='crit')?' crit':(it.on?' on':''));
  const ico = Array.isArray(it.tonnen) && it.tonnen.length ? '<span class="tonnen">'+it.tonnen.map(tonneSvg).join('')+'</span>'
    : it.iconUrl ? '<span class="ico img" style="--u:url(\''+esc(it.iconUrl)+'\')"></span>'
    : '<span class="ico">'+svg(ICONS[it.icon]||ICONS.info)+'</span>';
  const muell=(Array.isArray(it.tonnen) && it.tonnen.length) || it.frei;
  return '<div class="kz-w'+(muell?' muell':ton)+'"'+(attrs||'')+(it.color?' style="--ico:'+esc(it.color)+'"':'')+'>'+ico+
    '<span class="vl">'+esc(it.big||it.sublabel||'')+'</span><span class="nm">'+esc(it.label||'')+'</span></div>';
}
function kopfWerteHtml(items){ return items.map(it=>kopfWertHtml(it)).join(''); }
// Schirm-Hinweis (eigene Version, Ansicht ui.schirm): regnet es oder ist in den
// naechsten 6 Stunden Regen/Schnee/Gewitter angesagt, steht beim Wetter ein Schirm
const SCHIRM_SVG='<path d="M12 3a9 9 0 0 1 9 9H3a9 9 0 0 1 9-9z"/><path d="M12 12v6.5a2 2 0 0 1-4 0"/>';
function schirmHinweis(w){
  if(!schirmAn || !w) return '';
  const nass=['rain','drizzle','storm','snow'];
  if(nass.includes(w.icon)) return 'Regen';
  const h=(w.hourly||[]).slice(1,7).find(x=>x && nass.includes(x.icon));
  return h ? 'Regen ab '+h.h+' Uhr' : '';
}
function renderKopfzeile(){
  const kz=el('kopfzeile'); if(!kz || !kopfAktiv()) return;
  const d=frontData||{}, w=d.weather;
  let html='<div class="kz-uhr"><span class="t" id="kzTime">--:--</span><span class="d" id="kzDate"></span></div>';
  const schirm=schirmHinweis(w);
  if(w){ html+='<div class="kz-wx'+(schirm?' schirm':'')+'"><span class="ico">'+wxSvg(w.icon)+'</span><span class="t">'+tdeg(w.temp)+'</span>'+
    (schirm?'<span class="ico schirm-ico">'+svg(SCHIRM_SVG)+'</span>':'')+
    '<span class="m"><span class="c">'+esc(schirm||w.cond||'')+'</span>'+
    (schirm ? '<span>Schirm mitnehmen</span>'   // zweizeilig wie Wetterlage / Hoch-Tief
      : ((w.hi!=null||w.lo!=null)?'<span>Heute '+tdeg(w.hi)+' / '+tdeg(w.lo)+'</span>':''))+'</span></div>'; }
  // Werte nur, wenn die Kopfzeile welche nennt ("header:<uuid>,…") und der
  // Server sie schon geschickt hat; solange nicht, steht dort nichts.
  const items=(svArg(paneRawNow()||'') && Array.isArray(svStatusData)) ? svStatusData : [];
  if(items.length) html+='<div class="kz-werte">'+items.map(it=>kopfWertHtml(it, (it.id && !it.tonnen && !it.frei)?' data-id="'+esc(String(it.id))+'"':'')).join('')+'</div>';
  kz.classList.toggle('frei', kopfFrei);   // eigene Version: Werte ohne Kaesten
  kz.innerHTML=html; tickClock(); kopfEinpassen();
  // Tipp auf einen Wert oeffnet seine Detailseite (eigene Version), z. B. welche Fenster offen sind
  kz.querySelectorAll('.kz-w[data-id]').forEach(n=>{ n.style.cursor='pointer'; n.onclick=()=>nav({view:'control',id:n.dataset.id}); });
}
// Was rechts nicht mehr in die Zeile passt, bleibt weg - lieber drei ganze
// Werte als vier angeschnittene. Die gewaehlten Werte gehen dem Wettertext vor
// (Lage, Hoch/Tief): fiele sonst ein Wert weg, bleiben vom Wetter Symbol und
// Temperatur.
function kopfEinpassen(){
  const kz=el('kopfzeile'); if(!kz || kz.hidden) return;
  const box=kz.querySelector('.kz-werte'); if(!box) return;
  const wxText=kz.querySelector('.kz-wx .m');
  const passen=()=>{ const rechts=box.getBoundingClientRect().right;
    [...box.children].forEach(c=>{ c.hidden=false; });
    let weg=false;
    [...box.children].forEach(c=>{ if(c.getBoundingClientRect().right > rechts+1){ c.hidden=true; weg=true; } });
    return weg; };
  if(wxText) wxText.hidden=false;
  if(passen() && wxText){ wxText.hidden=true; passen(); }
}
// ---- Werteleiste (ui.valueBar, view.leiste) ----
// Die Anzeige-Bausteine einer Seite (Messwerte, Zaehler, Texte, Ein/Aus-
// Anzeigen) als Kette von Werten in EINER Zeile ueber dem Raster statt als
// Kacheln; der Server trennt sie (_leiste_trennen), das Raster bleibt dem
// Bedienbaren. Dieselben Chips wie die Werte der Kopfzeile, ein Tipp oeffnet
// wie die Kachel die Wertseite. Was nicht in die Zeile passt, scrollt
// waagerecht - nicht ausblenden wie dort: diese Werte haben keine Kachel mehr.
function leisteAktiv(){ return !!(view && !view.widget && !view.front && Array.isArray(view.leiste) && view.leiste.length); }
function leisteHoehe(ks){ return leisteAktiv() ? Math.round(LEISTE_H*(ks||kachelFaktor)) : 0; }
function leisteChip(it,i){ return kopfWertHtml(it, ' data-i="'+i+'" data-id="'+esc(String(it.id))+'"'); }
function renderLeiste(){
  const lz=el('werteleiste'), sc=document.querySelector('.screen'); if(!lz || !sc) return;
  const an=leisteAktiv();
  sc.classList.toggle('leiste', an); lz.hidden=!an;
  if(!an){ lz.innerHTML=''; return; }
  lz.innerHTML=view.leiste.map(leisteChip).join('');
  lz.querySelectorAll('.kz-w').forEach(n=>{ n.onclick=()=>{ const it=view.leiste[+n.dataset.i]; if(it&&it.nav) nav(it.nav); }; });
}
// Gleiche Seite, neue Werte: nur Zustand, Symbol und Texte der Chips nachziehen,
// die Zeile bleibt stehen (Scroll-Lage, keine neuen Elemente). Andere Werte
// oder eine andere Anzahl -> false, dann baut render() neu.
function updateLeiste(items){
  const lz=el('werteleiste'); if(!lz) return false;
  const neu=Array.isArray(items)?items:[];
  const nodes=lz.hidden?[]:[...lz.querySelectorAll('.kz-w')];
  if(nodes.length!==neu.length) return false;
  for(let i=0;i<neu.length;i++){ if(String(neu[i].id)!==nodes[i].dataset.id) return false; }
  neu.forEach((it,i)=>{
    const n=nodes[i], tmp=document.createElement('div'); tmp.innerHTML=leisteChip(it,i);
    const soll=tmp.firstChild;
    if(n.className!==soll.className) n.className=soll.className;
    if((n.getAttribute('style')||'')!==(soll.getAttribute('style')||'')) n.setAttribute('style', soll.getAttribute('style')||'');
    ['.ico','.vl','.nm'].forEach(q=>{ const a=n.querySelector(q), b=soll.querySelector(q); if(a&&b&&a.outerHTML!==b.outerHTML) a.outerHTML=b.outerHTML; });
  });
  return true;
}
// Mausrad ueber der Zeile scrollt sie waagerecht (am Touch-Panel wischt man)
{ const lz=el('werteleiste'); if(lz) lz.addEventListener('wheel', e=>{
    if(Math.abs(e.deltaY)>Math.abs(e.deltaX) && lz.scrollWidth>lz.clientWidth){ lz.scrollLeft+=e.deltaY; e.preventDefault(); } }, {passive:false}); }
function applyPane(){
  const sc=document.querySelector('.screen'); if(!sc) return;
  // Widget-Seite (Vollbild-Tab): das ganze Tab IST das Widget, kein Kachelgrid,
  // kein Split. Sonst die Pane 2 des aktiven Tabs (nur im 2-Pane-Betrieb).
  const wt = (view && view.widget) ? view.widget : null;
  const raw = paneRawNow();   // Widget-Seite, Pane 2 (nur mit Split) oder Kopfzeile (immer)
  const kind=paneKind(raw);
  const isPane=(kind==='player'||kind==='weather'||kind==='calendar'||kind==='energy'||kind==='camera'||kind==='chart'||kind==='status');   // Widget in Pane 2
  const isKopf=(kind==='header' && !wt);   // Kopfzeile ueber dem Raster, kein Split
  sc.classList.toggle('widgettab', !!wt);   // Widget fuellt die ganze Flaeche
  sc.classList.toggle('split', isPane && !wt);   // Widget in Pane 2 -> zweigeteilt
  sc.classList.toggle('kopf', isKopf);
  { const kz=el('kopfzeile'); if(kz){ kz.hidden=!isKopf; if(isKopf) renderKopfzeile(); else kz.innerHTML=''; } }
  applyHoch();
  sc.classList.toggle('fill', themeFill || gridAuto>0);  // "Bildschirm fuellen" fuellt Split UND Screen-fuellen
  sc.classList.toggle('auto', gridAuto>0);   // automatisches Raster: Widget auf ganzen Kachelspalten
  const pp=el('playerpane'), fp=el('frontpane');
  if(pp) pp.hidden=(kind!=='player');
  if(fp){
    fp.hidden=!(kind==='weather'||kind==='calendar'||kind==='energy'||kind==='camera'||kind==='chart'||kind==='status');
    fp.classList.toggle('cam', kind==='camera');
    // Kamera verlassen -> Video-Stream stoppen (Inhalt leeren), keine Hintergrund-Verbindung.
    // Auch, wenn der Screensaver darueber liegt: das <img> haengt direkt an
    // /mjpeg und streamt sonst unsichtbar weiter.
    if((kind!=='camera' || svSideOn()) && fp.dataset.cam!==undefined){ fp.innerHTML=''; delete fp.dataset.cam; delete fp.dataset.camsig; }
  }
  if(kind==='weather') renderWeatherPane(fp);
  else if(kind==='calendar') renderCalendarPane(fp);
  else if(kind==='energy') renderEnergyPane(fp);
  else if(kind==='camera' && !svSideOn()) renderCameraPane(fp);
  else if(kind==='chart') renderChartPane(fp);
  else if(kind==='status') renderWertePane(fp);   // frei gewaehlte Werte als Pane 2
  // Energiefluss und Kamera hat der Server je Verbindung nur EINMAL. Liegt der
  // Screensaver oben, gilt SEINE Wahl — die Pane darunter ist verdeckt, und ein
  // Kamerabild hinter dem Screensaver waere eine Dauerverbindung zur
  // Tuerstation, die niemand sieht. Sonst zaehlt die Pane des aktiven Tabs.
  const qraw = svSideOn() ? svSideRaw() : (raw||'');
  const qarg = (v,kopf)=> (v && v.indexOf(kopf)===0) ? v.slice(kopf.length) : '';
  // Energiefluss-Kachel dem Server melden (er pusht dann {t:'energy'}).
  const euid=qarg(qraw,'energy:');
  if(euid!==curEnergyUuid){ curEnergyUuid=euid; try{ send({t:'setenergy',uuid:euid}); }catch(e){} }
  // Kamera (Intercom) dem Server melden (er pusht dann {t:'camera'} mit Video+Buttons).
  // "camera:[page:|stack:]<uuid>[,<uuid>...]|<uuid>,..." - mehrere Kameras stehen
  // gestapelt untereinander (gemeldet werden alle) oder sind blaetterbare Seiten
  // ("page:", gemeldet wird nur die sichtbare); die Uhr-Seite stapelt immer.
  // Hinter dem Strich stehen Werte unter dem Bild.
  const camArg=qarg(qraw,'camera:');
  camList=camPaneUuids(camArg); camMode=camPaneModus(camArg);
  if(svSideOn() || camCamIdx>=camList.length) camCamIdx=0;
  const camMelden=camBlaettern() ? camList.slice(camCamIdx, camCamIdx+1) : camList;
  const cuid=camMelden.join(',');
  if(cuid!==curCameraUuid){ curCameraUuid=cuid; cameraData=null;
    if(fp){ delete fp.dataset.cam; delete fp.dataset.camsig; }
    const sb=el('svBox'); if(sb){ delete sb.dataset.cam; delete sb.dataset.camsig; }
    try{ send({t:'setcamera',uuid:camMelden[0]||'',uuids:camMelden}); }catch(e){}
    // Sofort einen Platzhalter zeigen, bis der Push kommt — je nachdem, wo die
    // Kamera gerade hingehoert.
    if(cuid){ if(svSideOn()) renderFront(); else if(kind==='camera') renderCameraPane(fp); }
  }
  // Verlaufs-Pane: Baustein und gewaehlten Zeitraum melden (er pusht dann
  // {t:'chart'}). Wie bei Energie/Kamera zaehlt der Screensaver, wenn er oben
  // liegt (chart als zweite Uhr-Spalte), sonst die Pane des aktiven Tabs.
  // "a,b" | "stack:a,b" | "page:a,b" - nur die Bausteine (ohne Modus) gehen an den Server
  const chArg=qarg(qraw,'chart:'), chm=chArg.match(/^(page|stack):([\s\S]*)$/);
  chartMode = chm ? chm[1] : 'stack';
  const chuid = chm ? chm[2] : chArg;
  const chkey=chuid ? chuid+'|'+chartRange : '';
  if(chkey!==curChartKey){ curChartKey=chkey; chartData=null;   // alten Stapel verwerfen, bis der neue Push kommt
    try{ send({t:'setchart',uuid:chuid,range:chartRange}); }catch(e){} }
  // Player-Zone (Audio) kontextabhaengig: liegt der Screensaver oben, seine Zone
  // (Audio als zweite Uhr-Spalte), sonst die Pane 2 des aktiven Tabs. Server
  // pusht {t:'player'} mit Cover/Titel/Transport.
  const zone=qarg(qraw,'player:');
  if(zone!==curPlayerZone){ curPlayerZone=zone; _playerBuilt=false; try{ send({t:'setplayer',zone:zone}); }catch(e){} }
  // Frei gewaehlte Werte (status) ebenso kontextabhaengig — Pane 2, Kopfzeile
  // ODER Uhr-Seite; die Kopfzeile nennt ihre Werte als "header:<uuid>,…", die
  // Kamera-Pane ihre Werte unter dem Bild als "camera:<uuid>|<uuid>,…".
  const suu = (svKind(qraw)==='status' || svKind(qraw)==='header') ? svArg(qraw)
            : ((svKind(qraw)==='camera') ? camPaneWerte(svArg(qraw)) : '');
  if(suu!==curSvStatus){ curSvStatus=suu; svStatusData=null;
    try{ send({t:'setsvstatus', uuids: suu?suu.split(','):[]}); }catch(e){} }
  // "Gross" nur, solange dieselbe Seite im Split steht (Pane-Sichtbarkeit steht jetzt)
  grossPruefen();
  // Seiten-Indikator und Griff nachziehen (blaetterbare Widgets, s. syncPager)
  requestAnimationFrame(()=>{ syncPager(kind==='camera' && camBlaettern() ? camPageTo : null); griffSetzen(); });
}

// ---- Gross: eine Seite des Splits zeitweise ueber die andere ziehen ----
// Das Widget (Pane 2) zieht ein Doppeltipp darauf oder der Pfeil am Rand
// ueber die Kacheln (quer beide Spalten, hochkant beide Zeilen). Umgekehrt
// zieht der Gegenpfeil jede Kachelseite (Kacheln, Anlagenschema, Bedienseite,
// Tuersprechanlage) ueber das Widget; dort bleibt der Doppeltipp bei den
// Kacheln, dem Zoom bzw. den Tasten. Nach paneGrossS Sekunden ohne Beruehrung (Panel-Option, 0 = aus)
// geht es von selbst zurueck, jede Beruehrung startet die Zeit neu, der
// Gegenpfeil oder ein zweiter Doppeltipp holt es sofort zurueck. Klingelt es,
// wird die Tuersprechanlage von selbst gross (klingelGross). Die verdeckte
// Seite bleibt im Raster stehen (nur verborgen) und wird nicht neu aufgebaut;
// die grosse passt sich ueber ihre ResizeObserver an wie beim Drehen.
const GROSS_TIPP_MS=350;   // so lange wartet ein Tipp auf den zweiten (wie GESTE_MEHRFACH_MS)
const GROSS_TIPP_PX=30;    // so weit duerfen die beiden Tipps auseinander liegen
const GROSS_WEG_PX=12;     // weiter bewegt: Wischen/Blaettern, kein Tipp
// Bedienelemente im Widget: ihr Doppeltipp bleibt ihrer (Lautstaerke, Transport, Kalender)
const GROSS_NICHT='button,a,input,select,textarea,.sbtn,[data-c],[data-sd],[data-mnav],[data-day],[data-calall]';
let _gross=null;           // null | 'pane' (Widget gross) | 'grid' (Kachelseite gross)
let _grossT=null, _grossSchluessel=null, _grossTipp=null, _grossDown=null;
function grossPane(){ const pp=el('playerpane'), fp=el('frontpane');
  return (pp && !pp.hidden) ? pp : ((fp && !fp.hidden) ? fp : null); }
function grossSplit(){ const sc=document.querySelector('.screen'); return !!(sc && sc.classList.contains('split')) && paneGrossS>0; }
// Jede Kachelseite laesst sich gross ziehen (Kacheln, Schema, Bedienseite …),
// nur nicht die Widget-Seite (dort gibt es kein Raster).
function gridGrossOk(){ const g=el('grid'), sc=document.querySelector('.screen');
  return !!(g && view && !view.widget && !(sc && sc.classList.contains('widgettab'))); }
// Tuersprechanlage auf der Kachelseite: nur sie zieht sich beim Klingeln von selbst gross
function tuerSeite(){ const g=el('grid');
  return !!(g && g.classList.contains('panel') && ((view && view.tuer) || g.classList.contains('intercom-page'))); }
// Woran haengt die grosse Seite: das Widget am Pane-Wert, die Kachelseite an der Route
function grossSchluessel(art){ return art==='pane' ? 'p:'+(paneRawNow()||'') : 'g:'+(view && view.route ? key(view.route) : ''); }
// Raster-Zeilen und -Spalten der grossen Seite und der verdeckten
// zusammenfassen. Aus dem berechneten Stil statt fester Regeln: Werteleiste,
// Kachel-Set "oben", Hochkant und automatisches Raster legen die Zeilen
// jeweils anders. Das grosse Widget deckt auch die Werteleiste (sie gehoert zu
// den Kacheln), die grosse Kachelseite waechst nur zum Widget hin und laesst
// ihre Werteleiste stehen.
function grossSpannen(art){
  const [gross, weg]=grossElemente(art); if(!gross) return;
  gross.style.gridRow=''; gross.style.gridColumn='';
  const sc=document.querySelector('.screen'), hoch=!!(sc && sc.classList.contains('hoch'));
  const teile = art==='pane' ? [gross, weg, el('werteleiste')] : [gross, weg];
  const stile=teile.filter(Boolean).map(n=>getComputedStyle(n)).filter(cs=>cs.display!=='none');
  const lage=(cs,a)=>{ const s=parseInt(cs['grid'+a+'Start'])||1, e=parseInt(cs['grid'+a+'End']);
    return [s, (e>s) ? e : s+1]; };
  const achsen = art==='pane' ? ['Row','Column'] : [hoch ? 'Row' : 'Column'];
  for(const a of achsen){ const l=stile.map(cs=>lage(cs,a));
    gross.style['grid'+a]=Math.min(...l.map(x=>x[0]))+' / '+Math.max(...l.map(x=>x[1])); }
}
function grossZurueckSetzen(){ ['playerpane','frontpane','grid'].forEach(id=>{ const q=el(id); if(q){ q.style.gridRow=''; q.style.gridColumn=''; } }); }
function grossElemente(art){ const p=grossPane(), g=el('grid');
  return art==='pane' ? [p, g] : [g, p]; }
// art: 'pane' | 'grid' | null (zurueck). Gleiche Art noch einmal: Zeit neu starten.
function paneGross(art){
  const sc=document.querySelector('.screen'); if(!sc) return;
  clearTimeout(_grossT); _grossT=null;
  const gl=el('grid'); if(!art && gl && gl.classList.contains('leer') && grossSplit() && grossPane()) art='pane';   // leere Seite: Widget bleibt gross
  if(art && !(grossSplit() && grossPane() && (art==='pane' || gridGrossOk()))) art=null;
  const vorher=_gross;
  if(art){
    if(art!==vorher){ grossZurueckSetzen(); grossSpannen(art);
      _grossSchluessel=grossSchluessel(art); }
    _grossT=setTimeout(()=>paneGross(null), paneGrossS*1000);
  } else { grossZurueckSetzen(); _grossSchluessel=null; }
  _gross=art||null;
  griffSetzen();
  if(_gross===vorher) return;
  sc.classList.toggle('gross', _gross==='pane');
  sc.classList.toggle('grossk', _gross==='grid');
  // kurz einblenden, in beide Richtungen (die Rasterflaeche selbst springt)
  const q=(_gross==='grid' || vorher==='grid') ? el('grid') : grossPane();
  if(q){ q.classList.remove('grossanim'); void q.offsetWidth; q.classList.add('grossanim'); }
  requestAnimationFrame(()=>{ syncPager(); if(typeof schemeFit==='function' && schemeFit && el('grid').classList.contains('scheme')) schemeFit(); griffSetzen(); });
}
// Gehoert die grosse Seite noch zur Ansicht? Anderer Tab, anderes Widget,
// Schema verlassen, Split aus: zurueck. Laeuft aus applyPane und bei jedem
// Wechsel der Kachelseite (Klassen von #grid).
// Klingel: die Visu springt auf die Tuersprechanlage (nav in verbindung.js);
// sobald deren Seite steht, zieht sie sich gross ueber das Widget. So lange
// wartet sie auf die Seite, danach nicht mehr (etwa ohne Split).
const KLINGEL_GROSS_MS=15000;
let _klingelGross=0;
function klingelGross(){ _klingelGross=Date.now(); grossPruefen(); }
function grossPruefen(){
  if(_klingelGross){
    if(Date.now()-_klingelGross>KLINGEL_GROSS_MS) _klingelGross=0;
    else if(view && view.route && view.route.view==='control' && tuerSeite()){
      _klingelGross=0; paneGross('grid'); return; }
  }
  if(_gross && !(grossSplit() && grossPane() && (_gross==='pane' || gridGrossOk()) && grossSchluessel(_gross)===_grossSchluessel)) paneGross(null);
  else griffSetzen();
}
// Griff mit zwei Pfeilen an der Grenze der beiden Seiten: der zur Kachelseite
// (links, hochkant oben) zieht das Widget gross bzw. die Kachelseite zurueck,
// der zum Widget (rechts, unten) umgekehrt. Er liegt ausserhalb der Panes,
// deren Inhalt staendig neu entsteht, und wird nach ihrer Lage gesetzt.
function griffSetzen(){
  const gf=el('grossGriff'), sc=document.querySelector('.screen'), p=grossPane(), g=el('grid');
  if(!gf) return;
  if(!grossSplit() || !p || !g || saverOn()){ gf.hidden=true; return; }   // Uhr-Seite oben: kein Griff
  const hoch=sc.classList.contains('hoch');
  const zurKachel = _gross!=='pane';                                     // links/oben: Widget gross oder Kachelseite zurueck
  const zumWidget = _gross==='pane' || (_gross===null && gridGrossOk());  // rechts/unten: Widget zurueck oder Kachelseite gross
  const bl=gf.querySelector('[data-r="k"]'), br=gf.querySelector('[data-r="w"]');
  bl.hidden=!zurKachel; br.hidden=!zumWidget;
  gf.classList.toggle('hoch', hoch);
  gf.hidden=false;
  // Grenze: Anfang des Widgets, bei grosser Kachelseite deren Ende
  const n = _gross==='grid' ? g : p;   // an dessen Kante zur anderen Seite
  let x, y;
  if(hoch){ x=n.offsetLeft + n.offsetWidth/2; y=(_gross==='grid' ? n.offsetTop+n.offsetHeight : n.offsetTop); }
  else { y=n.offsetTop + n.offsetHeight/2; x=(_gross==='grid' ? n.offsetLeft+n.offsetWidth : n.offsetLeft); }
  // Gross liegt die Kante am Rand des Kastens: Griff ganz hinein
  const hw=gf.offsetWidth/2+4, hh=gf.offsetHeight/2+4;
  x=Math.max(hw, Math.min(sc.clientWidth-hw, x)); y=Math.max(hh, Math.min(sc.clientHeight-hh, y));
  gf.style.left=x+'px'; gf.style.top=y+'px';
}
(function(){
  const sc=document.querySelector('.screen'); if(!sc) return;
  const gf=document.createElement('div'); gf.id='grossGriff'; gf.className='gross-griff'; gf.hidden=true;
  gf.innerHTML='<button type="button" data-r="k" aria-label="Größer / zurück">'+svg('<path d="M15 6l-6 6 6 6"/>')+'</button>'+
               '<button type="button" data-r="w" aria-label="Größer / zurück">'+svg('<path d="M9 6l6 6-6 6"/>')+'</button>';
  sc.appendChild(gf);
  gf.querySelectorAll('button').forEach(b=>b.addEventListener('click', e=>{ e.stopPropagation();
    if(b.dataset.r==='k') paneGross(_gross==='grid' ? null : 'pane');
    else paneGross(_gross==='pane' ? null : 'grid'); }));
  // Kachelseite gewechselt (Schema, Bedienseite, Kacheln): passt "gross" noch?
  const g=el('grid'); if(g && window.MutationObserver) new MutationObserver(()=>grossPruefen()).observe(g, {attributes:true, attributeFilter:['class']});
})();
['playerpane','frontpane','grid'].forEach(id=>{ const p=el(id); if(!p) return;
  p.addEventListener('animationend', ()=>p.classList.remove('grossanim'));
  p.addEventListener('pointerdown', ()=>{ if(_gross) paneGross(_gross); }, {passive:true, capture:true});   // Beruehrung: Zeit neu starten
});
['playerpane','frontpane'].forEach(id=>{ const p=el(id); if(!p) return;
  p.addEventListener('pointerdown', e=>{ _grossDown = e.isPrimary ? {x:e.clientX, y:e.clientY} : null; }, {passive:true});
  p.addEventListener('pointerup', e=>{
    const d=_grossDown; _grossDown=null;
    if(!d || !e.isPrimary || paneGrossS<=0 || (e.pointerType==='mouse' && e.button!==0)) return;
    if(Math.hypot(e.clientX-d.x, e.clientY-d.y)>GROSS_WEG_PX) { _grossTipp=null; return; }
    if(e.target && e.target.closest && e.target.closest(GROSS_NICHT)) { _grossTipp=null; return; }
    const t=Date.now(), v=_grossTipp;
    if(v && t-v.t<=GROSS_TIPP_MS && Math.hypot(e.clientX-v.x, e.clientY-v.y)<=GROSS_TIPP_PX){
      _grossTipp=null; paneGross(_gross==='pane' ? null : 'pane'); return; }
    _grossTipp={t:t, x:e.clientX, y:e.clientY};
  });
  p.addEventListener('pointercancel', ()=>{ _grossDown=null; _grossTipp=null; });
});
// Drehen oder neue Fenstergroesse: Spannweite und Griff neu, hochkant liegen die Zeilen anders
window.addEventListener('resize', ()=>requestAnimationFrame(()=>{
  if(_gross) grossSpannen(_gross);
  griffSetzen(); }));

// Inline-Style (CSS-Variablen + Farben) einer Kachel — von render() und
// updateGrid() gemeinsam genutzt, liefert den ROHEN Style (ohne HTML-Escape).
