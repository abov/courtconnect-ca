# Threat model: the agent merge gate (ADR 0019; gate retired 2026-12-01)

> **Retired 2026-12-01 (owner):** `.github/workflows/agent-merge-gate.yml` is deleted. Agents open PRs; a session or person merges once `dbt-build` is green. This page is kept as the record of why the gate was built and what its gaps were; "How the gate works" and the gate-specific gaps are history. The weekly audit (gap 4) and the kill switch still apply.
>
> **Added 2026-12-04:** CI now runs `ci/check_new_links.py` (risky-shaped or bulk new links fail). It narrows gap 1 for links only; export content is still not rebuilt in CI, and routine token scope is still unchecked. `enforce_admins` was turned on the same day, with limits (gap 7).

Written 2026-10-29 from reading `.github/workflows/agent-merge-gate.yml`, `ci/check_refresh_diff.py`, `.github/workflows/issue-to-pr.yml`, ADR 0019, the repo variables and branch protection (read-only `gh` calls). It is a design review, not a penetration test. Where a gap is listed, the code was checked; nothing was exploited.

## What is at stake
The public map: venue facts, event dates and the links that send people to other sites. There are no accounts and no personal data. A bad change is visible to every visitor but reversible (revert the squash commit, redeploy Pages). The real harm is trust: a wrong link or fact on a site that promises to label what it infers.

## How the gate works
An agent opens a PR from a `claude/refresh-*` branch. When `ci` passes, a workflow runs main's copy of `ci/check_refresh_diff.py` against the PR's files. If every changed file is on a short allowlist and the export diff is under the caps (venues: 2% added or removed, 5% changed, 1% drop, 0.5% gaining a URL; every other array: 20% of rows and 5 new URLs), it squash-merges that exact commit and redeploys Pages. Otherwise it comments "escalate" and a person decides.

**State today (as of 2026-12-01):** the gate is retired. Before that, `AGENTS_ENABLED` and `AGENT_AUTOMERGE_R0` were both `true` (the second set 2026-10-25) and it merged exactly one PR: #410 ("Refresh 2026-10-25", 6 files, 4 venues changed), out of 866 runs, almost all skipped. `ci/check_refresh_diff.py` stays as the refresh agent's pre-PR check.

## Who is trusted
- **Untrusted:** web pages the agent reads, issue text, forks.
- **Semi-trusted:** the agent and the token and machine it runs on. It can steer or be steered.
- **Trusted:** main's code, the gate script, repo settings.

## What holds (checked in the code)
- The rules come from main, so a PR cannot edit the classifier that judges it.
- The gate never executes anything from the PR. It only reads files, which is what makes checking out PR code with a write token acceptable.
- Forks are excluded, the PR's base must be `main`, and a stale CI run is ignored.
- The merge is pinned to the judged commit (`--match-head-commit`), so a push after classification cannot slip in.
- Two switches (`AGENTS_ENABLED`, `AGENT_AUTOMERGE_R0`) and the required `dbt-build` check.
- Issue text reaches `issue-to-pr` through environment variables, not shell interpolation, and a human `approved` label gates it.
- The app writes data with `textContent` (its only two `innerHTML` uses are static strings), and links must be http or https.

## Gaps
1. **Medium: the "rebuild must equal the export" gate (ADR 0019 gate 7) is not built.** CI builds only the small fixture dataset, and `check_export_fresh.py` checks what the seeds promise. An R0 PR can carry any `venues.json` content that stays inside the caps and the allowlist.
2. **Closed 2026-10-29: the caps only looked at the `venues` list.** `check_refresh_diff.py` now diffs every top-level array (`events`, `social`, `walls`, `platforms`, `sports`, and any new one): row caps for the data arrays, and a cap on new URLs for all of them.
3. **Closed 2026-10-29: there was no field-level policy.** Any URL a surviving venue did not have before (`w` or a link-out) counts, and more than 0.5% of venues (about 51) escalates to R3. The caps were checked against six past export commits, including the 2026-10 monthly refresh (38 of 10,266 surviving venues gained a URL, 12 of 90 events changed): all stay R0. Tested offline in `ci/test_check_refresh_diff.py`. Still open inside the caps: up to about 51 links can be swapped to another site, so the check limits the damage but a diff reader is still the real control.
4. **Partly closed 2026-11-22: weekly audit digest and stalled-chain alert.** `.github/workflows/weekly-audit.yml` (Mondays, `ci/weekly_audit.py`, offline test `ci/test_weekly_audit.py`) opens one issue: merged PRs that touched guarded paths (the ADR 0019 R3 list), PRs merged without a green `dbt-build`, and a reproducible 10% sample (minimum 5) to spot-check; it fails the run, so GitHub emails the owner, when no `claude/tournaments-*` or `claude/refresh-*` PR exists in 20 days. Still open: the second-model re-check of sampled facts (needs the ADR 0017 page reader), and the digest runs on GitHub's schedule, which pauses after 60 days without repo activity (not an issue while PRs merge daily). First dry run (week 48, 120 merged PRs) listed 32 guarded-path PRs and 2 PRs merged without a green `dbt-build` (#782, #878); nobody has looked into why yet.
5. **Low: the branch name is coupled to a prefix.** The gate matches `claude/refresh-*`, the refresh agent uses it, but the monthly runbook uses `claude/monthly-YYYY-MM`. That PR is outside the gate, which is safe, but the two will drift unless one name is chosen.
6. **Low: token and machine blast radius is unverified.** The agent runs on the owner's machine. ADR 0019 wants a fine-grained bot token (contents and pull requests only); I did not check which token is in use. A stolen token could push an allowlisted branch.
7. **Low: no concurrency control; admin bypass partly closed 2026-12-04.** Two refresh PRs could race (the runbook limits it to one). The owner turned on `enforce_admins` for `main` (required check `dbt-build`, 0 approvals, no rulesets), so `gh pr merge --admin` no longer skips the check. Limits: an admin token can still switch the protection off, and a PR can edit `.github/workflows/ci.yml`, so a green `dbt-build` only proves what that PR's own workflow ran.

## Suggested order
1. ~~Extend `check_refresh_diff.py` to diff every top-level array and cap new URLs.~~ Done 2026-10-29 (gaps 2 and 3).
2. Implement gate 7 in a form that works without the raw data: the agent records a hash of the export and the PR body carries the build log, or the gate rebuilds from a stored raw snapshot.
3. ~~Add the weekly digest and the "no refresh PR in 20 days" alert (ADR 0019).~~ Built 2026-11-22 (rule-based; see gap 4).
4. Pick one branch prefix, confirm the bot token's scope, and add a concurrency group to the gate.

## Not checked
The scheduled task's configuration, the agent's prompts and how they resist injected instructions, the token in use, GitHub Pages settings, and anything outside the files and settings named above.
