-- Guard against the same facility being listed twice (e.g. one school's courts as three pins, or two Overture listings of
-- one address). Two venues with the same name within 150 m fail the build; fix by merging (int_court_pairs / dim_place)
-- or, for hand-added venues, by an entry in manual_venue_matches / a name fix. Hand-added pairs are left to review.
-- Two hitting-wall pins named after the same school or park (int_wall_parent) are separate walls, told apart by int_venue_display_name.
{% set d %}sqrt(power((a.lat - b.lat) * 110540, 2) + power((a.lon - b.lon) * cos(radians(a.lat)) * 111320, 2)){% endset %}
select a.venue_id as venue_a, b.venue_id as venue_b, a.venue_name, round({{ d }}) as distance_m
from {{ ref('dim_venue') }} a
join {{ ref('dim_venue') }} b
  on a.venue_id < b.venue_id
 and lower(a.venue_name) = lower(b.venue_name)
 and abs(a.lat - b.lat) < 0.002 and abs(a.lon - b.lon) < 0.003
where {{ d }} <= 150
  and not (a.venue_source = 'manual' and b.venue_source = 'manual')
  and not (a.venue_kind = 'hitting_wall' and b.venue_kind = 'hitting_wall' and a.name_source = 'enclosing_feature' and b.name_source = 'enclosing_feature')
  and a.name_source <> 'unnamed' and b.name_source <> 'unnamed'
  -- pairs hand-checked as separate facilities that share a generic name (seeds/court_pair_not_duplicate.csv, keyed by any court of each pin)
  and not exists (
      select 1 from {{ ref('court_pair_not_duplicate') }} s
      join {{ ref('dim_court') }} ca on ca.court_id in (s.court_id_a, s.court_id_b)
      join {{ ref('dim_court') }} cb on cb.court_id in (s.court_id_a, s.court_id_b) and cb.court_id <> ca.court_id
      where ca.venue_id = a.venue_id and cb.venue_id = b.venue_id)
