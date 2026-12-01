-- Indoor / outdoor (and playing-surface) coverage per region, counted in VENUES (what the map's Indoor / Outdoor / Unknown chips filter), so each indoor/outdoor pass shows its effect.
-- One bucket per venue, strongest evidence first across the venue's court sports (same bits as the export's surfaceMask):
--   indoor_confirmed (1) > indoor_inferred (512) > outdoor_confirmed (256: tag or hand entry) > outdoor_likely (2 without 256: untagged pitch assumed outdoor) > unknown.
-- Covered courts are tagged 'covered' upstream and count as outdoor confirmed (the export has no separate covered bit); add a bucket here when one exists.
-- Hitting-wall pins and wall-supported sports (no court record) are left out: a wall has no indoor/outdoor setting.
with per_venue as (
    select
        venue_id,
        any_value(region)                    as region,
        coalesce(bool_or(has_indoor), false) as indoor_confirmed,
        bool_or(indoor_inferred)             as indoor_inferred,
        bool_or(has_outdoor_tagged)          as outdoor_confirmed,
        bool_or(has_outdoor)                 as outdoor_any,
        bool_or(surface_basis in ('manual_seed', 'osm_tag', 'manual_entry')) as surface_stated,   -- playing surface: stated for some sport here
        bool_or(surface_inferred)            as surface_guessed
    from {{ ref('mart_venue_finder') }}
    where in_courts and venue_kind <> 'hitting_wall' and lat is not null and lon is not null
    group by venue_id
),
bucketed as (
    select
        coalesce(region, '?') as region,
        case when indoor_confirmed then 'indoor_confirmed'
             when coalesce(indoor_inferred, false) then 'indoor_inferred'
             when coalesce(outdoor_confirmed, false) then 'outdoor_confirmed'
             when coalesce(outdoor_any, false) then 'outdoor_likely'
             else 'unknown' end as bucket,
        case when surface_stated then 'surface_confirmed' when surface_guessed then 'surface_inferred' else 'surface_unknown' end as surface_bucket
    from per_venue
)
select
    region,
    count(*)                                                    as venues,
    count(*) filter (where bucket = 'indoor_confirmed')         as indoor_confirmed,
    count(*) filter (where bucket = 'indoor_inferred')          as indoor_inferred,
    count(*) filter (where bucket = 'outdoor_confirmed')        as outdoor_confirmed,
    count(*) filter (where bucket = 'outdoor_likely')           as outdoor_likely,
    count(*) filter (where bucket = 'unknown')                  as unknown,
    round(100.0 * count(*) filter (where bucket in ('indoor_confirmed', 'outdoor_confirmed')) / count(*), 1) as confirmed_pct,
    round(100.0 * count(*) filter (where bucket = 'unknown') / count(*), 1)                                  as unknown_pct,
    -- playing surface, one bucket per venue (a surface stated for any sport > inferred > unknown); what the Sand / Clay / Grass / Hard chips can match
    count(*) filter (where surface_bucket = 'surface_confirmed')  as surface_confirmed,
    count(*) filter (where surface_bucket = 'surface_inferred')   as surface_inferred,
    count(*) filter (where surface_bucket = 'surface_unknown')    as surface_unknown,
    round(100.0 * count(*) filter (where surface_bucket = 'surface_unknown') / count(*), 1)                  as surface_unknown_pct
from bucketed
group by region
