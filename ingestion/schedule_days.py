"""Which weekdays an organizer's `schedule` text names (ADR 0043, slice 1: "Today" in Watch & Social).

    weekday_mask("Tue/Thu 5-7 p.m. (16+)")           -> 0b0001010 (bit 0 = Monday ... bit 6 = Sunday): Tue, Thu
    weekday_mask("Every night except Wednesday, 7-10") -> every day but Wednesday
    weekday_mask("Fridays (time not listed)")        -> Friday only
    weekday_mask("Mon-Fri 2-9 pm, from Dec 1 2026 ...; Sunday closed") -> None (changing or closing rules: never guessed)

None = cannot be read, so the app shows the series with "day not listed" and never says it is on or off today. The export ships the mask as `dw`.

Times (ADR 0043, slice 3): `weekly_slots` also reads the organizer's time ranges, but only when EVERY named day carries a clear "start-end" range
(both ends stated, am/pm stated or plain from the other end); one day without a time, "sunset", a lone start ("6:30 PM"), "from 10:30 AM" or
an end with no am/pm leaves the whole series at "time not listed", never guessed:
    weekly_slots("Wed and Fri 9 a.m.-12 p.m.; Mon 6-8:30 p.m.") -> 7 lists (Mon..Sun) of [startMin, endMin], the shape of the export's `hours` table
    weekly_slots("Tuesdays 4 PM-sunset and Sundays 12-5 PM")    -> None (Tuesday has no clear time)
Mirrored by nothing in the browser (it evaluates the table); ci/test_schedule_days.py checks both readers, ci/check_schedule_coverage.py lists what does not parse.
"""
from __future__ import annotations

import re

_NAMES = [("Mon", r"mon(?:day)?s?"), ("Tue", r"tue(?:s|sday)?s?|tu"), ("Wed", r"wed(?:nesday)?s?"), ("Thu", r"thu(?:r|rs|rsday)?s?|th"),
          ("Fri", r"fri(?:day)?s?"), ("Sat", r"sat(?:urday)?s?"), ("Sun", r"sun(?:day)?s?")]
_TOKEN = re.compile(r"\b(" + "|".join(f"(?P<d{i}>{p})" for i, (_, p) in enumerate(_NAMES)) + r")\b", re.I)
_LINK = re.compile(r"^\s*(?:-|–|to|through|thru)\s*$", re.I)
_ALL = 0b1111111
_DAILY = re.compile(r"\b(daily|every day|every night|seven days a week|7 days a week|7 days)\b", re.I)
_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
_BAD = re.compile(r"\b(closed|starting|beginning|until|season|summer|winter|peak|mid-|e\.g\.|garbled|vary|varies|changes|most|almost|calendar|inferred|reported)\b|\bdays?\b[^;.]{0,30}\bnot\b|\blisted\b|\bexcept\b(?!\s+(?:" + "|".join(p for _, p in _NAMES) + r")\b)|\b" + _MONTH + r"\b(?!\s*$)", re.I)
_START = re.compile(r"^\s*(?:weekdays?\b|weekends?\b|(?:" + "|".join(p for _, p in _NAMES) + r")\b|daily\b|every (?:day|night)\b)", re.I)


_ABBR = re.compile(r"\b[MTWFS]\s*/\s*[MTWFSh]\b")   # "M/W/F": initials are not read, so the whole text is unknown


def _clean(text: str) -> str:
    t = re.sub(r"\(fall \d{4} schedule; changes by season\)", "", text, flags=re.I)   # the standard seasonal footnote is not a rule change
    t = re.sub(r"\bweekdays\b", "Mon-Fri", t, flags=re.I)   # "Weekdays" = Monday to Friday, "weekends" = Saturday and Sunday
    t = re.sub(r"\bweekends\b", "Sat-Sun", t, flags=re.I)
    return re.sub(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}\s*-\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(?:,? \d{4})?,?( subject to change:)?", "", t, flags=re.I)   # "Aug 24 - Dec 31 2026" season prefix


def weekday_mask(text: str | None) -> int | None:
    if not text:
        return None
    t = _clean(text)
    if not _START.match(t) or _ABBR.search(t) or _BAD.search(t) or ";" in t and _DAILY.search(t) and _TOKEN.search(t):
        return None   # only a listing that opens with its days, free of dates, seasons and hedges, is read; anything else is "day not listed"
    hits = [(m.start(), m.end(), next(i for i in range(7) if m.group(f"d{i}"))) for m in _TOKEN.finditer(t)]
    if _DAILY.search(t):
        m = re.search(r"\bexcept\s+(\w+)", t, re.I)
        if not m:
            return _ALL
        ex = [i for i, (_, p) in enumerate(_NAMES) if re.fullmatch(p, m.group(1), re.I)]
        return _ALL & ~(1 << ex[0]) if ex else None
    if not hits:
        return None
    mask, i = 0, 0
    while i < len(hits):
        s, e, d = hits[i]
        if i + 1 < len(hits) and _LINK.match(t[e:hits[i + 1][0]]):
            d2 = hits[i + 1][2]
            n = (d2 - d) % 7
            for k in range(n + 1):
                mask |= 1 << ((d + k) % 7)
            i += 2
        else:
            mask |= 1 << d
            i += 1
    return mask or None


# ---- times ----
_ATOM = r"(?:noon|midnight|\d{1,2}(?::\d{2})?(?:\s*[ap]\.?m\.?)?)"
_RANGE = re.compile(rf"(?<![\w:.])({_ATOM})\s*(?:-|–|to)\s*({_ATOM})(?![\w:])", re.I)
_JOIN = re.compile(r"^[\s,/&:]*(?:and\s*)?[\s,/&:]*$", re.I)
_PAREN = re.compile(r"\([^)]*\)")   # "(18+)", "(Gym A)", "(ages 7+)": asides, never read for days or times


def _clock(a: str):
    """(minutes after midnight, meridiem 'a'/'p'/None) for '6', '6:30 pm', 'noon', or None when invalid."""
    a = a.lower().replace(".", "").strip()
    if a == "noon":
        return 720, "p"
    if a == "midnight":
        return 0, "a"
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*([ap]m)?", a)
    if not m:
        return None
    h, mi, mer = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or " ")[0]
    if mi > 59 or h > 12 or h < 1:
        return None   # 24-hour clocks and "0" are not read
    return (h % 12) * 60 + mi + (720 if mer == "p" else 0), (mer if mer in "ap" else None)


def _range(a: str, b: str):
    """[start, end] minutes for one stated range, or None. The END must carry am/pm (or be noon/midnight); a bare start takes the end's am/pm
    ("6-8 PM" = 6 pm), flipped to am only when that would end before it starts ("11-1 PM" = 11 am). Overnight ("9 PM-1 AM") runs past 1440."""
    ca, cb = _clock(a), _clock(b)
    if not ca or not cb or cb[1] is None:
        return None
    (sa, ma), (sb, mb) = ca, cb
    if ma is None:
        ma = mb
        sa = (sa % 720) + (720 if ma == "p" else 0)
        if sa >= sb and not re.search(r"midnight", b, re.I) and mb == "p":
            sa -= 720
    if sb == 0:
        sb = 1440   # "to midnight"
    if sb <= sa:
        sb += 1440   # overnight (both ends explicit)
    if sb - sa > 18 * 60 or sa == sb:
        return None
    return [sa, sb]


def weekly_slots(text: str | None):
    """Per-day time ranges [Mon..Sun] of [startMin, endMin] (venue clock; the shape of the export's `hours` table), or None = "time not listed"."""
    mask = weekday_mask(text)
    if mask is None or ";" in text and _DAILY.search(text):
        return None   # "Daily; many sessions from about 8 AM to 9 PM": days are stated, the clock is a hedge, never read as a time
    t = _PAREN.sub(" ", _clean(text))
    ranges = []
    for m in _RANGE.finditer(t):
        r = _range(m.group(1), m.group(2))
        if r:
            ranges.append((m.start(), r))
    hits = [(m.start(), m.end(), next(i for i in range(7) if m.group(f"d{i}"))) for m in _TOKEN.finditer(t)]
    if _DAILY.search(t):
        # "Daily 9-12", "Every night except Wednesday, 7:30-10 p.m.": one set of ranges for every day the mask names
        if not ranges:
            return None
        groups = [([d for d in range(7) if mask >> d & 1], [r for _, r in ranges])]
    else:
        groups, cur, cur_r = [], 0, []   # a run of days, then the ranges that follow it
        i = 0
        days_at: list[tuple[int, int, int]] = []     # (start, end, day mask) per day word or range, in text order
        while i < len(hits):
            s_, e_, d = hits[i]
            if i + 1 < len(hits) and _LINK.match(t[e_:hits[i + 1][0]]):
                d2 = hits[i + 1][2]
                days_at.append((s_, hits[i + 1][1], sum(1 << ((d + k) % 7) for k in range((d2 - d) % 7 + 1))))
                i += 2
            else:
                days_at.append((s_, e_, 1 << d))
                i += 1
        events = sorted([(p, "D", (e, dm)) for p, e, dm in days_at] + [(p, "T", r) for p, r in ranges])
        prev_end = None
        for pos, kind, val in events:
            if kind == "D":
                if cur_r:   # ranges seen: this day starts a new run
                    groups.append((cur, cur_r)); cur, cur_r, prev_end = 0, [], None
                elif prev_end is not None and not _JOIN.match(t[prev_end:pos]):
                    return None   # two days with something other than "and" / "," between and no time for the first ("Tuesdays 4 PM-sunset and Sundays 12-5 PM")
                prev_end, val = val[0], val[1]
                cur |= val
            else:
                if not cur:
                    return None
                cur_r.append(val)
        if cur:
            if not cur_r:
                return None   # a day with no clear time
            groups.append((cur, cur_r))
        groups = [([d for d in range(7) if dm >> d & 1], rs) for dm, rs in groups]
    raw: list[list[list[int]]] = [[] for _ in range(7)]
    for days, rs in groups:
        for d in days:
            raw[d].extend(rs)
    if any(mask >> d & 1 and not raw[d] for d in range(7)) or any(raw[d] and not mask >> d & 1 for d in range(7)):
        return None   # every named day needs a time; no time on an unnamed day
    week: list[list[list[int]]] = [[] for _ in range(7)]
    for d in range(7):
        for a, b in raw[d]:
            week[d].append([a, min(b, 1440)])
            if b > 1440:
                week[(d + 1) % 7].append([0, b - 1440])
    out = []
    for day in week:   # merge touching or overlapping ranges
        merged: list[list[int]] = []
        for a, b in sorted(day):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out.append(merged)
    return out
