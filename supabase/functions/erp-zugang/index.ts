// Kundenportal PPotthoff – Anmeldung im ERP aus dem Portal heraus (Stufe 2, zuerst Grafik Werkstatt).
// Aufruf aus dem Browser mit der Portal-Sitzung (Authorization: Bearer …). Ablauf:
//   1. Portal-Nutzer prüfen (gültige Sitzung, Mitglied, nicht gesperrt)
//   2. Freigabe in erp_freigaben suchen (Kunde + eigene Mail, aktiv); das Team gibt den Kunden der Kundensicht mit
//   3. Im ERP prüfen, dass erp_email Mitglied des freigegebenen Mandanten ist (Funktion portal_mitglied);
//      bei offener ERP-Einladung ohne Konto wird das Konto einmalig angelegt
//   4. Einmal-Link für erp_email erzeugen (magiclink) und zurückgeben; das Portal öffnet ihn im Rahmen
// Geheimnisse nur als Secrets im Portal-Projekt: ERP_URL, ERP_SERVICE_ROLE_KEY. Optional ERP_ADRESSE.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

const PORTAL = "https://portal.ppotthoff.io";
const ERP_ADRESSE = Deno.env.get("ERP_ADRESSE") ?? "https://erp.ppotthoff.io/";
const CORS = {
  "Access-Control-Allow-Origin": PORTAL,
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Vary": "Origin",
};
const antwort = (d: unknown, s = 200) => new Response(JSON.stringify(d), { status: s, headers: { ...CORS, "Content-Type": "application/json" } });
const portal = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: CORS });
  if (req.method !== "POST") return antwort({ fehler: "Nur POST" }, 405);
  // Leerzeichen und Zeilenumbrüche (auch mitten im Schlüssel) und einen Schrägstrich am Ende entfernen: häufige Kopierfehler
  const erpUrl = Deno.env.get("ERP_URL")?.trim().replace(/\/+$/, ""), erpKey = Deno.env.get("ERP_SERVICE_ROLE_KEY")?.replace(/\s+/g, "");
  if (!erpUrl || !erpKey) return antwort({ fehler: "Die Verbindung zum ERP ist noch nicht eingerichtet." }, 503);

  // 1. Wer ruft?
  const token = (req.headers.get("Authorization") ?? "").replace(/^Bearer\s+/i, "");
  const { data: { user } } = await portal.auth.getUser(token);
  if (!user?.email) return antwort({ fehler: "Nicht angemeldet." }, 401);
  const { data: m } = await portal.from("mitglieder").select("kunde_id, rolle, gesperrt_am").eq("user_id", user.id).maybeSingle();
  if (!m || m.gesperrt_am) return antwort({ fehler: "Kein Zugang." }, 403);
  let body: { kunde_id?: string } = {};
  try { body = await req.json(); } catch { /* leer ist erlaubt */ }
  const kundeId = m.rolle === "team" ? body.kunde_id : m.kunde_id;
  if (!kundeId || !/^[0-9a-f-]{36}$/.test(kundeId)) return antwort({ fehler: "Kunde fehlt." }, 400);

  // 2. Freigabe
  const { data: f } = await portal.from("erp_freigaben").select("erp_email, erp_mandant_id, ziel")
    .eq("kunde_id", kundeId).eq("email", user.email.toLowerCase()).eq("aktiv", true).maybeSingle();
  if (!f) return antwort({ fehler: "Für diesen Zugang ist das ERP nicht freigegeben." }, 403);

  // 3. Mitglied im ERP?
  const erp = createClient(erpUrl, erpKey, { auth: { persistSession: false } });
  const { data: uid, error: e1 } = await erp.rpc("portal_mitglied", { p_email: f.erp_email, p_mandant: f.erp_mandant_id });
  if (e1) {
    // Nur Rechnername und Fehlercode ins Protokoll. Nie den Fehlertext: der kann Kopfzeilen samt Schlüssel enthalten
    let host = "?"; try { host = new URL(erpUrl).host; } catch { host = "ungültige ERP_URL"; }
    console.error("portal_mitglied fehlgeschlagen", host, e1.code ?? "ohne Code");
    return antwort({ fehler: "Das ERP ist gerade nicht erreichbar." }, 502);
  }
  let mitglied = uid;
  if (!mitglied) {
    // Eingeladen, aber noch nie im ERP angemeldet (Portal-Nutzer haben kein ERP-Passwort): Konto anlegen.
    // Der Trigger einladung_einloesen macht daraus die Mitgliedschaft mit der eingeladenen Rolle.
    const { data: e } = await erp.from("mitglied_einladung").select("rolle")
      .eq("mandant_id", f.erp_mandant_id).eq("email", f.erp_email).is("angenommen_am", null).maybeSingle();
    if (e) {
      const { error: e3 } = await erp.auth.admin.createUser({ email: f.erp_email, email_confirm: true });
      if (e3) console.error("createUser fehlgeschlagen", e3.status ?? "ohne Status");
      const { data: neu } = await erp.rpc("portal_mitglied", { p_email: f.erp_email, p_mandant: f.erp_mandant_id });
      mitglied = neu;
    }
  }
  if (!mitglied) return antwort({ fehler: "Das ERP-Konto ist für diesen Mandanten nicht eingerichtet." }, 403);

  // 4. Einmal-Link
  const { data: l, error: e2 } = await erp.auth.admin.generateLink({
    type: "magiclink", email: f.erp_email, options: { redirectTo: `${ERP_ADRESSE}?mandant=${f.erp_mandant_id}&ziel=${encodeURIComponent(f.ziel)}` },
  });
  if (e2 || !l?.properties?.action_link) {
    console.error("generateLink fehlgeschlagen", e2?.status ?? "ohne Status");
    return antwort({ fehler: "Die Anmeldung im ERP hat nicht geklappt." }, 502);
  }
  await portal.from("protokoll").insert({ user_id: user.id, kunde_id: kundeId, aktion: "erp_geoeffnet", objekt: "erp", details: { erp_mandant_id: f.erp_mandant_id } }).then(() => {}, () => {});
  return antwort({ link: l.properties.action_link });
});
