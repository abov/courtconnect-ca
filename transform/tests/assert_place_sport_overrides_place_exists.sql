-- Every override points at a live Overture place, except places Overture dropped:
-- those rows stay as human evidence and overture_gone_places flags them for review (ADR 0026).
select o.place_id, o.sport, o.verdict
from {{ ref('place_sport_overrides') }} o
left join {{ ref('stg_overture_places') }} p using (place_id)
where p.place_id is null
  and o.place_id not in (select place_id from {{ ref('overture_gone_places') }})
