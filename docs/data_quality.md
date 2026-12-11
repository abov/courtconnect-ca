# Data quality scorecard

Generated 2026-12-11 by `make quality` (`ingestion/export_quality_scorecard.py`) from the current DuckDB build. Targets are stated service levels, not guarantees: they are set in the script and a breach is reported, not hidden.

## Service levels

| Measure | Now | Target | Status |
|---|---|---|---|
| OSM extract age | 9 days | <= 90 days | OK |
| Oldest current link-out check | 62 days | <= 60 days | **BREACH** |
| Oldest upcoming-event check | 29 days | <= 14 days | **BREACH** |
| Oldest current social-series check | 51 days | <= 35 days | **BREACH** |
| Website link-check age | 43 days | <= 60 days | OK |
| Dead venue websites (of checked) | 0.0 % | <= 10.0 % | OK |
| Venues seen in the last 35 days | 97.1 % | >= 99.0 % | **BREACH** |
| Venues with a real name | 26.7 % | >= 20.0 % | OK |

**4 of 8 service levels met.**

## Coverage

- Venues on the map: **29,795** (25,746 in OpenStreetMap, 3,914 in Overture places, 2,790 hand-curated; sources overlap).
- Of those, hitting-wall venues (ADR 0032; a wall that stands at no listed court venue): **497**; court venues: **29,298**.
- Venues with a real name: **7,950** (26.7%). The rest carry a name guessed from the park or school, or none. Counted as real: named by a source or person, or inside a named sports centre, community centre or club/resort.
- Venues with a usable website: **5,079** (17.0%).
- Sports on the sheet: **84**; with at least one venue: **47**; empty: **37**.

## Indoor / outdoor setting (venues)

- All regions: **5.1%** of venues have a confirmed setting (tag or hand entry); **7.7%** have none, not even an inferred one. Likely-outdoor (untagged pitch) and inferred-indoor venues count as neither: they are guesses, labelled inferred on the map.

| Region | Venues | Confirmed % | Unknown % | Indoor confirmed | Indoor inferred | Outdoor confirmed | Outdoor likely | Unknown |
|---|---|---|---|---|---|---|---|---|
| CA | 10,020 | 4.4 | 5.5 | 198 | 115 | 240 | 8,919 | 548 |
| TX | 5,551 | 2.8 | 5.4 | 120 | 41 | 34 | 5,057 | 299 |
| MX | 3,157 | 11.4 | 30.3 | 125 | 300 | 235 | 1,541 | 956 |
| AZ | 2,238 | 3.3 | 3.8 | 38 | 24 | 35 | 2,055 | 86 |
| WA | 2,084 | 5.8 | 4.4 | 91 | 27 | 29 | 1,846 | 91 |
| UT | 1,609 | 2.2 | 3.7 | 29 | 10 | 6 | 1,505 | 59 |
| BC | 1,362 | 9.0 | 4.0 | 63 | 43 | 59 | 1,143 | 54 |
| OR | 1,163 | 8.0 | 4.8 | 65 | 8 | 28 | 1,006 | 56 |
| NV | 564 | 7.6 | 6.9 | 27 | 10 | 16 | 472 | 39 |
| ID | 549 | 2.0 | 4.0 | 9 | 5 | 2 | 511 | 22 |
| NM | 538 | 6.1 | 3.5 | 28 | 6 | 5 | 480 | 19 |
| HI | 463 | 5.2 | 8.9 | 16 | 2 | 8 | 396 | 41 |

Falling unknown % is the goal of each indoor/outdoor pass. History: [setting_buckets_trend.csv](setting_buckets_trend.csv).

## Trust labels (hand-curated venues)

| Confirmation | Venues |
|---|---|
| official | 2675 |
| reported | 593 |
| visited | 3 |

Visited = seen in person; official = stated on the operator's own page; reported = told to us, not verified. Inferred data is labeled inferred on the map and never counted as confirmed.

Community reports: **0** venues reported by 1 person, **0** by 2 or more (2+ independent reports let a reviewer consider raising the level; nothing is raised automatically).

## Confidence bands (all venues, inferred)

Rule-based score from `mart_venue_confidence` (rules_v2): high >= 60, medium 30-59, low < 30. It is an inferred heuristic for prioritizing review, not a probability; it is not shown on the map.

| Band | All | AZ | BC | CA | HI | ID | MX | NM | NV | OR | TX | UT | WA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| high | 1,973 | 101 | 153 | 605 | 29 | 12 | 413 | 48 | 89 | 177 | 197 | 16 | 133 |
| medium | 2,545 | 111 | 112 | 754 | 55 | 14 | 620 | 23 | 57 | 78 | 495 | 48 | 178 |
| low | 25,310 | 2,034 | 1,107 | 9,086 | 382 | 523 | 2,124 | 467 | 419 | 963 | 4,870 | 1,546 | 1,789 |
| total | 29,828 | 2,246 | 1,372 | 10,445 | 466 | 549 | 3,157 | 538 | 565 | 1,218 | 5,562 | 1,610 | 2,100 |

## Freshness

- OSM extract: 9 days old.
- Current link-outs: 1060; 71 older than 60 days.
- Upcoming events: 86; 52 not re-checked in 14+ days.
- Current social series: 174; 51 not re-checked in 35+ days.
- Website liveness check: 43 days old; 0 of 1020 checked venue sites dead (0.0%).
- Venues seen by any source in the last 35 days: 28,970 of 29,828 (97.1%); oldest date 2026-10-10; 3 undated. Sources: OSM extract date, Overture release date, hand-added confirmation, link-out check (monthly runbook: docs/monthly_refresh.md).

Stale or undated venues (first 25):

| Venue | Source | Last seen |
|---|---|---|
| Beach Tennis San Diego courts (Brighton Ave, Ocean Beach) | manual | undated |
| Manhattan Heights Park | manual | undated |
| PDR | manual | undated |
| Prince O' Whales | manual | 2026-10-10 |
| 24 Hour Fitness Glendale Super Sport | manual | 2026-10-14 |
| Betty Ainsworth Sports Center (City of Hawthorne) | manual | 2026-10-14 |
| Ramona Park (City of Hawthorne) | manual | 2026-10-14 |
| Valley View Recreation Center | manual | 2026-10-14 |
| Central YMCA | manual | 2026-10-15 |
| East Valley Family YMCA | manual | 2026-10-15 |
| El Camino YMCA | manual | 2026-10-15 |
| Embarcadero YMCA | manual | 2026-10-15 |
| Lewis & Joan Platt East Palo Alto Family YMCA | manual | 2026-10-15 |
| Northwest YMCA | manual | 2026-10-15 |
| Palo Alto Family YMCA | manual | 2026-10-15 |
| Pleasant Hill YMCA | manual | 2026-10-15 |
| Presidio Community YMCA (Main Post) | manual | 2026-10-15 |
| Presidio Community YMCA Letterman Gym | manual | 2026-10-15 |
| Sequoia YMCA | manual | 2026-10-15 |
| South Valley Family YMCA | manual | 2026-10-15 |
| Southwest YMCA | manual | 2026-10-15 |
| Stonestown Family YMCA | manual | 2026-10-15 |
| Stuart M. Ketchum Downtown YMCA | manual | 2026-10-15 |
| Blooming Cactus Park | manual | 2026-10-16 |
| Chula Vista Community Park | manual | 2026-10-16 |

## Open leads

| Status | Leads |
|---|---|
| new | 423 |
| resolved | 167 |
| needs_location | 73 |
| needs_visit | 67 |
| rejected | 16 |
| confirmed | 12 |

## Tests

Last dbt run: 446 tests passed, 1 warned, 0 failed.

History: [data_quality_trend.csv](data_quality_trend.csv) (one row per run).
