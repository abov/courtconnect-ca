{{ config(severity='warn') }}
-- A venue_surface row that no longer reaches a pin (moved > ~70 m, merged into another id, or the sport left the venue) does nothing: re-check it.
-- Warn, not fail: CI builds on fixtures, where the real pins are absent.
select o.venue_id, o.sport
from {{ ref('venue_surface') }} o
where not exists (
    select 1 from {{ ref('mart_venue_finder') }} m
    where starts_with(m.venue_id, trim(o.venue_id)) and m.surface_basis = 'manual_seed'
      and (coalesce(trim(o.sport), '') = '' or m.sport_name = trim(o.sport)))
