-- 'likely_indoor' (inside a mapped building) is INFERRED: it may only sit on a pitch that has no indoor / covered / building tag at all,
-- so it never replaces what OSM states.
select c.court_id, c.setting, r.indoor, r.covered, r.building, r.leisure
from {{ ref('stg_osm_courts') }} c
join {{ source('raw', 'osm_courts') }} r on r.osm_type || '/' || cast(r.osm_id as varchar) = c.court_id
where c.setting = 'likely_indoor'
  and (r.indoor is not null or r.covered is not null or r.building is not null or r.leisure <> 'pitch' or c.host_building_id is null)
