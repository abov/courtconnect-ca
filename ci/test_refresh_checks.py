"""Offline test for ci/refresh_checks.py: pass/fail/lead/skip handling, the summary, and the one-issue rule. No network, no dbt."""
import sys
sys.path.insert(0, "ci")
import refresh_checks as rc

plan = rc.steps()
ids = [s["id"] for s in plan]
assert ids[:3] == ["links", "websites", "build"], ids
for want in ("regression", "export", "fresh", "drop", "diff", "seed_evidence", "sport_names", "regions", "review_priority", "eval_match"):
    assert want in ids, want
assert "diff_main" not in ids and "origin/main" in next(s for s in plan if s["id"] == "diff")["cmd"]
stacked = rc.steps("abc1234")
assert "abc1234" in next(s for s in stacked if s["id"] == "diff")["cmd"] and "diff_main" in [s["id"] for s in stacked]
assert not any("verified_on" in " ".join(s["cmd"]) or s["cmd"][0] == "git" for s in plan)   # nothing edits seeds or commits


def fake(fail=(), out="output line"):
    def run(cmd):
        return (1 if any(f in " ".join(cmd) for f in fail) else 0), out
    return run

# all green
res = rc.run_all(plan, fake())
assert not rc.failures(res) and all(r["status"] == "pass" for r in res)

# link failures are leads only: the run stays green and the leads are listed
res = rc.run_all(plan, fake(fail=("check_action_links",), out="FAIL https://x.example 404"))
assert not rc.failures(res) and [r["status"] for r in res if r["id"] == "links"] == ["lead"]
text = rc.summary(res)
assert "All gates passed." in text and "leads for a person" in text and "https://x.example" in text

# a gate failure fails the run and is named
res = rc.run_all(plan, fake(fail=("check_venue_drop",), out="venues fell 12%"))
assert [r["id"] for r in rc.failures(res)] == ["drop"]
assert "**FAIL**" in rc.summary(res) and "venues fell 12%" in rc.summary(res)
assert rc.issue_body(res).startswith("Failed: Venue drop vs origin/main.")

# a failed build skips the steps that read it, but the seed-only checks still run
res = rc.run_all(plan, fake(fail=("dbt",)))
by = {r["id"]: r["status"] for r in res}
assert by["build"] == "fail" and by["export"] == by["drop"] == by["diff"] == by["eval_match"] == "skip", by
assert by["seed_evidence"] == by["sport_names"] == by["regions"] == by["review_priority"] == "pass", by
assert [r["id"] for r in rc.failures(res)] == ["build"]

# a missing program is a failure, not a crash
code, tail = rc.execute(["definitely-not-a-program-xyz"])
assert code == 127 and "FileNotFoundError" in tail, (code, tail)

# one issue: comment on the open one, create only when none is open
calls = []
def gh_open(*a):
    calls.append(a)
    return '[{"number": 7, "title": "Refresh checks failed"}, {"number": 9, "title": "Other"}]' if a[0] == "issue" and a[1] == "list" else "ok"
rc.post("body", gh=gh_open)
assert calls[-1][:3] == ("issue", "comment", "7"), calls
calls.clear()
def gh_none(*a):
    calls.append(a)
    return "[]" if a[1] == "list" else "ok"
rc.post("body", gh=gh_none)
assert calls[-1][:2] == ("issue", "create") and rc.ISSUE_TITLE in calls[-1], calls
print("refresh_checks: ok")
