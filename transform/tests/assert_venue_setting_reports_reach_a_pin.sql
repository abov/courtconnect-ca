{{ config(severity='warn') }}
-- A venue_setting_reports row that no longer changes a pin (moved > ~70 m, merged into another id, or a tag / page / hand entry now states the setting) does nothing:
-- delete it or re-check it. Warn, not fail: CI builds on fixtures, where the real pins are absent.
select o.venue_id, o.sport
from {{ ref('venue_setting_reports') }} o
where not exists (
    select 1 from {{ ref('mart_venue_finder') }} m
    where starts_with(m.venue_id, trim(o.venue_id)) and m.indoor_basis = 'community_report'
      and (coalesce(trim(o.sport), '') = '' or m.sport_name = trim(o.sport)))
