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
   "quelle": "..."}                                              # optional, eigener Quellsatz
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


# ---------------------------------------------------------------- Format
def f(x, n=0):
    if x is None:
        return "–"
    s = f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def geld(x, z="€", n=None):
    if x is None:
        return "–"
    n = (0 if abs(x) >= 100 else 2) if n is None else n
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


EURO = [m for m in AKTIV if m["waehrung"] == "EUR"]
ALLE = AKTIV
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
kz.append({"bereich": "Verkauf", "name": "Umsatz alle Länder (netto, in Euro umgerechnet)", "wert": geld(ges),
           "vergleich": "Länder in anderer Währung mit dem EZB-Monatsdurchschnitt umgerechnet" if ges is not None
           else "Für mindestens ein Land fehlt der Umrechnungskurs"})
vergleich_kz.append({"gruppe": "Gesamt", "name": "Umsatz alle Länder (netto, in Euro)", "wert": round(ges, 2) if ges is not None else None, "einheit": "€"})

for feld, name in (("einheiten", "Einheiten"), ("bestellungen", "Bestellungen"), ("besuche", "Sitzungen")):
    j = summe_gruppe(ALLE, "jetzt", feld)
    p = summe_gruppe(ALLE, "vp", feld) if VP else None
    kz.append({"bereich": "Verkauf", "name": f"{name} alle Länder", "wert": f(j), "vergleich": vergl_text(j, p, None, None)})
    vergleich_kz.append({"gruppe": "Gesamt", "name": {"einheiten": "Verkaufte Packungen", "bestellungen": "Bestellungen", "besuche": "Besuche"}[feld],
                         "wert": j, "einheit": ""})
ej, eb = summe_gruppe(ALLE, "jetzt", "einheiten"), summe_gruppe(ALLE, "jetzt", "besuche")
if ej is not None and eb:
    kz.append({"bereich": "Verkauf", "name": "Verkaufte Packungen je 100 Besuche", "wert": f(ej / eb * 100, 1)})
    vergleich_kz.append({"gruppe": "Gesamt", "name": "Packungen je 100 Besuche", "wert": round(ej / eb * 100, 2), "einheit": ""})

for m in ALLE:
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
kopf_l = [["Land", ""], ["Umsatz brutto", "r"], ["Umsatz netto", "r"], ["Netto in Euro", "r"]]
if VP:
    kopf_l.append([WORT_VP + " (netto €)", "r"])
if VJ:
    kopf_l += [["Vorjahr (netto €)", "r"], ["Zum Vorjahr", "r"]]
kopf_l += [["Packungen", "r"], ["Bestellungen", "r"], ["Besuche", "r"], ["Packungen je 100 Besuche", "r"]]
zeilen = []
for m in ALLE:
    w = WERTE[m["kurz"]]; j = w["jetzt"]
    z = [m["name"] + ("" if m["waehrung"] == "EUR" else f" ({m['waehrung']})"), geld(j["brutto"], m["zeichen"]), geld(j["netto"], m["zeichen"]), geld(j["netto_eur"])]
    if VP:
        z.append(geld(w["vp"]["netto_eur"]) if w["vp"] else "–")
    if VJ:
        if w["vj"] and w["vj"]["brutto"] > 0:
            z += [geld(w["vj"]["netto_eur"]), vz(proz(j["netto_eur"], w["vj"]["netto_eur"]))]
        else:
            z += ["–", "–"]
    z += [f(j["einheiten"]), f(j["bestellungen"]), f(j["besuche"]), f(j["conv"], 1)]
    zeilen.append(z)
note = "Netto = brutto geteilt durch die Umsatzsteuer des Landes. Andere Währungen mit dem EZB-Monatsdurchschnitt in Euro umgerechnet."
ohne_vj = [m["name"] for m in ALLE if not m.get("vorjahr", True)]
if ohne_vj and VJ:
    note += f" Ohne Vorjahresvergleich: {', '.join(ohne_vj)}."
tabellen.append({"bereich": "Länder", "titel": "Alle Länder", "kopf": kopf_l, "zeilen": zeilen, "note": note})

# Artikel je Land und über alle Länder
PID = ZR if ZR[0] in "MW" else None
VPID = VP[2] if VP else None
VJID = VJ[2] if VJ and VJ[2] else None
TITEL_A = {}
for d in reversed(list(DATEN.values())):   # Reihenfolge der Konfiguration: der erste Marktplatz (Heimatmarkt) gewinnt
    TITEL_A.update({k: v for k, v in d.get("titel", {}).items() if v})


def artikel_von(kurz, pid):
    if not pid:
        return None
    p = DATEN[kurz]["perioden"].get(pid)
    return None if p is None else {r[1]: r for r in p}


gesamt_art = {}
for m in ALLE:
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
    tabellen.append({"bereich": "Produkte", "titel": f"Artikel {m['name']}", "kopf": kopf, "zeilen": zz,
                     "note": "Umsatz brutto in Landeswährung, wie in Seller Central. Buy Box: Anteil der Seitenaufrufe, in denen euer Angebot vorne stand."})

if gesamt_art:
    zz = [[f"{TITEL_A.get(a, '')} · {a}", geld(g["netto_eur"]) if not g["fehlt"] else "–", f(g["einheiten"])]
          for a, g in sorted(gesamt_art.items(), key=lambda x: -x[1]["netto_eur"])]
    tabellen.insert(1, {"bereich": "Produkte", "titel": "Artikel über alle Länder", "kopf": [["Artikel", ""], ["Umsatz netto in Euro", "r"], ["Packungen", "r"]],
                        "zeilen": zz, "note": "Summe aller Länder, netto, andere Währungen mit dem EZB-Monatsdurchschnitt umgerechnet."})

for linie, asins in (K.get("linien") or {}).items():
    s_eur, s_e = 0.0, 0
    for a in asins:
        if a in gesamt_art:
            s_eur += gesamt_art[a]["netto_eur"]; s_e += gesamt_art[a]["einheiten"]
    vergleich_kz.append({"gruppe": "Linien", "name": f"{linie} Umsatz netto", "wert": round(s_eur, 2) if gesamt_art else None, "einheit": "€"})
    vergleich_kz.append({"gruppe": "Linien", "name": f"{linie} Packungen", "wert": s_e if gesamt_art else None, "einheit": ""})
if K.get("linien") and gesamt_art:
    zz = []
    for linie, asins in K["linien"].items():
        s_eur = sum(gesamt_art[a]["netto_eur"] for a in asins if a in gesamt_art)
        s_e = sum(gesamt_art[a]["einheiten"] for a in asins if a in gesamt_art)
        zz.append([linie, geld(s_eur), f(s_e)])
    tabellen.append({"bereich": "Linien", "titel": "Linien", "kopf": [["Linie", ""], ["Umsatz netto in Euro", "r"], ["Packungen", "r"]], "zeilen": zz,
                     "note": "Summe aller Länder."})

# ---------------------------------------------------------------- Drei Sätze (Entwurf, werden vor dem Ablegen gelesen)
saetze = []
if eu_n is not None:
    if eu_vj:
        saetze.append(f"Die Euro-Länder kamen {('im ' + TITEL) if ART == 'monatsauswertung' else ('in der ' + TITEL) if ART == 'wochenstand' else 'beim Anlass'} auf {geld(eu_n)} netto, {vz(proz(eu_vj_now, eu_vj)).replace('+', '')} {'mehr' if eu_vj_now >= eu_vj else 'weniger'} als im Vorjahr.".replace("−", ""))
    elif eu_vp:
        saetze.append(f"Die Euro-Länder kamen auf {geld(eu_n)} netto, {vz(proz(eu_n, eu_vp)).replace('+', '').replace('−', '')} {'mehr' if eu_n >= eu_vp else 'weniger'} als im {WORT_VP}.")
    else:
        saetze.append(f"Die Euro-Länder kamen auf {geld(eu_n)} netto.")
wachs = [(m, proz(WERTE[m['kurz']]['jetzt']['netto'], WERTE[m['kurz']]['vj']['netto'])) for m in EURO_VJ
         if VJ and WERTE[m['kurz']]['vj'] and WERTE[m['kurz']]['vj']['brutto'] > 0 and eu_n and WERTE[m['kurz']]['jetzt']['netto'] >= 0.05 * eu_n]
wachs = [x for x in wachs if x[1] is not None]
if wachs:
    m, p_ = max(wachs, key=lambda x: x[1])
    if p_ > 0:
        saetze.append(f"Am stärksten zugelegt hat {m['name']} mit {vz(p_).replace('+', '')} mehr Umsatz als im Vorjahr.")
if gesamt_art:
    top = max(gesamt_art.items(), key=lambda x: x[1]["einheiten"])
    name = TITEL_A.get(top[0], top[0]).split("|")[0].split(",")[0].strip()
    saetze.append(f"Meistverkauft über alle Länder war {name} mit {f(top[1]['einheiten'])} Packungen.")

# ---------------------------------------------------------------- Ausgabe
luecken = []
fehlende_kurse = sorted({m["waehrung"] for m in ALLE if kurs(m, KURS_MONAT) is None})
if fehlende_kurse:
    luecken.append({"was": "Umrechnung in Euro", "warum": f"Kurs für {', '.join(fehlende_kurse)} fehlt noch"})
daten = {"zusammenfassung": {"saetze": saetze[:3]}, "art": ART, "konto": K.get("konto", ""), "woche": {"kw": TITEL}, "kennzahlen": kz, "tabellen": tabellen,
         "bereich_titel": {"Länder": "Länder", "Produkte": "Produkte je Land", "Linien": "Linien"},
         "quelle": K.get("quelle") or f"Quelle: Seller Central, Geschäftsberichte je Marktplatz, Konto {K.get('konto', '')}.",
         "luecken": luecken, "zeitraum": {"von": VON.isoformat(), "bis": BIS.isoformat()}}
json.dump(daten, open(AUS_D, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(vergleich_kz, open(AUS_K, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(ART, TITEL, VON, BIS, "Länder:", len(ALLE), "Tabellen:", len(tabellen), "Kennzahlen:", len(vergleich_kz))
