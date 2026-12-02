-- A venue action must point at a venue we hold, link out over https, and have sane dates.
-- Rows on places Overture dropped (overture_gone_places) stay as evidence; the closure signal flags them for review (ADR 0026).
select a.action_key, 'venue not found' as problem
from {{ ref('stg_venue_actions') }} a
join {{ ref('venue_actions') }} s on s.action_key = a.action_key
where a.venue_id is null
  and not (lower(trim(s.venue_ref_type)) = 'place'
           and trim(s.venue_ref) in (select place_id from {{ ref('overture_gone_places') }}))
union all
select action_key, 'link is not https' from {{ ref('stg_venue_actions') }} where url is null or url not like 'https://%'
union all
select action_key, 'end before start' from {{ ref('stg_venue_actions') }} where start_date is not null and end_date is not null and end_date < start_date
union all
select action_key, 'action_key not unique'
from {{ ref('stg_venue_actions') }} group by action_key having count(*) > 1
