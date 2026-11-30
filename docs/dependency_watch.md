# Dependency watch

What keeps versions from going stale without a person checking:

- **Dependabot** (`.github/dependabot.yml`): weekly PRs for `requirements.txt` and `dashboard/package.json` (minor and patch), monthly for GitHub Actions. Majors of dbt-core, dbt-duckdb and duckdb are ignored on purpose.
- **`ci/check_outdated.py`** (Mondays, a step in `weekly-audit.yml`): covers what Dependabot cannot see. It opens one issue ("Dependencies behind") when a CDN-pinned library in `app/*.html` (MapLibre) is behind its latest npm release, or when a held-back Python major (the `<2` caps) has a newer release. No issue means nothing is behind. It skips posting while one is already open.
- Not covered: Python and Node themselves (CI pins 3.12 and 22), and a bump of a pinned CDN library still needs a new `integrity` hash and a look at the map.
