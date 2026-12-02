"""Fail when the monthly setting re-read changed more than it may (venue-recheck workflow, ingestion/reconfirm_setting_rows.py).

    python ci/check_setting_recheck_guard.py <dir with the before copies>

The before copies are the four seeds as they were before the run, named as in transform/seeds. Allowed:
  - venue_setting.csv, venue_surface.csv, venue_court_counts.csv: same rows in the same order; only verified_on and evidence
    may change, evidence only by appending text, and verified_on never moves back.
  - venue_leads.csv: every old row unchanged; new rows only at the end, each with a lead_id starting "recheck-" and status "new".
"""
import csv
import io
import sys
from pathlib import Path

SEEDS = Path(__file__).resolve().parents[1] / "transform" / "seeds"
ROW_SEEDS = ["venue_setting.csv", "venue_surface.csv", "venue_court_counts.csv"]


def parse(text):
    reader = csv.DictReader(io.StringIO(text, newline=""))
    return reader.fieldnames or [], list(reader)


def row_problems(name, before_text, after_text):
    bh, before = parse(before_text)
    ah, after = parse(after_text)
    bad = []
    if bh != ah:
        bad.append(f"{name}: columns changed")
    if len(before) != len(after):
        bad.append(f"{name}: row count changed {len(before)} -> {len(after)}")
    for b, a in zip(before, after):
        key = f"{name} {b.get('venue_id', '?')} ({b.get('sport', '?')})"
        other = [c for c in bh if c not in ("verified_on", "evidence") and b.get(c) != a.get(c)]
        if other:
            bad.append(f"{key}: changed {other}")
        if not (a.get("evidence") or "").startswith((b.get("evidence") or "").rstrip()):
            bad.append(f"{key}: evidence not appended")
        if (a.get("verified_on") or "") < (b.get("verified_on") or ""):
            bad.append(f"{key}: verified_on moved back")
    return bad


def lead_problems(before_text, after_text):
    bh, before = parse(before_text)
    ah, after = parse(after_text)
    bad = []
    if bh != ah:
        bad.append("venue_leads.csv: columns changed")
    if after[: len(before)] != before:
        bad.append("venue_leads.csv: an existing lead changed or was removed")
    for a in after[len(before):]:
        if not a.get("lead_id", "").startswith("recheck-") or a.get("status") != "new":
            bad.append(f"venue_leads.csv: new row {a.get('lead_id')!r} is not a recheck lead with status new")
    return bad


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    before_dir = Path(sys.argv[1])
    bad, changed = [], 0
    for name in ROW_SEEDS + ["venue_leads.csv"]:
        before = (before_dir / name).read_text(encoding="utf-8")
        after = (SEEDS / name).read_text(encoding="utf-8")
        if before != after:
            changed += 1
        bad += row_problems(name, before, after) if name in ROW_SEEDS else lead_problems(before, after)
    print(f"{changed} setting seed file(s) changed by the re-read")
    if bad:
        print("Guard failed:\n  " + "\n  ".join(bad[:20]))
        sys.exit(1)


if __name__ == "__main__":
    main()
