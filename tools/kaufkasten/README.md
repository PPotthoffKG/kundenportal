# Kaufkasten-Monitoring: Stand anlegen

Reiter „Kaufkasten“ in der Kundensicht (zuerst Grafik Werkstatt). Daten: `kaufkasten_staende` (ein Stand je Kunde und Tag) und `kaufkasten_werte` (eine Zeile je ASIN). Neue Stände kommen unsichtbar an und werden im internen Bereich unter „Kaufkasten“ freigegeben.

Bis die SP-API steht, liest Claude von Hand ab (`quelle = 'manuell'`):

1. **Seller Central**, Konto „Grafik Werkstatt Shop / Deutschland“ (vorher prüfen, nur mit Patricks Erlaubnis umstellen), Produkte verwalten, alle Seiten mit pageSize 50. Je Zeile: ASIN, SKU, Titel, Angebotsstatus, Bestand und Preis (Eingabefelder im Shadow DOM, `id` beginnt mit `formField`), „Hervorgehobenes Angebot“ und „Niedrigster Preis“ mit Versand, Versandvorlage, Umsatz 30 Tage.
2. **Vendor Central**, Retail Analytics › Lagerbestand, Zeitraum = letzter Berichtstag. Je ASIN: Anzahl offener Aufträge, nicht erfüllte Kundenbestellungen, für den Verkauf vorrätige Einheiten. Die Liste blättert unzuverlässig: mehrfach durchlaufen, bis keine neuen ASINs mehr kommen.
3. **Ableiten**:
   - `versand_eigen`: Versandkostenfrei 0 €, Standardvorlage Amazon 5 €, Genuss und Design 2 €.
   - `kk_inhaber`: `gw`, wenn Preis und Versand des hervorgehobenen Angebots genau unserem Preis und `versand_eigen` entsprechen und Bestand > 0; sonst `amazon_vermutet` (ASIN auch im Vendor) bzw. `anderer`; ohne hervorgehobenes Angebot `keiner`.
   - `amazon_lieferbar`: `nein`, wenn wartende Kunden > 0 und Vendor-Bestand ≤ wartende Kunden; `kein_bestand` bei Bestand 0; sonst `ja`; ohne Vendor-Zeile leer.
   - `gruppe`: „Kalender 2027“ (Titel enthält 2027), „Kalender älter“ (Kalender/Planer), sonst „Sortiment“.
4. Stand und Werte anlegen (erst `kaufkasten_staende`, dann `kaufkasten_werte`, `sichtbar = false`), in der Kundensicht prüfen, Stichprobe gegen Seller Central, dann nach Patricks Go freigeben.

Keine Kundendaten in dieses Repo.
