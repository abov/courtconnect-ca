"""Checks ingestion/schedule_days.py (ADR 0043): days are read only from listings that open with their days; hedged or dated text stays unknown."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))
from schedule_days import weekday_mask, weekly_slots  # noqa: E402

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
    "Weekdays 8:00 am-2:30 pm": M | T | W | Th | F,
    "Weekends 9 AM-1 PM": Sa | Su,
    "Daily; many sessions from about 8 AM to 9 PM (see the club schedule)": 127,
    # unknown: never guessed
    "Daily 9-12; Sunday 10-12 only": None,
    "Daily; times and level groups vary by day": None,
    "Weekly; days and times are on Park Padel's live schedule": None,
    "Mon-Fri 2-9 pm, from Dec 1 2026 Mon-Fri 2-10 pm, Sunday closed": None,
    "Sep 2 - Nov 27, 2026; days and times not listed on the page. Centre hours Mon-Fri": None,
    "Saturdays 9:00 AM: Nov 21 and 28 listed": None,
    "Tue 1:30-5:45 p.m., M/W/F 5-8:45 p.m.": None,
    "Weekend mornings": None,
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

# times: only listings where EVERY named day carries a clear start-end range (ADR 0043); weekly table = Mon..Sun of [startMin, endMin]
def wk(**d):
    w = [[] for _ in range(7)]
    for k, v in d.items():
        w[["M", "T", "W", "Th", "F", "Sa", "Su"].index(k)] = v
    return w
TIMES = {
    "Fridays 6:00-8:00 PM": wk(F=[[1080, 1200]]),
    "Wed and Fri 9 a.m.-12 p.m.; Mon 6-8:30 p.m.": wk(M=[[1080, 1230]], W=[[540, 720]], F=[[540, 720]]),
    "Monday to Thursday, 10 AM to 12 PM and 6 PM to 9 PM": wk(M=[[600, 720], [1080, 1260]], T=[[600, 720], [1080, 1260]], W=[[600, 720], [1080, 1260]], Th=[[600, 720], [1080, 1260]]),
    "Tuesdays 6-8 PM; Tuesdays and Thursdays 8 AM-12 PM": wk(T=[[480, 720], [1080, 1200]], Th=[[480, 720]]),
    "Sat noon-2 pm": wk(Sa=[[720, 840]]),
    "Fridays 11-1 PM": wk(F=[[660, 780]]),                                  # "11-1 PM" can only mean 11 am-1 pm
    "Fridays 9 PM-1 AM": wk(F=[[1260, 1440]], Sa=[[0, 60]]),                # overnight spills into the next day
    "Every night except Wednesday, 7:30-10 p.m.": wk(M=[[1170, 1320]], T=[[1170, 1320]], Th=[[1170, 1320]], F=[[1170, 1320]], Sa=[[1170, 1320]], Su=[[1170, 1320]]),
    "Tu/Th 10 a.m.-1 p.m. (18+); family pickleball Mon 6-8 p.m. (10+) (fall 2026 schedule; changes by season)": wk(M=[[1080, 1200]], T=[[600, 780]], Th=[[600, 780]]),
    # time not listed: never guessed (days may still read)
    "Tuesdays 4 PM-sunset and Sundays 12-5 PM": None,                        # Tuesday has no clear time
    "Wednesdays 9 AM-12:30 PM and Saturday mornings": None,                  # Saturday has no time
    "Mondays 6:30 PM": None,                                                # a start with no end
    "Saturdays and Sundays from 10:30 AM, all day": None,
    "Fridays 7-10": None,                                                   # no am/pm
    "Tuesday, Friday and Sunday nights": None,
    "Daily, 90-minute sessions (times on the club site)": None,
    "Wednesdays (time not known)": None,
    "Daily; many sessions from about 8 AM to 9 PM (see the club schedule)": None,   # days read, clock is a hedge
    "Mon-Fri 2-9 pm, from Dec 1 2026 Mon-Fri 2-10 pm, Sunday closed": None,  # day unreadable, so no times either
    "": None,
}
for t, want in TIMES.items():
    if weekly_slots(t) != want:
        bad.append((t, weekly_slots(t), want)); print(f"FAIL times {t!r}: got {weekly_slots(t)}, want {want}")
# a time table never exists where the weekday mask does not, and names exactly the mask's days
for t in CASES:
    w = weekly_slots(t)
    if w is not None and sum(1 << d for d in range(7) if w[d]) != weekday_mask(t):
        bad.append(t); print(f"FAIL mask/times disagree {t!r}")
if bad:
    sys.exit(1)
print(f"schedule_days: {len(CASES)} day cases, {len(TIMES)} time cases ok")
