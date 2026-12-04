"""Offline test for ci/check_live_events.py: the 2026-12 case (seeded event absent from the live export) is caught."""
import csv, sys, tempfile
from pathlib import Path
sys.path.insert(0, "ci")
from check_live_events import compare, report, upcoming_seed_rows

COLS = ["event_key", "event_name", "sport", "city", "start_date", "end_date"]
ROWS = [
    ["xmas-2026", "Christmas Tournament", "Beach Tennis", "Manhattan Beach", "2026-12-12", "2026-12-12"],
    ["old-2026", "Past Open", "Tennis", "Reno", "2026-07-01", "2026-07-04"],
    ["moved-2027", "Moved Open", "Padel", "Austin", "2027-01-10", "2027-01-11"],
    ["fine-2027", "Fine Open", "Squash", "Vancouver", "2027-02-01", ""],
]
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "watch_events.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(COLS); w.writerows(ROWS)
    rows = upcoming_seed_rows(p, "2026-12-04")
assert [r["event_key"] for r in rows] == ["xmas-2026", "moved-2027", "fine-2027"], rows   # the past event is ignored

live = [{"n": "Moved Open", "s": "2027-01-09", "e": "2027-01-11"}, {"n": "Fine Open", "s": "2027-02-01"}]
missing, changed = compare(rows, live)
assert [r["event_key"] for r in missing] == ["xmas-2026"]
assert [r["event_key"] for r, _ in changed] == ["moved-2027"]
text = report(missing, changed)
assert "Christmas Tournament" in text and "dates differ" in text, text
assert compare(rows, live + [{"n": "Christmas Tournament", "s": "2026-12-12", "e": "2026-12-12"}, {"n": "Moved Open", "s": "2027-01-10", "e": "2027-01-11"}]) == ([], [])
print("check_live_events: ok")
