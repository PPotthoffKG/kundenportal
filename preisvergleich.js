/* Preisvergleich Amazon und Netz: interaktive Auswertung im Reiter „Preise“.
   Gebaut aus der Einzelseite khadi-preise (tools: bau_portal.py). Alles läuft im Container root;
   Elemente werden über data-pv gefunden, damit keine IDs mit dem Portal kollidieren. */
window.Preisvergleich = {
  render(root, D, opt = {}) {
    const MPN={DE:'Deutschland',FR:'Frankreich',IT:'Italien',ES:'Spanien',NL:'Niederlande',BE:'Belgien',PL:'Polen',UK:'Vereinigtes Königreich'};
    root.classList.add('pv');
    root.innerHTML = (opt.hinweis ? `<p class="entwurf" role="note">${opt.hinweis}</p>` : '') + '<section>\n  <div class="nr">01</div>\n  <h2>Warum der Preis im Netz den Preis auf Amazon <em>begrenzt</em></h2>\n  <div class="schritte">\n    <div class="schritt"><b>Amazon vergleicht mit anderen Shops</b><span>Amazon sucht dasselbe Produkt in Shops außerhalb von Amazon, auch in khadis eigenen Shops, und bildet daraus einen „wettbewerbsfähigen Preis“.</span></div>\n    <div class="schritt"><b>Darüber gibt es keinen Einkaufswagen</b><span>Liegt der Preis plus Versand auf Amazon darüber, kann das Angebot das hervorgehobene Angebot (Buy Box) verlieren. Es bleibt sichtbar, Kunden finden dann aber keinen direkten „In den Einkaufswagen“-Knopf mehr.</span></div>\n    <div class="schritt"><b>Jeder Shop setzt seinen eigenen Preis</b><span>Dasselbe Produkt kostet je nach Shop, Land und Aktion unterschiedlich viel. Amazon zieht davon nur einige Shops heran, nicht unbedingt den günstigsten, und rechnet deren Versand dazu.</span></div>\n    <div class="schritt"><b>Nicht jeder Shop zählt</b><span>Welche Shops Amazon heranzieht, veröffentlicht Amazon nicht. Den Wert selbst zeigt Seller Central je Angebot an. Hier steht er neben allen gefundenen Preisen.</span></div>\n  </div>\n  <p class="kasten" data-pv="kernbefund"></p>\n</section>\n\n<section>\n  <div class="nr">02</div>\n  <h2>Jedes Produkt im Einzelnen</h2>\n  <div class="steuer">\n    <label>Marktplatz <select data-pv="mp"></select></label>\n    <label>Produkt <select data-pv="pr"></select></label>\n    <label>Preise <span class="schalter" data-pv="steuer"><button data-v="brutto" aria-pressed="true">brutto</button><button data-v="netto" aria-pressed="false">netto</button></span></label>\n  </div>\n  <div class="kacheln" data-pv="kacheln"></div>\n  <div class="karte">\n    <span class="status" data-pv="status"></span>\n    <div class="erkl" data-pv="erkl"></div>\n    <svg class="chart" data-pv="chart" role="img" aria-label="Preise je Shop"></svg>\n    <div class="legende">\n      <span><i style="background:var(--pv-s1)"></i>Händler mit eigenem Shop</span>\n      <span><i style="background:var(--pv-s2)"></i>Anbieter auf anderen Marktplätzen</span>\n      <span><i style="background:var(--pv-s3)"></i>khadi-eigene Shops</span>\n      <span><i class="raute"></i>khadi auf Amazon</span>\n      <span><i class="strich"></i>Amazons wettbewerbsfähiger Preis</span>\n      <span><i style="background:var(--paper);border:1.5px solid var(--ink-soft)"></i>Normalpreis, wo der Shop gerade eine Aktion hat</span>\n    </div>\n  </div>\n  <h3 style="margin:32px 0 12px">Alle Fundstellen</h3>\n  <div class="tab-wrap"><table data-pv="fund"></table></div>\n  <p class="klein" data-pv="fund-fuss"></p>\n</section>\n\n<section>\n  <div class="nr">03</div>\n  <h2>Alle Produkte eines Marktplatzes</h2>\n  <p class="klein" style="margin-top:-6px">Zeile anklicken, um das Produkt oben zu öffnen. Sortiert nach Verkäufen auf Amazon in den letzten 30 Tagen.</p>\n  <div class="tab-wrap" style="max-height:70vh"><table data-pv="uebersicht"></table></div>\n</section>\n\n' + '<div class="quellen" data-pv="fuss"></div><div class="tip" data-pv="tip"></div>';
    const $=id=>root.querySelector('[data-pv="'+id+'"]');
    const P=D.produkte;
  let mp='DE', key=null, modus='brutto';
  const dt=new Date(D.stand+'T12:00:00').toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit',year:'numeric'});
  const wdt=new Date(D.wertstand+'T12:00:00').toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit',year:'numeric'});

  const cur=m=>D.waehrung[m]||'€';
  const n=(v,m)=>v==null?'–':(modus==='netto'?v/(1+D.ust[m]/100):v).toLocaleString('de-DE',{minimumFractionDigits:2,maximumFractionDigits:2})+' '+cur(m);
  const raw=(v,m)=>v==null?null:(modus==='netto'?v/(1+D.ust[m]/100):v);
  const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

  $('kernbefund').innerHTML=D.kernbefund||'';
  $('kernbefund').hidden=!D.kernbefund;
  // Auswahl
  $('mp').innerHTML=Object.keys(MPN).map(k=>`<option value="${k}">${MPN[k]}</option>`).join('');
  function produkteFuellen(){
    const L=[...P].sort((a,b)=>(b.rang[mp]||0)-(a.rang[mp]||0));
    $('pr').innerHTML=L.map(p=>`<option value="${p.key}">${esc(p.name)}</option>`).join('');
    if(!key||!L.some(p=>p.key===key)) key=L[0].key;
    $('pr').value=key;
  }
  $('mp').onchange=()=>{mp=$('mp').value;produkteFuellen();zeigen();};
  $('pr').onchange=()=>{key=$('pr').value;zeigen();};
  $('steuer').querySelectorAll('button').forEach(b=>b.onclick=()=>{modus=b.dataset.v;$('steuer').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));zeigen();});

  function lage(m){
    const k=m.amazon&&m.amazon.preis, w=m.wert;
    if(w==null){const A=m.amazon||{}; if(A.buybox==='khadi') return ['ok',`Amazon zeigt keinen Vergleichspreis – khadi hat die Buy Box zu ${n(A.bbpreis||A.preis,mp)}`]; return ['neutral','Für dieses Angebot liegt kein wettbewerbsfähiger Preis vor'];}
    if(k==null) return ['neutral','khadi war am Stichtag auf Amazon nicht sichtbar im Angebot'];
    if(k<=w+0.005) return ['ok','khadi liegt auf Amazon auf oder unter Amazons wettbewerbsfähigem Preis'];
    return ['warn','khadi liegt auf Amazon über Amazons wettbewerbsfähigem Preis'];
  }

  function zeigen(){
    const p=P.find(x=>x.key===key), m=p.m[mp], S=m.shops, A=m.amazon||{};
    const ext=S.filter(s=>s.typ!=='khadi.de');
    const pr=ext.map(s=>s.preis);
    const lo=pr.length?Math.min(...pr):null, hi=pr.length?Math.max(...pr):null;
    const uvp=S.find(s=>s.typ==='khadi.de'&&!/deutscher/.test(s.shop))||S.find(s=>s.typ==='khadi.de');
    const kacheln=[
      ['Fundstellen im Netz', String(ext.length), ext.length?'Shops außer khadis eigenen':'keine gefunden'],
      ['Preisspanne im Netz', lo==null?'–':n(lo,mp), hi==null||hi===lo?'':'bis '+n(hi,mp)+(lo?' · '+Math.round((hi/lo-1)*100)+' % Abstand':'')],
      ['khadi auf Amazon', n(A.preis,mp), A.preis==null?'kein khadi-Angebot sichtbar':(A.streich?'mit Streichpreis '+n(A.streich,mp):'ohne Streichpreis')+(A.buybox==='khadi'?' · hat die Buy Box':(A.buybox==='keine Buy Box'?' · keine Buy Box angezeigt':(A.buybox==='Amazon'?' · Buy Box bei Amazon':(A.buybox?' · Buy Box bei anderem Verkäufer':''))))],
      ['Amazons wettbewerbsfähiger Preis', n(m.wert,mp), m.wert==null?'Amazon zeigt keinen an':'laut Seller Central, Stand '+wdt]
    ];
    $('kacheln').innerHTML=kacheln.map(k=>`<div class="kachel"><div class="l">${k[0]}</div><div class="w">${k[1]}</div><div class="u">${esc(k[2])}</div></div>`).join('');
    const [cls,txt]=lage(m); $('status').className='status '+cls; $('status').textContent=txt;

    // Erklärung
    const satz=[];
    if(ext.length) satz.push(`Im Netz haben wir ${ext.length} ${ext.length===1?'Angebot':'Angebote'} von ${new Set(ext.map(s=>s.shop)).size} Shops gefunden${lo!==hi?`, von ${n(lo,mp)} bis ${n(hi,mp)}`:` zu ${n(lo,mp)}`}.`+(uvp?` Auf ${uvp.shop.replace(' (deutscher Shop)','')}${/deutscher/.test(uvp.shop)?', dem deutschen Shop,':''} kostet das Produkt ${n(uvp.preis,mp)}${uvp.versand!=null?' plus '+n(uvp.versand,mp)+' Versand':''}.`:''));
    else satz.push('Außerhalb von Amazon haben wir für diesen Marktplatz keinen Shop mit genau diesem Produkt gefunden.'+(uvp?` Auf ${uvp.shop.replace(' (deutscher Shop)','')} kostet es ${n(uvp.preis,mp)}.`:''));
    const akt=ext.filter(s=>s.aktion);
    if(akt.length) satz.push(`${akt.length} davon ${akt.length===1?'ist ein Aktionspreis':'sind Aktionspreise'}${akt.some(s=>s.normal)?'; der Normalpreis steht in der Tabelle':''}.`);
    if(m.wert!=null){
      const hk=m.herkunft||[];
      let t=`Amazon nannte am ${wdt} als wettbewerbsfähigen Preis ${n(m.wert,mp)}.`;
      if(hk.length){const tx=[...new Set(hk.map(h=>h.versand?`${h.shop} (${n(h.preis,mp)} plus ${n(h.versand,mp)} Versand)`:`${h.shop} (${n(h.preis,mp)}${h.shop==='Müller'?', ohne Versand, vermutlich weil die Abholung in der Filiale nichts kostet':''})`))]; t+=` Genau diesen Betrag ergibt ${tx.join(' sowie ')}.`;}
      else t+=' Keiner der gefundenen Shops ergibt genau diesen Betrag, weder mit noch ohne Versand. Woraus Amazon ihn bildet, zeigt Amazon nicht.';
      const drunter=ext.filter(s=>s.preis<m.wert-0.005);
      if(drunter.length) t+=` ${drunter.length} ${drunter.length===1?'Angebot liegt':'Angebote liegen'} ohne Versand darunter, ohne dass Amazons Wert ${drunter.length===1?'ihm':'ihnen'} folgt.`;
      satz.push(t);
      if(A.preis!=null){
        const d=m.wert-A.preis;
        satz.push(d>=-0.005?`khadi verkauft auf Amazon zu ${n(A.preis,mp)}, ${d>0.005?`also ${n(d,mp)} darunter. Bis zu Amazons Wert greift der Deckel durch das Netz nicht, solange sich der Wert nicht ändert.`:'also genau auf diesem Wert. Jeder Cent mehr kann die Buy Box kosten.'}`:`khadi verkauft auf Amazon zu ${n(A.preis,mp)}, also ${n(-d,mp)} über diesem Wert. Damit kann das Angebot die Buy Box verlieren.`);
      }
    } else {
      satz.push(`Amazon zeigt für dieses Angebot in Seller Central keinen wettbewerbsfähigen Preis an. Dann prüft Amazon den Preis nicht gegen andere Shops, und ein Deckel durch das Netz greift nicht.${(m.amazon||{}).buybox==='khadi'?' Deshalb kann khadi die Buy Box auch zu einem Preis halten, der über den Preisen der gefundenen Shops liegt, solange kein anderer Verkäufer auf Amazon günstiger ist.':''} Nach eigener Beschreibung vergleicht Amazon den Preis dann noch mit den jüngsten Preisen auf Amazon; stärkere Erhöhungen können also trotzdem die Buy Box kosten. Warum Amazon hier keinen Wert bildet, obwohl es Shops gibt, legt Amazon nicht offen.`);
    }
    if(A.buybox && A.buybox!=='khadi' && A.buybox!=='keine Buy Box') satz.push(A.buybox==='Amazon'?`Die Buy Box lag am Stichtag bei Amazon selbst, zu ${n(A.bbpreis,mp)}.`:`Die Buy Box lag am Stichtag bei einem anderen Verkäufer auf Amazon, zu ${n(A.bbpreis,mp)}.`);
    if(A.buybox==='keine Buy Box') satz.push('Auf der Amazon-Seite wurde am Stichtag keine Buy Box angezeigt.');
    $('erkl').innerHTML=satz.map(s=>`<p>${s}</p>`).join('');

    chart(p,m); tabelle(m); uebersicht();
  }

  function chart(p,m){
    const svg=$('chart'), W=1000, rowH=30, S=m.shops, A=m.amazon||{};
    const punkte=S.map(s=>({label:s.shop,v:s.preis,typ:s.typ,s}));
    if(A.preis!=null) punkte.push({label:'khadi auf Amazon',v:A.preis,typ:'amazon'});
    const werte=punkte.map(x=>x.v).concat(m.wert!=null?[m.wert]:[]);
    if(!werte.length){svg.setAttribute('viewBox','0 0 1000 60');svg.innerHTML='<text x="0" y="30" fill="currentColor">Keine Preise gefunden.</text>';return;}
    let lo=Math.min(...werte), hi=Math.max(...werte); const pad=Math.max((hi-lo)*0.08, hi*0.04); lo=Math.max(0,lo-pad); hi=hi+pad;
    const L=210, R=W-30, top=34;
    const sorted=[...punkte].sort((a,b)=>a.v-b.v);
    const H=top+sorted.length*rowH+34;
    svg.setAttribute('viewBox',`0 0 ${W} ${H}`);
    const x=v=>L+(raw(v,mp)-raw(lo,mp))/(raw(hi,mp)-raw(lo,mp))*(R-L);
    const col={Händler:'var(--pv-s1)',Marktplatz:'var(--pv-s2)','khadi.de':'var(--pv-s3)'};
    let g='';
    // Zonen: bis Amazons Wert Buy Box möglich, darüber nicht
    if(m.wert!=null){const xw=x(m.wert); g+=`<rect x="${L}" y="${top-8}" width="${Math.max(0,xw-L)}" height="${H-26-top+8}" fill="var(--pv-ok-bg)"/><rect x="${xw}" y="${top-8}" width="${Math.max(0,R-xw)}" height="${H-26-top+8}" fill="var(--pv-warn-bg)"/><text x="${L+6}" y="${H-32}" font-size="12" fill="#22372d">Buy Box möglich</text><text x="${R-6}" y="${H-32}" text-anchor="end" font-size="12" fill="#9a3b22">keine Buy Box</text>`;}
    // Achse
    const span=hi-lo, step=[0.5,1,2,5,10,20,50,100].find(s=>span/s<=6)||200; const t0=Math.ceil(lo/step)*step; for(let v=t0;v<=hi+1e-9;v+=step){const xx=x(v); g+=`<line x1="${xx}" x2="${xx}" y1="${top-8}" y2="${H-26}" stroke="var(--rule)"/><text x="${xx}" y="${H-8}" text-anchor="middle" font-size="12" fill="var(--ink-soft)">${n(v,mp)}</text>`;}
    // Amazons Wert
    if(m.wert!=null){const xx=x(m.wert); g+=`<line x1="${xx}" x2="${xx}" y1="${top-14}" y2="${H-26}" stroke="var(--ink)" stroke-width="2" stroke-dasharray="5 4"/><text x="${xx}" y="${top-18}" text-anchor="middle" font-size="12.5" font-weight="600" fill="var(--ink)">Amazons Wert ${n(m.wert,mp)}</text>`;}
    sorted.forEach((pt,i)=>{
      const y=top+i*rowH+rowH/2, xx=x(pt.v);
      g+=`<text x="${L-12}" y="${y+4}" text-anchor="end" font-size="13" fill="var(--ink)">${esc(pt.label.length>28?pt.label.slice(0,27)+'…':pt.label)}</text>`;
      g+=`<line x1="${L}" x2="${xx}" y1="${y}" y2="${y}" stroke="var(--rule)" stroke-width="2"/>`;
      if(pt.s&&pt.s.normal){const xn=x(pt.s.normal); g+=`<line x1="${xx}" x2="${xn}" y1="${y}" y2="${y}" stroke="var(--ink-soft)" stroke-width="1.5" stroke-dasharray="2 3"/><circle cx="${xn}" cy="${y}" r="4" fill="var(--paper)" stroke="var(--ink-soft)" stroke-width="1.5"/>`;}
      const tipTxt=esc(pt.label)+': '+n(pt.v,mp)+(pt.s&&pt.s.normal?' (Aktion, sonst '+n(pt.s.normal,mp)+')':'')+(pt.s&&pt.s.versand!=null?' · Versand '+n(pt.s.versand,mp):'');
      if(pt.typ==='amazon') g+=`<rect x="${xx-6}" y="${y-6}" width="12" height="12" transform="rotate(45 ${xx} ${y})" fill="var(--ink)" stroke="var(--paper)" stroke-width="2" data-tip="${tipTxt}"/>`;
      else g+=`<circle cx="${xx}" cy="${y}" r="6" fill="${col[pt.typ]}" stroke="var(--paper)" stroke-width="2" data-tip="${tipTxt}"/>`;
      g+=`<rect x="${L}" y="${y-rowH/2}" width="${R-L}" height="${rowH}" fill="transparent" data-tip="${tipTxt}"/>`;
    });
    svg.innerHTML='<title>Preise je Shop</title>'+g;
    const tip=$('tip');
    svg.querySelectorAll('[data-tip]').forEach(el=>{
      el.addEventListener('mousemove',e=>{tip.textContent=el.dataset.tip;tip.style.opacity=1;tip.style.left=(e.clientX+14)+'px';tip.style.top=(e.clientY+14)+'px';});
      el.addEventListener('mouseleave',()=>tip.style.opacity=0);
    });
  }

  function tabelle(m){
    const S=m.shops, A=m.amazon||{};
    const rows=S.map(s=>`<tr><td class="l">${s.url?`<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.shop)}</a>`:esc(s.shop)}</td><td class="l">${s.typ==='Marktplatz'?'anderer Marktplatz':s.typ}</td><td>${n(s.preis,mp)} ${s.aktion?'<span class="pill akt">Aktion</span>':''}</td><td>${s.normal?n(s.normal,mp):''}</td><td>${s.versand==null?'–':n(s.versand,mp)}</td><td>${s.versand==null?'–':n(s.preis+s.versand,mp)}</td><td>${s.gratisab?n(s.gratisab,mp):'–'}</td><td class="l">${s.lieferbar==='ja'?'ja':(s.lieferbar==='nein'?'nein':'unbekannt')}</td></tr>`);
    if(A.preis!=null) rows.push(`<tr><td class="l"><b>khadi auf Amazon</b></td><td class="l">Amazon</td><td>${n(A.preis,mp)} ${A.streich?'<span class="pill akt">Streichpreis</span>':''}</td><td></td><td>${n(0,mp)}</td><td>${n(A.preis,mp)}</td><td>–</td><td class="l">ja</td></tr>`);
    if(m.wert!=null) rows.push(`<tr><td class="l"><b>Amazons wettbewerbsfähiger Preis</b></td><td class="l">Seller Central</td><td>${n(m.wert,mp)}</td><td></td><td></td><td></td><td></td><td class="l">Stand ${wdt}</td></tr>`);
    $('fund').innerHTML=`<thead><tr><th class="l">Shop</th><th class="l">Art</th><th>Preis</th><th>Normalpreis</th><th>Versand</th><th>Preis mit Versand</th><th>Versandfrei ab</th><th class="l">Lieferbar</th></tr></thead><tbody>${rows.join('')||'<tr><td class="l" colspan="8">Keine Fundstellen.</td></tr>'}</tbody>`;
    $('fund-fuss').textContent=`Preise ${modus==='brutto'?'brutto, inklusive Umsatzsteuer, so wie Kunden sie sehen':'netto, ohne '+D.ust[mp]+' % Umsatzsteuer'}, in ${cur(mp)==='€'?'Euro':(cur(mp)==='£'?'Pfund':'Złoty')}. Versand für die kleinste Bestellung; „–“ heißt: auf der Seite nicht angegeben.`;
  }

  function uebersicht(){
    const L=[...P].sort((a,b)=>(b.rang[mp]||0)-(a.rang[mp]||0));
    const rows=L.map(p=>{const m=p.m[mp], A=m.amazon||{}; const ext=m.shops.filter(s=>s.typ!=='khadi.de'); const pr=ext.map(s=>s.preis); const lo=pr.length?Math.min(...pr):null, hi=pr.length?Math.max(...pr):null; const [cls,txt]=lage(m);
      const kurz={ok:'darunter',warn:'darüber',neutral:'–'}[cls];
      return `<tr class="klick${p.key===key?' aktiv':''}" data-k="${p.key}"><td class="l">${esc(p.name)}</td><td>${ext.length}</td><td>${n(lo,mp)}</td><td>${n(hi,mp)}</td><td>${lo&&hi&&hi>lo?Math.round((hi/lo-1)*100)+' %':'–'}</td><td>${n(A.preis,mp)}</td><td>${n(m.wert,mp)}</td><td class="l">${m.wert==null?'kein Wert':(A.preis==null?'–':'khadi '+kurz)}</td></tr>`;});
    $('uebersicht').innerHTML=`<thead><tr><th class="l">Produkt</th><th>Shops</th><th>Günstigster</th><th>Teuerster</th><th>Spanne</th><th>khadi auf Amazon</th><th>Amazons Wert</th><th class="l">Lage</th></tr></thead><tbody>${rows.join('')}</tbody>`;
    $('uebersicht').querySelectorAll('tr.klick').forEach(tr=>tr.onclick=()=>{key=tr.dataset.k;$('pr').value=key;zeigen();$('kacheln').scrollIntoView({behavior:'smooth',block:'start'});});
  }

  $('fuss').innerHTML=`<p><b>Wie die Zahlen entstanden sind.</b> Händlerpreise: Shopseiten je Land, geprüft am ${dt}, nach Ende der Black-Friday-Aktionen; wo eine Shopseite nicht lesbar war, ein Preisvergleich. Gezeigt wird je Shop das günstigste Angebot für genau dieses Produkt in derselben Größe; Sets, andere Größen und anonyme Preisvergleichs-Treffer sind nicht enthalten. Amazon-Preise: Produktseiten am selben Tag. Preise auf khadi.it und khadi.fr: Produktseiten am 03.12. Amazons wettbewerbsfähiger Preis: Seller Central, Inventarseite, Stand ${wdt}.</p>
  <p>Amazon beschreibt den wettbewerbsfähigen Preis als niedrigsten Preis bei anderen seriösen Händlern außerhalb von Amazon und vergleicht ihn mit dem eigenen Preis plus Versand: <a href="https://developer-docs.amazon.com/sp-api/docs/pricing-faq" target="_blank" rel="noopener">Amazon, Product Pricing FAQ</a> · <a href="https://sell.amazon.com/blog/buy-box-featured-offer" target="_blank" rel="noopener">Amazon, Featured Offer</a>.</p>
  <p>Erstellt von PPotthoff für khadi. Die Preise ändern sich laufend; diese Seite zeigt einen Stichtag.</p>`;

  
    produkteFuellen(); zeigen();
  }
};
