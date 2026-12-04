"""Run the scripted part of Part 5 (docs/refresh_agent.md steps 5 and 7) and report each gate. No model, no secrets, commits nothing.

    python ci/refresh_checks.py [--cycle-base SHA] [--post]

Used by .github/workflows/refresh-checks.yml (shadow run next to the Part 5 routine, 2026-12). Order: link checks (leads only), dbt build,
the step 7 gates, the CI checks of step 7.5. Every step runs even after an earlier failure, except that the steps that read the build
(scorecard, export, drop, diff) are skipped when the build failed. Writes a pass/fail table to $GITHUB_STEP_SUMMARY (or stdout) and
exits 1 when any gate failed, so the run goes red and GitHub emails the owner. --post also opens or updates ONE issue (needs issues: write).

Link failures are leads for a person, never gates and never an edit to venue_actions.csv / closed_places.csv or a re-dated verified_on
(ADR 0017, class E). --cycle-base: the commit the open tournament cycle PR is at; check_refresh_diff then measures what the refresh adds
on top of that PR (its seed edits are the tournament chain's, not the refresh's) and also prints the class against origin/main as info.
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISSUE_TITLE = "Refresh checks failed"
TAIL_LINES = 12

PY = sys.executable
# kind: link = leads only, never fails the run | gate = fails the run | info = shown, never fails
# needs_build: skipped when the dbt build failed (the step reads the warehouse or the export it builds)
def steps(cycle_base=None):
    diff_base = cycle_base or "origin/main"
    out = [
        dict(id="links", name="Link-outs (check_action_links)", kind="link", cmd=[PY, "ingestion/check_action_links.py"]),
        dict(id="websites", name="Website domains (check_websites)", kind="link", cmd=[PY, "ingestion/check_websites.py"]),
        dict(id="build", name="dbt build", kind="gate", cmd=["dbt", "build", "--project-dir", "transform", "--profiles-dir", "transform"], is_build=True),
        dict(id="scorecard", name="Quality scorecard (appends the trend line)", kind="gate", needs_build=True, cmd=[PY, "ingestion/export_quality_scorecard.py"]),
        dict(id="coverage", name="Coverage report", kind="gate", needs_build=True, cmd=[PY, "ingestion/export_coverage_report.py"]),
        dict(id="regression", name="Scorecard regression vs origin/main", kind="gate", needs_build=True, cmd=[PY, "ci/check_scorecard_regression.py", "--base-ref", "origin/main"]),
        dict(id="export", name="Export (export_app_data)", kind="gate", needs_build=True, cmd=[PY, "ingestion/export_app_data.py"]),
        dict(id="fresh", name="Export fresh (check_export_fresh)", kind="gate", needs_build=True, cmd=[PY, "ci/check_export_fresh.py"]),
        dict(id="drop", name="Venue drop vs origin/main", kind="gate", needs_build=True, cmd=[PY, "ci/check_venue_drop.py", "--base-ref", "origin/main"]),
        dict(id="diff", name="Refresh diff class" + (" (on top of the cycle PR)" if cycle_base else " vs origin/main"), kind="gate", needs_build=True,
             cmd=[PY, "ci/check_refresh_diff.py", "--base-ref", diff_base]),
    ]
    if cycle_base:
        out.append(dict(id="diff_main", name="Refresh diff class vs origin/main (info: R3 is expected while the cycle PR edits seeds)", kind="info", needs_build=True,
                        cmd=[PY, "ci/check_refresh_diff.py", "--base-ref", "origin/main"]))
    out += [
        dict(id="seed_evidence", name="Seed evidence", kind="gate", cmd=[PY, "ci/check_seed_evidence.py"]),
        dict(id="sport_names", name="Sport names", kind="gate", cmd=[PY, "ci/check_sport_names.py"]),
        dict(id="regions", name="Regions", kind="gate", cmd=[PY, "ci/check_regions.py"]),
        dict(id="review_priority", name="Review priority", kind="gate", cmd=[PY, "ci/check_review_priority.py"]),
        dict(id="eval_match", name="Match gold set", kind="gate", needs_build=True, cmd=[PY, "ingestion/eval_match_gold.py", "--check"]),
    ]
    return out


def execute(cmd):
    """Run one command; return (exit code, last lines of its output). A missing program or a timeout is a failure, not a crash."""
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45 * 60)
        text, code = (p.stdout or "") + (p.stderr or ""), p.returncode
    except (OSError, subprocess.TimeoutExpired) as e:
        text, code = f"{type(e).__name__}: {e}", 127
    lines = [l for l in text.strip().splitlines() if l.strip()]
    return code, "\n".join(lines[-TAIL_LINES:])


def run_all(plan, run=execute):
    """Return one result per step: status pass | fail | lead | skip | info, plus the output tail."""
    results, build_ok = [], True
    for s in plan:
        if s.get("needs_build") and not build_ok:
            results.append(dict(s, status="skip", detail="skipped: the dbt build failed"))
            continue
        code, tail = run(s["cmd"])
        if s["kind"] == "gate":
            status = "pass" if code == 0 else "fail"
        elif s["kind"] == "link":
            status = "pass" if code == 0 else "lead"
        else:
            status = "info"
        if s.get("is_build") and code != 0:
            build_ok = False
        results.append(dict(s, status=status, code=code, detail=tail))
    return results


def failures(results):
    return [r for r in results if r["status"] == "fail"]


def summary(results, context=""):
    icon = {"pass": "pass", "fail": "**FAIL**", "lead": "leads", "skip": "skipped", "info": "info"}
    lines = ["### Refresh checks (shadow of Part 5, docs/refresh_agent.md steps 5 and 7)", ""]
    if context:
        lines += [context, ""]
    lines += ["| Step | Result |", "|---|---|"] + [f"| {r['name']} | {icon[r['status']]} |" for r in results]
    bad = failures(results)
    lines += ["", f"{len(bad)} gate(s) failed." if bad else "All gates passed."]
    leads = [r for r in results if r["status"] == "lead"]
    if leads:
        lines += ["", "Link failures are leads for a person (ADR 0017 class E); nothing was edited or re-dated:"]
    for r in bad + leads + [r for r in results if r["status"] == "info"]:
        lines += ["", f"<details><summary>{r['name']}: {icon[r['status']]}</summary>", "", "```", r.get("detail", ""), "```", "</details>"]
    return "\n".join(lines) + "\n"


def issue_body(results, context=""):
    bad = failures(results)
    names = ", ".join(r["name"] for r in bad)
    run = ""
    if os.environ.get("GITHUB_RUN_ID") and os.environ.get("GITHUB_REPOSITORY"):
        run = f"\nRun: https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}\n"
    return (f"Failed: {names}.\n{run}\n" + summary(results, context) +
            "\nThis Action runs next to the Part 5 routine for one cycle and fixes nothing (`docs/cloud_routines.md`, \"Refresh checks Action\"). "
            "Reproduce: `python ci/refresh_checks.py` after `python ingestion/cloud_bootstrap.py`.")


def post(body, gh=None):
    def default_gh(*a):
        out = subprocess.run(["gh", *a], capture_output=True, text=True, timeout=120, cwd=ROOT)
        if out.returncode:
            raise RuntimeError(f"gh {a[0]} {a[1]} failed: {out.stderr.strip()[:200]}")
        return out.stdout.strip()
    gh = gh or default_gh
    found = json.loads(gh("issue", "list", "--state", "open", "--search", f'"{ISSUE_TITLE}" in:title', "--json", "number,title") or "[]")
    found = [i for i in found if i["title"] == ISSUE_TITLE]
    return gh("issue", "comment", str(found[0]["number"]), "--body", body) if found else gh("issue", "create", "--title", ISSUE_TITLE, "--body", body)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cycle-base", help="commit of the open tournament cycle PR (check_refresh_diff then diffs against it)")
    ap.add_argument("--context", default="", help="one line for the top of the summary (which commit was checked)")
    ap.add_argument("--post", action="store_true", help="on a failure open or update ONE GitHub issue (needs issues: write)")
    args = ap.parse_args()
    results = run_all(steps(args.cycle_base))
    text = summary(results, args.context)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)
    bad = failures(results)
    if bad and args.post:
        try:
            print(post(issue_body(results, args.context)))
        except Exception as e:  # the red run is the alert; a failed post must not hide it
            print(f"could not post the issue: {e}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
