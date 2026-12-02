// "Open now (per posted hours)": evaluates the weekly table that ingestion/export_app_data.py builds from OpenStreetMap opening_hours
// (ingestion/opening_hours.py parses only a simple subset). `hours` = top-level list of [IANA zone, [Mo..Su] of [startMin, endMin]];
// a venue's `hs` indexes it. "Now" is the clock in the venue's own time zone, never the browser's. Public holidays and seasons are not applied.
// Browser: window.OpeningHours; Node: require("../app/opening-hours.js").
(function (root) {
  const fmts = new Map(), DAY = {Mon: 0, Tue: 1, Wed: 2, Thu: 3, Fri: 4, Sat: 5, Sun: 6}, NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  function local(zone, now) {   // {day 0 = Monday, min of day} in the zone, or null when the browser does not know it
    try {
      let f = fmts.get(zone);
      if (!f) fmts.set(zone, f = new Intl.DateTimeFormat("en-US", {timeZone: zone, weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23"}));
      const p = {}; for (const x of f.formatToParts(now)) p[x.type] = x.value;
      return {day: DAY[p.weekday], min: (+p.hour % 24) * 60 + +p.minute};
    } catch (e) { return null; }
  }
  const clock = m => { m %= 1440; if (m === 0) return "midnight"; const h = Math.floor(m / 60), mm = m % 60; return (h % 12 || 12) + (mm ? ":" + String(mm).padStart(2, "0") : "") + (h < 12 ? " am" : " pm"); };
  const when = (dayOffset, day, m) => (dayOffset ? NAMES[(day + dayOffset) % 7] + " " : "") + clock(m);
  // {open, text}: text = "until 10 pm" / "opens 8 am" / "open 24 hours"; null when the schedule or zone cannot be read (then say nothing about open or closed)
  function status(entry, now) {
    if (!entry || !entry[1] || entry[1].length !== 7) return null;
    const l = local(entry[0], now || new Date()); if (!l) return null;
    const week = entry[1], today = week[l.day].find(r => l.min >= r[0] && l.min < r[1]);
    if (today) {
      let end = today[1], off = 0;
      while (end === 1440 && off < 7) { const nx = week[(l.day + off + 1) % 7].find(r => r[0] === 0); if (!nx) break; end = nx[1]; off++; }   // runs through midnight
      if (end === 1440 && off >= 7) return {open: true, text: "open 24 hours"};
      return {open: true, text: "until " + when(off, l.day, end)};
    }
    for (let off = 0; off < 8; off++) {
      const next = week[(l.day + off) % 7].find(r => off > 0 || r[0] > l.min);
      if (next) return {open: false, text: "opens " + (off === 0 ? "" : when(off, l.day, next[0]).replace(/ \d.*$/, "") + " ") + clock(next[0])};
    }
    return {open: false, text: ""};
  }
  root.OpeningHours = {status, local};
  if (typeof module !== "undefined") module.exports = root.OpeningHours;
})(typeof window !== "undefined" ? window : globalThis);
