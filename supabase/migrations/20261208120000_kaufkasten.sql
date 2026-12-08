-- Kaufkasten-Monitoring als eigener Reiter in der Kundensicht (zuerst Grafik Werkstatt).
-- Ein Stand je Kunde und Tag (kaufkasten_staende), darunter eine Zeile je ASIN (kaufkasten_werte).
-- Der Kunde sieht nur Werte freigegebener Stände, das Team alles. Neue Stände kommen unsichtbar an.
-- Wer den Kaufkasten hält, ist bei quelle = 'manuell' aus Seller Central abgeleitet (kk_abgeleitet).
create table public.kaufkasten_staende (
  id uuid primary key default gen_random_uuid(),
  kunde_id uuid not null references public.kunden(id) on delete cascade,
  stand date not null,
  quelle text not null default 'manuell',
  notiz text,
  vendor_stand date,
  sichtbar boolean not null default false,
  erstellt_am timestamptz not null default now(),
  unique (kunde_id, stand)
);
create index kaufkasten_staende_kunde on public.kaufkasten_staende (kunde_id, stand desc);

create table public.kaufkasten_werte (
  kunde_id uuid not null references public.kunden(id) on delete cascade,
  stand date not null,
  asin text not null,
  sku text,
  titel text,
  gruppe text,
  in_seller boolean not null default false,
  in_vendor boolean not null default false,
  seller_preis numeric, seller_bestand int, seller_status text, versandvorlage text, versand_eigen numeric,
  kk_preis numeric, kk_versand numeric, niedrigster_preis numeric, niedrigster_versand numeric,
  kk_inhaber text, kk_abgeleitet boolean not null default true,
  amazon_lieferbar text,
  vendor_bestand int, vendor_wartend int, vendor_offen_po int,
  seller_umsatz_30t numeric,
  primary key (kunde_id, stand, asin),
  foreign key (kunde_id, stand) references public.kaufkasten_staende (kunde_id, stand) on delete cascade
);
create index kaufkasten_werte_asin on public.kaufkasten_werte (kunde_id, asin, stand desc);

alter table public.kaufkasten_staende enable row level security;
alter table public.kaufkasten_werte enable row level security;

create policy kunde_lesen on public.kaufkasten_staende for select to authenticated
  using (kunde_id = public.meine_kunde_id() and sichtbar);
create policy team_alles on public.kaufkasten_staende for all to authenticated
  using (public.ist_team()) with check (public.ist_team());

create policy kunde_lesen on public.kaufkasten_werte for select to authenticated
  using (kunde_id = public.meine_kunde_id() and exists (
    select 1 from public.kaufkasten_staende s
    where s.kunde_id = kaufkasten_werte.kunde_id and s.stand = kaufkasten_werte.stand and s.sichtbar));
create policy team_alles on public.kaufkasten_werte for all to authenticated
  using (public.ist_team()) with check (public.ist_team());

revoke all on public.kaufkasten_staende from anon;
revoke all on public.kaufkasten_werte from anon;
grant select, insert, update, delete on public.kaufkasten_staende to authenticated;
grant select, insert, update, delete on public.kaufkasten_werte to authenticated;
grant all on public.kaufkasten_staende to service_role;
grant all on public.kaufkasten_werte to service_role;
