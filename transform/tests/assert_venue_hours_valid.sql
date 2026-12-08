-- seeds/venue_hours.csv: hours a venue's page states. Each row needs a dated quote, an https page.
-- Whether `hours` parses is checked by ci/check_venue_hours.py (the same parser the export uses).
select venue_id, 'evidence or verified_on missing' as problem
from {{ ref('venue_hours') }} where coalesce(trim(evidence), '') = '' or try_cast(verified_on as date) is null
union all
select venue_id, 'source is not an https page'
from {{ ref('venue_hours') }} where not starts_with(lower(trim(source)), 'https://')
