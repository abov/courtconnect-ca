"""Offline test of the posted-hours subset parser and time zones (ingestion/opening_hours.py), plus the browser evaluator via node.
    python ci/test_opening_hours.py"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
from opening_hours import parse, zone_for

def week(*days):
    return [list(d) for d in days]

DAILY = [[[360, 1320]]] * 7
cases = {
    "Mo-Fr 06:00-22:00; Sa,Su 08:00-20:00; PH off": [[[360, 1320]]] * 5 + [[[480, 1200]]] * 2,
    "24/7": [[[0, 1440]]] * 7,
    "06:00-22:00": DAILY,
    "Mo-Fr 08:00-12:00,14:00-18:00; Su off": [[[480, 720], [840, 1080]]] * 5 + [[], []],
    "Mo-Fr 08:00-12:00, Sa 09:00-12:00": [[[480, 720]]] * 5 + [[[540, 720]], []],
    "Fr 22:00-02:00": [[], [], [], [], [[1320, 1440]], [[0, 120]], []],
    "Mo-Su 18:00-00:00": [[[1080, 1440]]] * 7,
}
for text, want in cases.items():
    assert parse(text) == want, (text, parse(text))
for text in ["dawn-dusk", "sunrise-sunset", "Apr-Oct 08:00-20:00", "Mo-Fr 09:00-17:00; 10:00-12:00", "by appointment", "open", "Mo-Fr 09:00-17:00 \"call\"", "Mo 10:00-10:00", "", None, "PH off", "Mo off"]:
    assert parse(text) is None, text
zones = [("CA", 34.0, -118.2, "America/Los_Angeles"), ("AZ", 33.4, -112.0, "America/Phoenix"), ("HI", 21.3, -157.8, "Pacific/Honolulu"),
         ("ID", 43.6, -116.2, "America/Boise"), ("ID", 47.7, -116.8, "America/Los_Angeles"), ("TX", 32.8, -96.8, "America/Chicago"),
         ("TX", 31.8, -106.4, "America/Denver"), ("UT", 40.7, -111.9, "America/Denver"), ("BC", 49.3, -123.1, "America/Vancouver"),
         ("MX", 32.5, -117.0, "America/Tijuana"), ("MX", 29.1, -110.9, "America/Hermosillo"), ("MX", 22.9, -109.9, "America/Mazatlan"), ("OR", 44.0, -116.96, "America/Boise")]
for r, y, x, z in zones:
    assert zone_for(r, y, x) == z, (r, y, x, zone_for(r, y, x))

js = r"""
const O = require(process.argv[1] + "/app/opening-hours.js"), assert = require("assert");
const wk = (a, b) => [...Array(7)].map(() => [[a, b]]), d = s => new Date(s);
// 2026-07-15 (summer, DST): 20:30Z = 13:30 PDT in LA, 13:30 MST in Phoenix (no DST), 10:30 in Honolulu
const la = ["America/Los_Angeles", wk(660, 1320)], az = ["America/Phoenix", wk(660, 1320)], hi = ["Pacific/Honolulu", wk(660, 1320)];
assert.deepStrictEqual(O.status(la, d("2026-07-15T20:30:00Z")), {open: true, text: "until 10 pm"});
assert.deepStrictEqual(O.status(az, d("2026-07-15T20:30:00Z")), {open: true, text: "until 10 pm"});
assert.strictEqual(O.status(hi, d("2026-07-15T20:30:00Z")).open, false);          // 10:30 am there, opens 11
assert.strictEqual(O.status(la, d("2026-07-16T05:30:00Z")).open, false);          // 22:30 PDT
assert.strictEqual(O.status(la, d("2026-07-16T04:30:00Z")).open, true);           // 21:30 PDT
assert.strictEqual(O.status(la, d("2026-01-15T05:30:00Z")).open, false);          // winter 21:30 PST is open: 05:30Z = 21:30 PST
""".replace('assert.strictEqual(O.status(la, d("2026-01-15T05:30:00Z")).open, false);          // winter 21:30 PST is open: 05:30Z = 21:30 PST', 'assert.strictEqual(O.status(la, d("2026-01-15T05:30:00Z")).open, true);           // winter: 05:30Z = 21:30 PST') + r"""
assert.strictEqual(O.status(["Mars/Base", wk(0, 1440)], new Date()), null);       // unknown zone: no claim
assert.strictEqual(O.status(null, new Date()), null);
const night = ["America/Chicago", [[[0, 120]], [], [], [], [], [], [[1080, 1440]]]];   // Sun 18:00 to Mon 02:00
const s = O.status(night, d("2026-07-20T06:30:00Z"));                              // Sun 01:30 CDT? 06:30Z = Mon 01:30 CDT
assert.strictEqual(s.open, true);
console.log("opening-hours.js ok");
"""
out = subprocess.run(["node", "-e", js, str(ROOT)], capture_output=True, text=True)
print(out.stdout.strip(), out.stderr.strip())
assert out.returncode == 0
print("opening hours ok")
