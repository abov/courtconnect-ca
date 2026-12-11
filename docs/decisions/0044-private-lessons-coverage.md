# 0044. Private lessons coverage: most venues offer them, the map shows almost none

Date: 2026-12-04. Status: accepted (owner, 2026-12-11); option 3 first slice built. Built: seed `lesson_likely_rules.csv`, export key `lk`, popup line, "+ likely lessons (inferred)" chip next to Private lessons. Coverage line built (`make quality`, per region: confirmed, likely, none). Option 2, CA tennis, first batch (2026-12-11): 18 confirmed `private_lesson` rows from the venues' own pages (San Diego, LA, Bay Area),; pages that were unreachable or did not state private lessons were skipped. Option 2, TX tennis (2026-12-11): 22 more confirmed rows (Dallas-Fort Worth, Houston, Austin, San Antonio area) from the venues' own pages; same skip rule. More passes (other metros, sports, regions) not done yet.

## Context
The "Private lessons" offering (`L` in `venues.json`, chip in Filters) shows on only 10 of ~29,800 venues in the 2026-12-04 export: 6 in CA, 3 in NV, 1 in MX, none in OR, WA, AZ, TX, UT, NM, ID, HI or BC. Owner's observation: most clubs, tennis centres, academies and padel/pickleball facilities offer private lessons, so the filter and the venue popup understate them badly.

Why it is thin: an offering exists only when a hand-checked row says so. `L` comes from `manual_venues.offerings` or a `venue_actions.csv` row of type `private_lesson` (10 of 1,065 rows; `ingestion/export_app_data.py`, `ACTION_OFFER`). Each row needs the venue's own page, `evidence` and `verified_on`. Nothing is inferred from venue type, and no dataset we may use (OSM, Overture; ADR 0005) states lessons per venue. Reading ~30,000 pages is not realistic, and "honesty over polish" forbids showing a guess as confirmed.

## Options (to decide before building)
1. **Inferred "likely" tag.** A separate offering state, e.g. `L?`, set by rule for venue types where lessons are near-universal (named club, academy, tennis/padel/pickleball centre, school or resort with a website; not a lone public court, park court or home-like pin). Shown as "Private lessons: likely (inferred), ask the venue". The filter offers "Confirmed only" and "Include likely". A confirmed row always overrides it, and so does a verified "no".
2. **Verify from venue pages, per region.** Add confirmed `private_lesson` rows to `venue_actions.csv`, one region or sport per session, starting with the densest (CA, TX, AZ tennis and padel clubs with websites). Sourced and honest but slow; reaches "all regions" only over many sessions.
3. **Both:** ship option 1 for every region, then upgrade venues to confirmed through option 2 passes. Recommended starting point.
4. **Treat as confirmed.** Rejected unless the owner rules otherwise: it presents a guess as fact (CLAUDE.md honesty rule) and breaks ADR 0034's labelling of inferred data.

## Decision (proposed)
Option 3, with these rules when accepted:
- Inference is by venue type and sport only, via a seed-driven rule (e.g. `lesson_likely_rules.csv`: sport + venue kind + minimum signals), the same for every region (ADR 0034 one-rule principle). No per-region hiding.
- The inferred tag never sets `L`; it uses its own field so confirmed data, counts and the Ask box stay clean. The popup and filter label it as inferred, never "offers".
- RacketConnect still links out only: no booking, no prices unless a page states them. A likely tag links to the venue's own website, not to a booking flow.
- Confirmed rows are added per region with `verified_on` and evidence as today; a coverage line per region (confirmed, likely, none) goes in `make quality`.
- Coaches without a court address stay rejected (ADR 0016); a coach who names a venue is a lead for that venue, and can confirm lessons there.

## Defaults taken (owner 2026-12-11)
- "Likely" is acceptable, labelled inferred. Venue kinds: a named venue with a website, not home-like, whose name says club, academy or centre (or the sport's own name for padel, badminton, squash, table tennis). Park courts and school names are excluded by `name_exclude`. Sports: tennis, pickleball, padel, badminton, squash, table tennis. Resorts and hotels stay out until a rule row names them.

## Open questions (answered by the defaults above)
- Is "likely" acceptable at all, or only confirmed rows (option 2)?
- Which venue kinds count as near-universal (clubs and academies yes; public park courts no; gyms, resorts, hotels case by case, ADR 0028)?
- Should the popup show likely lessons for every sport, or only sports where coaching is the norm (tennis, pickleball, padel, badminton, squash, table tennis)?

## Consequences
- Fixes the visible gap in every region at once without claiming facts we have not read; the confirmed layer keeps growing underneath.
- Adds one inferred field and a filter state to the app, the `map.json`/`details.json` export (`docs/architecture.md`; no written size limit) and the data dictionary.
- Until built, the Private lessons chip and "Offers lessons/play" copy keep understating availability.
