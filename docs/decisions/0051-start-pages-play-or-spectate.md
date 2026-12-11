# 0051. Start pages: Welcome, then Play or Spectate, then one narrowing choice at a time

Date: 2026-12-11. Status: proposed (owner idea 2026-12-11; mockup `docs/mockups/start-v2.html` to be reviewed before anything reaches prod; nothing built). Replaces step 1 of 0046 (five cards) and the question order of 0045 if accepted; the map, dates (0047), social focus (0048) and the "no bookings, no accounts" rules stand.

## Context
Today `start.html` opens with "What are you here for?" and five cards (0046), then sport and distance, then filters. The owner wants a friendlier front door and a map that always shows exactly what the visitor last picked, with filters that fit that pick and nothing else.

## Decision (proposed)
1. **Page 1: "Welcome to RacketConnect."** Question "Do you want to play or spectate?" with two cards: **Play** and **Spectate**.
2. **Page 2 depends on page 1.**
   - Play: **Practice**, **Play a set game**, **Find new games & events**.
   - Spectate: **Watch tournaments** (goes straight to its filters; it has no sub-options).
3. **Page 3: one dropdown of options for the chosen card**, plus the filters that fit the current pick.
   - Practice: Private lessons; Group lessons, clinics & camps; Solo: find hitting walls.
   - Play a set game: Find players for my set game; Find set games that need players; Book my own court; Find court sizes for personal games.
   - Find new games & events: Meetup activities; Events to participate in; Open play, leagues, tournaments.
4. **The map follows the last choice only, no more, no less.** A "Show ... on the map" button is on every page. Pressed on page 1 it opens the main map, everything unfiltered; on Play, everything under Play; on Practice, everything under Practice; on "Private lessons", only that. Going back and picking a wider choice widens the map. With no filter set the visitor sees the main map with everything.
5. **Filters show only what is relevant to the last choice** (matrix in the mockup). Sport and where apply to every pick; the rest only where they mean something: date for events, group lessons and watch; day of week for series and meetups; kind (open play, drop-in, leagues, tournaments); indoor/outdoor, surface, lights, free, open now for courts and walls; court size for the size pick. Every filter is optional.
6. **The map gets one `scope` value** (the last choice, e.g. `practice.wall`) plus its filters, instead of the current action + toggles. `scope` maps onto existing data, so no new data is needed for the build (table below).
7. **Reused, not rebuilt:** the "Skip, show me everything" link, the "ask in your own words" box (0046), the date picker (0047), the sport and where answers, and the `cc.start` on-device store.

| Pick | Existing data |
|---|---|
| Private lessons | lesson rows, ADR 0044 (thin; the page says so) |
| Group lessons, clinics & camps | `venue_actions` lessons/clinics, own pages only |
| Solo: hitting walls | walls as venues, ADR 0032 |
| Find players / Find set games needing players | `social_events`, `player_groups`, leagues (0048); venues and series only |
| Book my own court | court venues + booking links out |
| Court sizes | existing "Find by court size" on the map |
| Meetups / Events / Open play, leagues, tournaments | `social_events` kinds, `watch_events` |
| Watch tournaments | Watch & Social, `watch_events` |

## Side blurbs (owner idea 2026-12-11, proposed)
Small optional "Did you know?" notes beside the content, one per spot, never blocking the choice. On wide screens they sit to the right; on phones they sit under the choices. Mockup: `BLURBS` in `docs/mockups/start-v2.html`.
- **Page 1 (first blurb):** "Did you know there are 80+ racket and paddle sports? Want to see which ones you can play in your area, or browse them all?" with two buttons, **What can I play near me?** (sports with a listed venue near the visitor) and **Show me them all** (the sports list, using the sheet's Blurb column). "80+" is deliberate (owner 2026-12-11): `all_racquet.csv` lists 84 today, there may be more, and we have no record of the rest or their rules, so we round down and never type an exact count. This is also the home for "Try a new sport" (see the open question below).
- **Others:** Practice (lessons only where the venue lists them), hitting walls (practise alone), court sizes (a tennis court fits two pickleball courts), Find new games (the "Not sure which sport?" switch), Watch (verified dates only).
- Rules: every blurb states only what we can back, makes no availability or player-count claim, and can be closed or ignored. Wording is a proposal for the owner's review.

## Honesty rules (unchanged from 0046/0048)
- "Find players" and "Find set games needing players" list venues, groups and series with a link to the organiser. We list no individual players or games, and the labels say "series", not "games".
- No claim of court availability, player counts or game times we do not have; empty results say "Nothing listed" and do not show other dates.
- Practice results say "only what's listed".

## Open questions for the owner (recommended default first)
- **Racket vacation** and **Try a new sport** have no card in the owner's list. Recommended: a small "Planning a trip?" link under the page-1 cards keeps vacations; "Not sure which sport?" stays inside the sport filter (as in 0046).
- **Spectate has one option.** Recommended: keep the card; page 2 for Spectate is the Watch filters directly (as in the mockup), so there is no one-item page.
- **Dropdown vs cards on page 3.** The mockup uses a dropdown, as asked. A card list is quicker on phones; try both in review.
- **Overlap:** "Find players for my set game" and "Find set games that need players" are opposite sides of one need (0046 kept them apart). Kept apart here.
- **Existing links:** old `start.html` links and `cc.start` values must keep working; recommended: map the old actions onto `scope`.

## Out of scope: rename (separate task, this weekend)
The owner wants everything renamed to RacketConnect, including the repo, and LinkedIn updated. That reverses the "keep `courtconnect` names" part of ADR 0029 and touches the GitHub Pages path (`/courtconnect-ca/`), the DB file, dbt project, env vars, workflows, the project User-Agent in `CLAUDE.md`, the dashboard and GoatCounter URLs. It needs its own ADR and plan (redirects, canonical URLs, secrets) and is not part of this one. LinkedIn is outside the repo.

## Plan
1. Owner reviews `docs/mockups/start-v2.html`, rules on the open questions, status becomes accepted.
2. Build in `app/start.html` and the map's `scope` handling as one PR. Nothing ships to prod before the review.
3. Update any doc or tool-dictionary row that describes the old five cards.
