"""Terminnotiz fürs Kundenportal (eine Seite, Rahmen wie der Montagsbrief).

Aufruf: python3 terminnotiz_portal.py <notiz.json> <ausgabeordner>

notiz.json: {"titel": "Jour Fixe 06.11.2026", "datum": "2026-11-06", "teilnehmer": "...",
             "themen": [{"titel": "...", "punkte": ["...", ...]}, ...],
             "vereinbart": [{"wer": "...", "was": "..."}, ...], "naechster_termin": "..."}
Schreibt seite1.html und zusammenfassung.txt (höchstens drei Sätze aus "zusammenfassung").
"""
import html, json, os, re, sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "montagsbrief"))
import theme as T  # noqa: E402

# CSS aus dem Montagsbrief übernehmen, damit Notiz und Brief gleich aussehen
_quelle = open(os.path.join(HIER, "..", "montagsbrief", "wochenstand_portal.py"), encoding="utf-8").read()
CSS = T.FONTS + re.search(r'CSS = T\.FONTS \+ """(.*?)"""', _quelle, re.S).group(1)
e = html.escape

D = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
d = D["datum"]
datum = f"{d[8:10]}.{d[5:7]}.{d[0:4]}"

teil = f"<h2>{e(D['titel'])}</h2>"
teil += f'<div class="lage"><p>{datum}{(" · " + e(D["teilnehmer"])) if D.get("teilnehmer") else ""}</p></div>'
for t in D.get("themen", []):
    teil += f"<h3>{e(t['titel'])}</h3><ul class=\"punkte\">" + "".join(f"<li>{e(p)}</li>" for p in t["punkte"]) + "</ul>"
if D.get("vereinbart"):
    zeilen = "".join(f'<tr><td data-k="Wer">{e(v["wer"])}</td><td data-k="Was">{e(v["was"])}</td></tr>' for v in D["vereinbart"])
    teil += ('<h2>Vereinbart</h2><table class="t"><thead><tr><th scope="col">Wer</th><th scope="col">Was</th></tr></thead>'
             f"<tbody>{zeilen}</tbody></table>")
if D.get("naechster_termin"):
    teil += f'<p class="quelle">Nächster Termin: {e(D["naechster_termin"])}</p>'
teil += f'<p class="druckkopf">PPotthoff · Terminnotiz {datum} · Fragen: kontakt@patrickpotthoff.de</p>'
seite = (f'<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f'<title>{e(D["titel"])}</title><style>{CSS}</style></head><body>{teil}</body></html>')
open(os.path.join(OUT, "seite1.html"), "w", encoding="utf-8").write(seite)
open(os.path.join(OUT, "zusammenfassung.txt"), "w", encoding="utf-8").write("\n".join(D.get("zusammenfassung", [])[:3]) + "\n")
print(os.path.join(OUT, "seite1.html"))
