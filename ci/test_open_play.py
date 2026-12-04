"""Offline test of open-play schedules: the seed -> weekly table (ingestion/open_play.py) and the browser logic (app/open-play.js) across time zones.
    python ci/test_open_play.py"""
import csv, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
from open_play import week_table, minutes

assert minutes("08:00") == 480 and minutes("24:00") == 1440
for bad in ["25:00", "8", "12:60", "24:30", ""]:
    try:
        minutes(bad); raise SystemExit("accepted " + bad)
    except ValueError:
        pass
w = week_table([{"weekdays": "Mon;Wed", "start": "08:00", "end": "12:00"}, {"weekdays": "Wed", "start": "18:00", "end": "21:00"}])
assert w == [[[480, 720]], [], [[480, 720], [1080, 1260]], [], [], [], []], w
for bad in [{"weekdays": "Mon", "start": "12:00", "end": "08:00"}, {"weekdays": "Monday", "start": "08:00", "end": "09:00"}]:
    try:
        week_table([bad]); raise SystemExit("accepted " + str(bad))
    except ValueError:
        pass
# every real seed row must parse and have an https source
rows = list(csv.DictReader((ROOT / "transform/seeds/open_play_schedule.csv").open(encoding="utf-8")))
for r in rows:
    week_table([r]); assert r["source_url"].startswith("https://") and r["evidence"].strip() and r["access"] in ("public", "members", "not_stated"), r

js = r"""
const P = require(process.argv[1] + "/app/open-play.js"), assert = require("assert"), d = s => new Date(s);
const LA = "America/Los_Angeles", NY = "America/New_York", AZ = "America/Phoenix", HI = "Pacific/Honolulu";
const wk = (...x) => [0, 1, 2, 3, 4, 5, 6].map(i => x[i] || []);
const sun = [LA, wk([], [], [], [], [], [], [[930, 1110]])];                 // Sun 3:30-6:30 pm Pacific
// "Sunday 3:30 am" in a New York viewer's clock = Sun 12:30 am in LA (Thu 2026-12-03 18:00Z is the reference "now")
const t = P.instantFor(6, 210, NY, d("2026-12-03T18:00:00Z"));
assert.strictEqual(t.toISOString(), "2026-12-06T08:30:00.000Z");
assert.strictEqual(P.clockIn(LA, t), "Sun 12:30 am PST"); assert.strictEqual(P.clockIn(NY, t), "Sun 3:30 am EST");
assert.strictEqual(P.at(sun, t).open, false); assert.strictEqual(P.at(sun, t).text, "opens 3:30 pm");
// the same wall time read on the court's own clock: Sun 3:30 pm LA is open, until 6:30 pm
const u = P.instantFor(6, 930, LA, d("2026-12-03T18:00:00Z"));
assert.strictEqual(u.toISOString(), "2026-12-06T23:30:00.000Z"); assert.deepStrictEqual(P.at(sun, u), {open: true, text: "until 6:30 pm"});
// 3:30 pm Monday: a Monday 3:30 pm instant in LA, evaluated for an Arizona venue (no DST: 3:30 pm PST = 4:30 pm MST in winter, 3:30 pm MST in summer)
const mon = P.instantFor(0, 930, LA, d("2026-12-03T18:00:00Z")); assert.strictEqual(mon.toISOString(), "2026-12-07T23:30:00.000Z");
assert.strictEqual(P.clockIn(AZ, mon), "Mon 4:30 pm MST");
const monJul = P.instantFor(0, 930, LA, d("2026-07-01T18:00:00Z")); assert.strictEqual(P.clockIn(AZ, monJul), "Mon 3:30 pm MST"); assert.strictEqual(P.clockIn(HI, monJul), "Mon 12:30 pm HST");
// an instant earlier today rolls to next week; daylight saving: US spring forward 2026-03-08 (Sun)
assert.strictEqual(P.instantFor(3, 600, LA, d("2026-12-03T19:00:00Z")).toISOString(), "2026-12-10T18:00:00.000Z");
assert.strictEqual(P.instantFor(6, 120 + 30, LA, d("2026-03-05T00:00:00Z")).toISOString(), "2026-03-08T10:30:00.000Z");   // 2:30 am does not exist on 8 Mar: resolves to 3:30 am PDT, never a crash
assert.strictEqual(P.instantFor(6, 600, "Not/AZone", d("2026-12-03T18:00:00Z")), null);
// today / tonight on the venue's clock: Thu 2026-12-03 18:00Z = 10 am Thu in LA
const thu = [LA, wk([], [], [], [[540, 720], [1080, 1260]])];
const now = d("2026-12-03T18:00:00Z");
assert.deepStrictEqual(P.today(thu, now).ranges, [[540, 720], [1080, 1260]]); assert.deepStrictEqual(P.tonight(thu, now).ranges, [[1080, 1260]]);
assert.deepStrictEqual(P.today(thu, d("2026-12-03T21:00:00Z")).ranges, [[1080, 1260]]);      // 1 pm: the morning session is over
assert.deepStrictEqual(P.today(thu, d("2026-12-04T18:00:00Z")).ranges, []);                  // Friday: nothing
assert.deepStrictEqual(P.today(thu, d("2026-12-04T05:30:00Z")).ranges, []);                  // 9:30 pm Thu in LA: both sessions over
// the same instant is already Friday in New York: a viewer there is not told Thursday's sessions run "today" for an LA court
assert.strictEqual(P.today(thu, d("2026-12-04T05:30:00Z")).day, 3);
assert.strictEqual(P.describe(thu), "Thu 9\u201312 pm, 6\u20139 pm".replace("9\u201312 pm", "9 am\u201312 pm"));
// stale: 90 days
assert.strictEqual(P.isStale("2026-09-05", d("2026-12-04T00:00:00Z")), false); assert.strictEqual(P.isStale("2026-09-04", d("2026-12-04T00:00:00Z")), true); assert.strictEqual(P.isStale("", d()), true);
console.log("open-play js ok");
"""
r = subprocess.run(["node", "-e", js, str(ROOT)], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
if r.returncode:
    sys.exit(1)
print("open play tests passed")
