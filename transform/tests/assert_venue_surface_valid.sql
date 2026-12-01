-- seeds/venue_surface.csv: a playing surface a venue's own page states. Each row needs a known surface, a dated quote, and a sport that exists.
select venue_id, 'surface not hard/clay/grass/turf/sand' as problem
from {{ ref('venue_surface') }} where surface not in ('hard', 'clay', 'grass', 'turf', 'sand')
union all
select venue_id, 'evidence or verified_on missing'
from {{ ref('venue_surface') }} where coalesce(trim(evidence), '') = '' or try_cast(verified_on as date) is null
union all
select o.venue_id, 'unknown sport'
from {{ ref('venue_surface') }} o
where coalesce(trim(o.sport), '') <> '' and not exists (select 1 from {{ ref('dim_sport') }} s where s.sport_name = trim(o.sport))
