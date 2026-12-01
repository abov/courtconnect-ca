"""Monthly re-read of the own pages behind setting, surface and court-count rows (ADR 0008, docs/monthly_refresh.md).

    python ingestion/reconfirm_setting_rows.py --dry-run     # what would change, nothing written
    python ingestion/reconfirm_setting_rows.py --limit 50    # the run the venue-recheck workflow does (hard cap 50)

Covers rows whose evidence links an https page and whose verified_on is 28+ days old, oldest first:
  - venue_setting.csv: indoor / outdoor / covered / both. The page must name the sport and every word the setting needs.
  - venue_surface.csv: hard / clay / grass / turf / sand. The page must name the sport and the surface.
  - venue_court_counts.csv: N courts. The page must put the number next to a sport word (within three words).

Outcomes (nothing is inferred; each re-dated row's evidence says what was checked):
  - page readable and still states the value  -> row re-dated (verified_on = today), evidence appended.
  - page readable and no longer states it     -> one lead per row in venue_leads.csv (status new); the seed row is NOT changed.
  - page not readable (blocked, gone, JavaScript-only) -> data/raw/reconfirm_setting_queue.csv for a person; nothing changes.
Rows with no page link are left for a person (the count is printed). No model reads anything. Only the seed lines that
change are rewritten; every other line stays byte-for-byte. ci/check_setting_recheck_guard.py checks that before a PR opens.
Run from a connection that reaches the city sites (GitHub's runners do; cloud sessions often do not).
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconfirm_manual_venues as base  # noqa: E402  (fetch, fold, sport_on_page, SPORT_WORDS)
from rawdir import raw_path  # noqa: E402

SEEDS = {  # kind -> seed path; the value column is the same name as the kind except courts
    "setting": "transform/seeds/venue_setting.csv",
    "surface": "transform/seeds/venue_surface.csv",
    "courts": "transform/seeds/venue_court_counts.csv",
}
VALUE_COL = {"setting": "setting", "surface": "surface", "courts": "courts"}
LEADS = "transform/seeds/venue_leads.csv"
QUEUE = raw_path("reconfirm_setting_queue.csv")
HARD_CAP = 50
PAUSE = 1.5                      # seconds between requests to the same host
FETCH = base.fetch               # tests replace this; it returns (status, folded page text)

SETTING_VALUES = {"indoor": ["indoor"], "outdoor": ["outdoor"], "covered": ["covered"], "both": ["indoor", "outdoor"]}
SURFACE_VALUES = {"hard": ["hard court", "hardcourt"], "clay": ["clay"], "grass": ["grass"], "turf": ["turf"], "sand": ["sand"]}
URL = re.compile(r"https?://[^\s\"')]+")
LEAD_COLS = ["lead_id", "name", "city", "sport", "claim", "source_type", "source_url", "status", "next_step", "noted_on", "notes", "directories_seen"]
QUEUE_COLS = ["kind", "venue_id", "sport", "value", "website", "reason", "verified_on"]


def page_url(evidence: str) -> str:
    m = URL.search(evidence or "")
    return m.group(0).rstrip(".,;") if m else ""


def sport_terms(sport: str) -> str:
    names = [base.fold(sport).strip()] + [base.fold(w).strip() for w in base.SPORT_WORDS.get(sport.lower(), [])]
    return "(?:" + "|".join(re.escape(n) for n in dict.fromkeys(names) if n) + ")"


def states(kind: str, value: str, sport: str, text: str) -> bool:
    """True when the folded page text still states the value for this sport. `text` comes from base.fetch."""
    if kind == "setting":
        return all(f" {w} " in text for w in SETTING_VALUES[value]) and base.sport_on_page(sport, text)
    if kind == "surface":
        return any(f" {w} " in text for w in SURFACE_VALUES[value]) and base.sport_on_page(sport, text)
    n, s = str(int(value)), sport_terms(sport)
    return bool(re.search(rf" {n} (?:[a-z]+ ){{0,3}}{s} ", text) or re.search(rf" {s} (?:[a-z]+ ){{0,3}}{n} ", text))


def valid(kind: str, value: str) -> bool:
    if kind == "courts":
        return value.isdigit() and int(value) > 0
    return value in (SETTING_VALUES if kind == "setting" else SURFACE_VALUES)


def records(raw: str):
    """(newline, lines, header, [(first line index, end line index, row)]); a quoted field may span lines."""
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    reader = csv.reader(io.StringIO(raw, newline=""))
    header = next(reader)
    recs, start = [], reader.line_num
    for fields in reader:
        if fields:
            recs.append((start, reader.line_num, dict(zip(header, fields))))
        start = reader.line_num
    return nl, lines, header, recs


def csv_line(header, row) -> str:
    buf = io.StringIO()
    csv.writer(buf, lineterminator="").writerow([row.get(h, "") for h in header])
    return buf.getvalue()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--older-than", type=int, default=28, help="re-read rows whose verified_on is older than this many days")
    ap.add_argument("--limit", type=int, default=HARD_CAP, help=f"read at most this many pages (cap {HARD_CAP})")
    ap.add_argument("--dry-run", action="store_true", help="print what would change, write nothing")
    ap.add_argument("--today", help="YYYY-MM-DD (tests)")
    ap.add_argument("--queue", default=str(QUEUE))
    args = ap.parse_args()

    today = date.fromisoformat(args.today) if args.today else date.today()
    cutoff = today - timedelta(days=args.older_than)
    limit = min(args.limit or HARD_CAP, HARD_CAP)

    seeds, due, no_link, invalid = {}, [], 0, 0
    for kind, path in SEEDS.items():
        raw = Path(path).read_text(encoding="utf-8")
        nl, lines, header, recs = records(raw)
        seeds[kind] = (path, nl, lines, header, recs)
        for first, end, row in recs:
            value = row.get(VALUE_COL[kind], "").strip()
            if not valid(kind, value):
                invalid += 1
                continue
            try:
                verified = date.fromisoformat(row.get("verified_on", ""))
            except ValueError:
                invalid += 1
                continue
            if verified > cutoff:
                continue
            url = page_url(row.get("evidence", ""))
            if not url:
                no_link += 1
                continue
            due.append((verified, kind, first, end, row, url))
    due.sort(key=lambda d: (d[0], d[1], d[4]["venue_id"]))
    picked = due[:limit]
    print(f"{len(due)} setting, surface and court rows due (verified before {cutoff}); reading {len(picked)} this run (cap {limit}); "
          f"{no_link} due rows have no page link; {invalid} rows with an unknown value or date")

    lead_ids = set()
    if Path(LEADS).exists():
        lead_ids = {r["lead_id"] for r in csv.DictReader(open(LEADS, encoding="utf-8", newline=""))}
    cache, last_hit = {}, {}
    redated, leads, queue, already = {k: 0 for k in SEEDS}, [], [], 0
    for _, kind, first, end, row, url in picked:
        if url not in cache:
            host = urlsplit(url).netloc
            wait = PAUSE - (time.monotonic() - last_hit.get(host, 0))
            if wait > 0:
                time.sleep(wait)
            cache[url] = FETCH(url)
            last_hit[host] = time.monotonic()
        status, text = cache[url]
        value, sport, venue = row[VALUE_COL[kind]].strip(), row["sport"], row["venue_id"]
        if status != "ok":
            queue.append({"kind": kind, "venue_id": venue, "sport": sport, "value": value, "website": url,
                          "reason": status, "verified_on": row["verified_on"]})
            continue
        if states(kind, value, sport, text):
            row["verified_on"] = today.isoformat()
            note = f"Re-read {today.isoformat()} (reconfirm_setting_rows.py): the page still states {value} for {sport}."
            row["evidence"] = row["evidence"].rstrip() + " " + note
            seeds[kind][2][first] = csv_line(seeds[kind][3], row)
            for j in range(first + 1, end):
                seeds[kind][2][j] = None
            redated[kind] += 1
        else:
            lead_id = f"recheck-{kind}-{venue}"
            if lead_id in lead_ids:
                already += 1
                continue
            lead_ids.add(lead_id)
            leads.append({"lead_id": lead_id, "name": f"{sport} at venue {venue}", "city": "", "sport": sport,
                          "claim": f"{kind} '{value}' was stated on this page when the row was added",
                          "source_type": "page", "source_url": url, "status": "new",
                          "next_step": f"Read the page. If it no longer says {value} for {sport}, change or delete the {Path(SEEDS[kind]).name} row; "
                                       "if it does, the next monthly re-read re-dates the row.",
                          "noted_on": today.isoformat(),
                          "notes": "Opened by reconfirm_setting_rows.py: the page was readable and did not state the value.",
                          "directories_seen": ""})

    total = sum(redated.values())
    print(f"re-dated {total} setting/surface/court rows "
          f"({', '.join(f'{k} {v}' for k, v in redated.items())}); leads opened {len(leads)} ({already} already open); "
          f"{len(queue)} left for a person (page unreadable)")
    if args.dry_run:
        print("dry run: nothing written")
        return
    for kind, (path, nl, lines, header, recs) in seeds.items():
        if redated[kind]:
            Path(path).write_text(nl.join(l for l in lines if l is not None), encoding="utf-8", newline="")
    if leads:
        new_file = not Path(LEADS).exists() or Path(LEADS).stat().st_size == 0
        text = Path(LEADS).read_text(encoding="utf-8") if not new_file else ""
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=LEAD_COLS, lineterminator="\n")
        if new_file:
            w.writeheader()
        w.writerows(leads)
        sep = "" if (not text or text.endswith("\n")) else "\n"
        Path(LEADS).write_text(text + sep + buf.getvalue(), encoding="utf-8", newline="")
    if queue:
        qpath = Path(args.queue)
        qpath.parent.mkdir(parents=True, exist_ok=True)
        with qpath.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=QUEUE_COLS)
            w.writeheader()
            w.writerows(queue)


if __name__ == "__main__":
    main()
