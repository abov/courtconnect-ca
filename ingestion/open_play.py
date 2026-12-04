"""Open-play / drop-in schedules stated on a venue's own or an official page (transform/seeds/open_play_schedule.csv).

`week_table(rows)` -> 7 lists (Mon..Sun) of [start, end] minutes, the same shape as the posted-hours table (ingestion/opening_hours.py),
so the browser evaluates both with app/opening-hours.js. Times are local to the venue (zone_for). Only what a page states is recorded;
nothing here parses free text. Mirrored in the browser by app/open-play.js; ci/test_open_play.py checks both.
"""
from __future__ import annotations

import re

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_T = re.compile(r"^(\d{1,2}):(\d{2})$")


def minutes(t: str) -> int:
    m = _T.match((t or "").strip())
    if not m or int(m[2]) > 59 or int(m[1]) > 24 or (int(m[1]) == 24 and m[2] != "00"):
        raise ValueError(f"bad time {t!r}")
    return int(m[1]) * 60 + int(m[2])


def week_table(rows: list[dict]) -> list[list[list[int]]]:
    week: list[list[list[int]]] = [[] for _ in DAYS]
    for r in rows:
        s, e = minutes(r["start"]), minutes(r["end"])
        if e <= s:
            raise ValueError(f"end must be after start: {r}")
        for d in (r["weekdays"] or "").split(";"):
            if d.strip() not in DAYS:
                raise ValueError(f"bad weekday {d!r}")
            week[DAYS.index(d.strip())].append([s, e])
    return [sorted(x) for x in week]
