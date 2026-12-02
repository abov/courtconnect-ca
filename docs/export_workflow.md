# Export workflow: seed merges reach the live map without a local build (owner 2026-12-02)

`.github/workflows/export-venues.yml` rebuilds `app/data/venues.json` (+ `changes.json`) from the full raw data after a data change merges, and opens a PR that merges once `dbt-build` is green. No schedule; it is the push-triggered half of ADR 0041.

- **Triggers:** a push to `main` touching `transform/seeds/**`, `models/**`, `macros/**` or `ingestion/export_app_data.py`; or run it by hand (Actions tab, "export-venues"). The export PR touches only `app/**`, so it does not retrigger itself. Merges close together share one run (concurrency group).
- **Raw data:** the `raw-data` release of this repo, downloaded by `cloud_bootstrap.py` with the built-in token: no secret, no second repo. Keep it current after every extract: `make push-data` (dry run first, then `ARGS=--push`; `docs/cloud_routines.md`).
- **Guards (any failure = no PR, the map keeps the last good export):** missing region files warn in `cloud_bootstrap.py`; `export_app_data.py` refuses a >20% regional drop; `ci/check_venue_drop.py` fails on a >10% drop vs main; then `check_export_fresh.py` and `build_changes.py --check`. No change beyond the `meta` line = no PR.
- **Merge:** the workflow starts `ci` on the branch and asks for auto-merge (squash). If the repo does not allow auto-merge, merge it yourself once `dbt-build` is green. Then confirm the Pages deploy.
- **Setup once (owner):** from the checkout that holds `data/raw`, run `make push-data` then `make push-data ARGS=--push` to create the release (about 655 MB upload). Optional: Settings > General > Allow auto-merge. Until the release exists the workflow fails in `cloud_bootstrap.py` with "raw-data release not available".
- **What still needs a local export:** a change the owner wants live before the workflow finishes; a new region, sport or monthly refresh (ADR 0041 decision 3).
