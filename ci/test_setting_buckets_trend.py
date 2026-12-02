"""Offline test for ingestion/setting_buckets_trend.py (merge by date) and ci/check_setting_swings.py (warning thresholds)."""
import sys
sys.path.insert(0, "ingestion")
sys.path.insert(0, "ci")
import setting_buckets_trend as t  # noqa: E402
import check_setting_swings as s  # noqa: E402

def line(date, region, venues, conf, unk):
    return {"date": date, "region": region, "venues": str(venues), "indoor_confirmed": "0", "indoor_inferred": "0",
            "outdoor_confirmed": "0", "outdoor_likely": "0", "unknown": "0", "confirmed_pct": str(conf), "unknown_pct": str(unk)}

old = [line("2026-11-01", "CA", 1000, 40, 20), line("2026-11-01", "NV", 100, 10, 50)]
new = t.merged(old, [line("2026-12-01", "CA", 1002, 41, 20), line("2026-12-01", "NV", 100, 10, 50)])
assert [(r["region"], r["date"]) for r in new] == [("CA", "2026-11-01"), ("CA", "2026-12-01"), ("NV", "2026-11-01"), ("NV", "2026-12-01")]
rerun = t.merged(new, [line("2026-12-01", "CA", 1500, 41, 20)])   # same day again replaces that day's line only
assert len(rerun) == 3 and [r["venues"] for r in rerun if r["date"] == "2026-12-01" and r["region"] == "CA"] == ["1500"]

assert s.swings(new) == []                                                  # +2 venues, +1 point: quiet
assert any("venues 1000 -> 1100" in w for w in s.swings([line("2026-11-01", "CA", 1000, 40, 20), line("2026-12-01", "CA", 1100, 40, 20)]))
assert any("confirmed share" in w for w in s.swings([line("2026-11-01", "CA", 1000, 40, 20), line("2026-12-01", "CA", 1000, 46, 20)]))
assert any("unknown share" in w for w in s.swings([line("2026-11-01", "NV", 100, 10, 50), line("2026-12-01", "NV", 100, 10, 40)]))
assert s.swings([line("2026-12-01", "HI", 50, 10, 10)]) == []              # one line: nothing to compare
print("setting_buckets_trend: OK")
