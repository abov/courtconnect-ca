---
name: dashboard
description: Open, run or refresh the RacketConnect Evidence dashboards (data quality scorecard and the GoatCounter usage page), local or production. Use when the user says "dashboard", "usage dashboard", "how many visitors", "link-out rate", "run the dashboard locally", or asks for the dashboard links.
---

# RacketConnect dashboards

Production (GitHub Pages, rebuilt on every relevant push to main and daily 11:17 UTC; each page shows a "production build" stamp):
- Usage (GoatCounter counts): https://abov.github.io/courtconnect-ca/dashboard/usage
- Data quality scorecard: https://abov.github.io/courtconnect-ca/dashboard/

## Run it locally (stamp reads "local build")
```bash
python ingestion/export_dashboard_data.py   # writes the git-ignored CSVs the pages read (make dashboard-data)
cd dashboard && npm install                 # once
npm run sources && npm run dev
```
Open http://localhost:3000/courtconnect-ca/dashboard/usage (scorecard: `.../dashboard/`). Port 3000 unless the terminal says otherwise. Keep the dev server on localhost only (`dashboard/README.md`, "Known risks").

## Fresh numbers
Local counts stop at the last committed roll-up (`docs/usage_daily.csv`, `docs/usage_events.csv`; the stamp line says "usage counts through"). To refresh: `make usage` (needs `GOATCOUNTER_API_TOKEN` in the project env file; never read or print it), then rerun the export. The weekly `usage-refresh` workflow opens that PR on its own. Commit the two usage CSVs only.

## Rules
- Aggregate counts only; never commit or show ask-box question text (`docs/goat_analysis.md`).
- Editing a page: `dashboard/pages/*.md`; check with `npm run build` and load the page as text (no screenshots unless asked). Details: `dashboard/README.md`.
- Traffic is small: say "directional", not exact.
