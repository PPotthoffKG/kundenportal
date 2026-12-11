-- ERP im Kundenportal (Stufe 2, zuerst Grafik Werkstatt): Wer aus dem Portal heraus im ERP angemeldet wird.
-- Eine Zeile je Portal-Zugang. erp_email ist das Konto im ERP (meist dieselbe Adresse; beim Testzugang eine andere).
-- Pflegen darf nur das Team. Ein Kunde sieht nur die eigene Zeile, damit das Portal den Menüpunkt „ERP“ zeigen kann.
-- Den Einmal-Link erzeugt die Funktion erp-zugang; sie prüft zusätzlich im ERP, dass erp_email Mitglied des Mandanten ist.
create table public.erp_freigaben (
  id uuid primary key default gen_random_uuid(),
  kunde_id uuid not null references public.kunden(id) on delete cascade,
  email text not null check (email = lower(btrim(email)) and email like '%@%'),
  erp_email text not null check (erp_email = lower(btrim(erp_email)) and erp_email like '%@%'),
  erp_mandant_id uuid not null,
  ziel text not null default '/start' check (ziel ~ '^/[a-z0-9/-]{0,80}$'),
  aktiv boolean not null default true,
  notiz text,
  erstellt_am timestamptz not null default now(),
  unique (kunde_id, email)
);

alter table public.erp_freigaben enable row level security;
create policy kunde_lesen on public.erp_freigaben for select to authenticated
  using (kunde_id = public.meine_kunde_id() and aktiv and email = lower(coalesce(auth.jwt() ->> 'email', '')));
create policy team_alles on public.erp_freigaben for all to authenticated
  using (public.ist_team()) with check (public.ist_team());

revoke all on public.erp_freigaben from anon;
grant select, insert, update, delete on public.erp_freigaben to authenticated;
grant all on public.erp_freigaben to service_role;
