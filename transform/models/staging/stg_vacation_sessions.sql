-- Camp session dates as the camp's own page states them (owner 2026-12-10, ADR 0047): one row per start-end pair, from seeds/vacation_sessions.csv.
-- Only rows whose page lists dates; resorts and "dates not posted" camps have none (never guessed). The date picker matches a camp when a session overlaps the picked days.
select
    trim(vacation_key)                                        as vacation_key,
    md5('vacation/' || trim(vacation_key))                   as vacation_id,
    cast(start_date as date)                                  as start_date,
    cast(end_date as date)                                    as end_date,
    nullif(trim(session_label), '')                           as session_label,
    nullif(trim(evidence), '')                                as evidence,
    cast(verified_on as date)                                 as verified_on
from {{ ref('vacation_sessions') }}
