-- What the app queries: one row per (venue, sport) with the facts a player cares about:
-- how many courts, which surfaces (hard / clay / grass / sand / ...), indoor and/or outdoor, plus where the data came from.
with osm_facts as (
    select
        c.venue_id,
        b.sport_id,
        case when max(case when c.setting = 'indoor' then 1 else 0 end) = 1 then true
             when max(case when c.setting in ('outdoor', 'covered') then 1 else 0 end) = 1 then false end as has_indoor,   -- null = unknown
        max(case when c.setting in ('outdoor', 'likely_outdoor', 'covered') then 1 else 0 end) = 1  as has_outdoor,
        max(case when c.setting in ('outdoor', 'covered') then 1 else 0 end) = 1                    as has_outdoor_tagged,   -- outdoor from a tag, not the untagged-pitch assumption
        max(case when c.setting = 'covered' then 1 else 0 end) = 1                                  as has_covered,   -- roofed, open sides (OSM covered=yes); also counted in has_outdoor and has_outdoor_tagged
        max(case when c.setting = 'likely_indoor' then 1 else 0 end) = 1                            as has_indoor_in_building,   -- untagged pitch inside a mapped building (inferred)
        max(case when c.surface_type = 'sand' then 1 else 0 end) = 1                                as has_sand_beach,
        max(case when c.surface_type = 'clay' then 1 else 0 end) = 1                                as has_clay,
        max(case when c.surface_type = 'grass' then 1 else 0 end) = 1                               as has_grass,
        max(case when c.surface_type = 'hard' then 1 else 0 end) = 1                                as has_hard,
        max(case when c.surface_type = 'turf' then 1 else 0 end) = 1                                as has_turf
    from {{ ref('dim_court') }} c
    join {{ ref('bridge_court_sport') }} b on b.court_id = c.court_id
    group by 1, 2
),

-- A venue's own page states the setting (seeds/venue_setting.csv): confirmed, basis manual_seed. Keyed by the venue id or its 10-character app id
-- (the export's id), plus the pin position: a row is ignored once the pin has moved more than ~70 m. A blank sport applies to every sport there.
-- Rows combine per sport: indoor + outdoor = both. covered counts as outdoor (roofed, open sides), as with OSM tags.
seed_setting as (
    select
        bvs.venue_id,
        bvs.sport_id,
        max(case when o.setting in ('indoor', 'both') then 1 else 0 end) = 1             as is_indoor,
        max(case when o.setting in ('outdoor', 'covered', 'both') then 1 else 0 end) = 1 as is_outdoor,
        max(case when o.setting = 'covered' then 1 else 0 end) = 1                       as is_covered
    from {{ ref('venue_setting') }} o
    join {{ ref('dim_venue') }} dv
      on starts_with(dv.venue_id, trim(o.venue_id))
     and abs(dv.lat - o.lat) < 0.0007 and abs(dv.lon - o.lon) < 0.0007
    join {{ ref('bridge_venue_sport') }} bvs on bvs.venue_id = dv.venue_id
    join {{ ref('dim_sport') }} sp on sp.sport_id = bvs.sport_id
    where coalesce(trim(o.sport), '') = '' or sp.sport_name = trim(o.sport)
    group by 1, 2
),

-- Players' reports (seeds/venue_setting_reports.csv, written by ci/aggregate_setting_reports.py after a reviewed PR): used ONLY where nothing else states a setting
-- (no venue_setting row, no OSM tag, no hand-entered setting), so a report never overrides an official page or a tag. Basis community_report, shown as
-- "reported by players" (export bit 4096). Same keying as seed_setting.
report_setting as (
    select
        bvs.venue_id,
        bvs.sport_id,
        max(case when o.setting in ('indoor', 'both') then 1 else 0 end) = 1             as is_indoor,
        max(case when o.setting in ('outdoor', 'covered', 'both') then 1 else 0 end) = 1 as is_outdoor,
        max(case when o.setting = 'covered' then 1 else 0 end) = 1                       as is_covered,
        max(try_cast(o.last_report_on as date))                                          as report_on
    from {{ ref('venue_setting_reports') }} o
    join {{ ref('dim_venue') }} dv
      on starts_with(dv.venue_id, trim(o.venue_id))
     and abs(dv.lat - o.lat) < 0.0007 and abs(dv.lon - o.lon) < 0.0007
    join {{ ref('bridge_venue_sport') }} bvs on bvs.venue_id = dv.venue_id
    join {{ ref('dim_sport') }} sp on sp.sport_id = bvs.sport_id
    where coalesce(trim(o.sport), '') = '' or sp.sport_name = trim(o.sport)
    group by 1, 2
)

{% set reported -%}
(rs.venue_id is not null and ss.venue_id is null
 and (case when v.venue_source = 'manual' then v.indoor_basis = 'unknown' else f.has_indoor is null and not coalesce(f.has_outdoor_tagged, false) end))
{%- endset %}

select
    v.venue_id,
    coalesce(dn.display_name, v.venue_name, 'Unnamed courts')  as venue_name,   -- same-name inferred pins get a computed position + court-count suffix (int_venue_display_name); name_source stays inferred
    v.name_source,
    v.venue_source,
    v.venue_kind,
    s.sport_name,
    bvs.courts                                                as courts_for_sport,
    bvs.in_osm,
    bvs.in_places,
    bvs.in_manual,
    bvs.in_wall,
    bvs.in_courts,
    v.offerings,
    v.lat,
    v.lon,
    coalesce(cf.city_to, a.city)                              as city,   -- venue city, else the nearest address point's city; seeds/city_label_fixes.csv merges duplicate/sub-area labels
    v.region,                                                 -- CA / NV (ADR 0014)
    a.address_line,                                           -- own address, else the nearest Overture address (inferred); never a street for home-like pins
    a.address_source,
    a.address_distance_m,
    a.near_street,                                            -- road name only (inferred), for pins with no address; shown as "Near <street>"
    a.is_home_like,                                           -- likely a private residence court (ADR 0016): no street is ever inferred; the dashboard scorecard leaves these out of completeness
    v.website,
    v.website_status,
    case when v.website_status = 'dead' then null else v.website end   as website_usable,   -- hides links to domains that no longer exist
    v.phone,
    v.opening_hours,
    v.google_place_id,
    -- court-level facts come from OSM; hand-curated venues carry their own surface and setting
    -- a venue_setting row (the venue's own page) wins over both
    case when ss.venue_id is not null then ss.is_indoor
         when {{ reported }} then rs.is_indoor
         when v.venue_source = 'manual' then v.has_indoor else f.has_indoor end                       as has_indoor,   -- null = unknown (the export treats it as "not indoor")
    case when ss.venue_id is not null then 'manual_seed'
         when {{ reported }} then 'community_report'
         when v.venue_source = 'manual' then v.indoor_basis when f.has_indoor is not null then 'osm_tag' else 'unknown' end as indoor_basis,
    case when ss.venue_id is not null then ss.is_outdoor or coalesce(f.has_outdoor_tagged, false)
         when {{ reported }} then rs.is_outdoor
         when v.venue_source = 'manual' then v.has_outdoor else coalesce(f.has_outdoor, false) end   as has_outdoor,   -- includes likely_outdoor (inferred)
    case when ss.venue_id is not null then ss.is_outdoor or coalesce(f.has_outdoor_tagged, false)
         when {{ reported }} then rs.is_outdoor
         when v.venue_source = 'manual' then v.has_outdoor and v.indoor_basis <> 'unknown'
         else coalesce(f.has_outdoor_tagged, false) end       as has_outdoor_tagged,   -- outdoor stated by an OSM tag, a hand entry or a venue_setting row; false = inferred or unknown
    case when ss.venue_id is not null then ss.is_covered or coalesce(f.has_covered, false)
         when {{ reported }} then rs.is_covered
         when v.venue_source = 'manual' then v.has_covered else coalesce(f.has_covered, false) end    as has_covered,   -- a court is tagged (or a venue_setting row says) covered: roofed, open sides; still true in has_outdoor / has_outdoor_tagged
    -- INFERRED indoor, only where nothing states a setting (no indoor/outdoor tag, no hand-entered setting). Reason, strongest first:
    -- 'in_building': an untagged pitch for this sport has its centre inside a mapped building way (stg_osm_courts setting 'likely_indoor';
    --                such a pitch no longer counts as likely outdoor); 'sport': the sport sheet lists the sport as indoor-only
    -- (dim_sport.special_surface = 'indoor': squash, racquetball, 4-wall paddleball, ...) and the name has no "park"/"playground"; 'name': the
    -- venue's own name has the word "indoor" and not "outdoor". Never overrides has_indoor; the map labels it "Likely indoor (inferred: ...)".
    -- Kept tight on purpose: "club", "gym", "center" are not evidence. A venue can carry both this and the likely-outdoor assumption.
    case when ss.venue_id is null   -- no venue_setting row (that states the setting)
          and rs.venue_id is null   -- and no players' report
          and (case when v.venue_source = 'manual' then v.has_indoor else f.has_indoor end) is null
          and not (case when v.venue_source = 'manual' then v.has_outdoor and v.indoor_basis <> 'unknown'
                        else coalesce(f.has_outdoor_tagged, false) end)
    then case
        when coalesce(f.has_indoor_in_building, false) then 'in_building'
        when coalesce(s.special_surface, '') = 'indoor'   -- ...except at a named park or playground: city parks have outdoor racquetball walls (e.g. Craig Park, Fullerton)
             and not regexp_matches(lower(coalesce(v.venue_name, '')), '\b(park|playground)\b') then 'sport'
        when regexp_matches(lower(coalesce(v.venue_name, '')), '\bindoor\b') and not regexp_matches(lower(coalesce(v.venue_name, '')), 'outdoor') then 'name'
    end end                                                   as indoor_inferred_reason,
    indoor_inferred_reason is not null                        as indoor_inferred,
    case when v.venue_source = 'manual' then v.has_sand else coalesce(f.has_sand_beach, false) end   as has_sand_beach,
    coalesce(f.has_clay, false)                               as has_clay,
    coalesce(f.has_grass, false)                              as has_grass,
    coalesce(f.has_hard, false)                               as has_hard,
    coalesce(f.has_turf, false)                               as has_turf,
    v.has_lit_courts,
    v.has_unlit_courts,
    v.is_confirmed_public,
    v.has_free_courts,
    v.is_members_only,
    v.also_listed_as,
    case when {{ reported }} then rs.report_on end            as setting_report_on   -- date of the newest player report behind the setting; null = not from reports
from {{ ref('bridge_venue_sport') }} bvs
join {{ ref('dim_venue') }} v on v.venue_id = bvs.venue_id
join {{ ref('int_venue_address') }} a on a.venue_id = bvs.venue_id
left join {{ ref('int_venue_display_name') }} dn on dn.venue_id = bvs.venue_id
join {{ ref('dim_sport') }} s on s.sport_id = bvs.sport_id
left join {{ ref('city_label_fixes') }} cf on cf.region = v.region and lower(cf.city_from) = lower(a.city)
left join osm_facts f on f.venue_id = bvs.venue_id and f.sport_id = bvs.sport_id
left join seed_setting ss on ss.venue_id = bvs.venue_id and ss.sport_id = bvs.sport_id
left join report_setting rs on rs.venue_id = bvs.venue_id and rs.sport_id = bvs.sport_id
-- exclude_private_members = yes (Pitton on badminton courts): a members-only venue does not get the sport by inference, even when its
-- own court is unmarked; a seed row that lists the sport itself is kept.
-- Hitting walls (ADR 0032) are rows here too: venue_kind 'hitting_wall' venues, and wall-supported sports at court venues (in_wall, not in_courts).
-- The export still lists court venues only (step 3 of the plan turns the walls on), so it filters on venue_kind.
where not (
    v.is_members_only
    and not bvs.in_manual
    and s.sport_name in (select trim(also_sport) from {{ ref('sport_also_played') }} where lower(trim(coalesce(exclude_private_members, ''))) = 'yes')
)
-- Verified-only regions (var hide_unverified_regions, empty by default; ADR 0034): in a listed region an automatic OSM/Overture pin shows only when a hand-checked seed row backs it
-- (manual_venues.csv or venue_name_official.csv). Measured precision of the automatic layer was 1 in 5 (docs/mexico_metro_trial.md).
and (
    coalesce(v.region, '') not in ('{{ var("hide_unverified_regions") | join("', '") }}')
    or v.name_source = 'manual'
    or bvs.in_manual
)
