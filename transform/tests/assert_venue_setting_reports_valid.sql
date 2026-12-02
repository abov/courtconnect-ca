-- seeds/venue_setting_reports.csv: a known setting, at least 2 agreeing reporters, a date, evidence saying "community report", and a sport that exists.
select venue_id, 'setting not indoor/outdoor/covered/both' as problem
from {{ ref('venue_setting_reports') }} where setting not in ('indoor', 'outdoor', 'covered', 'both')
union all
select venue_id, 'fewer than 2 reporters'
from {{ ref('venue_setting_reports') }} where coalesce(reports, 0) < 2
union all
select venue_id, 'evidence must start with "community report" and dates must be set'
from {{ ref('venue_setting_reports') }}
where lower(coalesce(trim(evidence), '')) not like 'community report%' or try_cast(last_report_on as date) is null or try_cast(verified_on as date) is null
union all
select o.venue_id, 'unknown sport'
from {{ ref('venue_setting_reports') }} o
where coalesce(trim(o.sport), '') <> '' and not exists (select 1 from {{ ref('dim_sport') }} s where s.sport_name = trim(o.sport))
