---
title: RacketConnect operations dashboard
---

```sql build
select env, built_at, "commit", strftime(cast(usage_through as date), '%Y-%m-%d') as usage_through from courtconnect.build_info
```

```sql meta
select * from courtconnect.ops_meta
```

```sql prs_daily
select * from courtconnect.ops_prs_daily where cast(day as date) > date '2000-01-01'
```

```sql open_prs
select * from courtconnect.ops_open_prs where cast(number as integer) > 0
```

```sql open_issues
select * from courtconnect.ops_open_issues where cast(number as integer) > 0
```

```sql runs_daily
select * from courtconnect.ops_runs_daily where cast(day as date) > date '2000-01-01'
```

```sql workflows
select * from courtconnect.ops_workflows where workflow != '(none)'
```

```sql now_totals
select
  (select count(*) from ${open_prs}) as open_prs,
  (select coalesce(sum(cast(needs_attention as integer)), 0) from ${open_prs}) as prs_attention,
  (select coalesce(max(cast(age_hours as double)), 0) from ${open_prs}) as oldest_pr_hours,
  (select count(*) from ${workflows} where status in ('failing', 'stale')) as workflows_attention,
  (select count(*) from ${open_issues}) as open_issues,
  (select coalesce(max(cast(age_days as double)), 0) from ${open_issues}) as oldest_issue_days
```

```sql prs_attention
select '#' || cast(number as integer) as pr, 'https://github.com/abov/courtconnect-ca/pull/' || cast(number as integer) as pr_url, kind as branch_kind, author_type as by, checks,
  failing_checks, mergeable_state as merge_state, round(cast(age_hours as double), 1) as age_hours, round(cast(idle_hours as double), 1) as idle_hours
from ${open_prs} where cast(needs_attention as integer) = 1
order by case checks when 'failing' then 0 else 1 end, cast(age_hours as double) desc
```

```sql open_prs_all
select '#' || cast(number as integer) as pr, 'https://github.com/abov/courtconnect-ca/pull/' || cast(number as integer) as pr_url, kind as branch_kind, author_type as by, checks,
  mergeable_state as merge_state, round(cast(age_hours as double), 1) as age_hours, round(cast(idle_hours as double), 1) as idle_hours
from ${open_prs} order by cast(age_hours as double) desc
```

```sql wf_health
select workflow, status, last_conclusion as last_run, failure_streak as failing_in_a_row, cast(failed_recent as integer) || ' of ' || cast(runs_recent as integer) as failed_of_recent,
  round(try_cast(hours_since_success as double), 1) as hours_since_success, median_min, p90_min, scope,
  coalesce(nullif(schedule, ''), 'on events') as schedule
from ${workflows}
order by case status when 'failing' then 0 when 'stale' then 1 when 'disabled' then 3 else 2 end, workflow
```

```sql wf_attention
select * from ${wf_health} where status in ('failing', 'stale')
```

```sql wf_durations
select workflow, median_min as median, p90_min as p90 from ${workflows} where cast(runs_recent as integer) > 0 order by p90_min desc
```

```sql flow_totals
select sum(merged) as merged, sum(bot) as bot, sum(human) as human,
  sum(venues_json) * 1.0 / nullif(sum(merged), 0) as venues_json_share,
  sum(conflict_signal) * 1.0 / nullif(sum(merged), 0) as conflict_share,
  median(median_open_min) as typical_open_min,
  count(*) as days
from ${prs_daily}
```

```sql flow_daily
select cast(day as date) as day, 'Human' as by, human as merged from ${prs_daily}
union all select cast(day as date), 'Bot', bot from ${prs_daily}
order by 1
```

```sql flow_weekly
select date_trunc('week', cast(day as date)) as week,
  sum(merged) as merged,
  sum(venues_json) * 1.0 / nullif(sum(merged), 0) as venues_json_share,
  sum(conflict_signal) * 1.0 / nullif(sum(merged), 0) as conflict_share
from ${prs_daily} group by 1 order by 1
```

```sql open_time
select cast(day as date) as day, median_open_min as median, p90_open_min as p90 from ${prs_daily} order by 1
```

```sql fail_daily
select cast(day as date) as day, workflow, sum(failed) as failed
from ${runs_daily} where scope = 'main' group by 1, 2 order by 1
```

```sql fail_rates
select workflow, scope, sum(runs) as runs, sum(failed) as failed, sum(cancelled) as cancelled,
  sum(failed) * 1.0 / nullif(sum(runs), 0) as failure_rate
from ${runs_daily} group by 1, 2 order by failure_rate desc, runs desc
```

```sql issue_age
select bucket, count(*) as issues from (
  select case when cast(age_days as double) < 7 then '1. under a week' when cast(age_days as double) < 30 then '2. 1 to 4 weeks'
    else '3. over a month' end as bucket from ${open_issues}
) group by 1 order by 1
```

```sql issue_labels
select label, count(*) as issues from (
  select unnest(string_split(labels, ';')) as label from ${open_issues}
) group by 1 order by 2 desc, 1
```

```sql oldest_issues
select '#' || cast(number as integer) as issue, 'https://github.com/abov/courtconnect-ca/issues/' || cast(number as integer) as issue_url, labels,
  round(cast(age_days as double), 1) as age_days, round(cast(idle_days as double), 1) as idle_days, comments
from ${open_issues} order by cast(age_days as double) desc limit 10
```

```sql issues_weekly
select date_trunc('week', cast(date as date)) as week, sum(opened) as opened, sum(closed) as closed
from courtconnect.issues group by 1 order by 1
```

```sql issues_open
select cast(date as date) as date, open_now from courtconnect.issues order by 1
```

```sql sla_pr
select coalesce(sum(merged), 0) as merged, coalesce(sum(within_target), 0) as within,
  sum(within_target) * 1.0 / nullif(sum(merged), 0) as share,
  (select cast(sla_pr_share as double) from ${meta}) as target_share,
  (select cast(sla_pr_minutes as double) from ${meta}) as target_min
from ${prs_daily}
```

```sql sla_pr_weekly
select date_trunc('week', cast(day as date)) as week, sum(within_target) * 1.0 / nullif(sum(merged), 0) as share
from ${prs_daily} group by 1 order by 1
```

```sql green_wf
select workflow, counted, failed, green_rate, verdict from (
  select g.workflow, g.counted, g.failed, g.green_rate,
    case when g.counted < m.min_runs then 'too few runs' when g.green_rate >= m.target then 'met' else 'missed' end as verdict
  from (
    select workflow, sum(runs) - sum(cancelled) as counted, sum(failed) as failed,
      1 - sum(failed) * 1.0 / nullif(sum(runs) - sum(cancelled), 0) as green_rate
    from ${runs_daily} where scope = 'main' group by 1
  ) g cross join (select cast(sla_min_runs as integer) as min_runs, cast(sla_green as double) as target from ${meta}) m
)
order by case verdict when 'missed' then 0 when 'met' then 1 else 2 end, green_rate, workflow
```

```sql green_all
select coalesce(sum(runs) - sum(cancelled), 0) as counted, coalesce(sum(failed), 0) as failed,
  1 - sum(failed) * 1.0 / nullif(sum(runs) - sum(cancelled), 0) as green_rate,
  (select cast(sla_green as double) from ${meta}) as target
from ${runs_daily} where scope = 'main'
```

```sql green_weekly
select date_trunc('week', cast(day as date)) as week, 1 - sum(failed) * 1.0 / nullif(sum(runs) - sum(cancelled), 0) as green_rate
from ${runs_daily} where scope = 'main' group by 1 order by 1
```

```sql sla_rows
select 'PR merge time' as service_level,
  'at least ' || cast(round(target_share * 100) as integer) || '% of PRs merged within ' || cast(round(target_min / 60, 1) as varchar) || ' h' as target,
  case when merged = 0 then 'no data' else cast(round(share * 100, 1) as varchar) || '% (' || cast(within as integer) || ' of ' || cast(merged as integer) || ')' end as actual,
  case when merged = 0 then 'no data' when share >= target_share then 'met' else 'missed' end as status
from ${sla_pr}
union all
select 'Main branch green',
  'at least ' || cast(round(target * 100) as integer) || '% of runs on main do not fail',
  case when counted = 0 then 'no data' else cast(round(green_rate * 100, 1) as varchar) || '% (' || cast(failed as integer) || ' failed of ' || cast(counted as integer) || ')' end,
  case when counted = 0 then 'no data' when green_rate >= target then 'met' else 'missed' end
from ${green_all}
```

```sql sla_totals
select count(*) filter (where status = 'met') as met, count(*) filter (where status != 'no data') as total,
  (select count(*) from ${green_wf} where verdict = 'missed') as wf_missed
from ${sla_rows}
```

> **{build[0].env} build** · built {build[0].built_at} · commit {build[0].commit} · GitHub data read {meta[0].generated_at}

[Map](https://abov.github.io/courtconnect-ca/) · [Data quality](https://abov.github.io/courtconnect-ca/dashboard/quality) · [All dashboards](https://abov.github.io/courtconnect-ca/dashboard/) · [Usage](https://abov.github.io/courtconnect-ca/dashboard/usage) · **Operations** · [Hub](https://abov.github.io/courtconnect-ca/hub.html) · [Source](https://github.com/abov/courtconnect-ca)

How the project is run, not what it holds: open pull requests and issues, workflow health, and how fast work flows through. It is read from GitHub when the page is built (every push to main that touches the dashboard, and daily), so "now" means "at the build time above". Only numbers, ages, labels and check names appear; no titles, bodies or people.

{#if meta[0].error}

**The GitHub read did not finish** ({meta[0].error}). Sections below may be empty or partial.

{/if}

## Service levels

<BigValue data={sla_totals} value=met title="Service levels met" fmt=num0 />
<BigValue data={sla_totals} value=total title="Measured" fmt=num0 />
<BigValue data={sla_totals} value=wf_missed title="Workflows under the green target" fmt=num0 />

{sla_totals[0].met} of {sla_totals[0].total} measured service levels are met. The targets are proposals for the owner to confirm; they sit at the top of `ingestion/export_ops_data.py` and are the only place to change them.

<DataTable data={sla_rows} rows=5>
  <Column id=service_level title="Service level" />
  <Column id=target />
  <Column id=actual />
  <Column id=status />
</DataTable>

**PR merge time.** A merged PR counts as on time when it merged within {meta[0].sla_pr_minutes} minutes of being opened. Over the {meta[0].window_days} days read.

<LineChart data={sla_pr_weekly} x=week y=share yFmt=pct0 yMin=0 yMax=1 title="Share of PRs merged on time, by week">
  <ReferenceLine y={meta[0].sla_pr_share} label="Target" />
</LineChart>

**Main branch green.** Each workflow's completed runs on main that did not fail or time out; cancelled runs are left out. A workflow needs at least {meta[0].sla_min_runs} counted runs to get a verdict. It reads GitHub's latest 500 runs, so quiet workflows can have too few.

{#if green_wf.length > 0}

<DataTable data={green_wf} rows=15>
  <Column id=workflow />
  <Column id=counted title="Runs" fmt=num0 />
  <Column id=failed fmt=num0 />
  <Column id=green_rate title="Green rate" fmt=pct1 />
  <Column id=verdict />
</DataTable>

<LineChart data={green_weekly} x=week y=green_rate yFmt=pct0 yMin=0 yMax=1 title="Share of runs on main that did not fail, by week, all workflows">
  <ReferenceLine y={meta[0].sla_green} label="Target" />
</LineChart>

{:else}

No runs on main were read.

{/if}

## What needs attention now

<BigValue data={now_totals} value=prs_attention title="PRs needing attention" fmt=num0 />
<BigValue data={now_totals} value=open_prs title="Open PRs" fmt=num0 />
<BigValue data={now_totals} value=workflows_attention title="Workflows failing or stale" fmt=num0 />
<BigValue data={now_totals} value=open_issues title="Open issues" fmt=num0 />
<BigValue data={now_totals} value=oldest_issue_days title="Oldest open issue (days)" fmt=num0 />

A PR needs attention when its checks are failing, it has a merge conflict, or it has had no activity for over 48 hours (drafts excepted). A workflow is failing when its latest completed runs on main failed in a row, and stale when a scheduled one has not succeeded within about twice its schedule.

{#if prs_attention.length > 0}

<DataTable data={prs_attention} rows=15 link=pr_url>
  <Column id=pr title="PR" />
  <Column id=branch_kind title="Branch" />
  <Column id=by />
  <Column id=checks />
  <Column id=failing_checks title="Failing checks" wrap=true />
  <Column id=merge_state title="Merge state" />
  <Column id=age_hours title="Age (h)" fmt=num1 />
  <Column id=idle_hours title="Idle (h)" fmt=num1 />
</DataTable>

{:else}

No open PR is blocked right now.

{/if}

{#if wf_attention.length > 0}

<DataTable data={wf_attention} rows=10>
  <Column id=workflow />
  <Column id=status />
  <Column id=failing_in_a_row title="Failing in a row" />
  <Column id=hours_since_success title="Hours since success" fmt=num0 />
  <Column id=schedule />
</DataTable>

{:else}

Every workflow is succeeding on schedule.

{/if}

{#if open_prs_all.length > 0}

<DataTable data={open_prs_all} rows=10 link=pr_url>
  <Column id=pr title="All open PRs" />
  <Column id=branch_kind title="Branch" />
  <Column id=by />
  <Column id=checks />
  <Column id=merge_state title="Merge state" />
  <Column id=age_hours title="Age (h)" fmt=num1 />
  <Column id=idle_hours title="Idle (h)" fmt=num1 />
</DataTable>

{:else}

No open PRs.

{/if}

## How work flows

<BigValue data={flow_totals} value=merged title="PRs merged" fmt=num0 />
<BigValue data={flow_totals} value=typical_open_min title="Typical minutes open" fmt=num0 />
<BigValue data={flow_totals} value=venues_json_share title="Touched venues.json" fmt=pct0 />
<BigValue data={flow_totals} value=conflict_share title="Merge or rebase commits" fmt=pct0 />

Over the {meta[0].window_days} days read ({flow_totals[0].days} days with a merge). Bots opened {flow_totals[0].bot} of the {flow_totals[0].merged}. "Merge or rebase commits" is inferred from commit headlines because GitHub does not record conflicts. `venues.json` is the one generated file every PR can collide on, so a high share of both is the collision bottleneck ([ops_metrics.md](https://github.com/abov/courtconnect-ca/blob/main/docs/ops_metrics.md)).

<BarChart data={flow_daily} x=day y=merged series=by type=stacked title="PRs merged per day" />

<LineChart data={flow_weekly} x=week y={["venues_json_share","conflict_share"]} yFmt=pct0 yMin=0 title="Share of PRs touching venues.json and carrying merge or rebase commits, by week" />

<LineChart data={open_time} x=day y={["median","p90"]} yAxisTitle="Minutes" title="Minutes from open to merge, per day" />

{#if meta[0].prs_truncated === 1}

The PR list hit its page cap, so the earliest days in the window may be missing.

{/if}

## Workflow health

Each workflow's own last 30 completed runs, on main where it has any. "Failed (recent)" counts those 30 runs, so an old burst of failures fades slowly; the status only looks at the current streak. Failures on pull request branches are normal and are shown separately below.

<DataTable data={wf_health} rows=15>
  <Column id=workflow />
  <Column id=status />
  <Column id=last_run title="Last run" />
  <Column id=failing_in_a_row title="Failing in a row" />
  <Column id=failed_of_recent title="Failed (recent)" />
  <Column id=hours_since_success title="Hours since success" fmt=num0 />
  <Column id=median_min title="Median min" fmt=num1 />
  <Column id=p90_min title="p90 min" fmt=num1 />
  <Column id=schedule />
</DataTable>

<BarChart data={wf_durations} x=workflow y={["median","p90"]} yAxisTitle="Minutes" title="How long each workflow takes" />

<BarChart data={fail_daily} x=day y=failed series=workflow type=stacked title="Failed runs on main, per day" />

<DataTable data={fail_rates} rows=15>
  <Column id=workflow />
  <Column id=scope title="Where" />
  <Column id=runs fmt=num0 />
  <Column id=failed fmt=num0 />
  <Column id=cancelled fmt=num0 />
  <Column id=failure_rate title="Failure rate" fmt=pct0 contentType=colorscale colorScale=#e9a23b />
</DataTable>

The run table covers GitHub's latest 500 runs ({meta[0].runs_seen} read), so a busy workflow like ci fills it and quiet ones may not appear.

## Backlog

Open issues, how old they are, and the flow in and out. Issue titles are left out on purpose: the repo is public and some issues are visitor reports.

{#if oldest_issues.length > 0}

<BarChart data={issue_age} x=bucket y=issues title="Open issues by age" />

<BarChart data={issue_labels} x=label y=issues title="Open issues by label" swapXY=true />

<DataTable data={oldest_issues} rows=10 link=issue_url>
  <Column id=issue title="Oldest open" />
  <Column id=labels />
  <Column id=age_days title="Age (days)" fmt=num1 />
  <Column id=idle_days title="Idle (days)" fmt=num1 />
  <Column id=comments />
</DataTable>

{:else}

No open issues.

{/if}

<LineChart data={issues_open} x=date y=open_now yMin=0 title="Open feedback issues over time" />

<BarChart data={issues_weekly} x=week y={["opened","closed"]} type=grouped title="Issues opened and closed per week" />

## Planning from this page

- **Blocked now:** the first two tables. Anything there is the next thing to unblock.
- **Chronic friction:** a rising `venues.json` share or merge-commit share means more time lost to conflicts; the fix is fewer PRs touching the generated file (the export-release change in [export_workflow.md](https://github.com/abov/courtconnect-ca/blob/main/docs/export_workflow.md)).
- **Slow or flaky workflows:** compare median and p90 minutes and the failure rate on main; a workflow that fails in a row on main blocks everything behind it.
- **Reliability of unattended jobs:** "stale" means a scheduled job missed its window; the refresh watchdog and weekly audit are meant to catch this, but nothing pages you.

## About these numbers

- Source: GitHub REST API via `ingestion/export_ops_data.py`; definitions and limits in `docs/ops_metrics.md` and `dashboard/README.md`.
- Not covered: Claude token cost and session activity (local logs only, `make agent-activity`), build-step timings inside dbt (`make ops-metrics`), and data health ([data quality page](https://abov.github.io/courtconnect-ca/dashboard/quality), Elementary).
