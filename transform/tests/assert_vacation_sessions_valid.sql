-- Fails on a camp session row that cannot be trusted: a vacation_key not in racket_vacations, a row on a resort (resorts carry no dates,
-- owner 2026-12-10), an end before the start, a session over 120 days (a typo), or no evidence / verified_on.
select s.vacation_key, 'unknown vacation_key' as problem
from {{ ref('stg_vacation_sessions') }} s left join {{ ref('stg_racket_vacations') }} v using (vacation_key)
where v.vacation_key is null
union all
select s.vacation_key, 'session dates on a ' || v.kind || ' (camps only)'
from {{ ref('stg_vacation_sessions') }} s join {{ ref('stg_racket_vacations') }} v using (vacation_key)
where v.kind <> 'camp'
union all
select vacation_key, 'missing or reversed dates' from {{ ref('stg_vacation_sessions') }}
where start_date is null or end_date is null or end_date < start_date or end_date - start_date > 120
union all
select vacation_key, 'missing evidence or verified_on' from {{ ref('stg_vacation_sessions') }}
where evidence is null or verified_on is null
