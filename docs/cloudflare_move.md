# Move hosting to Cloudflare Pages, then make the repo private

Started 2026-12-08. Goal: the live site no longer depends on GitHub Pages, so the repo can go private. #1293 (`app/_redirects`) was the first step.

URL (owner 2026-12-08): the free `https://racketconnect.pages.dev/`, no paid domain. A custom domain later only changes the links in step 3.

Done: step 1 (secrets set, project `racketconnect` created 2026-12-08); step 2 deploys alongside GitHub Pages (#1296, #1297). Cloudflare caps files at 25 MiB, so the ~33 MiB DuckDB wasm of the dashboard redirects to the identical npm file on jsDelivr (`pages.yml`).

## Why the order matters
On a free GitHub plan a private repo loses three things this project uses:
- **GitHub Pages**: the map, `/dashboard/` and `/dbt-docs/` all go offline (and the `_redirects` from #1293 point at them).
- **Branch protection on `main`** (`enforce_admins`, required `dbt-build`): not offered for private repos on Free. The merge rule in `CLAUDE.md` relies on it.
- **Unlimited Actions minutes**: private repos get 2,000 min/month on Free. This repo ran ~2,500 workflow runs from 2026-11-08 to 2026-12-08 (8 scheduled workflows plus CI), so it would run out.

So: either GitHub Pro (~$4/month keeps Pages, protection and 3,000 min) or move everything first. This plan is the move.

## Steps
1. **Owner (Cloudflare dashboard):** create a Pages project (Direct Upload), note the project name; create an API token with *Cloudflare Pages: Edit* only; add repo secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.
2. **`pages.yml`:** keep the build job; deploy the same `_site` folder with `wrangler pages deploy` (cloudflare/wrangler-action) instead of `deploy-pages`, so the map, dashboard and dbt docs all ship to Cloudflare. Then delete `app/_redirects`.
3. **Links:** replace `abov.github.io/courtconnect-ca` (~53 hits in html/js/py/md/yml) with the new URL; update the repo homepage, GoatCounter site settings and the `useragent.py` contact if it changes. Keep GitHub Pages running in parallel until the new URL is checked.
   Done 2026-12-08: every `abov.github.io/courtconnect-ca` link in html/js/py/md/yml (canonical/og tags, `llms.txt`, README, docs, dashboard pages, skills, `check_live_events.py`, hub checks) now points at `https://racketconnect.pages.dev` without the `/courtconnect-ca/` prefix. `useragent.py` still names the GitHub repo: change it in step 6. Owner-only, still open: repo homepage setting, GoatCounter site settings, the two UptimeRobot monitors (ADR 0037).
4. **Actions minutes** (first cut 2026-12-08, #1301: CI no longer re-runs on push to main (daily run instead), PR unstick off push, Pages push builds only for `app/**`/`dashboard/**`).
   Measured 2026-12-08 (`gh api .../actions/runs`, 3,230 runs 11-08..12-08; billed = each job rounded up, from ~60 sampled job timings): ~660 merges to main and ~950 PR CI runs a month. Billed before the cut ~6,000 min (CI on PRs ~1,650 at 1.7/run, CI on main pushes ~1,300, Pages ~1,900 at 3.6/run with build+deploy jobs, PR unstick on push ~600, export-venues ~600 at 4.5/run).
   Projection after #1301 and this pass, at the same volume: **~4,000 billed min/month**: CI on PRs ~1,650; Pages ~1,500 (381 pushes/month still touch `app/**`, mostly the `venues.json` export PRs, plus the daily rebuild); export-venues ~600 (~135 runs: the concurrency group collapses back-to-back seed merges); daily CI ~90; PR unstick ~60; live events ~60; monthly/weekly jobs (refresh-checks, venue-recheck, audit, usage, watchdog, event-source watch) ~100. Dependabot runs are not billed.
   Cut in this pass: PR unstick every 12 h (was 4 h), live events watch every 12 h (was 6 h; its alert still fires once a row is 30 h late). Saves ~180.
   Owner 2026-12-08: the repo stays on GitHub Free (no Pro), so cut to under 2,000.
   Done (second pass): `export-venues.yml` runs at 01:41 and 13:41 UTC instead of per seed merge (owner lifted the 2026-12-02 "no schedule" ruling); a ~1 min `check` job stops the run when no data input changed since the last export. Map data can trail main by up to 12 h; commit `venues.json` in the PR to ship today. Saves ~550: export ~600 -> ~290 (60 checks + ~50 exports), export PR CI ~230 -> ~85, Pages pushes from export PRs ~85 fewer (~300).
   **Projection now: ~3,450 billed min/month** (PR CI ~1,500, Pages ~1,200, export ~290, the rest ~460 as above).
   Open, owner decision: **Cloudflare builds the site instead of Actions** (Pages ~1,200 -> ~120 for a daily job). Checked 2026-12-08 in the Cloudflare docs: a Direct Upload project "cannot switch to Git integration later", so it needs a new Git-integrated project. Either (a) a new name, so a new URL and step 3 again, or (b) delete the `racketconnect` Direct Upload project and create the Git-integrated one under the same name, which keeps `racketconnect.pages.dev` only if Cloudflare frees the name (not documented; GitHub Pages stays live meanwhile). Owner does the dashboard steps either way. Constraints for the build: 500 builds/month on Free (turn preview deployments off, ~950 PR pushes a month; build watch paths `app/**`, `dashboard/**`; the docs don't say whether skipped builds count), 20 min build limit, 25 MiB per file (keep the jsDelivr redirect). A Git project still accepts `wrangler pages deploy`, but each deploy replaces the whole site, so the dashboard and dbt docs (need the GitHub token and GoatCounter secret) must reach the Cloudflare build: the daily `pages.yml` run would publish them as a release tarball that the Cloudflare build downloads (needs a read-only token as a Cloudflare build secret once the repo is private).
   **Remaining gap after that: ~350 min/month**, almost all PR CI (~1,500 at ~1.7/run). Options (owner): a lighter PR check for docs-only and data-only diffs, or fewer, larger PRs.
5. **Merge gate without branch protection:** decide (owner): GitHub Pro, or a session rule that never merges unless `dbt-build` is green (the `ship-pr` skill already checks), and update `CLAUDE.md` Merging line.
6. **Links that need a public repo:** the suggest-a-change form -> PR flow (ADR 0008), issue links, "Edit on GitHub" and `ci/fixtures` links on the site stop working for visitors once private. List and replace or drop them.
7. **LAST STEP, owner:** GitHub Settings > General > Danger Zone > *Change visibility* > Private. Then check the live Cloudflare site, a PR merge and one scheduled workflow.
