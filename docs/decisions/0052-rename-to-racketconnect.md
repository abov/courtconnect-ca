# 0052. Rename the technical names to RacketConnect

Date: 2026-12-11. Status: accepted (owner, chat 2026-12-11: option c, repo last; defaults for the open questions accepted). Owner request 2026-12-11: "Refactor everything to RacketConnect including the repo (I think) and update LinkedIn too". Reverses the "Kept" part of ADR 0029. The repo rename is the last step and the owner's action.

## Problem
ADR 0029 changed the display name only. Everything technical still says `courtconnect`, so the brand and the places people meet it (repo, site URL, User-Agent, dashboards) disagree. ADR 0029 kept the old names because renaming breaks worktrees, CI, routines and published links for no visitor-facing gain.

## Inventory (from Grep, 2026-12-11)
- **Repo and URLs:** `abov/courtconnect-ca` (56 tracked files mention it), `abov/courtconnect-data` (13 files), Pages `https://abov.github.io/courtconnect-ca/` (canonical, `og:url`, `og:image`/`twitter:image` share card, `llms.txt`, data-dictionary and dataset links; 46 non-docs files, 6 docs), issue-form links in `app/index.html`, the dashboard `basePath: /courtconnect-ca/dashboard` (`dashboard/evidence.config.yaml`), `/dbt-docs/`, `app/hub.html` (generated).
- **Technical names:** `courtconnect.duckdb` and `COURTCONNECT_DB`, dbt project and profile `courtconnect` (`transform/dbt_project.yml`, `profiles.yml`), the `courtconnect_map` exposure id, env vars `COURTCONNECT_DATA_DIR`, `_DATA_REPO`, `_DB`, `_USER_AGENT`, `view_db.bat`, `ingestion/cloud_bootstrap.py` and about 45 more files.
- **User-Agent:** `courtconnect-ca/0.1 (+https://github.com/abov/courtconnect-ca)` in `ingestion/useragent.py` and `CLAUDE.md`. A site that rate-limits or allowlists this UA by name sees a new client; the URL inside it must stay a live page (the redirect covers that).
- **Automation:** four workflows hard-code the repo (`event-source-watch`, `export-venues`, `live-events-watch`, `refresh-checks`), `.claude/hooks/guard.py`, the `ship-pr` and `dashboard` skills, the cloud routines' git sources and prompts, `gh api repos/abov/courtconnect-ca/...` calls in docs. The only Actions secret named in workflows is `GOATCOUNTER_API_TOKEN`. There is no `CODEOWNERS` file. Branch protection on `main` (`enforce_admins`, required `dbt-build`) is repo settings, not files.
- **Analytics and monitoring:** GoatCounter site `courts` (`courts.goatcounter.com`; `GOATCOUNTER_CODE` in `app/index.html`, `app/start.html`, `ingestion/extract_goatcounter.py`, `usage_daily.py`, `goat_report.py`, `usage-refresh.yml`), the usage dashboard that reads it, UptimeRobot monitors on the old URL (ADR 0037).
- **Browser storage:** `cc.start`, `cc.hash`, `cc_ask_profile` in `app/`. Existing visitors' saved answers live under those keys.
- **Text:** `docs/`, `README.md`, `docs/cloudflare_move.md` (parked; has a `/courtconnect-ca/*` rewrite). Older ADRs, `docs/archive/` and `docs/sessions/` stay as written (ADR 0029).

## Options
- **(a) Product name only (status quo).** No risk, mismatch stays.
- **(b) Rename user-facing text and docs, keep DB, dbt and env names.** Prose, User-Agent, docs/skills links, GoatCounter display name. Repo and Pages path stay. Low risk, but the repo and site URL, the two names people actually see, still say CourtConnect.
- **(c) Rename everything, including the GitHub repo.** Fully consistent; medium risk; about a weekend plus owner actions.

**Recommendation: (c) in two steps, repo rename last.** Internal renames first (reversible in one PR), the repo rename last because it is the only step that moves public URLs. If the owner prefers low risk, stop at (b). The cleanest way to remove the URL risk for good is a custom domain (ADR 0029 "Revisit"): then the repo name never reaches visitors. Suggested new name: `racketconnect` (the `-ca` no longer fits the scope), giving `https://abov.github.io/racketconnect/`.

### What a repo rename does (GitHub docs; re-check before doing it)
- **Redirected:** web URLs (issues, PRs, blob links) and git remotes. Update local remotes and the sandbox repo scope anyway.
- **Not redirected:** GitHub Pages. `abov.github.io/courtconnect-ca/` returns 404 after the rename, including `data/venues.json`, `llms.txt`, the share card and the dashboard. Anything that fetches the JSON directly breaks (a static host cannot redirect it). A stub at the old path cannot live in a new repo named `courtconnect-ca`: taking the old name ends the git/web redirects. Use the user-site repo `abov/abov.github.io` with `courtconnect-ca/index.html` doing a meta refresh plus JS to the new URL, keeping the query string and `#` hash.
- **Carried over:** Actions secrets, branch protection, Pages settings, issues, stars. After renaming, check `enforce_admins` and the required `dbt-build` check on `main` (the CLAUDE.md merge rule depends on them), run one workflow, and confirm Pages still deploys.
- **Not carried:** UptimeRobot monitors, PR subscriptions, cloud routine git sources, bookmarks. GoatCounter is keyed by site code, not the repo, but check its allowed-domains setting.
- **External links at risk:** anything pointing at the Pages URL (social posts, LinkedIn, directories, forum or OSM notes, search results). Web and issue links keep working; Pages links work only through the stub. Add `rel=canonical` on the new site; expect a search-traffic dip for some weeks.

### Pages path and storage
`/courtconnect-ca/` to `/racketconnect/` stays on the origin `abov.github.io`, so localStorage is shared and old keys stay readable. A custom domain is a new origin: saved answers are lost there (only a start answer and a profile; accepted). Either way, new code reads the old key as a fallback (`cc.start`, then the new key), writes the new one, and never deletes the old one in the same PR.

## Safe order of work
1. Owner answers the questions below. Check the name `racketconnect` is free on GitHub (ADR 0029 left that check undone).
2. PR 1, internal names: `RACKETCONNECT_*` env vars accepted with fallback to the old `COURTCONNECT_*`, User-Agent string, DB file name (`fresh_db.py`), dbt project/profile, exposure id. Needs `--full-refresh` and a fresh DB per worktree. `make build` and `check_export_fresh` green.
3. PR 2, user-facing: new localStorage keys with old-key fallback, GoatCounter display name (keep site code `courts`: changing it splits history), docs, skills, `make hub`.
4. PR 3, prepared but not merged until step 5: new URLs (canonical, `og:*`, `llms.txt`, dashboard `basePath`, workflows, issue links), plus the stub in `abov/abov.github.io`.
5. Owner renames the repo in Settings. Then: update remotes, merge PR 3, wait for the Pages deploy, publish the stub, check `enforce_admins`, re-point UptimeRobot, the routines and the sandbox repo scope. `courtconnect-data` stays unless the owner wants it renamed.
6. Check the live site, `data/venues.json`, `llms.txt`, the share card, `dashboard/usage` and `dashboard/quality`, the old URL through the stub (path, query, hash), and that `courts.goatcounter.com` counts a test visit from the new URL.

**Rollback:** rename the repo back (old redirects resume), revert PR 3, re-run the Pages deploy, delete the stub. PR 1 and 2 revert as ordinary PRs; the env-var and storage fallbacks keep old local config and visitor state working meanwhile. Keep the stub at the old path indefinitely once published.

## LinkedIn (owner action, outside the repo; the session does none of it)
- Company or profile name: "RacketConnect" (tagline "where to play racket sports" if wanted).
- Custom URL/handle: `linkedin.com/company/racketconnect` if free.
- Links: website and Featured/Projects entries to the new Pages URL, the GitHub link to the renamed repo, About text and logo if they still say CourtConnect.
- Do it after step 5 so links are not dead; refresh the link preview in LinkedIn's Post Inspector.

## Decisions (owner, 2026-12-11)
1. Scope: (c), internal names first, GitHub repo rename last.
2. Repo name: `racketconnect` (Pages path `/racketconnect/`). **Open check:** that the GitHub name `racketconnect` is free under `abov` is still not verified; do it before the rename.
3. No custom domain now; revisit once the names settle.
4. Keep a stub at the old Pages path forever.
5. GoatCounter site code stays `courts`.
6. `courtconnect-data` repo keeps its name.
7. Timing: PR 1 (internal names) and PR 2 (user-facing) can land any time; PR 3 and the rename only with no PR mid-flight and no merges to `main` between steps 4 and 6.
