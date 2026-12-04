"""Weekly change-watcher for the tournament sources: which event pages changed, vanished or stayed unreadable. No model.

    python ingestion/watch_event_pages.py --list                         # the pages that would be fetched
    python ingestion/watch_event_pages.py --snapshot snap.csv            # fetch, compare, update snap.csv, print the report
    python ingestion/watch_event_pages.py --snapshot snap.csv --post     # also open or update ONE GitHub issue (needs `gh` + issues: write)

Why (owner 2026-12-04): event discovery is agent page-reading twice a month and small beach tennis events are announced and held between runs.
This looks at the public organizer and aggregator pages every week for the price of a few HTTP requests, so the next run (Part 3 of
docs/tournament_run_parts.md) reads only the pages the issue names, and a source that stays unreadable shows up in the exception queue.

Pages: the active rows of docs/event_sources.csv that carry a `watch_url` (that page), or whose kind is a small organizer / club / venue site and
whose method is plain HTTP (WebFetch / curl): the domain's home page. A row with a browser-only method and no `watch_url`, status blocked / candidate / rejected, and Instagram are
never fetched (no scraping, no workarounds, ADR 0009). Fetching and hashing are the `make check-pages` ones (check_page_changes.py: conditional
request, hash of the visible text, project User-Agent from useragent.py, one request per page, no retries, a pause between requests to a host).

Snapshot: a CSV kept as the `source_snapshots.csv` asset of the `source-snapshots` release (the workflow cannot push to main; the file is
tiny). The first run only records a baseline. Per page: status (new | unchanged | changed | volatile | gone | error), text hash, `unread_cycles`
(consecutive runs the page was error or gone), `changed_on` (set when it changed, vanished or appeared; cleared once the issue is closed, so a
change is never lost between a run that reports it and a tournament run that reads it). A page that changes 4 weeks running is marked volatile
and no longer reported (the same guard as make check-pages, looser because the cadence is weekly).
Escalation: 2 unread cycles in a row -> ci/exception_queue.py lists the page by URL for a local run with a browser. A source that scripts
cannot read for good is set to status `blocked` in event_sources.csv (and a browser-only method) and the watcher stops fetching it.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from check_page_changes import FIELDS, check

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "docs" / "event_sources.csv"
SNAP_FIELDS = FIELDS + ["domain", "detail", "unread_cycles", "last_read", "changed_on"]
ISSUE_TITLE = "Event source watch: pages changed or unread"
UNREAD_ESCALATE = 2          # unread cycles in a row before the exception queue lists a page
VOLATILE_AFTER = 4           # changed runs in a row (weekly) before a page stops being reported
PAUSE = 1.0
UNREAD = ("error", "gone")
PLAIN_HTTP = ("webfetch", "curl")
HOME_KINDS = ("organizer", "club", "club_site", "club_page", "venue_page", "event_site", "tournament_site")
BROWSER_ONLY = ("browser", "never sign in", "link only", "not read")


def watch_pages(path: Path = SOURCES) -> list[dict]:
    """Pages to watch: [{url, domain, name}] from the active rows of event_sources.csv (see the module docstring for the rules)."""
    out, seen = [], set()
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            domain, method = (r.get("domain") or "").strip().lower(), (r.get("method") or "").lower()
            url = (r.get("watch_url") or "").strip()
            if r.get("status") != "active" or domain == "instagram.com":
                continue
            if not url:
                # no page named: only a small organizer or club site's home page is worth a weekly look (aggregator, governing-body, news and
                # platform home pages change daily and say nothing about one event)
                if r.get("kind") not in HOME_KINDS or not any(k in method for k in PLAIN_HTTP) or any(k in method for k in BROWSER_ONLY):
                    continue
                url = f"https://{domain}/"
            if url.startswith("https://") and url not in seen:
                seen.add(url)
                out.append({"url": url, "domain": domain, "name": r.get("name") or domain})
    return out


def read_snapshot(path: Path) -> dict[str, dict]:
    if not path.exists() or not path.stat().st_size:
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["url"]: r for r in csv.DictReader(f)}


def write_snapshot(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SNAP_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows[u] for u in sorted(rows))


def step(pages: list[dict], prev: dict[str, dict], fetch, today: str, issue_open: bool = True, pause: float = PAUSE, sleep=time.sleep):
    """One weekly run. Returns (new snapshot rows, events), events = {baseline, changed, vanished, appeared} lists of rows.

    `fetch(url, prev_row)` is check_page_changes.check in production, a fake in the offline test. A page never seen before is only recorded
    (no event). With no open issue, earlier `changed_on` marks are cleared first: the issue was closed, so someone has read them."""
    events = {"baseline": not prev, "changed": [], "vanished": [], "appeared": []}
    rows: dict[str, dict] = {}
    last_hit: dict[str, float] = {}
    for p in pages:
        url, old = p["url"], prev.get(p["url"])
        host = urlsplit(url).hostname or ""
        wait = pause - (time.monotonic() - last_hit.get(host, -pause))
        if wait > 0:
            sleep(wait)
        row = dict(fetch(url, old))
        last_hit[host] = time.monotonic()
        status, was = row["status"], (old or {}).get("status", "")
        had_hash = bool((old or {}).get("text_hash"))
        row.update(domain=p["domain"], unread_cycles=str((int((old or {}).get("unread_cycles") or 0) + 1) if status in UNREAD else 0),
                   last_read=today if status not in UNREAD else (old or {}).get("last_read", ""),
                   changed_on=(old or {}).get("changed_on", "") if issue_open else "")
        if old and not events["baseline"]:
            if status == "changed":
                row["changed_on"] = row["changed_on"] or today
                events["changed"].append(row)
            elif status == "gone" and was != "gone":
                row["changed_on"] = row["changed_on"] or today
                events["vanished"].append(row)
            elif status == "new" and not had_hash and was in UNREAD:
                row["changed_on"] = row["changed_on"] or today
                events["appeared"].append(row)
        rows[url] = row
    return rows, events


def pending(rows: dict[str, dict]) -> list[dict]:
    return sorted((r for r in rows.values() if r.get("changed_on")), key=lambda r: (r["changed_on"], r["url"]))


def unread_rows(rows) -> list[dict]:
    """Pages unread UNREAD_ESCALATE or more runs in a row (what ci/exception_queue.py lists)."""
    return sorted((r for r in rows if int(r.get("unread_cycles") or 0) >= UNREAD_ESCALATE), key=lambda r: r["url"])


def describe(r: dict, names: dict[str, str]) -> str:
    name = names.get(r["url"]) or r.get("domain", "")
    return f"{name}: {r['url']}"


def report(rows: dict[str, dict], names: dict[str, str]) -> str:
    """The issue body: every page flagged since the issue was last closed, then the pages unread for 2+ runs."""
    lines = ["Weekly page watch (`ingestion/watch_event_pages.py`, no model). The next tournament run reads only these pages "
             "(`docs/tournament_run_parts.md`, Part 3); close this issue when it has."]
    flagged = pending(rows)
    if flagged:
        lines += ["", "## Changed, vanished or appeared"]
        for r in flagged:
            how = {"gone": "vanished (404/410)", "new": "readable for the first time"}.get(r["status"], "text changed")
            lines.append(f"- {r['changed_on']}: {describe(r, names)} ({how if r['status'] != 'unchanged' else 'changed earlier, unchanged since'})")
    stuck = unread_rows(rows.values())
    if stuck:
        lines += ["", "## Unread for 2+ weekly runs (a local run with a browser reads these; `make exception-queue` lists them)"]
        for r in stuck:
            lines.append(f"- {describe(r, names)}: unread {r['unread_cycles']} runs ({r.get('detail') or r['status']}); last read {r.get('last_read') or 'never'}")
    return "\n".join(lines)


def gh(*a: str) -> str:
    out = subprocess.run(["gh", *a], capture_output=True, text=True, timeout=120, cwd=ROOT)
    if out.returncode:
        raise RuntimeError(f"gh {a[0]} {a[1]} failed: {out.stderr.strip()[:200]}")
    return out.stdout.strip()


def open_issue_number() -> int | None:
    found = json.loads(gh("issue", "list", "--state", "open", "--search", f'"{ISSUE_TITLE}" in:title', "--json", "number,title") or "[]")
    found = [i for i in found if i["title"] == ISSUE_TITLE]
    return found[0]["number"] if found else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--snapshot", default=str(ROOT / "data" / "raw" / "source_snapshots.csv"))
    ap.add_argument("--sources", default=str(SOURCES))
    ap.add_argument("--list", action="store_true", help="print the pages that would be fetched and stop")
    ap.add_argument("--post", action="store_true", help="open or update ONE GitHub issue (needs gh and issues: write)")
    args = ap.parse_args()
    pages = watch_pages(Path(args.sources))
    if args.list:
        print(f"{len(pages)} pages")
        for p in pages:
            print(f"  {p['url']}  ({p['name']})")
        return 0

    snap = Path(args.snapshot)
    prev = read_snapshot(snap)
    issue = open_issue_number() if args.post else (1 if prev else None)
    today = datetime.now(timezone.utc).date().isoformat()
    rows, ev = step(pages, prev, lambda u, o: check(u, o, volatile_after=VOLATILE_AFTER), today, issue_open=issue is not None)
    write_snapshot(snap, rows)

    names = {p["url"]: p["name"] for p in pages}
    counts: dict[str, int] = {}
    for r in rows.values():
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"{len(rows)} pages: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    if ev["baseline"]:
        print("first run: baseline recorded, nothing to report")
    for key in ("changed", "vanished", "appeared"):
        for r in ev[key]:
            print(f"{key}: {describe(r, names)}")
    for r in unread_rows(rows.values()):
        print(f"unread {r['unread_cycles']} runs: {describe(r, names)} ({r.get('detail') or r['status']})")

    if args.post and pending(rows):
        body = report(rows, names)
        if issue:
            gh("issue", "edit", str(issue), "--body", body)
            print(f"updated issue #{issue}")
        else:
            print(gh("issue", "create", "--title", ISSUE_TITLE, "--body", body))
    return 0


if __name__ == "__main__":
    sys.exit(main())
