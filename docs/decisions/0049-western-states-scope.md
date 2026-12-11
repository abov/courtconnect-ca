# 0049. Remaining western states: scope and order

Date: 2026-12-09. Status: accepted (owner, 2026-12-09: "complete all of Louisiana and include Alaska as well", after the proposal to cover every US state west of the Mississippi). Extends ADR 0014 and 0028 (US states); their rules carry over unchanged, including "full CA parity" per state, resorts case by case, and no Google Places data. This ADR overrides the 2026-11-13 note that Colorado, Oklahoma and Montana were off (owner 2026-12-09).

## Scope
Fourteen US states are not yet on the map. All of each state is in scope, not only its western part:

Minnesota, Iowa, Missouri, Arkansas, Louisiana, Kansas, Nebraska, Oklahoma, South Dakota, North Dakota, Montana, Wyoming, Colorado, Alaska.

- **Louisiana:** the whole state, including the part east of the Mississippi (owner ruling). Its east side is still reached through the same per-state checklist.
- **Alaska:** the whole state, including the Aleutians and the Southeast panhandle (owner ruling).
- **Already built, not repeated:** CA, NV, OR, WA, HI, AZ, ID, UT, NM, TX, and British Columbia (ADR 0042).
- **Not in scope:** the rest of Canada and Mexico beyond the ADR 0034 pilot. Illinois, Wisconsin and the states east of the river are outside this ADR.

## Why this shape
Each state follows `docs/new_region_checklist.md` in full: data layer, extract, home view, region text, research passes (facilities, walls, events, groups, padel, courts coming soon, leads) and `ci/region_parity.py --region XX --strict`. No state is "done" with an unlisted zero. Nothing about the checklist is relaxed for the larger or more remote states.

## Order
*Amended by ADR 0050 (2026-12-11): the data layer and automatic pins for all 14 states come first (stage 1); the order below applies to each state's research and parity (stage 2).*

One state at a time, one state per session (as in ADR 0038 and 0039). Order is by proximity to a finished region and by metro size, so the shared shortcuts and lessons carry forward:

1. Colorado (borders NM and UT; Denver)
2. Oklahoma (borders TX and NM; Oklahoma City, Tulsa)
3. Kansas (Wichita, Kansas City metro)
4. Missouri (St. Louis, Kansas City)
5. Minnesota (Minneapolis-St. Paul)
6. Iowa (Des Moines)
7. Nebraska (Omaha, Lincoln)
8. Arkansas (Little Rock, Fayetteville)
9. Louisiana (New Orleans, Baton Rouge, Shreveport; statewide)
10. Montana (Billings, Missoula)
11. Wyoming (Cheyenne, Casper)
12. South Dakota (Sioux Falls)
13. North Dakota (Fargo)
14. Alaska (Anchorage, Fairbanks, Juneau; statewide)

Louisiana and Alaska are later in the order because they need more decisions (below) and a new kind of shortcut.

## What is different for each new state
- **Census FIPS codes** (for `regions.json` `fips`): Minnesota 27, Iowa 19, Missouri 29, Arkansas 05, Louisiana 22, Kansas 20, Nebraska 31, Oklahoma 40, South Dakota 46, North Dakota 38, Montana 30, Wyoming 56, Colorado 08, Alaska 02. These are the standard Census state codes; check each against the Census file the extract reads before use.
- **OSM border relation IDs and bounding boxes:** not yet looked up. Each one is verified on Overpass (as in ADR 0028) on the owner's PC, because the cloud proxy blocks Overpass. No ID is guessed in this ADR.
- **Alaska's bounding box crosses the 180 degree line** (the Aleutians lie on both sides). A plain `[south, west, north, east]` box will not cover it. The data layer needs a split box or a box that wraps the antimeridian, decided in Alaska's own PR. Its home view also needs a shortcut like Hawaii's (`home_shortcut`), since the map cannot frame the state with the mainland view.
- **Louisiana** is flat and low; venues cluster in the south and along I-10 and I-20. Its research passes follow the same checklist, with the east bank of the river included.
- **Metros** (`regions.json` `metros`) are added per state: at least the largest city and any metro that crosses a state line (for example Kansas City, St. Louis, Fargo-Moorhead, Texarkana). Cross-state metros follow the Portland rule in ADR 0028.
- **Border tests** in `ci/check_regions.py` for each state, including neighbours across each border (for example Kansas City MO vs KS, Fargo ND vs Moorhead MN, Texarkana TX vs AR).

## Effort (estimate, not measured)
Each state is one data-layer PR plus several research sessions. Earlier states took 2-4 sessions each (NM and TX took more). Rough total for these 14 states: 35-55 sessions. Alaska and Louisiana are the largest; Wyoming, the Dakotas and Montana are the smallest by venue count. These numbers will be revised after the first state (Colorado) is measured.

## Open items for the owner
- None blocking the start. Colorado can begin as soon as the first session runs.
- Resorts and hotel courts in any state (including Alaska lodges and Montana or Wyoming resorts): case by case under ADR 0028. Hawaii-style "ask the owner first" applies only to Hawaii.
- Military bases in these states: ADR 0014 rule (public pages only).
- Whether Louisiana and Alaska need a separate home-view design beyond the shortcut: decided in their own PRs, not here.

## Constraints that do not change
- Public pages and community reports only; no owner logins (ADR 0007); no partnership or data-license emails; no Google Places (ADR 0005).
- Requests use the project User-Agent only: `courtconnect-ca/0.1 (+https://github.com/abov/courtconnect-ca)`.
- Overture + OSM for the base layer; leads that cannot be settled go to `venue_leads.csv`.
- Parity is a gate: a state is done only when `--strict` passes or each zero is logged in `ci/parity_logged_empty.csv`.

## Hand-off
This ADR is the scope only. No data has been pulled. The next step is Colorado's data layer (OSM relation ID and bounding box verified on Overpass, then the `regions.json` entry and CI test points), in its own session.
