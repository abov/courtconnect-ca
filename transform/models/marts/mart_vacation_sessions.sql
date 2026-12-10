-- Session dates of the vacations the map shows (verified rows only, ADR 0036 / 0047). Link-out only: dates are the camp's own, availability is not known.
select
    s.vacation_id,
    s.start_date,
    s.end_date,
    s.session_label
from {{ ref('stg_vacation_sessions') }} s
join {{ ref('mart_racket_vacations') }} v on v.vacation_id = s.vacation_id
