// Kundenportal PPotthoff – Ablage. Seit dem Umzug ins ERP (11.12.2026) geht jede Anfrage unverändert an die ERP-Funktion „ablage“
// (gleiche Schnittstelle, gleiche Ablage-Schlüssel). So müssen die anderen Chats nichts ändern. Quelle: Repo PPotthoffKG/kundenportal.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";

const WEITER_AN = (Deno.env.get("ABLAGE_WEITER_AN") ?? "").trim() || "https://dkpfmetbmrntlqjxzwjw.supabase.co/functions/v1/ablage";

Deno.serve(async (req) => {
  if (req.method !== "POST") return new Response(JSON.stringify({ fehler: "Nur POST" }), { status: 405, headers: { "Content-Type": "application/json" } });
  const r = await fetch(WEITER_AN, {
    method: "POST",
    headers: { "Content-Type": "application/json", "x-ablage-schluessel": req.headers.get("x-ablage-schluessel") ?? "" },
    body: await req.text(),
  });
  return new Response(await r.text(), { status: r.status, headers: { "Content-Type": "application/json" } });
});
