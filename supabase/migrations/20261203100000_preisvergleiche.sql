-- Preisvergleich Amazon und Netz als eigener Reiter in der Kundensicht.
-- Eine Zeile je Kunde und Stichtag; daten enthält die komplette Auswertung (Produkte, Marktplätze, Shops, Amazons Wert).
-- Der Kunde sieht nur freigegebene Stände (sichtbar), das Team alles. Neue Stände kommen unsichtbar an.
create table public.preisvergleiche (
  id uuid primary key default gen_random_uuid(),
  kunde_id uuid not null references public.kunden(id) on delete cascade,
  stand date not null,
  titel text not null default 'Preisvergleich Amazon und Netz',
  daten jsonb not null,
  sichtbar boolean not null default false,
  erstellt_am timestamptz not null default now(),
  unique (kunde_id, stand)
);
create index preisvergleiche_kunde on public.preisvergleiche (kunde_id, stand desc);

alter table public.preisvergleiche enable row level security;
create policy kunde_lesen on public.preisvergleiche for select to authenticated
  using (kunde_id = public.meine_kunde_id() and sichtbar);
create policy team_alles on public.preisvergleiche for all to authenticated
  using (public.ist_team()) with check (public.ist_team());

revoke all on public.preisvergleiche from anon;
grant select, insert, update, delete on public.preisvergleiche to authenticated;
grant all on public.preisvergleiche to service_role;
