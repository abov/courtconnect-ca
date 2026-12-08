"""Fail when the committed app/data/venues.json is stale relative to the seeds.

CI only has a small fixture dataset, so it cannot regenerate the full export. Instead this checks what the seeds promise:
every `also_sport` in sport_also_played.csv must be listed with venues, and every watch event that has not ended by the
export date must be present. If it fails: `make app-data` (or run ingestion/export_app_data.py) after a full build, commit venues.json.
"""
import csv
import json
import sys
from pathlib import Path

seeds = Path("transform/seeds")
data = json.loads(Path("app/data/venues.json").read_text(encoding="utf-8"))
generated = data["meta"]["generated"]
problems = []

venues_by_sport = {s["n"]: s["v"] for s in data["sports"]}
with open(seeds / "sport_also_played.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if venues_by_sport.get(row["also_sport"], 0) == 0:
            problems.append(f"{row['also_sport']} (also played on {row['sport']} courts) has no venues in venues.json")

with open(seeds / "watch_events.csv", encoding="utf-8", newline="") as f:
    expected = {r["event_name"] for r in csv.DictReader(f) if (r["end_date"] or r["start_date"]) >= generated}
exported = {e["n"] for e in data["events"]}
for name in sorted(expected - exported):
    problems.append(f"watch event missing from venues.json: {name}")

with open(seeds / "social_events.csv", encoding="utf-8", newline="") as f:
    expected_social = {r["series_name"] for r in csv.DictReader(f) if (r["last_listed_date"] or "9999-12-31") >= generated}
exported_social = {e["n"] for e in data.get("social", [])}
for name in sorted(expected_social - exported_social):
    problems.append(f"social series missing from venues.json: {name}")

with open(seeds / "racket_vacations.csv", encoding="utf-8", newline="") as f:
    expected_vac = {r["name"] for r in csv.DictReader(f) if r["status"].strip().lower() == "verified"}
exported_vac = {v["n"] for v in data.get("vacations", [])}
for name in sorted(expected_vac - exported_vac):
    problems.append(f"verified racket vacation missing from venues.json: {name}")

# venue_hours rows (the venue's own page, ADR 0043) must show on the pin: oh text, hs schedule and hv label. Skipped for a row whose pin is not in the export (fixture data).
with open(seeds / "venue_hours.csv", encoding="utf-8", newline="") as f:
    hour_rows = list(csv.DictReader(f))
by_id = {v["i"]: v for v in data["venues"]}
for r in hour_rows:
    v = by_id.get(r["venue_id"][:10])
    if v is not None and (v.get("oh") != " ".join(r["hours"].split()) or "hs" not in v or not v.get("hv")):
        problems.append(f"venue_hours row not exported on its pin: {r['venue_id']} ({v.get('n')})")

if problems:
    print("app/data/venues.json is stale (generated " + generated + "):\n  " + "\n  ".join(problems))
    sys.exit(1)
print(f"venues.json is consistent with the seeds ({len(exported)} events).")
