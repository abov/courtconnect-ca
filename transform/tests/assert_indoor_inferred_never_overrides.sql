-- indoor_inferred is a guess for pins with no stated setting: it must never sit on a row where a tag or a hand entry says indoor/outdoor.
select venue_id, sport_name, has_indoor, has_outdoor_tagged
from {{ ref('mart_venue_finder') }}
where indoor_inferred and (has_indoor is not null or has_outdoor_tagged)
