// Open play / drop-in schedules stated on an official page (seeds/open_play_schedule.csv, ingestion/open_play.py) and "play at a chosen time".
// A venue's `op` entry = [sport index, index into DATA.hours, access p/m/n, note, source name, source URL, verified on]; DATA.hours[i] = [IANA zone, [Mon..Sun] of [startMin, endMin]]
// in the VENUE's own clock, the same table posted hours use, so app/opening-hours.js does the evaluating. The viewer's clock only picks the instant:
// "Sunday 3:30 am" is read in the viewer's zone (or the court's, if asked), turned into one instant, then looked up in each venue's zone. Holidays are not applied.
// Browser: window.OpenPlay; Node: require("../app/open-play.js").
(function (root) {
  const OH = root.OpeningHours || (typeof require !== "undefined" ? require("./opening-hours.js") : null);
  const NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], STALE_DAYS = 90, fmts = new Map();
  function parts(zone, d) {   // {y, m, d, day (0 = Monday), min} on the wall clock of `zone`; null when the zone is unknown
    try {
      let f = fmts.get(zone);
      if (!f) fmts.set(zone, f = new Intl.DateTimeFormat("en-CA", {timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit", weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23"}));
      const p = {}; for (const x of f.formatToParts(d)) p[x.type] = x.value;
      return {y: +p.year, m: +p.month, d: +p.day, day: NAMES.indexOf(p.weekday), min: (+p.hour % 24) * 60 + +p.minute};
    } catch (e) { return null; }
  }
  function wallToInstant(zone, y, m, d, min) {   // the instant at which the wall clock of `zone` reads y-m-d min (two nudges cover daylight-saving offsets)
    const want = Date.UTC(y, m - 1, d, Math.floor(min / 60), min % 60); let t = want;
    for (let i = 0; i < 3; i++) { const p = parts(zone, new Date(t)); if (!p) return null; const got = Date.UTC(p.y, p.m - 1, p.d, Math.floor(p.min / 60), p.min % 60); if (got === want) break; t += want - got; }
    return new Date(t);
  }
  // Next instant (not in the past) when the wall clock of `zone` reads weekday `day` (0 = Mon) at `min` minutes after midnight. null if the zone is unknown.
  function instantFor(day, min, zone, now) {
    now = now || new Date(); const p = parts(zone, now); if (!p) return null;
    const base = Date.UTC(p.y, p.m - 1, p.d);
    for (let off = 0; off < 15; off++) {
      const dd = new Date(base + off * 864e5);
      if ((dd.getUTCDay() + 6) % 7 !== day) continue;
      const t = wallToInstant(zone, dd.getUTCFullYear(), dd.getUTCMonth() + 1, dd.getUTCDate(), min);
      if (t && t >= now) return t;
    }
    return null;
  }
  // Date to instant (ADR 0047): the instant at which the wall clock of `zone` reads calendar date `iso` (YYYY-MM-DD) at `min` minutes after midnight; null for a bad date or unknown zone.
  function instantOn(iso, min, zone) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || ""); if (!m) return null;
    return wallToInstant(zone, +m[1], +m[2], +m[3], min || 0);
  }
  // {iso, day (0 = Monday)}: the calendar date on the wall clock of `zone` at an instant; null when the zone is unknown
  function localDate(zone, instant) {
    const p = parts(zone, instant || new Date()); if (!p) return null;
    const pad = n => String(n).padStart(2, "0");
    return {iso: p.y + "-" + pad(p.m) + "-" + pad(p.d), day: p.day};
  }
  const clock = m => { m %= 1440; if (m === 0) return "midnight"; const h = Math.floor(m / 60), mm = m % 60; return (h % 12 || 12) + (mm ? ":" + String(mm).padStart(2, "0") : "") + (h < 12 ? " am" : " pm"); };
  const range = ([a, b]) => { const A = clock(a), B = b === 1440 ? "midnight" : clock(b), sa = A.slice(-2), sb = B.slice(-2); return (sa === sb && (sa === "am" || sa === "pm") ? A.slice(0, -3) : A) + "–" + B; };
  // "Mon, Wed, Fri 8 am–12 pm; Sat 3:30–6:30 pm": days that share the same windows are joined (in the venue's own clock)
  function describe(entry) {
    const week = entry && entry[1]; if (!week || week.length !== 7) return "";
    const groups = new Map();
    week.forEach((rs, i) => { if (rs.length) { const k = rs.map(range).join(", "); groups.set(k, (groups.get(k) || []).concat(NAMES[i])); } });
    return [...groups].map(([k, days]) => days.join(", ") + " " + k).join("; ");
  }
  // sessions on the venue's wall-clock "today": {day, ranges: [[start, end]...] still to come or running (end after now), nowMin}; null when the zone is unknown
  function today(entry, now) {
    const p = entry && parts(entry[0], now || new Date()); if (!p || !entry[1] || entry[1].length !== 7) return null;
    return {day: p.day, nowMin: p.min, ranges: entry[1][p.day].filter(r => r[1] > p.min)};
  }
  const EVENING = 17 * 60;   // "tonight" = a session still on at or after 5 pm today, venue time
  function tonight(entry, now) {
    const t = today(entry, now); if (!t) return null;
    return {day: t.day, nowMin: t.nowMin, ranges: t.ranges.filter(r => r[1] > EVENING)};
  }
  // {open, text} for one entry at an instant (open play running then); null when unreadable
  const at = (entry, instant) => OH ? OH.status(entry, instant) : null;
  function ageDays(iso, now) { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || ""); if (!m) return null; return Math.floor(((now || new Date()) - Date.UTC(+m[1], +m[2] - 1, +m[3])) / 864e5); }
  const isStale = (iso, now) => { const a = ageDays(iso, now); return a === null || a > STALE_DAYS; };
  function zoneLabel(zone, instant) {   // "PST", "MST": the venue's zone abbreviation at that instant (empty if the browser has none)
    try { const x = new Intl.DateTimeFormat("en-US", {timeZone: zone, timeZoneName: "short"}).formatToParts(instant || new Date()).find(y => y.type === "timeZoneName"); return x ? x.value : ""; } catch (e) { return ""; }
  }
  // "Sun 3:30 am PST": an instant on the wall clock of `zone`, for showing the court's local time next to the viewer's
  function clockIn(zone, instant) { const p = parts(zone, instant); return p ? NAMES[p.day] + " " + clock(p.min) + " " + zoneLabel(zone, instant) : ""; }
  root.OpenPlay = {instantFor, instantOn, localDate, describe, today, tonight, at, ageDays, isStale, clockIn, zoneLabel, STALE_DAYS, NAMES};
  if (typeof module !== "undefined") module.exports = root.OpenPlay;
})(typeof window !== "undefined" ? window : globalThis);
