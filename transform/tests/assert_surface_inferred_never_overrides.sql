-- surface_inferred is a guess for venue-sports with no stated surface: it must never carry a confirmed basis (OSM tag, hand entry, venue_surface row),
-- must always carry its reason, and each reason sets exactly its own surface (no stray clay or grass, which are never inferred).
select venue_id, sport_name, surface_basis, surface_inferred, surface_inferred_reason
from {{ ref('mart_venue_finder') }}
where (surface_inferred and surface_basis <> 'inferred')
   or (surface_basis = 'inferred' and not surface_inferred)
   or (surface_inferred is distinct from (surface_inferred_reason is not null))
   or (surface_inferred and (has_clay or has_grass))
   or (surface_inferred_reason = 'sport_turf' and not (has_turf and not has_hard and not has_sand_beach))
   or (surface_inferred_reason = 'sport_sand' and not (has_sand_beach and not has_hard and not has_turf))
   or (surface_inferred_reason in ('basketball', 'sport_hard', 'park_tennis') and not (has_hard and not has_turf and not has_sand_beach))
   or (surface_basis = 'unknown' and (has_hard or has_clay or has_grass or has_turf or has_sand_beach))
