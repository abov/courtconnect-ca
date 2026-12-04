# 0043. "Open now" and "Today": find courts, venues and events by time

Date: 2026-12-01. Status: accepted (owner 2026-12-01). Slice 1 built 2026-12-01 (Today filter in Watch & Social); venue "Open now" from OSM hours was already live (#1134, `app/opening-hours.js`).

Update 2026-12-04: the "Open play today" and "Open play tonight" venue filter chips were removed from the Filters popover (owner request); "Open at a time" stays. The Watch & Social Today chip is unchanged.

## Context
The map answers "where", not "when". A player at 6 pm wants courts open now, a match on today, or a session later today. The data already has the pieces: OSM `opening_hours` (in `dim_court` / `int_venue_court`), recurring `schedule` text in `social_events.csv` (open play, social nights), and dated `start_date`/`end_date` in `watch_events.csv`. None is filterable by time, and most venues have no hours at all.

## Decision
- Add a time filter in the app, next to the sport and age chips: **Open now** and **Today** (later: pick a day/time). It applies to venues, social/open-play series and watch events together.
- Three states per item, never collapsed: **open/on** (hours or schedule say so), **closed/not today**, **unknown** (no hours). Unknown stays visible with a note ("Hours not listed"), as the age filter does; hiding it would drop most pins. A "Hide unknown" toggle is optional.
- Sources, in order of trust:
  1. Events: `watch_events` dates (today inside start..end) and a parsed `social_events.schedule` (weekday + time range). Rows that do not parse stay "unknown" and are listed in a check, not guessed.
  2. Venue hours from OSM `opening_hours` (and Overture hours only if its licence passes the ADR 0005 / 0034 filter). Never Google hours (ADR 0005).
  3. Venue `venue_actions` / `rules` text is not parsed; a person-reported hours seed (`venue_hours.csv`: `venue_id` or pin lat/lon, `hours`, quoted `evidence`, `verified_on`) may come later, same pattern as `venue_setting.csv`.
- Honesty: hours from OSM are labelled "from OpenStreetMap, may be out of date"; parsed schedules are labelled "from the organizer's listing". Holidays, closures and court bookings are not known: the label says "open per listed hours", never "courts free". No bookings or availability (RacketConnect links out).
- Time is evaluated in the browser against the venue's own timezone (derive from region/lat-lon; BC, MX and the Mountain/Pacific split matter), not the user's.
- Build: a pipeline step parses `opening_hours` and `schedule` into a normalized weekly table (`mart_venue_hours`, `mart_event_slots`), exported as compact fields in `map.json`/`details.json` (ADR 0041 size rules); a CI check lists unparseable rows and the share of pins with hours per region.

## Consequences
- Coverage will be thin at first (OSM hours on a minority of pins); the unknown state is what keeps the filter honest. The share with hours is reported in `make quality`.
- Event data gets a stricter `schedule` format; existing rows are fixed in a one-time pass.
- Slice 1 (built): a **Today** chip in Watch & Social. Events match when today is inside `start..end`; series match on a weekday bitmask `dw` read from the organizer's wording by `ingestion/schedule_days.py` (only listings that open with their days and carry no dates, seasons or hedges; ~95 of 164 parse, the rest show "Day not listed"). "Today" is the date and weekday in the item's own zone `z` (inferred from the pin). Days only, no times, so it says "Listed for today", not "on now".
- Slice 2 (already live as #1134): venue "Open now (posted hours)" from OSM `opening_hours`. Still open: times for series ("on now"), a day/time picker, and a person-reported `venue_hours.csv` seed.
