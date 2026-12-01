-- seeds/venue_setting.csv: a setting a venue's own page states. Each row needs a known setting, a dated quote, and a sport that exists.
select venue_id, 'setting not indoor/outdoor/covered/both' as problem
from {{ ref('venue_setting') }} where setting not in ('indoor', 'outdoor', 'covered', 'both')
union all
select venue_id, 'evidence or verified_on missing'
from {{ ref('venue_setting') }} where coalesce(trim(evidence), '') = '' or try_cast(verified_on as date) is null
union all
select o.venue_id, 'unknown sport'
from {{ ref('venue_setting') }} o
where coalesce(trim(o.sport), '') <> '' and not exists (select 1 from {{ ref('dim_sport') }} s where s.sport_name = trim(o.sport))
