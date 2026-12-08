{{ config(severity='warn') }}
-- Posted hours go stale (new season, new owner, new schedule). Warn when a row has not been re-read for 90 days (re-check the page and re-date it, or delete the row).
select venue_id, hours, verified_on
from {{ ref('venue_hours') }}
where cast(verified_on as date) < current_date - 90
