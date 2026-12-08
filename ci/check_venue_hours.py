"""Check seeds/venue_hours.csv (ADR 0043): each `hours` value parses with the SAME parser the export uses (ingestion/opening_hours.py), the evidence is a
quote of the page (contains a double quote) and the pin keys are well formed. Offline.
    python ci/check_venue_hours.py"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
from opening_hours import parse

errors, n = [], 0
with (ROOT / "transform" / "seeds" / "venue_hours.csv").open(newline="", encoding="utf-8") as f:
    seen = set()
    for i, r in enumerate(csv.DictReader(f), start=2):
        n += 1
        where = f"venue_hours.csv:{i} ({r['venue_id']})"
        if parse(r["hours"]) is None:
            errors.append(f"{where}: hours {r['hours']!r} is outside the subset ingestion/opening_hours.py parses (see its docstring)")
        if '"' not in r["evidence"]:
            errors.append(f"{where}: evidence must quote the page")
        if r["venue_id"] in seen:
            errors.append(f"{where}: duplicate venue_id")
        seen.add(r["venue_id"])
        try:
            float(r["lat"]); float(r["lon"])
        except ValueError:
            errors.append(f"{where}: lat/lon must be numbers")
        if len(r["venue_id"]) < 10:
            errors.append(f"{where}: venue_id must be the venue id or its 10-character app id")
if errors:
    print("\n".join(errors)); sys.exit(1)
print(f"venue_hours ok: {n} rows, all parse")
