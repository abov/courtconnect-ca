# Cloudflare Pages move (parked backup)


Note 2026-12-11: the repo and Pages path become `racketconnect` (ADR 0052); every `/courtconnect-ca/` path below would read `/racketconnect/`.
Status: **parked 2026-12-08, not in use.** Owner decision 2026-12-08: the move was too cumbersome. The repo stays public and GitHub Pages (<https://abov.github.io/courtconnect-ca/>) is the one live site. This page keeps what is needed to bring Cloudflare back if we ever switch again.

## Why we looked at it
On GitHub Free a private repo loses three things this project uses: GitHub Pages (map, `/dashboard/`, `/dbt-docs/`), branch protection on `main` (`enforce_admins`, required `dbt-build`, which the `CLAUDE.md` merge rule relies on) and unlimited Actions minutes (private: 2,000 min/month; this repo ran ~2,500 workflow runs 2026-11-08..12-08). A public repo keeps all three; GitHub Pro (~$4/month) would too.

## What existed (2026-12-08)
- Cloudflare Pages project `racketconnect` (Direct Upload), URL `https://racketconnect.pages.dev/`, free subdomain, no custom domain. Repo secrets `CLOUDFLARE_API_TOKEN` (*Cloudflare Pages: Edit* only) and `CLOUDFLARE_ACCOUNT_ID`.
- PRs: #1293 (`app/_redirects`), #1294 (plan), #1296 (deploy step), #1297 (deploy before `configure-pages`), #1298 + #1299 (25 MiB cap, jsDelivr redirect), #1305 (link switch). Removed again when parked.

## Cloudflare notes
- Files over 25 MiB are rejected. The dashboard's DuckDB wasm is ~33 MiB, so the deploy left it off and redirected it to the byte-identical npm file on jsDelivr (CORS open, `application/wasm`).
- A Direct Upload project "cannot switch to Git integration later" (Cloudflare docs, checked 2026-12-08): letting Cloudflare build the site needs a new Git-integrated project (new name = new URL, or delete `racketconnect` and hope the name frees up).
- Free plan: 500 builds/month (turn preview deployments off; use build watch paths `app/**`, `dashboard/**`), 20 min build limit. Each `wrangler pages deploy` replaces the whole site.

## Restore recipe
1. Owner: recreate or reuse project `racketconnect` and the two repo secrets.
2. Put `app/_redirects` back (GitHub Pages ignores it):

```
# Cloudflare Pages only (GitHub Pages ignores this file).
# The site is built with GitHub Pages absolute paths (the Evidence dashboard's basePath is /courtconnect-ca/dashboard),
# so on Cloudflare, where the same files sit at the root, rewrite that prefix away. 200 = serve, not redirect.
/courtconnect-ca/* /:splat 200
```

3. In `.github/workflows/pages.yml`, build job, after the `split_app_data.py` step and before `actions/configure-pages`, add:

```yaml
      # Mirror the same build to Cloudflare Pages (project: racketconnect), alongside GitHub Pages (docs/cloudflare_move.md step 2).
      # app/_redirects rewrites the /courtconnect-ca/ prefix away so the dashboard and dbt docs resolve at the Cloudflare root.
      # No secrets, or Cloudflare down: the step warns and the GitHub Pages deploy still runs.
      - name: Deploy to Cloudflare Pages
        continue-on-error: true
        env: {CLOUDFLARE_API_TOKEN: "${{ secrets.CLOUDFLARE_API_TOKEN }}", CLOUDFLARE_ACCOUNT_ID: "${{ secrets.CLOUDFLARE_ACCOUNT_ID }}"}
        run: |
          if [ -z "$CLOUDFLARE_API_TOKEN" ] || [ -z "$CLOUDFLARE_ACCOUNT_ID" ]; then echo "no Cloudflare secrets; skipping Cloudflare deploy"; exit 0; fi
          npx --yes wrangler@4 pages project create racketconnect --production-branch main 2>/dev/null || echo "project racketconnect already exists"
          # Cloudflare Pages rejects any file over 25 MiB (first deploy 2026-12-08); the dashboard's DuckDB wasm is ~33 MiB. Leave such files off
          # the Cloudflare copy and redirect each to the byte-identical npm file on jsDelivr (CORS open, application/wasm). GitHub Pages keeps its own copy.
          cf="$RUNNER_TEMP/cf"; rm -rf "$cf" && mkdir -p "$cf" && cp -r app/. "$cf/"
          ver=$(node -p "require('./dashboard/node_modules/@duckdb/duckdb-wasm/package.json').version")
          : > "$RUNNER_TEMP/big"
          find "$cf" -type f -size +24M | while read -r f; do
            src="dashboard/node_modules/@duckdb/duckdb-wasm/dist/$(basename "$f" | cut -d. -f1).wasm"
            cmp -s "$f" "$src" || { echo "::error::${f#$cf/} is over 25 MiB and not a stock duckdb-wasm file"; exit 1; }
            rel=${f#$cf}; url="https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@$ver/dist/$(basename "$src")"
            echo "::warning::left off Cloudflare (over 25 MiB), redirected to jsDelivr: ${rel#/}"
            printf '%s %s 302\n/courtconnect-ca%s %s 302\n' "$rel" "$url" "$rel" "$url" >> "$RUNNER_TEMP/big"
            rm "$f"
          done
          cat "$RUNNER_TEMP/big" "$cf/_redirects" > "$RUNNER_TEMP/r" && mv "$RUNNER_TEMP/r" "$cf/_redirects"
          npx --yes wrangler@4 pages deploy "$cf" --project-name racketconnect --branch main --commit-dirty=true
```

4. Link switch (#1305; `git show 968309f`): replace `https://abov.github.io/courtconnect-ca/` with `https://racketconnect.pages.dev/` (no `/courtconnect-ca/` prefix) in canonical/og/twitter tags of `app/index.html`, `app/how-its-built.html`, `app/run-history.html`; `app/llms.txt`; `SITE` and the URL regexes in `ci/check_docs_hub.py`; `LIVE_URL` in `ci/check_live_events.py`; `STUB`, `SITE` and the `PAGE` canonical in `ingestion/build_hub_page.py`; `transform/models/exposures.yml`; `README.md`; `docs/README.md`, `docs/feedback.md`, `docs/goat_analysis.md`, `docs/ops_metrics.md`, ADR 0037; `dashboard/README.md` and `dashboard/pages/*.md`; `.claude/skills/dashboard` and `ship-pr`. Then `make hub` (regenerates `app/hub.html`, `app/all-docs.html`) and `python ci/check_docs_hub.py`. Keep the User-Agent string and github.com repo links.
5. Owner: repo homepage, GoatCounter site settings, the two UptimeRobot monitors (ADR 0037).
6. Before any switch to private: replace or drop links that need a public repo (suggest-a-change PR flow, ADR 0008; issue links; "Edit on GitHub"; `ci/fixtures` links), and settle the merge gate (step 5 below).

## Step 4 (Actions minutes), short note
Measured 2026-12-08: ~4,000 billed min/month after #1301, ~3,450 after #1308/#1310 (export twice a day, PR unstick and live-events watch every 12 h). The cuts only mattered for a private repo; with the repo public, minutes are unlimited again. The cuts stay as they are; reconsider them only if the faster cadence is missed.

## Step 5 (merge gate without branch protection)
Only relevant if the repo goes private on Free: GitHub Pro, or a session rule that never merges unless `dbt-build` is green (`ship-pr` already checks), plus a `CLAUDE.md` update.
