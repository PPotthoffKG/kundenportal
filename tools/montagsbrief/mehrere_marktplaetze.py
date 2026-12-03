"""Montagsbrief, Monatsauswertung oder Anlass für Kunden mit mehreren Marktplätzen und Währungen.

Baut aus den Rohdaten der Geschäftsberichte (Tageswerte je Marktplatz, Werte je Artikel je Zeitraum) die Daten
für wochenstand_portal.py und die Kennzahlen für den Vergleich im Portal.

Aufruf:
  python3 mehrere_marktplaetze.py <konfig.json> <rohordner> <zeitraum-id> <ausgabe-daten.json> <ausgabe-kennzahlen.json>

zeitraum-id: M2026-10 (Monat), W2026-47 (Kalenderwoche) oder A:<name>:<von>:<bis>[:<vj_von>:<vj_bis>] (Anlass).

konfig.json (liegt beim Kunden, nicht im Repo):
  {"konto": "...", "marktplaetze": [{"kurz": "de", "name": "Deutschland", "waehrung": "EUR", "zeichen": "€", "ust": 19, "vorjahr": true}, ...],
   "kurse": {"GBP": {"2026-10": 0.8712, ...}, ...},            # EZB-Monatsdurchschnitt: 1 € = x Fremdwährung
   "linien": {"Linienname": ["ASIN", ...]},                    # optional, Artikel je Linie
   "quelle": "...",                                              # optional, eigener Quellsatz
   "werbung": "werbung/werbung_portal.json"}                     # optional, relativ zur Konfiguration:
       {"laender": {kurz: {"waehrung", "zeichen", "T": {datum: [kosten, werbeumsatz]}, "M": {monat: [kosten, werbeumsatz]}}},
        "ohne_kampagnen": [kurz, ...], "quelle": "..."}  – Werte wie in der Werbekonsole abgelesen
Rohordner: je Marktplatz <kurz>.json mit "tage" [[datum, umsatz, umsatz_b2b, einheiten, bestellposten, seitenaufrufe,
  sitzungen, buybox, erstattet], ...] und "perioden" {id: [[eltern, kind, sitzungen, seitenaufrufe, buybox, einheiten, umsatz, bestellposten], ...]}, "titel" {asin: titel}.

Regeln: Umsätze aus den Geschäftsberichten sind brutto; netto = brutto / (1 + USt des Marktplatzlandes).
Umrechnung in Euro nur mit dem Kurs aus der Konfiguration; fehlt ein Kurs, bleibt der Euro-Wert leer (Lücke), geschätzt wird nichts.
"""
import json, os, sys, datetime as dt

KONF, ROH, ZR, AUS_D, AUS_K = sys.argv[1:6]
K = json.load(open(KONF, encoding="utf-8"))
MP = K["marktplaetze"]
DATEN = {m["kurz"]: json.load(open(os.path.join(ROH, m["kurz"] + ".json"), encoding="utf-8"))
         for m in MP if os.path.exists(os.path.join(ROH, m["kurz"] + ".json"))}
MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"]
D = dt.date


# ---------------------------------------------------------------- Zeiträume
def monat_grenzen(j, m):
    a = D(j, m, 1)
    return a, D(j + (m == 12), m % 12 + 1, 1) - dt.timedelta(1)


def zeitraeume(zr):
    """-> art, titel, (von, bis), vorperiode (von, bis, id) oder None, vorjahr (von, bis, id), wort_vp, kurs_monat"""
    if zr.startswith("M"):
        j, m = int(zr[1:5]), int(zr[6:8])
        a, b = monat_grenzen(j, m)
        pj, pm = (j, m - 1) if m > 1 else (j - 1, 12)
        return ("monatsauswertung", f"{MONATE[m - 1]} {j}", (a, b), (*monat_grenzen(pj, pm), f"M{pj}-{pm:02d}"),
                (*monat_grenzen(j - 1, m), f"M{j - 1}-{m:02d}"), "Vormonat", f"{j}-{m:02d}")
    if zr.startswith("W"):
        j, w = int(zr[1:5]), int(zr[6:8])
        a = D.fromisocalendar(j, w, 1); b = a + dt.timedelta(6)
        va = a - dt.timedelta(7); vj = D.fromisocalendar(j - 1, w, 1)
        vw = va.isocalendar()
        do = a + dt.timedelta(3)
        return ("wochenstand", f"KW {w} {j}", (a, b), (va, va + dt.timedelta(6), f"W{vw[0]}-{vw[1]:02d}"),
                (vj, vj + dt.timedelta(6), f"W{j - 1}-{w:02d}"), "Vorwoche", f"{do.year}-{do.month:02d}")
    _, name, von, bis, *vj = zr.split(":")
    a, b = D.fromisoformat(von), D.fromisoformat(bis)
    vjt = (D.fromisoformat(vj[0]), D.fromisoformat(vj[1]), None) if vj else None
    return ("anlass", name, (a, b), None, vjt, None, f"{a.year}-{a.month:02d}")


ART, TITEL, (VON, BIS), VP, VJ, WORT_VP, KURS_MONAT = zeitraeume(ZR)


# ---------------------------------------------------------------- Werte
def summe(kurz, von, bis):
    """Summen aus den Tageswerten; None, wenn ein Tag im Zeitraum fehlt."""
    t = {r[0]: r for r in DATEN[kurz]["tage"]}
    tage = [(von + dt.timedelta(i)).isoformat() for i in range((bis - von).days + 1)]
    if any(x not in t for x in tage):
        return None
    z = [t[x] for x in tage]
    return {"brutto": sum(r[1] for r in z), "einheiten": sum(r[3] for r in z), "bestellungen": sum(r[4] for r in z),
            "aufrufe": sum(r[5] for r in z), "besuche": sum(r[6] for r in z), "erstattet": sum(r[8] for r in z)}


def kurs(m, monat):
    if m["waehrung"] == "EUR":
        return 1.0
    return (K.get("kurse", {}).get(m["waehrung"]) or {}).get(monat)


def mit_netto(m, s, monat):
    if s is None:
        return None
    s = dict(s)
    s["netto"] = s["brutto"] / (1 + m["ust"] / 100)
    k = kurs(m, monat)
    s["netto_eur"] = s["netto"] / k if k else None
    s["conv"] = s["einheiten"] / s["besuche"] * 100 if s["besuche"] else None
    return s


def monat_von(d):
    return f"{d.year}-{d.month:02d}"


def kurs_monat_fuer(von, bis):
    do = von + dt.timedelta(3) if (bis - von).days == 6 else von
    return monat_von(do)


WERTE = {}
for m in MP:
    k = m["kurz"]
    if k not in DATEN:
        continue
    WERTE[k] = {"jetzt": mit_netto(m, summe(k, VON, BIS), KURS_MONAT),
                "vp": mit_netto(m, summe(k, VP[0], VP[1]), kurs_monat_fuer(VP[0], VP[1])) if VP else None,
                "vj": mit_netto(m, summe(k, VJ[0], VJ[1]), kurs_monat_fuer(VJ[0], VJ[1])) if VJ and m.get("vorjahr", True) else None}
AKTIV = [m for m in MP if m["kurz"] in WERTE and WERTE[m["kurz"]]["jetzt"] and WERTE[m["kurz"]]["jetzt"]["brutto"] > 0]

WB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(KONF)), K["werbung"]), encoding="utf-8")) if K.get("werbung") else None


def _summe(werte):
    """Kosten immer; Umsatz aus Werbung nur, wenn er für jeden Tag/Monat vorliegt."""
    return {"kosten": sum(w[0] for w in werte),
            "umsatz": None if any(w[1] is None for w in werte) else sum(w[1] for w in werte)}


def werbung(kurz, von, bis):
    """Werbekosten und Werbeumsatz im Zeitraum: aus Tageswerten, sonst aus ganzen Monaten; None, wenn nicht vollständig vorhanden."""
    if not WB or kurz not in WB["laender"]:
        return None
    L = WB["laender"][kurz]
    tage = [(von + dt.timedelta(i)).isoformat() for i in range((bis - von).days + 1)]
    if all(t in L["T"] for t in tage):
        return _summe([L["T"][t] for t in tage])
    if von.day == 1 and (bis + dt.timedelta(1)).day == 1:
        ms, d = [], von
        while d <= bis:
            ms.append(monat_von(d)); d = monat_grenzen(d.year, d.month)[1] + dt.timedelta(1)
        if all(m in L["M"] for m in ms):
            return _summe([L["M"][m] for m in ms])
    return None


# ---------------------------------------------------------------- Format
def f(x, n=0):
    if x is None:
        return "–"
    s = f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def geld(x, z="€", n=None):
    if x is None:
        return "–"
    n = (0 if abs(x) >= 100 or x == 0 else 2) if n is None else n
    return f"{f(x, n)} {z}"


def proz(a, b):
    if a is None or b in (None, 0):
        return None
    return (a - b) / abs(b) * 100


def vz(p):
    return "–" if p is None else ("+" if p >= 0 else "−") + f(abs(p), 1) + " %"


def summe_gruppe(ms, wann, feld):
    xs = [WERTE[m["kurz"]][wann] for m in ms]
    if any(x is None or x.get(feld) is None for x in xs):
        return None
    return sum(x[feld] for x in xs)


# Regionen: Europa (Standard) und Nordamerika (USA, Kanada) als eigener Teil im selben Bericht
NA = [m for m in AKTIV if m.get("region") == "Nordamerika"]
ALLE = [m for m in AKTIV if m not in NA]   # "alle Länder" = alle Länder in Europa
EURO = [m for m in ALLE if m["waehrung"] == "EUR"]
EURO_VJ = [m for m in EURO if m.get("vorjahr", True)]


# ---------------------------------------------------------------- Kennzahlen (Seite 1 und Vergleich)
kz, vergleich_kz = [], []


def vergl_text(jetzt, vp, vj, z="€"):
    teile = []
    if vp is not None:
        teile.append(f"{WORT_VP} {geld(vp, z) if z else f(vp)} ({vz(proz(jetzt, vp))})")
    if vj is not None:
        teile.append(f"Vorjahr {geld(vj, z) if z else f(vj)} ({vz(proz(jetzt, vj))})")
    return " · ".join(teile)


eu_n = summe_gruppe(EURO, "jetzt", "netto")
eu_vp = summe_gruppe(EURO, "vp", "netto") if VP else None
eu_vj_now = summe_gruppe(EURO_VJ, "jetzt", "netto")
eu_vj = summe_gruppe(EURO_VJ, "vj", "netto") if VJ else None
if not eu_vj:
    eu_vj = None   # kein Vorjahr in den Daten (Seller Central zeigt nur zwei Jahre)
kz.append({"bereich": "Verkauf", "name": "Umsatz Euro-Länder (netto)", "wert": geld(eu_n), "leit": True,
           "vergleich": " · ".join(x for x in [f"{WORT_VP} {geld(eu_vp)} ({vz(proz(eu_n, eu_vp))})" if eu_vp is not None else "",
                                              f"Vorjahr {geld(eu_vj)} ({vz(proz(eu_vj_now, eu_vj))}"
                                              + (f", ohne {', '.join(m['name'] for m in EURO if m not in EURO_VJ)}" if EURO_VJ != EURO else "") + ")"
                                              if eu_vj is not None else ""] if x)})
vergleich_kz.append({"gruppe": "Gesamt", "name": "Umsatz Euro-Länder (netto)", "wert": round(eu_n, 2) if eu_n is not None else None, "einheit": "€"})

ges = summe_gruppe(ALLE, "jetzt", "netto_eur")
kz.append({"bereich": "Verkauf", "name": "Umsatz Europa (netto, in Euro umgerechnet)", "wert": geld(ges),
           "vergleich": "Länder in anderer Währung mit dem EZB-Monatsdurchschnitt umgerechnet" if ges is not None
           else "Für mindestens ein Land fehlt der Umrechnungskurs"})
vergleich_kz.append({"gruppe": "Gesamt", "name": "Umsatz Europa (netto, in Euro)", "wert": round(ges, 2) if ges is not None else None, "einheit": "€"})

for feld, name in (("einheiten", "Verkaufte Packungen"), ("bestellungen", "Bestellungen"), ("besuche", "Besuche")):
    j = summe_gruppe(ALLE, "jetzt", feld)
    p = summe_gruppe(ALLE, "vp", feld) if VP else None
    vj_alle = [m for m in ALLE if m.get("vorjahr", True)]
    v = summe_gruppe(vj_alle, "vj", feld) if VJ else None
    teil = vergl_text(j, p, None, None)
    if v:
        jn = summe_gruppe(vj_alle, "jetzt", feld)
        teil = " · ".join(x for x in [teil, f"Vorjahr {f(v)} ({vz(proz(jn, v))}" + (f", ohne {', '.join(m['name'] for m in ALLE if m not in vj_alle)}" if vj_alle != ALLE else "") + ")"] if x)
    kz.append({"bereich": "Verkauf", "name": f"{name} Europa", "wert": f(j), "vergleich": teil})
    vergleich_kz.append({"gruppe": "Gesamt", "name": {"einheiten": "Verkaufte Packungen", "bestellungen": "Bestellungen", "besuche": "Besuche"}[feld],
                         "wert": j, "einheit": ""})
ej, eb = summe_gruppe(ALLE, "jetzt", "einheiten"), summe_gruppe(ALLE, "jetzt", "besuche")
if ej is not None and eb:
    kz.append({"bereich": "Verkauf", "name": "Verkaufte Packungen je 100 Besuche Europa", "wert": f(ej / eb * 100, 1)})
    vergleich_kz.append({"gruppe": "Gesamt", "name": "Packungen je 100 Besuche", "wert": round(ej / eb * 100, 2), "einheit": ""})

for m in ALLE + NA:
    w = WERTE[m["kurz"]]
    j = w["jetzt"]
    for name, wert, ein in (("Umsatz netto", j["netto"], m["zeichen"]), ("Umsatz netto in Euro", j["netto_eur"], "€"),
                            ("Verkaufte Packungen", j["einheiten"], ""), ("Besuche", j["besuche"], ""),
                            ("Packungen je 100 Besuche", j["conv"], "")):
        if m["waehrung"] == "EUR" and name == "Umsatz netto in Euro":
            continue
        vergleich_kz.append({"gruppe": m["name"], "name": name, "wert": round(wert, 2) if wert is not None else None, "einheit": ein})


# ---------------------------------------------------------------- Tabellen
tabellen = []
kopf_l = [["Land", ""], ["Umsatz netto", "r"], ["Netto in Euro", "r"]]
if VP:
    kopf_l.append([WORT_VP + " (netto €)", "r"])
if VJ:
    kopf_l += [["Vorjahr (netto €)", "r"], ["Zum Vorjahr", "r"]]
kopf_l += [["Packungen", "r"], ["Besuche", "r"], ["Je 100 Besuche", "r"]]
def laender_zeilen(ms):
  zeilen = []
  for m in ms:
    w = WERTE[m["kurz"]]; j = w["jetzt"]
    z = [m["name"] + ("" if m["waehrung"] == "EUR" else f" ({m['waehrung']})"), geld(j["netto"], m["zeichen"]), geld(j["netto_eur"])]
    if VP:
        z.append(geld(w["vp"]["netto_eur"]) if w["vp"] else "–")
    if VJ:
        if w["vj"] and w["vj"]["brutto"] > 0:
            z += [geld(w["vj"]["netto_eur"]), vz(proz(j["netto_eur"], w["vj"]["netto_eur"]))]
        else:
            z += ["–", "–"]
    z += [f(j["einheiten"]), f(j["besuche"]), f(j["conv"], 1)]
    zeilen.append(z)
  return zeilen


zeilen = laender_zeilen(ALLE)
note = "Netto = brutto geteilt durch die Umsatzsteuer des Landes. Je 100 Besuche: verkaufte Packungen je 100 Besuche. Andere Währungen mit dem EZB-Monatsdurchschnitt in Euro umgerechnet."
ohne_vj = [m["name"] for m in ALLE if not m.get("vorjahr", True)]
if ohne_vj and VJ:
    note += f" Ohne Vorjahresvergleich: {', '.join(ohne_vj)}."
tabellen.append({"bereich": "Länder", "titel": "Alle Länder in Europa", "kopf": kopf_l, "zeilen": zeilen, "note": note})
NA_B = "USA und Kanada"

# Artikel je Land und über alle Länder
PID = ZR if ZR[0] in "MW" else f"AN:{VON.isoformat()}:{BIS.isoformat()}"   # Anlass: Artikelwerte unter "AN:<von>:<bis>"
VPID = VP[2] if VP else None
VJID = (VJ[2] if VJ[2] else f"AN:{VJ[0].isoformat()}:{VJ[1].isoformat()}") if VJ else None
TITEL_A = {}
for d in reversed(list(DATEN.values())):   # Reihenfolge der Konfiguration: der erste Marktplatz (Heimatmarkt) gewinnt
    TITEL_A.update({k: v for k, v in d.get("titel", {}).items() if v})


def artikel_von(kurz, pid):
    if not pid:
        return None
    p = DATEN[kurz]["perioden"].get(pid)
    return None if p is None else {r[1]: r for r in p}


gesamt_art, na_art = {}, {}
for m in ALLE + NA:
    a = artikel_von(m["kurz"], PID)
    if not a:
        continue
    vp = artikel_von(m["kurz"], VPID) or {}
    vj = artikel_von(m["kurz"], VJID) if m.get("vorjahr", True) else None
    k_ = kurs(m, KURS_MONAT)
    zz = []
    for asin, r in sorted(a.items(), key=lambda x: -x[1][6]):
        if r[6] <= 0 and r[5] <= 0:
            continue
        netto = r[6] / (1 + m["ust"] / 100)
        if m in NA and m["kurz"] == "us":
            n_ = na_art.setdefault(asin, {"umsatz": 0.0, "einheiten": 0}); n_["umsatz"] += r[6]; n_["einheiten"] += r[5]
        if m not in NA:
            g = gesamt_art.setdefault(asin, {"netto_eur": 0.0, "einheiten": 0, "fehlt": False})
            g["einheiten"] += r[5]
            if k_:
                g["netto_eur"] += netto / k_
            else:
                g["fehlt"] = True
        z = [f"{TITEL_A.get(asin, '')} · {asin}", geld(r[6], m["zeichen"]), f(r[5])]
        if VPID:
            z.append(geld(vp[asin][6], m["zeichen"]) if asin in vp else "–")
        if vj is not None:
            z.append(geld(vj[asin][6], m["zeichen"]) if asin in vj else "–")
        z += [f(r[2]), f(r[4], 1) + " %"]
        zz.append(z)
    kopf = [["Artikel", ""], ["Umsatz brutto", "r"], ["Packungen", "r"]]
    if VPID:
        kopf.append([WORT_VP + " brutto", "r"])
    if vj is not None:
        kopf.append(["Vorjahr brutto", "r"])
    kopf += [["Besuche", "r"], ["Buy Box", "r"]]
    tabellen.append({"bereich": NA_B if m in NA else "Produkte", "titel": f"Artikel {m['name']}", "kopf": kopf, "zeilen": zz,
                     "note": ("Umsatz in Landeswährung, wie in Seller Central (ohne Sales Tax)." if m in NA else "Umsatz brutto in Landeswährung, wie in Seller Central.") + " Buy Box: Anteil der Seitenaufrufe, in denen euer Angebot vorne stand."})

if gesamt_art:
    zz = [[f"{TITEL_A.get(a, '')} · {a}", geld(g["netto_eur"]) if not g["fehlt"] else "–", f(g["einheiten"])]
          for a, g in sorted(gesamt_art.items(), key=lambda x: -x[1]["netto_eur"])]
    tabellen.insert(1, {"bereich": "Produkte", "titel": "Artikel über alle Länder in Europa", "kopf": [["Artikel", ""], ["Umsatz netto in Euro", "r"], ["Packungen", "r"]],
                        "zeilen": zz, "note": "Summe aller Länder in Europa, netto, andere Währungen mit dem EZB-Monatsdurchschnitt umgerechnet."})

for linie, asins in (K.get("linien") or {}).items():
    s_eur, s_e = 0.0, 0
    for a in asins:
        if a in gesamt_art:
            s_eur += gesamt_art[a]["netto_eur"]; s_e += gesamt_art[a]["einheiten"]
    vergleich_kz.append({"gruppe": "Linien", "name": f"{linie} Umsatz netto", "wert": round(s_eur, 2) if gesamt_art else None, "einheit": "€"})
    vergleich_kz.append({"gruppe": "Linien", "name": f"{linie} Packungen", "wert": s_e if gesamt_art else None, "einheit": ""})
if K.get("linien") and (gesamt_art or na_art):
    zz = []
    for linie, asins in K["linien"].items():
        s_eur = sum(gesamt_art[a]["netto_eur"] for a in asins if a in gesamt_art)
        s_e = sum(gesamt_art[a]["einheiten"] for a in asins if a in gesamt_art)
        z = [linie, geld(s_eur) if gesamt_art else "–", f(s_e) if gesamt_art else "–"]
        if na_art:
            u_ = sum(na_art[a]["umsatz"] for a in asins if a in na_art); e_ = sum(na_art[a]["einheiten"] for a in asins if a in na_art)
            z += [geld(u_, "$"), f(e_)]
            vergleich_kz.append({"gruppe": "Linien", "name": f"{linie} Umsatz USA", "wert": round(u_, 2), "einheit": "$"})
        zz.append(z)
    kopf = [["Linie", ""], ["Europa: Umsatz netto in Euro", "r"], ["Europa: Packungen", "r"]] + ([["USA: Umsatz", "r"], ["USA: Packungen", "r"]] if na_art else [])
    tabellen.append({"bereich": "Linien", "titel": "Linien", "kopf": kopf, "zeilen": zz,
                     "note": "Europa: Summe aller Länder, netto. USA: Umsatz wie in Seller Central, ohne Sales Tax. Ayurveda Everyday: Handcreme, Handwash, Bodylotion und Bodywash der fünf Duftwelten."})

# ---------------------------------------------------------------- Werbung
WB_B = "Werbung"
luecken_w = []
if WB:
    def brutto_eur(m, wann):
        w = WERTE[m["kurz"]][wann]
        if not w:
            return None
        k = kurs(m, KURS_MONAT if wann == "jetzt" else kurs_monat_fuer(*(VP if wann == "vp" else VJ)[:2]))
        return w["brutto"] / k if k else None

    def pz(a, b):
        return None if a is None or not b else a / b * 100

    eu_wb = [m for m in ALLE if m["kurz"] in WB["laender"]]
    jetzt = {m["kurz"]: werbung(m["kurz"], VON, BIS) for m in eu_wb}
    vorp = {m["kurz"]: werbung(m["kurz"], VP[0], VP[1]) for m in eu_wb} if VP else {}
    vorj = {m["kurz"]: werbung(m["kurz"], VJ[0], VJ[1]) for m in eu_wb} if VJ else {}
    def ges(d):
        if not d or any(v is None for v in d.values()):
            return None
        return {"kosten": sum(v["kosten"] for v in d.values()),
                "umsatz": None if any(v["umsatz"] is None for v in d.values()) else sum(v["umsatz"] for v in d.values())}
    gj, gp, gv = ges(jetzt), ges(vorp), ges(vorj)
    def g_u(g):
        return g["umsatz"] if g else None
    mit_w = [m for m in eu_wb if jetzt[m["kurz"]] and jetzt[m["kurz"]]["kosten"] > 0]   # Länder mit Werbung; fehlende werden nicht erwähnt
    null_w = [m for m in eu_wb if jetzt[m["kurz"]] and jetzt[m["kurz"]]["kosten"] == 0]  # in diesem Zeitraum keine Kampagnen
    if mit_w and gj is not None:
        b_eur = sum(x for x in (brutto_eur(m, "jetzt") for m in ALLE) if x is not None) if all(brutto_eur(m, "jetzt") is not None for m in ALLE) else None
        kz.append({"bereich": WB_B, "name": "Werbekosten Europa", "wert": geld(gj["kosten"]),
                   "vergleich": vergl_text(gj["kosten"], gp["kosten"] if gp else None, gv["kosten"] if gv else None)})
        if gj["umsatz"] is not None:
            kz.append({"bereich": WB_B, "name": "Umsatz aus Werbung Europa", "wert": geld(gj["umsatz"]),
                       "vergleich": vergl_text(gj["umsatz"], g_u(gp), g_u(gv))})
        acos, acos_p, acos_v = pz(gj["kosten"], gj["umsatz"]), pz(gp["kosten"], g_u(gp)) if gp else None, pz(gv["kosten"], g_u(gv)) if gv else None
        if acos is not None:
          kz.append({"bereich": WB_B, "name": "Werbekosten je 100 € Umsatz aus Werbung", "wert": f(acos, 1) + " %",
                   "vergleich": " · ".join(x for x in [f"{WORT_VP} {f(acos_p, 1)} %" if acos_p is not None else "", f"Vorjahr {f(acos_v, 1)} %" if acos_v is not None else ""] if x)})
        tacos = pz(gj["kosten"], b_eur)
        kz.append({"bereich": WB_B, "name": "Werbekosten je 100 € Gesamtumsatz", "wert": f(tacos, 1) + " %" if tacos is not None else "–"})
        vergleich_kz += [{"gruppe": "Werbung", "name": "Werbekosten Europa", "wert": round(gj["kosten"], 2), "einheit": "€"},
                         {"gruppe": "Werbung", "name": "Umsatz aus Werbung Europa", "wert": round(gj["umsatz"], 2) if gj["umsatz"] is not None else None, "einheit": "€"},
                         {"gruppe": "Werbung", "name": "Werbekosten je 100 € Umsatz aus Werbung", "wert": round(acos, 2) if acos is not None else None, "einheit": "%"},
                         {"gruppe": "Werbung", "name": "Werbekosten je 100 € Gesamtumsatz", "wert": round(tacos, 2) if tacos is not None else None, "einheit": "%"}]
    if mit_w:
        kopf_w = [["Land", ""], ["Werbekosten", "r"], ["Umsatz aus Werbung", "r"], ["Je 100 € Umsatz aus Werbung", "r"], ["Je 100 € Gesamtumsatz", "r"]]
        if VP:
            kopf_w.append([f"Werbekosten {WORT_VP}", "r"])
        if VJ:
            kopf_w.append(["Werbekosten Vorjahr", "r"])
        zz = []
        for m in mit_w:
            j, be = jetzt[m["kurz"]], brutto_eur(m, "jetzt")
            a_ = pz(j["kosten"], j["umsatz"])
            z = [m["name"], geld(j["kosten"]), geld(j["umsatz"]), (f(a_, 1) + " %") if a_ is not None else "–", (f(pz(j["kosten"], be), 1) + " %") if be else "–"]
            if VP:
                z.append(geld(vorp[m["kurz"]]["kosten"]) if vorp.get(m["kurz"]) else "–")
            if VJ:
                z.append(geld(vorj[m["kurz"]]["kosten"]) if vorj.get(m["kurz"]) else "–")
            zz.append(z)
            vergleich_kz.append({"gruppe": m["name"], "name": "Werbekosten", "wert": round(j["kosten"], 2), "einheit": "€"})
        for i in range(len(kopf_w) - 1, 4, -1):   # Vergleichsspalten ohne einen einzigen Wert weglassen
            if all(z[i] == "–" for z in zz):
                del kopf_w[i]
                for z in zz: del z[i]
        ohne = [m["name"] for m in ALLE if m["kurz"] in (WB.get("ohne_kampagnen") or []) or m in null_w]
        tabellen.append({"bereich": WB_B, "titel": "Werbung je Land", "kopf": kopf_w, "zeilen": zz,
                         "note": "Werte wie in der Werbekonsole. Umsatz aus Werbung: Verkäufe, die Amazon einer Anzeige zuordnet (brutto). „Je 100 € Umsatz aus Werbung“: Werbekosten geteilt durch Umsatz aus Werbung. „Je 100 € Gesamtumsatz“: Werbekosten geteilt durch den gesamten Umsatz des Landes (brutto, in Euro, wie Amazon den Umsatz aus Werbung zählt). Großbritannien: von Amazon in Euro umgerechnet."
                         + (f" Keine Werbekampagnen in: {', '.join(ohne)}." if ohne else "")})

# ---------------------------------------------------------------- USA und Kanada (eigener Teil)
if NA:
    na_eur = summe_gruppe(NA, "jetzt", "netto_eur")
    for m in NA:
        w = WERTE[m["kurz"]]; j = w["jetzt"]
        vj_ = w["vj"]["netto"] if w["vj"] and w["vj"]["brutto"] > 0 else None
        kz.append({"bereich": NA_B, "name": f"Umsatz {m['name']}", "wert": geld(j["netto"], m["zeichen"]), "leit": False,
                   "vergleich": vergl_text(j["netto"], w["vp"]["netto"] if w["vp"] else None, vj_, m["zeichen"])})
        kz.append({"bereich": NA_B, "name": f"Verkaufte Packungen {m['name']}", "wert": f(j["einheiten"]),
                   "vergleich": vergl_text(j["einheiten"], w["vp"]["einheiten"] if w["vp"] else None, None, None)})
    kz.append({"bereich": NA_B, "name": "Umsatz USA und Kanada in Euro umgerechnet", "wert": geld(na_eur),
               "vergleich": "EZB-Monatsdurchschnitt" if na_eur is not None else "Für mindestens ein Land fehlt der Umrechnungskurs"})
    w_us = werbung("us", VON, BIS) if any(m["kurz"] == "us" for m in NA) else None
    if WB and "us" in WB["laender"] and any(m["kurz"] == "us" for m in NA):
        if w_us is None:
            pass   # fehlende Werbezahlen werden nicht erwähnt
        else:
            wp = werbung("us", VP[0], VP[1]) if VP else None
            wv = werbung("us", VJ[0], VJ[1]) if VJ else None
            us_b = WERTE["us"]["jetzt"]["brutto"]
            kz.append({"bereich": NA_B, "name": "Werbekosten USA", "wert": geld(w_us["kosten"], "$"),
                       "vergleich": vergl_text(w_us["kosten"], wp["kosten"] if wp else None, wv["kosten"] if wv else None, "$")})
            if w_us["umsatz"] is not None:
                kz.append({"bereich": NA_B, "name": "Umsatz aus Werbung USA", "wert": geld(w_us["umsatz"], "$")})
            a_ = w_us["kosten"] / w_us["umsatz"] * 100 if w_us["umsatz"] else None
            t_ = w_us["kosten"] / us_b * 100 if us_b else None
            kz.append({"bereich": NA_B, "name": "Werbekosten je 100 $ Umsatz aus Werbung USA", "wert": f(a_, 1) + " %" if a_ is not None else "–"})
            kz.append({"bereich": NA_B, "name": "Werbekosten je 100 $ Gesamtumsatz USA", "wert": f(t_, 1) + " %" if t_ is not None else "–",
                       "vergleich": "Werbekonto USA einschließlich Kanada und Mexiko; Gesamtumsatz nur USA"})
            vergleich_kz += [{"gruppe": "USA", "name": "Werbekosten", "wert": round(w_us["kosten"], 2), "einheit": "$"},
                             {"gruppe": "USA", "name": "Werbekosten je 100 $ Umsatz aus Werbung", "wert": round(a_, 2) if a_ is not None else None, "einheit": "%"},
                             {"gruppe": "USA", "name": "Werbekosten je 100 $ Gesamtumsatz", "wert": round(t_, 2) if t_ is not None else None, "einheit": "%"}]
    vergleich_kz.append({"gruppe": "Gesamt", "name": "Umsatz USA und Kanada (in Euro)", "wert": round(na_eur, 2) if na_eur is not None else None, "einheit": "€"})
    tabellen.append({"bereich": NA_B, "titel": "USA und Kanada", "kopf": kopf_l, "zeilen": laender_zeilen(NA),
                     "note": "Umsatz wie in Seller Central, dort ohne Sales Tax; brutto und netto sind deshalb gleich. In Euro mit dem EZB-Monatsdurchschnitt umgerechnet."
                     + (f" Ohne Vorjahresvergleich: {', '.join(m['name'] for m in NA if not m.get('vorjahr', True))}." if VJ and any(not m.get('vorjahr', True) for m in NA) else "")})

# ---------------------------------------------------------------- Drei Sätze (Entwurf, werden vor dem Ablegen gelesen)
saetze = []
WANN = ('im ' + TITEL) if ART == 'monatsauswertung' else ('in der ' + TITEL) if ART == 'wochenstand' else f'im Zeitraum {TITEL} ({VON:%d.%m.}–{BIS:%d.%m.%Y})'
if eu_n is not None:
    if eu_vj and eu_vj_now >= eu_vj:
        saetze.append(f"Die Euro-Länder kamen {WANN} auf {geld(eu_n)} netto, {vz(proz(eu_vj_now, eu_vj)).replace('+', '')} {'mehr' if eu_vj_now >= eu_vj else 'weniger'} als im Vorjahr.".replace("−", ""))
    elif eu_vp and eu_n >= eu_vp:
        saetze.append(f"Die Euro-Länder kamen {WANN} auf {geld(eu_n)} netto, {vz(proz(eu_n, eu_vp)).replace('+', '')} mehr als im {WORT_VP}.")
    else:
        saetze.append(f"Die Euro-Länder kamen {WANN} auf {geld(eu_n)} netto.")
wachs = [(m, proz(WERTE[m['kurz']]['jetzt']['netto'], WERTE[m['kurz']]['vj']['netto'])) for m in EURO_VJ
         if VJ and WERTE[m['kurz']]['vj'] and WERTE[m['kurz']]['vj']['brutto'] > 0 and eu_n and WERTE[m['kurz']]['jetzt']['netto'] >= 0.05 * eu_n]
wachs = [x for x in wachs if x[1] is not None]
if wachs:
    m, p_ = max(wachs, key=lambda x: x[1])
    if p_ > 0:
        saetze.append(f"Am stärksten zugelegt hat {m['name']} mit {vz(p_).replace('+', '')} mehr Umsatz als im Vorjahr.")
if gesamt_art:
    top = max(gesamt_art.items(), key=lambda x: x[1]["einheiten"])
    import re as _re
    name = _re.split(r"\s[|–-]\s|,|\s\(", TITEL_A.get(top[0], top[0]))[0].strip()
    name = " ".join(w.capitalize() if w.isupper() and len(w) > 3 else w for w in name.split()[:6])
    saetze.append(f"Meistverkauft in Europa war {name} mit {f(top[1]['einheiten'])} Packungen.")

# ---------------------------------------------------------------- Ausgabe
luecken = []
fehlende_kurse = sorted({m["waehrung"] for m in ALLE + NA if kurs(m, KURS_MONAT) is None})
luecken += luecken_w
if fehlende_kurse:
    luecken.append({"was": "Umrechnung in Euro", "warum": f"Kurs für {', '.join(fehlende_kurse)} fehlt noch"})
daten = {"zusammenfassung": {"saetze": saetze[:3]}, "art": ART, "konto": K.get("konto", ""), "woche": {"kw": TITEL}, "kennzahlen": kz, "tabellen": tabellen,
         "bereich_titel": {"Länder": "Länder in Europa", "Produkte": "Produkte je Land in Europa", "Linien": "Linien", NA_B: NA_B, WB_B: "Werbung"},
         "quelle": K.get("quelle") or f"Quelle: Seller Central, Geschäftsberichte je Marktplatz, Konto {K.get('konto', '')}.",
         "luecken": luecken, "zeitraum": {"von": VON.isoformat(), "bis": BIS.isoformat()}}
json.dump(daten, open(AUS_D, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(vergleich_kz, open(AUS_K, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(ART, TITEL, VON, BIS, "Länder:", len(ALLE), "Tabellen:", len(tabellen), "Kennzahlen:", len(vergleich_kz))
