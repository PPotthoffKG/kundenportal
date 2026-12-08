/* Kaufkasten-Monitoring (Reiter „Kaufkasten“): wer das hervorgehobene Angebot hält, Preise, Bestand,
   Vendor-Lieferfähigkeit und Handlungsbedarf je ASIN. Nur Anzeige, ändert nichts bei Amazon.
   Alles läuft im Container root; Elemente werden über data-kk gefunden, damit keine IDs mit dem Portal kollidieren. */
window.Kaufkasten = {
  render(root, D, opt = {}) {
    // D = { stand, vendor_stand, quelle, werte: [...], vortag: Map(asin -> Zeile) | null }
    // opt = { hinweis, verlauf: async (asin) => Zeilen, t: (sie, du) => Text }
    const t = opt.t || ((sie) => sie);
    const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const eur = (v) => (v == null ? "–" : Number(v).toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €");
    const num = (v) => (v == null ? "–" : Number(v).toLocaleString("de-DE"));
    const dat = (d) => (d ? new Date(d + "T12:00:00").toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" }) : "–");
    const n = (v) => (v == null ? null : Number(v));

    // ---------- Bewertung je Artikel ----------
    function bewerte(s, v) {
      const bestand = (s.seller_bestand || 0) > 0 && s.seller_status === "Aktiv";
      const x = { s, v, bestand };
      if (!s.in_seller) { x.amp = "grau"; x.kk = { c: "grau", t: "kein Seller-Angebot" }; }
      else if (s.kk_inhaber === "gw") { x.amp = "ok"; x.kk = { c: "ok", t: "GW-Shop" }; }
      else if (s.kk_inhaber === "amazon_vermutet") { x.amp = bestand ? "rot" : "grau"; x.kk = { c: bestand ? "rot" : "grau", t: "Amazon (abgeleitet)" }; }
      else if (s.kk_inhaber === "anderer") { x.amp = bestand ? "rot" : "grau"; x.kk = { c: bestand ? "rot" : "grau", t: "nicht GW" }; }
      else { x.amp = bestand ? "gelb" : "grau"; x.kk = { c: bestand ? "gelb" : "grau", t: "kein Kaufkasten" }; }
      const kk = n(s.kk_preis), sp = n(s.seller_preis);
      if (s.in_seller && bestand && kk != null && s.kk_inhaber !== "gw") {
        const ziel = Math.round((kk + (n(s.kk_versand) || 0) - 0.1 - (n(s.versand_eigen) || 0)) * 100) / 100;
        if (ziel > 0 && ziel >= sp * 0.7) x.emp = { t: `Preis auf ${eur(ziel)} setzen` };
        else x.emp = { t: n(s.versand_eigen) >= 5 ? "nicht erreichbar (5 € Versand)" : "Abstand zu groß, prüfen", blk: true };
      }
      const lf = s.amazon_lieferbar;
      x.lf = lf === "nein" ? { c: "rot", t: "nein" } : lf === "ja" ? { c: "ok", t: "ja" } : lf === "kein_bestand" ? { c: "gelb", t: "kein Bestand" } : { c: "grau", t: s.in_vendor ? "–" : "nicht im Vendor-Bericht" };
      if (v) {
        x.verloren = v.kk_inhaber === "gw" && s.kk_inhaber !== "gw" && bestand;
        x.nachgezogen = v.kk_preis != null && kk != null && kk < n(v.kk_preis) - 0.004 && s.kk_inhaber !== "gw";
      }
      return x;
    }
    const ALL = D.werte.map((s) => bewerte(s, D.vortag ? D.vortag.get(s.asin) : null));

    // ---------- Gerüst ----------
    root.classList.add("kk");
    root.innerHTML = (opt.hinweis ? `<p class="entwurf" role="note">${opt.hinweis}</p>` : "") + `
      <div class="kk-kopf"><span>Stand ${dat(D.stand)}${D.vendor_stand ? ` · Vendor-Daten Stand ${dat(D.vendor_stand)}` : ""}</span>${D.quelle === "manuell" ? '<span class="kk-marke">von Hand abgelesen</span>' : ""}</div>
      <div class="kk-zahlen" data-kk="zahlen"></div>
      <section><h2>Handlungsbedarf heute</h2><p class="kk-leise">Nur Anzeige. Preise ändert das Portal nicht.</p><div class="kk-todo" data-kk="todo"></div></section>
      <section><h2>Alle Artikel</h2><p class="kk-leise">Zeile anklicken zeigt den Verlauf.</p>
        <div class="kk-steuer"><div class="kk-reiter" data-kk="reiter" role="group" aria-label="Auswahl"></div><label><span class="sr">Suchen</span><input type="search" data-kk="q" placeholder="Artikel, SKU oder ASIN"></label></div>
        <div class="kk-tab"><table><thead data-kk="thead"></thead><tbody data-kk="tbody"></tbody></table></div></section>
      <div class="kk-fuss" data-kk="fuss"></div>`;
    const $ = (id) => root.querySelector(`[data-kk="${id}"]`);
    const st = { tab: "seller", q: "", sort: "prio", dir: 1, offen: null, mehr: {} };

    // ---------- Handlungsbedarf ----------
    const k27 = (x) => (x.s.gruppe === "Kalender 2027" ? 0 : 1);
    const nachUmsatz = (a, b) => k27(a) - k27(b) || (n(b.s.seller_umsatz_30t) || 0) - (n(a.s.seller_umsatz_30t) || 0) || (b.s.seller_bestand || 0) - (a.s.seller_bestand || 0);
    const A = ALL.filter((x) => x.emp && !x.emp.blk).sort(nachUmsatz);
    const A2 = ALL.filter((x) => x.emp && x.emp.blk).sort(nachUmsatz);
    const B = ALL.filter((x) => x.s.in_seller && x.s.amazon_lieferbar === "nein" && !x.bestand).sort((a, b) => (b.s.vendor_wartend || 0) - (a.s.vendor_wartend || 0));
    const C = ALL.filter((x) => x.verloren || x.nachgezogen);
    const V = ALL.filter((x) => !x.s.in_seller && x.s.amazon_lieferbar === "nein").sort((a, b) => (b.s.vendor_wartend || 0) - (a.s.vendor_wartend || 0));
    const handlung = A.length + B.length + C.length;

    const kkText = (s) => `${eur(s.kk_preis)}${n(s.kk_versand) ? " + " + eur(s.kk_versand) : ""}`;
    function todo() {
      const li = (x, meta, act, blk) => `<li><div><div class="kk-art">${esc(x.s.titel)}</div><div class="kk-meta">${meta}</div></div><div class="kk-act${blk ? " blk" : ""}">${act}</div></li>`;
      const grp = (id, titel, arr, f, leer) => {
        const k = st.mehr[id] ? arr.length : Math.min(arr.length, 8);
        return `<div><h3>${titel} <span class="kk-zahl">${arr.length}</span></h3>${arr.length ? `<ul>${arr.slice(0, k).map(f).join("")}</ul>${arr.length > k ? `<button type="button" class="text" data-kk-mehr="${id}">Alle ${arr.length} zeigen</button>` : ""}` : `<p class="kk-leise">${leer}</p>`}</div>`;
      };
      $("todo").innerHTML =
        grp("A", "Bestand da, Kaufkasten nicht bei uns", A, (x) => li(x, `SKU ${esc(x.s.sku)} · Bestand ${num(x.s.seller_bestand)} · unser Preis ${eur(x.s.seller_preis)} · Kaufkasten ${kkText(x.s)} (${x.kk.t})`, x.emp.t), "Überall, wo GW Bestand hat, liegt der Kaufkasten bei uns.") +
        grp("B", "Amazon nicht lieferfähig, Seller ohne Bestand", B, (x) => li(x, `SKU ${esc(x.s.sku)} · Vendor-Bestand ${num(x.s.vendor_bestand)} · wartende Kunden ${num(x.s.vendor_wartend)} · offene PO ${num(x.s.vendor_offen_po)}`, "Seller-Bestand einbuchen"), "Keine.") +
        grp("C", "Seit dem letzten Stand: Kaufkasten verloren oder Amazon günstiger", C, (x) => li(x, `SKU ${esc(x.s.sku)} · vorher ${eur(x.v.kk_preis)} (${x.v.kk_inhaber === "gw" ? "GW" : "nicht GW"}) · jetzt ${kkText(x.s)} (${x.kk.t})`, x.verloren ? "Kaufkasten verloren" : "Amazon hat nachgezogen"), D.vortag ? "Keine Veränderung zum letzten Stand." : "Vergleich ab dem zweiten Stand.") +
        grp("A2", "Mit jetziger Versandvorlage nicht erreichbar", A2, (x) => li(x, `SKU ${esc(x.s.sku)} · Bestand ${num(x.s.seller_bestand)} · unser Preis ${eur(x.s.seller_preis)} + ${eur(x.s.versand_eigen)} Versand · Kaufkasten ${kkText(x.s)}`, x.emp.t, true), "Keine.") +
        grp("V", "Nur Vendor: Amazon nicht lieferfähig", V, (x) => li(x, `ASIN ${esc(x.s.asin)} · Vendor-Bestand ${num(x.s.vendor_bestand)} · wartende Kunden ${num(x.s.vendor_wartend)} · offene PO ${num(x.s.vendor_offen_po)}`, "kein Seller-Angebot"), "Keine.");
      root.querySelectorAll("[data-kk-mehr]").forEach((b) => (b.onclick = () => { st.mehr[b.dataset.kkMehr] = 1; todo(); }));
    }

    // ---------- Kennzahlen ----------
    function zahlen() {
      const sel = ALL.filter((x) => x.s.in_seller && x.bestand), bei = sel.filter((x) => x.s.kk_inhaber === "gw").length;
      const s27 = sel.filter((x) => x.s.gruppe === "Kalender 2027"), b27 = s27.filter((x) => x.s.kk_inhaber === "gw").length;
      const nl = ALL.filter((x) => x.s.amazon_lieferbar === "nein"), nlOhne = nl.filter((x) => !x.bestand).length;
      $("zahlen").innerHTML = `
        <div><div class="kk-gross">${bei}<small> von ${sel.length}</small></div><div class="kk-was">Kaufkasten bei uns</div><div class="kk-leise">Seller-Angebote mit Bestand · Kalender 2027: ${b27} von ${s27.length}</div></div>
        <div><div class="kk-gross${handlung ? " warn" : ""}">${handlung}</div><div class="kk-was">Handlungsbedarf heute</div><div class="kk-leise">siehe Liste</div></div>
        <div><div class="kk-gross${nl.length ? " warn" : ""}">${nl.length}</div><div class="kk-was">Amazon nicht lieferfähig</div><div class="kk-leise">Vendor-Bestand ≤ wartende Kunden · davon ${nlOhne} ohne Seller-Bestand</div></div>`;
    }

    // ---------- Tabelle ----------
    const REITER = [["seller", "Seller"], ["k27", "Kalender 2027"], ["rot", "Nicht bei uns"], ["vendor", "Nur Vendor"]];
    const SPALTEN = [["prio", "Artikel", ""], ["kk", "Kaufkasten", ""], ["kkp", "Preis Kaufkasten", "r"], ["sp", "Unser Preis", "r"], ["sb", "Seller-Bestand", "r"], ["lf", "Amazon lieferfähig", ""], ["vb", "Vendor-Bestand / wartend", "r"], ["emp", "Empfehlung", ""]];
    const ORD = { rot: 0, gelb: 1, ok: 3, grau: 4 };
    const schl = (x, k) => ({ prio: [ORD[x.amp], k27(x), -(n(x.s.seller_umsatz_30t) || 0), x.s.titel || ""], kk: x.kk.t, kkp: n(x.s.kk_preis) ?? -1, sp: n(x.s.seller_preis) ?? -1, sb: x.s.seller_bestand ?? -1, lf: x.lf.t, vb: x.s.vendor_wartend ?? -1, emp: x.emp ? x.emp.t : "~" }[k]);
    const vgl = (a, b) => { const A = schl(a, st.sort), B = schl(b, st.sort);
      if (Array.isArray(A)) { for (let i = 0; i < A.length; i++) { if (A[i] < B[i]) return -st.dir; if (A[i] > B[i]) return st.dir; } return 0; }
      return (A < B ? -1 : A > B ? 1 : 0) * st.dir; };
    function tabelle() {
      $("reiter").innerHTML = REITER.map(([k, l]) => `<button type="button" data-kk-tab="${k}" aria-pressed="${st.tab === k}">${l}</button>`).join("");
      root.querySelectorAll("[data-kk-tab]").forEach((b) => (b.onclick = () => { st.tab = b.dataset.kkTab; st.offen = null; tabelle(); }));
      $("thead").innerHTML = "<tr>" + SPALTEN.map(([k, l, c]) => `<th class="${c}" scope="col"><button type="button" class="text" data-kk-sort="${k}">${l}${st.sort === k ? (st.dir > 0 ? " ▲" : " ▼") : ""}</button></th>`).join("") + "</tr>";
      root.querySelectorAll("[data-kk-sort]").forEach((b) => (b.onclick = () => { if (st.sort === b.dataset.kkSort) st.dir *= -1; else { st.sort = b.dataset.kkSort; st.dir = 1; } tabelle(); }));
      const q = st.q.toLowerCase();
      const rows = ALL.filter((x) => {
        if (st.tab === "seller" && !x.s.in_seller) return false;
        if (st.tab === "k27" && x.s.gruppe !== "Kalender 2027") return false;
        if (st.tab === "rot" && !(x.amp === "rot" || x.amp === "gelb")) return false;
        if (st.tab === "vendor" && (x.s.in_seller || !((x.s.vendor_bestand || 0) > 0 || (x.s.vendor_wartend || 0) > 0 || (x.s.vendor_offen_po || 0) > 0))) return false;
        return !q || `${x.s.titel} ${x.s.sku || ""} ${x.s.asin}`.toLowerCase().includes(q);
      }).sort(vgl);
      $("tbody").innerHTML = rows.map((x) => {
        const s = x.s;
        return `<tr class="kk-zeile" data-asin="${esc(s.asin)}" tabindex="0" aria-expanded="${st.offen === s.asin}">
          <td class="kk-titel"><span class="kk-amp kk-${x.amp}" aria-hidden="true"></span><span class="kk-t1">${esc(s.titel)}</span><div class="kk-t2">${s.sku ? "SKU " + esc(s.sku) + " · " : ""}ASIN ${esc(s.asin)}${s.in_seller && s.seller_status !== "Aktiv" ? " · " + esc(s.seller_status || "") : ""}</div></td>
          <td><span class="kk-pill kk-${x.kk.c}">${x.kk.t}</span></td>
          <td class="r">${eur(s.kk_preis)}${n(s.kk_versand) ? `<div class="kk-t2">+ ${eur(s.kk_versand)} Versand</div>` : ""}</td>
          <td class="r">${eur(s.seller_preis)}${n(s.versand_eigen) ? `<div class="kk-t2">+ ${eur(s.versand_eigen)} Versand</div>` : ""}</td>
          <td class="r">${num(s.seller_bestand)}</td>
          <td><span class="kk-pill kk-${x.lf.c}">${x.lf.t}</span></td>
          <td class="r">${s.in_vendor ? num(s.vendor_bestand) + " / " + num(s.vendor_wartend) : "–"}</td>
          <td>${x.emp ? `<span class="${x.emp.blk ? "kk-t2" : "kk-t1"}">${x.emp.t}</span>` : ""}</td></tr>` +
          (st.offen === s.asin ? `<tr class="kk-verlauf"><td colspan="8" data-kk="verlauf">Lade Verlauf …</td></tr>` : "");
      }).join("") || `<tr><td colspan="8" class="kk-leise">Keine Artikel.</td></tr>`;
      root.querySelectorAll("tr.kk-zeile").forEach((tr) => {
        const auf = () => { st.offen = st.offen === tr.dataset.asin ? null : tr.dataset.asin; tabelle(); };
        tr.onclick = auf; tr.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); auf(); } };
      });
      if (st.offen) verlauf(st.offen);
    }
    const INH = { gw: "GW-Shop", amazon_vermutet: "Amazon (abgel.)", anderer: "nicht GW", keiner: "keiner" };
    async function verlauf(asin) {
      let h = [];
      try { h = opt.verlauf ? await opt.verlauf(asin) : []; } catch { h = []; }
      const el = $("verlauf"); if (!el) return;
      el.innerHTML = `<table><thead><tr><th>Tag</th><th>Kaufkasten</th><th class="r">Preis Kaufkasten</th><th class="r">Unser Preis</th><th class="r">Seller-Bestand</th><th>Amazon lieferfähig</th><th class="r">Vendor-Bestand / wartend</th></tr></thead><tbody>${
        h.map((s) => `<tr><td>${dat(s.stand)}</td><td>${INH[s.kk_inhaber] || "–"}</td><td class="r">${eur(s.kk_preis)}</td><td class="r">${eur(s.seller_preis)}</td><td class="r">${num(s.seller_bestand)}</td><td>${{ ja: "ja", nein: "nein", kein_bestand: "kein Bestand" }[s.amazon_lieferbar] || "–"}</td><td class="r">${num(s.vendor_bestand)} / ${num(s.vendor_wartend)}</td></tr>`).join("")
      }</tbody></table>${h.length < 2 ? '<p class="kk-t2">Der Verlauf füllt sich mit jedem Stand.</p>' : ""}`;
    }

    $("fuss").innerHTML = `<p><b>Woher die Zahlen kommen.</b> Seller-Preis, Bestand und „Hervorgehobenes Angebot“ aus Seller Central, Seite Produkte verwalten. Vendor-Bestand, wartende Kunden (nicht erfüllte Kundenbestellungen) und offene PO-Mengen aus Vendor Central, Retail Analytics Lagerbestand; Amazon liefert diese Werte mit 2 bis 5 Tagen Verzug.</p>
      <p><b>Was abgeleitet ist.</b> Seller Central sagt nicht, wer den Kaufkasten hat. Passen Preis und Versand des hervorgehobenen Angebots genau zu unserem Angebot und haben wir Bestand, zählt es als GW. Sonst bei Artikeln, die auch im Vendor laufen, als Amazon. Das ist eine Vermutung, es kann auch ein anderer Händler sein. Fehlt ein Artikel im Vendor-Lagerbericht, steht dort nur „nicht GW“. „Amazon nicht lieferfähig“ heißt: Vendor-Bestand ist nicht größer als die wartenden Kundenbestellungen, dann zeigt Amazon meist ein spätes Lieferdatum.</p>
      <p><b>Empfehlung.</b> Zielpreis = Kaufkasten-Preis inklusive Versand minus 10 Cent minus unser Versand. Liegt das unter 70 % unseres Preises, steht dort keine Zahl.</p>`;

    $("q").oninput = (e) => { st.q = e.target.value; st.offen = null; tabelle(); };
    zahlen(); todo(); tabelle();
  },
};
