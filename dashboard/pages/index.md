---
title: RacketConnect dashboards
---

```sql build
select env, built_at, "commit", strftime(cast(usage_through as date), '%Y-%m-%d') as usage_through from courtconnect.build_info
```

> **{build[0].env} build** · built {build[0].built_at} · commit {build[0].commit} · usage data through {build[0].usage_through}

[Map](https://racketconnect.pages.dev/) · **All dashboards** · [Data quality](https://racketconnect.pages.dev/dashboard/quality) · [Usage](https://racketconnect.pages.dev/dashboard/usage) · [Operations](https://racketconnect.pages.dev/dashboard/ops) · [Hub](https://racketconnect.pages.dev/hub.html) · [Source](https://github.com/abov/courtconnect-ca)

Three dashboards, each answering a different question.

- [**Data quality**](/quality): how complete and fresh the venue data is, coverage gaps, ask-box use and service levels. Reads committed aggregate files only.
- [**Operations**](/ops): how the project runs: blocked PRs, failing workflows, backlog and PR flow. Reads the GitHub API at build time.
- [**Usage**](/usage): how people use the map: link-out rate, who gets clicks, searches that found nothing. Reads GoatCounter roll-ups.

The data-quality scorecard used to be this page. It moved to [/dashboard/quality](/quality); older bookmarks to `/dashboard/` now land here.
