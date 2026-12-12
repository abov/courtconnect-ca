// One `scope` value for the map (ADR 0051): the visitor's LAST choice on the start pages, e.g. "practice.wall". Pure data and logic, no DOM, so node can test it (ci/test_scope.py).
// A scope maps onto the map's existing link keys (mode, solo, offer, lead, open): no new data. Keys written in the link win over the scope's, so a scope is only a starting point.
// `short` is the lower-case name in the start page's "Show ... on the map" button (top-level picks use their label).
// `filters` lists the filters that mean something for that pick (the start page shows only these); `opts` are the page-3 dropdown choices under a card.
// Browser: window.Scope; Node: require("../app/scope.js").
(function (root) {
  // Link keys per scope. offer letters are the map's OFFER: O open play, C clinics, L private lessons, G group classes, D drop-in, T tournaments, E leagues, S social events.
  const TREE = {
    play: {label: "Play", map: {}},
    spectate: {label: "Spectate", map: {mode: "watch"}, filters: ["sport", "where", "date"]},
    practice: {label: "Practice", map: {offer: "CLG"}, filters: ["sport", "where"], note: "Lessons and clinics are only what venues list. Hitting walls are under Solo.",
      opts: {
        private: {label: "Private lessons", short: "private lessons", map: {offer: "L"}, filters: ["sport", "where"], note: "Only venues whose own page lists private lessons (ADR 0044). Coverage is thin."},
        group: {label: "Group lessons, clinics & camps", short: "group lessons and clinics", map: {offer: "CG"}, filters: ["sport", "where", "date"], note: "Only what venues list; dates only where the venue gives them."},
        wall: {label: "Solo: find hitting walls", short: "hitting walls", map: {solo: "1"}, filters: ["where", "free", "lit"], note: "Hitting a wall works for any sport, so there is no sport to pick."}}},
    set: {label: "Play a set game", map: {}, filters: ["sport", "where"],
      opts: {
        players: {label: "Find players for my set game", short: "players for set games", map: {lead: "games", offer: "ODE", open: "players"}, filters: ["sport", "where"], note: "Shows the find-players apps we list for the sport first, then groups, series and venues. We list no individual players."},
        games: {label: "Find set games that need players", short: "set games needing players", map: {lead: "games", offer: "ODE"}, filters: ["sport", "where", "date"], note: "Series, leagues and venues with a link to the organiser. We do not list individual games."},
        book: {label: "Book my own court", short: "courts to book", map: {}, filters: ["sport", "where", "setting", "surface", "lit", "free"], note: "Courts, with booking links out. No live availability."},
        size: {label: "Find court sizes for personal games", short: "court sizes", map: {open: "court"}, filters: ["where", "setting"], note: "Opens the map's Find by court size: what fits inside the court."}}},
    new: {label: "Find new games & events", map: {lead: "games", offer: "ODETS"}, filters: ["sport", "where", "date"],
      opts: {
        meetup: {label: "Meetup activities", short: "meetups", map: {lead: "games", offer: "S"}, filters: ["sport", "where", "date"], note: "Meetups, social nights and mixers."},
        events: {label: "Events to participate in", short: "events to join", map: {mode: "watch"}, filters: ["sport", "where", "date"], note: "Only events with a date we have verified."},
        circuit: {label: "Open play, leagues, tournaments", short: "open play and leagues", map: {lead: "games", offer: "ODET"}, filters: ["sport", "where", "kind", "date"], note: "Leagues show season dates only where the organiser states them."}}},
    trips: {label: "Racket vacations", short: "racket vacations", map: {mode: "trips"}, filters: ["sport", "where"]},
  };
  TREE.watch = TREE.spectate;
  const OPT_OFFERS = {O: "Open play", D: "Drop-in", E: "Leagues", T: "Tournaments"};   // the "kind" filter

  function find(id) {   // "practice" | "practice.wall" | "spectate" ... -> {id, label, map, filters, note, opts?, parent?} or null
    const [a, b] = String(id || "").split(".");
    const top = Object.prototype.hasOwnProperty.call(TREE, a) ? TREE[a] : null;
    if (!top) return null;
    if (!b) return Object.assign({id: a === "watch" ? "spectate" : a}, top);
    const o = top.opts && Object.prototype.hasOwnProperty.call(top.opts, b) ? top.opts[b] : null;
    return o ? Object.assign({id: a + "." + b, parent: a}, o) : null;
  }
  function params(id) { const n = find(id); return n ? Object.assign({}, n.map) : null; }   // the link keys for one scope, or null for an unknown scope
  // The hash the map reads, with `scope=` expanded: keys already in the link win. An unknown scope is ignored.
  function expand(p) {
    const q = new URLSearchParams(p.toString()), m = params(p.get("scope"));
    if (m) for (const k of Object.keys(m)) if (!q.has(k)) q.set(k, m[k]);
    return q;
  }
  // Which filters the start page shows for a scope (empty = just the main map's own).
  const filtersFor = id => { const n = find(id); return n && n.filters ? n.filters.slice() : []; };
  const api = {TREE, OPT_OFFERS, find, params, expand, filtersFor};
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Scope = api;
})(typeof window !== "undefined" ? window : globalThis);
