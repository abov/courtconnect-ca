"""Which weekdays an organizer's `schedule` text names (ADR 0043, slice 1: "Today" in Watch & Social).

    weekday_mask("Tue/Thu 5-7 p.m. (16+)")           -> 0b0001010 (bit 0 = Monday ... bit 6 = Sunday): Tue, Thu
    weekday_mask("Every night except Wednesday, 7-10") -> every day but Wednesday
    weekday_mask("Fridays (time not listed)")        -> Friday only
    weekday_mask("Mon-Fri 2-9 pm, from Dec 1 2026 ...; Sunday closed") -> None (changing or closing rules: never guessed)

Days only, never times: the app says "on today per the organizer's listing", not "on now". None = cannot be read, so the app shows the series
with "day not listed" and never says it is on or off today. Mirrored by nothing in the browser (the export ships the mask as `dw`);
ci/test_schedule_days.py checks it.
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
_START = re.compile(r"^\s*(?:(?:" + "|".join(p for _, p in _NAMES) + r")\b|daily\b|every (?:day|night)\b)", re.I)


_ABBR = re.compile(r"\b[MTWFS]\s*/\s*[MTWFSh]\b")   # "M/W/F": initials are not read, so the whole text is unknown


def weekday_mask(text: str | None) -> int | None:
    if not text:
        return None
    t = re.sub(r"\(fall \d{4} schedule; changes by season\)", "", text, flags=re.I)   # the standard seasonal footnote is not a rule change
    t = re.sub(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}\s*-\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(?:,? \d{4})?,?( subject to change:)?", "", t, flags=re.I)   # "Aug 24 - Dec 31 2026" season prefix
    if not _START.match(t) or _ABBR.search(t) or _BAD.search(t) or ";" in t and _DAILY.search(t):
        return None   # only a listing that opens with its days, free of dates, seasons and hedges, is read; anything else is "day not listed"
    if re.search(r"\bweekdays?\b", t, re.I) or re.search(r"\bweekends?\b", t, re.I):
        return None   # grouped words are not expanded: unknown beats a guess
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
