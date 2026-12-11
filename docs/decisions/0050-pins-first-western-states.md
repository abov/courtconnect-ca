# 0050. Pins first for the remaining western states

Date: 2026-12-11. Status: accepted; stage 1 data layer built for 11 states (this PR, 2026-12-11; no data extracted) (owner, 2026-12-11: "approve the split, keep ADR 0049's order"; items 3-5 below still open). Amends ADR 0049 ("Order") and the "done" rule in `docs/new_region_checklist.md`; ADR 0049's scope (the 14 states, all of each) is unchanged.

## Problem
ADR 0049 builds 14 states one at a time, each to full parity (est. 35-55 sessions). Until a state is finished, it is not on the map at all, although its automatic pins (OSM + Overture) cost almost nothing once the data layer exists. Most of the cost is local research (park and rec pages, walls, groups, courts coming soon).

## Decision (proposed)
Split each state into two stages and run stage 1 for all 14 states first.

**Stage 1: pins (all 14 states, batched).**
- One owner session on the owner's PC verifies every OSM relation ID and bbox on Overpass (the cloud proxy blocks it) and records them in one place. No ID is guessed (ADR 0049).
- One data-layer PR (or two, east/west halves) adds all `regions.json` entries, FIPS codes, `dbt_project.yml` regions, `ci/check_regions.py` border tests (including cross-state metros: Kansas City, St. Louis, Fargo-Moorhead, Texarkana), `ci/fixtures` rows, state outlines, ZIPs and places, and the region sentence.
- Extract and load the OSM courts and Overture places for the new states, then reverse-geocode and parents scripts. Pins follow the one rule for every region (ADR 0034): automatic pins show labelled inferred; no inferred street for home-like pins.
- Alaska (antimeridian bbox, home shortcut) and Louisiana (east bank) keep their own PRs, as ADR 0049 says.
- The home view frames all covered states. A state in stage 1 is labelled on the map and in `docs/status.md` as "automatic pins only: research not done", never as covered.

**Nationwide sweeps (once, not per state).** Done after stage 1 for every covered state at once:
- Gym chains (`docs/gym_chain_scan.md`): Life Time, 24 Hour, LA Fitness and the rest.
- National-body calendars: USTA, USA Pickleball, USA Table Tennis, USA Badminton, USA Padel, handball and racquetball associations (`watch_events.csv`).
- OSM walls extract: `extract_osm_walls.py --area <name>` for each state.
- Chains and national bodies only; operator is not venue (owner 2026-10-17) still applies.

**Stage 2: parity (one state per session, ADR 0049 order).** The full `docs/new_region_checklist.md` section 2 for the state: parks and rec, hand-added walls, link-outs, events and groups, arenas, padel and the other sports, courts coming soon, leads. Stage 2 ends with `ci/region_parity.py --region XX --strict` passing.

## What changes in the rules
- A state may be on the map in stage 1 before parity. It is not "done" until stage 2 passes; the PR says "stage 1 only" and lists every open item.
- `ci/region_parity.py --strict` stays the gate for "done". It must not be loosened. A `--stage1` mode that checks only the data-layer items (outline, home view, region text, fixtures, border tests) is needed so stage 1 can be checked, and so the Arizona failure (PR #525: border hidden by the home view) cannot repeat.
- The checklist's "never call a state done with an unlisted zero" stands; stage 1 states are "not done" by definition.
- No change to: ADR 0005 (no Google Places), ADR 0007 (no owner logins), no partnership emails, project User-Agent only.

## Why
- Users in 14 states see pins months sooner; the 35-55 sessions are spread over time instead of gating all visibility.
- One Overpass session and one data-layer review replace 14.
- Sweeps by chain or national body are the same work in every state; doing them once is cheaper than 14 times.

## Risks
- Automatic pins alone are thin and noisy (no walls, few link-outs, home-like pins). Mitigation: labelled inferred everywhere; the map says research is not done for the state.
- Arizona's lesson: a data layer without a checked home view looks broken. Mitigation: the `--stage1` check and the "open the map" step from the checklist run before merge.
- Raw-data size and extract time grow with 14 states. Mitigation: extract in batches; `make extract` is not run without the owner's go (CLAUDE.md).
- A state stuck in stage 1 could look like coverage. Mitigation: a status line per state in `docs/status.md`, and a stage-1 label in the app.

## Owner rulings (2026-12-11)
1. The split is approved: stage 1 for all 14 states, then stage 2 per state.
2. Stage 2 keeps ADR 0049's order (Colorado first).

## Open items for the owner
3. How stage 1 states show in the app: a "pins only" note in the region text, or a state-level badge.
4. Louisiana and Alaska: in the first batch, or after the 12 simpler states.
5. A date for the Overpass session on the owner's PC.

## Hand-off
Built (2026-12-11, stage 1 data layer only, no data extracted) for MN, IA, MO, AR, KS, NE, OK, SD, ND, MT, WY: `regions.json` (bbox, fips, cache name; `relation` null, `defer` true), dbt `regions` var, border test points in `ci/check_regions.py`, state outlines, ZIPs and places (Census), CI fixture rows, the region sentence ("the western and central US, British Columbia and parts of Mexico"), picker and About notes in `app/index.html`, and `ci/region_parity.py --stage1`. Owner defaults used: short region sentence; home view not widened (only its north edge, 49.3 to 49.7, so Minnesota's Northwest Angle clears the 0.25 margin); "automatic pins only: research not done" About line per state.
Borders are bbox plus Census 2023 cartographic lines (local, not committed), not OSM: no relation ID was guessed.
Open: (1) Overpass session on the owner's PC: relation IDs and real borders for these 11 and the rest; (2) extract/load/parents/reverse-geocode for the 11 (`make extract` is not run without the owner's go; drop `defer` then); (3) link-domain batching under `ci/check_new_links.py`'s 50-domain limit (`ingestion/link_holdback.txt`); (4) Louisiana and Alaska, own PRs; (5) stage 2 per state. `python ci/region_parity.py --stage1` is the check for stage 1.
