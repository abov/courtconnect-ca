"""Append each region's indoor / outdoor / unknown venue buckets to docs/setting_buckets_trend.csv (one line per region per day).

    python ingestion/setting_buckets_trend.py     # after make build; reads marts.mart_venue_setting_coverage

Why: a rule change (ADR 0034 style inference, a new seed) can move whole regions' buckets without anyone noticing. The
twice-monthly refresh runs this, then ci/check_setting_swings.py, which warns on big moves between the last two lines of a
region. Re-running on the same day replaces that day's lines, so the file keeps one line per region per date.
"""
import csv
from datetime import date
from pathlib import Path

import duckdb
from dbfile import db_path

DB = str(db_path())
TREND = Path(__file__).resolve().parents[1] / "docs" / "setting_buckets_trend.csv"
COLS = ["date", "region", "venues", "indoor_confirmed", "indoor_inferred", "outdoor_confirmed", "outdoor_likely",
        "unknown", "confirmed_pct", "unknown_pct"]


def snapshot(today: str, db_rows) -> list[dict]:
    return [dict(zip(COLS, [today, *row])) for row in db_rows]


def merged(existing: list[dict], new: list[dict]) -> list[dict]:
    days = {r["date"] for r in new}
    kept = [r for r in existing if r["date"] not in days]
    return sorted(kept + new, key=lambda r: (r["region"], r["date"]))


def write(new: list[dict], path: Path = TREND) -> list[dict]:
    existing = list(csv.DictReader(path.open(encoding="utf-8", newline=""))) if path.exists() else []
    rows = merged(existing, new)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows


def main() -> None:
    con = duckdb.connect(DB, read_only=True)
    db_rows = con.execute(
        "select region, venues, indoor_confirmed, indoor_inferred, outdoor_confirmed, outdoor_likely, unknown, confirmed_pct, unknown_pct "
        "from marts.mart_venue_setting_coverage order by region"
    ).fetchall()
    con.close()
    new = snapshot(date.today().isoformat(), db_rows)
    rows = write(new)
    print(f"{len(new)} region lines for {new[0]['date'] if new else '-'} written to {TREND.name} ({len(rows)} lines in all)")


if __name__ == "__main__":
    main()
