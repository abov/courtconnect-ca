-- seeds/venue_hours.csv: hours a venue's page states. Each row needs a dated quote, an https page and a pin that still matches a venue.
-- Whether `hours` parses is checked by ci/check_venue_hours.py (the same parser the export uses).
select venue_id, 'evidence or verified_on missing' as problem
from {{ ref('venue_hours') }} where coalesce(trim(evidence), '') = '' or try_cast(verified_on as date) is null
union all
select venue_id, 'source is not an https page'
from {{ ref('venue_hours') }} where not starts_with(lower(trim(source)), 'https://')
union all
select o.venue_id, 'no venue at this pin (moved or removed)'
from {{ ref('venue_hours') }} o
where not exists (select 1 from {{ ref('dim_venue') }} dv
                  where starts_with(dv.venue_id, trim(o.venue_id)) and abs(dv.lat - o.lat) < 0.0007 and abs(dv.lon - o.lon) < 0.0007)
