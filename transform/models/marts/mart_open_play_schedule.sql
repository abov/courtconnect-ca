-- Open-play windows keyed by the venue id the map uses (a hand-added venue merged into an OSM/Overture venue resolves to that venue).
select
    mm.effective_venue_id as venue_id,
    s.venue_key,
    s.sport,
    s.weekdays,
    s.start_time,
    s.end_time,
    s.access,
    s.note,
    s.source_name,
    s.source_url,
    s.evidence,
    s.verified_on,
    s.verified_on < current_date - 90 as is_stale
from {{ ref('stg_open_play_schedule') }} s
join {{ ref('int_manual_venue_match') }} mm on mm.venue_key = s.venue_key
