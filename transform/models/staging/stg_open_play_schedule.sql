-- Open-play / drop-in windows stated on a venue's own or an official page (transform/seeds/open_play_schedule.csv).
-- One row per sport, weekday set and time window. Times are local to the venue; the app works the time zone out from the pin.
select
    trim(venue_key)                         as venue_key,
    trim(sport)                             as sport,
    trim(weekdays)                          as weekdays,        -- Mon;Tue;... (semicolon list)
    trim(start)                             as start_time,      -- HH:MM 24 h, venue-local
    trim("end")                             as end_time,
    lower(trim(access))                     as access,          -- public | members | not_stated
    nullif(trim(note), '')                  as note,
    trim(source_name)                       as source_name,
    trim(source_url)                        as source_url,
    trim(evidence)                          as evidence,
    cast(trim(verified_on) as date)         as verified_on
from {{ ref('open_play_schedule') }}
