-- The indoor/outdoor buckets must add up to the venue total, per region and overall, and the total must equal the court venues on the map (hitting-wall and wall-only pins excluded).
with m as (
    select region, venues, indoor_confirmed + indoor_inferred + outdoor_confirmed + outdoor_likely + unknown as bucket_sum,
           surface_confirmed + surface_inferred + surface_unknown as surface_sum
    from {{ ref('mart_venue_setting_coverage') }}
),
expected as (
    select count(distinct venue_id) as n
    from {{ ref('mart_venue_finder') }}
    where in_courts and venue_kind <> 'hitting_wall' and lat is not null and lon is not null
)
select region, venues, bucket_sum from m where venues <> bucket_sum or venues <> surface_sum
union all
select 'ALL', (select sum(venues) from m), (select n from expected) where (select sum(venues) from m) <> (select n from expected)
