"""Write app/data/popular.json: cities and sport-in-city pairs with enough venue opens in the last 30 days for the
"Popular on RacketConnect" tag (ADR 0048). Reads docs/usage_events.csv (anonymous GoatCounter counts: events
demand-where "<city> <ST>" and demand-sport-where "<sport> <city>"). City level only; nothing per venue or visitor.
Only entries at or above MIN_VIEWS are written, and counts are rounded DOWN to a multiple of ROUND_TO ("20+"),
so thin traffic never shows and small samples are not echoed back. Run by usage-refresh.yml after usage_daily.py."""
import csv
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "usage_events.csv"
OUT = ROOT / "app" / "data" / "popular.json"
MIN_VIEWS = 20      # the one threshold; the dashboard "Most viewed" section uses the same number
ROUND_TO = 10
WINDOW_DAYS = 30


def main() -> None:
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    last = max(date.fromisoformat(r["day"]) for r in rows)
    start = last - timedelta(days=WINDOW_DAYS)
    tot: dict[str, dict[str, int]] = {"demand-where": {}, "demand-sport-where": {}}
    for r in rows:
        if r["event"] in tot and date.fromisoformat(r["day"]) > start:
            k = r["detail"].strip().lower()
            tot[r["event"]][k] = tot[r["event"]].get(k, 0) + int(r["count"])

    def keep(d: dict[str, int]) -> dict[str, int]:
        return {k: n // ROUND_TO * ROUND_TO for k, n in sorted(d.items()) if n >= MIN_VIEWS}

    out = {"through": last.isoformat(), "days": WINDOW_DAYS, "min": MIN_VIEWS,
           "cities": keep(tot["demand-where"]), "sport_cities": keep(tot["demand-sport-where"])}
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out['cities'])} popular cities, {len(out['sport_cities'])} sport-in-city pairs -> {OUT}")


if __name__ == "__main__":
    main()
