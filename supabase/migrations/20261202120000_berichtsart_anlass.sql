-- Neue Berichtsart „Anlass“: eigene Auswertung je Anlass (z. B. Black Friday Woche, Prime Deal Days), im Portal vergleichbar wie Wochen und Monate
alter table public.berichte drop constraint if exists berichte_art_check;
alter table public.berichte
  add constraint berichte_art_check check (art in ('wochenstand', 'monatsauswertung', 'terminnotiz', 'listingcheck', 'konzept', 'anlass'));
