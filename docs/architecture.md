# Architecture

![Architecture diagram](architecture.svg)

The same flow as text:

```
Google Sheet (master sports list) ─┐
OpenStreetMap courts, walls (Overpass) ─┤
OpenStreetMap parks, schools, clubs ────┼─► RAW ─► STAGING ─► INTERMEDIATE ─► CORE ─► MARTS ─► export ─► venues.json ─► map
Overture places + addresses (S3) ───────┤  (landing) (clean)   (graph, joins)  (dims)  (what users read)
Census boundaries ──────────────────────┤
Hand-edited seeds (with evidence) ──────┘
   extract / sync (Python)               load (idempotent)        dbt: tests, docs, lineage
```

No server or API: the static page in `app/` reads one exported file, `app/data/venues.json`, hosted on GitHub Pages. The deploy splits it in two (`ingestion/split_app_data.py`) so phones load the pins first (`map.json`) and addresses and links after (`details.json`).

## Layers (dbt, DuckDB)

| Layer | Objects | Purpose |
|---|---|---|
| raw | OSM courts, walls and parents, Overture places and addresses, Census boundaries, `all_racquet`, tag maps (full list: `transform/models/sources.yml`) | Untouched source data. `all_racquet` is synced from the Google Sheet. |
| seeds | about 40 CSVs in `transform/seeds/`: `manual_venues`, `venue_actions`, `watch_events`, `social_events`, `venue_leads`, `place_sport_overrides`, `closed_places`, `sport_aliases` and others | Human knowledge as code. Every fact carries `evidence` + `verified_on`. |
| staging | `stg_*` (one per source or seed) | Typed, standardised, de-duplicated. Surface and indoor/outdoor derived here. |
| intermediate | `int_court_pairs`, `int_court_clusters`, `int_court_parent`, `int_place_venue_match`, `int_manual_venue_match`, `int_venue_address`, `int_wall_clusters` | Proximity graph, venue clustering, enclosing park / school / club, Overture-to-OSM matching, address tiers and the home-privacy check |
| core | `dim_venue`, `dim_court`, `dim_place`, `dim_sport`, `dim_wall`, `bridge_*`, `ref_sport_fit` | Business entities |
| marts | `mart_venue_finder`, `mart_court_finder`, `mart_venue_confidence`, `mart_sport_evidence`, `mart_venue_actions`, `mart_watch_events`, `mart_social_events`, `mart_wall_pins`, `mart_venue_leads`, `mart_places_to_review`, coverage and quality marts | What the export and reports read |

- `mart_venue_finder`: one row per (venue, sport), with surfaces, indoor/outdoor, address and website.
- `mart_court_finder`: one row per (court, sport), for drawing individual courts on a map.
- `mart_venue_confidence`: the rules-based trust score behind the pin styling (confirmed, business listing, inferred).
- `mart_sport_gaps`: every sport with an honest status (`covered`, `sparse`, `tagged_none_found`, `no_osm_tag`) and the next source to try.

Warehouse: **DuckDB only** (ADR 0018; Snowflake retired 2026-10-14, see ADR 0001 for the original plan). Existing `adapter.dispatch` macros stay; new SQL needs no engine-portable form.

## Lifecycle

1. **Sync** (twice a month, [`monthly_refresh.md`](monthly_refresh.md)): `make sync-sports`, `make extract`, `make load`.
2. **Fill**: Overture address points, reverse-geocode of blanks (cached Nominatim, 1 request a second), OSM parents, city from Census boundaries.
3. **Intake**: `make sync-reports` (approved community-form reports become seed edits) and `make issues` (read-only triage).
4. **Build**: `make build` runs seeds, models and tests.
5. **Export**: `make app-data` writes `venues.json`; it is committed.
6. **Measure**: `make quality` (scorecard with a 35-day freshness SLA), `make report`, `make eval-match`.
7. **Ship**: PR, CI, squash-merge; `pages.yml` deploys by itself when `app/**` changed.
8. **Monitor**: a free UptimeRobot check on the live map page and `venues.json` (ADR 0037); Elementary anomaly tests ([`data_observability.md`](data_observability.md)); the scorecard dashboard.

Between syncs, the suggest-a-change flow (ADR 0008) turns an approved issue into a one-row seed PR through `issue-to-pr.yml`. Issue text is untrusted and reaches the script through environment variables only.

## Scope and additions since the rename

- **Regions:** California, Nevada, Oregon, Washington, Idaho, Utah, Hawaii, Arizona, New Mexico, Texas, British Columbia and parts of Mexico (ADR 0028, 0034, 0035, 0038); the region list lives in `ingestion/regions.json`.
- **Hitting walls are venues** (ADR 0032): `int_wall_clusters`, `dim_wall` and `mart_wall_pins` feed wall pins and the `wl` field on court venues.
- **Racket vacations** (ADR 0036): `mart_racket_vacations`, link-out only, exported as `vacations`.
- **Contracts and checks:** the marts the export reads have dbt model contracts (`transform/models/schema.yml`), so a changed column fails the build.

## CI/CD (GitHub Actions)

- **`ci.yml`** (every PR, daily on main, and by hand) never calls live sources. It loads a small real-data sample (`ci/fixtures`, Pasadena area), runs the gate scripts, then `dbt build`. Path-aware (2026-12-04): when every file in a PR is `docs/**/*.md` or a root `*.md` (`ci/docs_only.py`), only the docs, seed-evidence and site gates run and the job still reports `dbt-build`; main pushes and manual runs run everything. Gates: seed evidence, sport names, export freshness, review-priority file, sync-reports test, gold-set match check, scorecard no-regression against main, and the offline LLM-reader guard rail.
- **`issue-to-pr.yml`**: approved issue to a PR that edits one seed row.
- **`venue-recheck.yml`** (3rd to 5th of each month, first day that runs wins; and by hand): `make reconfirm` on a GitHub runner, then a PR that re-dates rows in `manual_venues.csv` only; a guard fails the run if any row is added, removed or otherwise changed, and `venues.json` is never rebuilt there.
- **`usage-refresh.yml`** (Mondays, and by hand): `make usage` on a GitHub runner (needs the `GOATCOUNTER_API_TOKEN` repo secret), then a PR that changes only `docs/usage_daily.csv` and `docs/usage_events.csv`; a guard fails the run on any other change.
- **`pages.yml`**: builds dbt docs and deploys `app/` to GitHub Pages. Runs on every push to main that touches `app/**`, `dashboard/**` or the workflow, daily (dbt docs and dashboard trends catch up then) (so merging an app or export change publishes it), and by hand (`workflow_dispatch`), e.g. after a change under `transform/` that should reach the dbt docs.
- Never hand-resolve `venues.json` conflicts: take main's copy, rebuild, re-export.

## Data access, storage and privacy

- **In:** public and open sources only (OSM, Overture, Census, public pages, community reports). No Google Places (ADR 0005), no owner logins (ADR 0007), the project User-Agent only on outgoing requests.
- **Stored:** raw CSVs in one shared folder (the main checkout's `data/raw`), the DuckDB file per worktree (`make fresh-db` rebuilds it), seeds and `venues.json` in git.
- **Out:** one static JSON file. Phone numbers are never exported; residential homes show the city only.

## ML and agents

Models and LLMs only suggest; code, tests and people decide. See [`ml.md`](ml.md) (review-queue ranker, address fill, LLM page reader with quote checking), ADR 0017 (page reader), ADR 0019 and [`self_service_plan.md`](self_service_plan.md) (staged agent autonomy), and [`ml.md`](ml.md) (the order and case for AI taking over the project's work).

Decisions: [`docs/decisions`](decisions). Coverage: [`coverage_snapshot.md`](coverage_snapshot.md). Sports we cannot find: [`sport_name_review.md`](sport_name_review.md). All tools and strategies: [`tools_and_strategies.md`](tools_and_strategies.md).
