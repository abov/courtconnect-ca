{{ config(severity='warn') }}
-- Posted schedules change: warn when a row has not been re-read for 90 days (the app also flags it as old).
select venue_key, sport, verified_on
from {{ ref('stg_open_play_schedule') }}
where verified_on < current_date - 90
