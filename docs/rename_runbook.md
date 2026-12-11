# Owner runbook: rename the repo to `racketconnect` (ADR 0052 steps 5-6)

Order matters. The PR "URLs to racketconnect" must NOT merge before step 1. No other PR mid-flight, no merges to `main` between steps 1 and 4.

1. GitHub: repo Settings > General > Repository name > `racketconnect`. (Keep `courtconnect-data` and GoatCounter site `courts`.) Pages is now `https://abov.github.io/racketconnect/` once the next deploy runs; the old path 404s until step 4.
2. Local: `git remote set-url origin https://github.com/abov/racketconnect.git` in every clone and worktree.
3. Merge the URL PR (`dbt-build` green), then wait for the Pages deploy (`pages.yml`) and open the new site.
4. Publish the stub: copy `docs/redirect_stub/courtconnect-ca/` into the root of `abov/abov.github.io` and push (details in `docs/redirect_stub/README.md`). Do not delete it later.
5. Check on `racketconnect`: Settings > Branches: `enforce_admins` on and `dbt-build` required for `main`; run one workflow (e.g. `export-venues`) and see it pass.
6. Re-point: UptimeRobot monitors to the new URL; cloud routines' git sources and the sandbox repo scope to `abov/racketconnect`; the Claude GitHub App if it lists the repo by name; courts.goatcounter.com > Settings: allowed domains still include `abov.github.io`.
7. Live check: map, `data/venues.json`, `llms.txt`, `share-card.png`, `dashboard/usage`, `dashboard/quality`, the old URL via the stub (path, `?query`, `#hash`), and a test visit counted in GoatCounter.
8. Then LinkedIn (ADR 0052): new links, refresh Post Inspector.

Rollback: rename the repo back (old redirects resume), revert the URL PR, re-run the Pages deploy, delete the stub.
