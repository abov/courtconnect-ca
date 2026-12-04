-- A window must have valid weekdays, HH:MM times and end after start (a window that crosses midnight is entered as two rows).
select venue_key, sport, weekdays, start_time, end_time
from {{ ref('stg_open_play_schedule') }}
where not regexp_full_match(start_time, '([01]?[0-9]|2[0-3]):[0-5][0-9]')
   or not regexp_full_match(end_time, '(([01]?[0-9]|2[0-3]):[0-5][0-9]|24:00)')
   or cast(split_part(end_time, ':', 1) as integer) * 60 + cast(split_part(end_time, ':', 2) as integer)
      <= cast(split_part(start_time, ':', 1) as integer) * 60 + cast(split_part(start_time, ':', 2) as integer)
   or not regexp_full_match(weekdays, '(Mon|Tue|Wed|Thu|Fri|Sat|Sun)(;(Mon|Tue|Wed|Thu|Fri|Sat|Sun))*')
