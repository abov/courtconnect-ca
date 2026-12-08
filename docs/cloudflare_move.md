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
4. **Actions minutes** (first cut 2026-12-08: ~4,600 wall-clock min/month at 11/27–12/08 merge rates; CI no longer re-runs on push to main (daily run instead), PR unstick every 4 h instead of per push, Pages push builds only for `app/**`/`dashboard/**`. Re-measure after a month.): count real minutes per workflow (`gh api repos/abov/courtconnect-ca/actions/runs` timing), cut or merge scheduled ones until the month fits 2,000 min, or decide on Pro.
5. **Merge gate without branch protection:** decide (owner): GitHub Pro, or a session rule that never merges unless `dbt-build` is green (the `ship-pr` skill already checks), and update `CLAUDE.md` Merging line.
6. **Links that need a public repo:** the suggest-a-change form -> PR flow (ADR 0008), issue links, "Edit on GitHub" and `ci/fixtures` links on the site stop working for visitors once private. List and replace or drop them.
7. **LAST STEP, owner:** GitHub Settings > General > Danger Zone > *Change visibility* > Private. Then check the live Cloudflare site, a PR merge and one scheduled workflow.
