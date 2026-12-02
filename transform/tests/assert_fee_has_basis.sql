-- Free / paid is only set when something backs it (fee_basis); unknown must leave both false, and a seed row must name its source.
select venue_id, sport_name, has_free_courts, has_paid_courts, fee_basis, fee_source
from {{ ref('mart_venue_finder') }}
where (fee_basis = 'unknown' and (has_free_courts or has_paid_courts))
   or (fee_basis <> 'unknown' and not has_free_courts and not has_paid_courts)
   or (fee_basis = 'manual_seed' and (fee_source is null or fee_verified_on is null))
