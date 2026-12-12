-- A sand surface read from an OSM tag must belong to a sport the sheet lists on sand: regular tennis is never played on sand (owner 2026-10-21),
-- so a surface=sand tag on a tennis / pickleball court is dropped in dim_court. Hand entries and venue pages (basis manual_*) may still state sand.
select m.venue_id, m.sport_name, m.surface_basis
from {{ ref('mart_venue_finder') }} m
join {{ ref('dim_sport') }} s on s.sport_name = m.sport_name
where m.has_sand_beach
  and m.surface_basis = 'osm_tag'
  and not s.plays_on_sand
  and (s.plays_on_concrete or s.plays_on_grass or s.special_surface is not null)
  -- a sport that inherits a sand court from one that plays on sand (Pitton from Badminton on a sand volleyball court) is fine
  and not exists (
      select 1
      from {{ ref('mart_venue_finder') }} m2
      join {{ ref('dim_sport') }} s2 on s2.sport_name = m2.sport_name
      where m2.venue_id = m.venue_id and m2.has_sand_beach and m2.surface_basis = 'osm_tag' and s2.plays_on_sand
  )
