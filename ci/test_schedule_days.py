"""Checks ingestion/schedule_days.py (ADR 0043): days are read only from listings that open with their days; hedged or dated text stays unknown."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))
from schedule_days import weekday_mask  # noqa: E402

M, T, W, Th, F, Sa, Su = (1 << i for i in range(7))
CASES = {
    "Fridays 6:00-8:00 PM": F,
    "Tue/Thu 5-7 p.m. (16+) (fall 2026 schedule; changes by season)": T | Th,
    "Monday to Thursday, 10 AM to 12 PM and 6 PM to 9 PM": M | T | W | Th,
    "Mon-Fri 9 a.m.-7:45 p.m. (ages 7+)": M | T | W | Th | F,
    "Tuesday, Friday and Sunday nights": T | F | Su,
    "Every night except Wednesday, 7:30-10 p.m.": 127 & ~W,
    "Daily 9:00 am-noon, weather dependent": 127,
    "Tuesdays 4 PM-sunset and Sundays 12-5 PM": T | Su,
    "Sat-Sun 7-10 AM": Sa | Su,
    # unknown: never guessed
    "Weekly; days and times are on Park Padel's live schedule": None,
    "Mon-Fri 2-9 pm, from Dec 1 2026 Mon-Fri 2-10 pm, Sunday closed": None,
    "Sep 2 - Nov 27, 2026; days and times not listed on the page. Centre hours Mon-Fri": None,
    "Saturdays 9:00 AM: Nov 21 and 28 listed": None,
    "Tue 1:30-5:45 p.m., M/W/F 5-8:45 p.m.": None,
    "Weekdays 8:00 am-2:30 pm": None,
    "Most mornings 8:30 AM-12:30 PM": None,
    "Peak season Oct-May: Mon and Fri": None,
    "Courts reserved for the club Monday-Saturday 7 AM-3 PM": None,
    "": None,
}
bad = [(t, weekday_mask(t), want) for t, want in CASES.items() if weekday_mask(t) != want]
for t, got, want in bad:
    print(f"FAIL {t!r}: got {got}, want {want}")
if bad:
    sys.exit(1)
print(f"schedule_days: {len(CASES)} cases ok")
