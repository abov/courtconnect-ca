{{ config(severity='warn') }}
-- Hand-entered setting, surface and court-count rows are re-read monthly where their evidence links a page
-- (ingestion/reconfirm_setting_rows.py). Warn when a row was last checked 90+ days ago: a row with no page link is
-- never re-read by the script, so it shows here until a person re-dates it or removes it.
select 'venue_setting' as seed, venue_id, sport, verified_on
from {{ ref('venue_setting') }}
where cast(verified_on as date) < current_date - 90
union all
select 'venue_surface', venue_id, sport, verified_on
from {{ ref('venue_surface') }}
where cast(verified_on as date) < current_date - 90
union all
select 'venue_court_counts', venue_id, sport, verified_on
from {{ ref('venue_court_counts') }}
where cast(verified_on as date) < current_date - 90
