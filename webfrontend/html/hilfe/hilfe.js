/* LoxPanel-Anleitung: laedt den Inhalt (/hilfe/inhalt.html, englisch
 * /hilfe/inhalt-en.html) in eine Flaeche,
 * baut daraus die Gliederung und die Suche. Zwei Nutzer:
 *   - der Konfigurator, Reiter "Anleitung" (config.html, kern.js)
 *   - die eigene Seite /hilfe (hilfe.html), fuer LoxBerry-Widget und App
 * Der Inhalt steht nur einmal im Repo; die Gestaltung kommt aus config.css
 * (.hl-*), die Geraete-Grafiken aus den .ovw-Regeln der Uebersicht.
 *
 * LoxHilfe.laden({inhalt, toc, suche, leeren, treffer, scroller, geheZu})
 *   inhalt   Element, in das der Text kommt
 *   toc      Element fuer die Gliederung
 *   suche    Eingabefeld, leeren: Knopf "x", treffer: Zeile mit der Trefferzahl
 *   scroller das Element, das scrollt (Konfigurator: #scroll), sonst window
 *   geheZu   optional: Ziel eines Uebersichts-Kastens (data-goto, z. B.
 *            "pconf:raster"). Ohne: Sprung zum passenden Abschnitt.
 * LoxHilfe.springe(id) zeigt einen Abschnitt, auch waehrend einer Suche.
 * Sprache: die des Konfigurators (i18n.js, window.I18N.lang). Deutsch liest
 * inhalt.html, jede andere Sprache inhalt-en.html (gleiche Anker), notfalls
 * wieder inhalt.html. Ohne i18n.js bleibt alles deutsch. */
(function(){
  'use strict';
  var Z=null, geladen=null, ziel=null;

  function tr(s){ return (typeof window.T==='function') ? window.T(s) : s; }
  function sprache(){ return (window.I18N && window.I18N.lang) || 'de'; }
  var DE='/hilfe/inhalt.html', EN='/hilfe/inhalt-en.html';
  function holen(url){
    return fetch(url, {cache:'no-store'})
      .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.text(); });
  }

  // Kasten aus der Uebersicht -> Abschnitt der Anleitung (fuer /hilfe ohne Konfigurator)
  var GOTO_ANKER={pconf:'ansicht-', vorgaben:'vorgaben-', settings:'einstellungen-'};
  function gotoAnker(g){
    var t=(g||'').split(':'), r=t[0], s=t[1];
    if(GOTO_ANKER[r] && s) return GOTO_ANKER[r]+s;
    return {displays:'geraete', wizard:'geraet-einrichten', verbinden:'geraet-verbinden'}[r] || 'konfigurator';
  }

  function norm(s){ return (s||'').toLowerCase().replace(/ß/g,'ss').normalize('NFD').replace(/[̀-ͯ]/g,''); }

  function aufbauen(o){
    var text=o.inhalt, toc=o.toc;
    var kapitel=[].slice.call(text.querySelectorAll('section.kap'));
    var eintraege=[];
    toc.innerHTML='';
    kapitel.forEach(function(k){
      var h2=k.querySelector('h2'), nr=h2.querySelector('.nr');
      var a=document.createElement('a'); a.href='#'+k.id; a.className='t2'; a.dataset.ziel=k.id;
      a.textContent=(nr?nr.textContent+'. ':'')+[].slice.call(h2.childNodes)
        .filter(function(n){return n!==nr;}).map(function(n){return n.textContent;}).join('');
      toc.appendChild(a); eintraege.push({a:a, el:k});
      // Unterabschnitte (h3) und deren Unterpunkte (h4) mit Anker, in Lesereihenfolge
      [].slice.call(k.querySelectorAll(':scope > h3[id], :scope > h4[id]')).forEach(function(h){
        var b=document.createElement('a'); b.href='#'+h.id; b.className=h.tagName==='H4'?'t4':'t3'; b.dataset.ziel=h.id;
        b.textContent=h.textContent; toc.appendChild(b); eintraege.push({a:b, el:h});
      });
    });
    // Abschnitte fuer die Suche: Kapitel-Einleitung, dann je h3 bis zum naechsten
    var abschnitte=[];
    kapitel.forEach(function(k){
      var g={kap:k, kopf:null, teile:[]}; abschnitte.push(g);
      [].slice.call(k.children).forEach(function(c){
        if(c.tagName==='H3'){ g={kap:k, kopf:c, teile:[c]}; abschnitte.push(g); }
        else if(c.tagName!=='H2') g.teile.push(c);
      });
    });
    abschnitte.forEach(function(g){
      g.text=norm(g.teile.map(function(t){return t.textContent;}).join(' ')+' '+(g.kopf?'':g.kap.querySelector('h2').textContent));
    });
    return {kapitel:kapitel, eintraege:eintraege, abschnitte:abschnitte};
  }

  function markWeg(root){
    [].slice.call(root.querySelectorAll('mark')).forEach(function(m){
      var p=m.parentNode; p.replaceChild(document.createTextNode(m.textContent), m); p.normalize(); });
  }
  function markieren(root, woerter){
    var w=document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null), knoten=[], n;
    while((n=w.nextNode())) if(n.nodeValue.trim() && !n.parentNode.closest('svg')) knoten.push(n);
    knoten.forEach(function(n){
      var roh=n.nodeValue, nn=norm(roh);
      if(nn.length!==roh.length) return;   // ß verschiebt die Stellen: dann ohne Markierung
      var st=[];
      woerter.forEach(function(wo){ var i=0; while((i=nn.indexOf(wo,i))>-1){ st.push([i,i+wo.length]); i+=wo.length; } });
      if(!st.length) return;
      st.sort(function(a,b){return a[0]-b[0];});
      var f=document.createDocumentFragment(), pos=0;
      st.forEach(function(s){ if(s[0]<pos) return;
        f.appendChild(document.createTextNode(roh.slice(pos,s[0])));
        var m=document.createElement('mark'); m.textContent=roh.slice(s[0],s[1]); f.appendChild(m); pos=s[1]; });
      f.appendChild(document.createTextNode(roh.slice(pos)));
      n.parentNode.replaceChild(f, n);
    });
  }

  function suchen(){
    var o=Z.o, q=norm(o.suche.value.trim());
    if(o.leeren) o.leeren.hidden=!q;
    markWeg(o.inhalt);
    var woerter=q.split(/\s+/).filter(function(w){return w.length>1;});
    var leer=o.inhalt.querySelector('.hl-leer');
    if(!woerter.length){
      Z.abschnitte.forEach(function(g){ g.teile.forEach(function(t){ t.classList.remove('hl-weg'); }); });
      Z.kapitel.forEach(function(k){ k.classList.remove('hl-weg'); });
      Z.eintraege.forEach(function(e){ e.a.classList.remove('hl-weg'); });
      if(o.treffer) o.treffer.hidden=true;
      if(leer) leer.hidden=true;
      return;
    }
    var sichtbar=new Set(), anzahl=0;
    Z.abschnitte.forEach(function(g){
      var ok=woerter.every(function(w){ return g.text.indexOf(w)>-1; });
      g.teile.forEach(function(t){ t.classList.toggle('hl-weg', !ok); });
      if(ok){ sichtbar.add(g.kap); if(g.kopf) sichtbar.add(g.kopf); anzahl++;
        g.teile.forEach(function(t){ markieren(t, woerter); }); }
    });
    Z.kapitel.forEach(function(k){ k.classList.toggle('hl-weg', !sichtbar.has(k)); });
    Z.eintraege.forEach(function(e){ e.a.classList.toggle('hl-weg', !sichtbar.has(e.el)); });
    if(o.treffer){ o.treffer.hidden=false;
      o.treffer.textContent= anzahl ? (anzahl===1 ? tr('1 Abschnitt gefunden') : tr('{n} Abschnitte gefunden').replace('{n}', anzahl)) : tr('Nichts gefunden'); }
    if(leer) leer.hidden=!!anzahl;
    oben();
  }

  function scrollTop(){ var s=Z.o.scroller; return s===window ? window.scrollY : s.scrollTop; }
  function oben(){ var s=Z.o.scroller; if(s===window) window.scrollTo(0,0); else s.scrollTop=0; }

  function aktiv(){
    if(!Z) return;
    var s=Z.o.scroller, basis=(s===window ? 0 : s.getBoundingClientRect().top)+90, best=null;
    Z.eintraege.forEach(function(e){ if(e.el.offsetParent!==null && e.el.getBoundingClientRect().top<=basis) best=e; });
    Z.eintraege.forEach(function(e){ e.a.classList.toggle('aktiv', e===best); });
  }

  function springe(id){
    if(!Z){ ziel=id; return; }
    if(Z.o.suche.value){ Z.o.suche.value=''; suchen(); }
    var el=id && Z.o.inhalt.querySelector('#'+CSS.escape(id));
    if(el) el.scrollIntoView({block:'start'}); else oben();
    aktiv();
  }

  function binden(){
    var o=Z.o, warte=null;
    o.suche.addEventListener('input', function(){ clearTimeout(warte); warte=setTimeout(suchen, 120); });
    o.suche.addEventListener('keydown', function(e){
      if(e.key==='Escape'){ o.suche.value=''; suchen(); }
      if(e.key==='Enter'){ var m=o.inhalt.querySelector('mark'); if(m) m.scrollIntoView({block:'center'}); }
    });
    if(o.leeren) o.leeren.addEventListener('click', function(){ o.suche.value=''; suchen(); o.suche.focus(); });
    // Links innerhalb der Anleitung und in der Gliederung: im eigenen Scrollbereich springen
    function klick(e){
      var a=e.target.closest('a[href^="#"]'); if(!a) return;
      var id=a.getAttribute('href').slice(1); if(!id) return;
      e.preventDefault(); springe(id);
      if(o.scroller===window && history.replaceState) history.replaceState(null,'','#'+id);
      if(o.nachSprung) o.nachSprung();
    }
    o.inhalt.addEventListener('click', klick);
    o.toc.addEventListener('click', klick);
    // Kaesten aus der Uebersicht
    o.inhalt.addEventListener('click', function(e){
      var b=e.target.closest('.ovbox'); if(!b) return;
      if(o.geheZu) o.geheZu(b.dataset.goto||''); else springe(gotoAnker(b.dataset.goto));
    });
    (o.scroller===window ? window : o.scroller).addEventListener('scroll', aktiv, {passive:true});
  }

  function laden(o){
    if(geladen) return geladen;
    var de=sprache()==='de';
    geladen=(de ? holen(DE) : holen(EN).catch(function(){ return holen(DE); }))
      .then(function(html){
        o.inhalt.innerHTML=html;
        Z=aufbauen(o); Z.o=o; binden();
        if(ziel){ var z=ziel; ziel=null; springe(z); } else aktiv();
      })
      .catch(function(err){
        geladen=null;
        var p=document.createElement('p'); p.className='hl-fehler';
        p.textContent=tr('Die Anleitung konnte nicht geladen werden')+' ('+String(err.message||err)+').';
        o.inhalt.innerHTML=''; o.inhalt.appendChild(p);
      });
    return geladen;
  }

  window.LoxHilfe={laden:laden, springe:springe, gotoAnker:gotoAnker};
})();
