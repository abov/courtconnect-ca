"""Lists the social series whose `schedule` the app cannot read for "Today" (days) or "On now" (times), and the share that parse (ADR 0043).

    python ci/check_schedule_coverage.py            print the share and every unparseable row
    python ci/check_schedule_coverage.py --quiet    share only

Unparseable rows are not errors: they stay in the app as "Day not listed" / "Time not listed", never guessed. The check fails only if the share
falls below a floor (a reader regression, or a seed format that stopped parsing), so a person looks before the Today / On now chips go quiet.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ingestion"))
from schedule_days import weekday_mask, weekly_slots  # noqa: E402

FLOOR_DAYS, FLOOR_TIMES = 0.50, 0.40   # of all series; today ~58% and ~49%

rows = list(csv.DictReader(open(ROOT / "transform/seeds/social_events.csv", encoding="utf-8")))
days = [r for r in rows if weekday_mask(r["schedule"]) is not None]
times = [r for r in rows if weekly_slots(r["schedule"]) is not None]
print(f"social series: {len(rows)}; days read {len(days)} ({len(days) / len(rows):.0%}), times read {len(times)} ({len(times) / len(rows):.0%})")
if "--quiet" not in sys.argv:
    for label, ok in (("day not listed", days), ("time not listed (day read)", times)):
        ok_keys = {r["series_key"] for r in ok}
        miss = [r for r in rows if r["series_key"] not in ok_keys and (label.startswith("day") or weekday_mask(r["schedule"]) is not None)]
        print(f"\n{label}: {len(miss)}")
        for r in miss:
            print(f"  {r['series_key']}: {r['schedule'][:110]}")
bad = []
if len(days) / len(rows) < FLOOR_DAYS: bad.append(f"days {len(days) / len(rows):.0%} < {FLOOR_DAYS:.0%}")
if len(times) / len(rows) < FLOOR_TIMES: bad.append(f"times {len(times) / len(rows):.0%} < {FLOOR_TIMES:.0%}")
if bad:
    print("FAIL: " + "; ".join(bad))
    sys.exit(1)
