-- A surface=sand tag only counts as sand where it can be true: a court tagged only with sports whose sheet row lists a surface but not sand
-- (Tennis, Pickleball, ...) is not a sand court; regular tennis is never played on sand (owner 2026-10-21), so the tag is a mis-tag (clay,
-- sand-filled turf, a copied tag). Such a court gets surface 'unknown' (nothing stated, so the labelled inference may apply) and
-- surface_sand_dropped = true. Any tagged sport that plays on sand (Beach Tennis, Badminton, Volleyball, ...) keeps the tag.
with court_sports as (
    select
        sc.court_id,
        bool_or(ds.plays_on_sand)                                                                               as any_sand_sport,
        bool_or(not ds.plays_on_sand and (ds.plays_on_concrete or ds.plays_on_grass or ds.special_surface is not null)) as any_no_sand_sport
    from {{ ref('stg_osm_courts') }} sc
    cross join unnest(string_split(sc.sport_tag_delimited, ';')) as t(tag)
    join {{ ref('osm_sport_map') }} m on m.osm_sport_key = t.tag
    join {{ ref('dim_sport') }} ds on ds.sport_name = m.sport
    where sc.surface_type = 'sand'
    group by 1
)

select
    c.court_id,
    k.cluster_label                                           as venue_key,
    md5(k.cluster_label)                                      as venue_id,
    c.record_kind,
    c.court_name,
    c.lat,
    c.lon,
    case when cs.any_no_sand_sport and not cs.any_sand_sport then 'unknown' else c.surface_type end as surface_type,
    coalesce(cs.any_no_sand_sport and not cs.any_sand_sport, false)  as surface_sand_dropped,
    c.setting,
    c.is_lit,
    c.is_unlit,
    c.access_type,
    c.is_free,
    c.operator_name,
    try_cast(c.courts_count_raw as integer)                   as courts_count,
    c.osm_leisure_type,
    c.website,
    c.phone,
    c.opening_hours,
    c.address_line,
    c.city,
    p.parent_name,
    p.parent_kind,
    p.parent_area,
    c.extracted_at,
    c.region
from {{ ref('stg_osm_courts') }} c
join {{ ref('int_court_clusters') }} k on k.court_id = c.court_id
left join {{ ref('int_court_parent') }} p on p.court_id = c.court_id
left join court_sports cs on cs.court_id = c.court_id
