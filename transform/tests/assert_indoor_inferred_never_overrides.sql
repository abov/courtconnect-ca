-- indoor_inferred is a guess for pins with no stated setting: it must never sit on a row where a tag or a hand entry says indoor/outdoor,
-- it must always carry its reason, and a reason must never appear without the flag.
select venue_id, sport_name, has_indoor, has_outdoor_tagged, indoor_inferred, indoor_inferred_reason
from {{ ref('mart_venue_finder') }}
where (indoor_inferred and (has_indoor is not null or has_outdoor_tagged))
   or (indoor_inferred is distinct from (indoor_inferred_reason is not null))
