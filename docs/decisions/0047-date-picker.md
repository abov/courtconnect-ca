# 0047. Date picker for every path: what a date can honestly promise

Date: 2026-12-09. Status: proposed; vacations decided (owner 2026-12-09: no dates, contact the operator) (owner asked for this to be written down for a later build; nothing built). Split out of 0046 (owner 2026-12-09): the first page asks where; dates are asked here. Vacation dates are an open question (below) because the data has none today.

## Context
ADR 0046 puts "where" on the first page and moves "when" out. Visitors travelling need to ask "what is open on these dates at this place", for every path: Play, Watch, Racket vacation, Find people, Practice and the group court. Today the map has only "Open now" and "Open at a time" (ADR 0043), with no date.

What the data can support today (`app/data-dictionary.md`):
- **Venues**: posted weekly hours in `hours` (ADR 0043, `venue_hours`), 204 rows, with a time zone per row. Most venues have no hours listed.
- **Events** (181): start and end dates `s`/`e` and a date status `d`. Some have no dates.
- **Social series** (170): recurring; weekdays `dw` and clear start-end times `hs` only where the wording states them.
- **Vacations** (14): no date field at all (ADR 0036). A trip cannot be filtered by date.

Nothing in the data says which courts are free on a date. Bookings stay with the venue and link out.

## Decision (proposed)
A date picker on every path, with these rules:
1. **Input**: one date, or a date range (for a trip). Quick choices "Today" and "This weekend". Any date can be picked, as far ahead as needed (owner ruling 2026-12-09).
2. **Nothing listed for that date**: the page says "Nothing listed for this date" and shows no results from other dates. No silent fallback. It then offers alternatives as separate choices, never as results for the picked date:
   - **Nearest listed dates**: "Next listed: Sun 13 Dec, 3 places" (and the previous one), each a button that changes the date.
   - **Wider time window**: the same date with the time window removed, where that finds listings.
   - **Wider area**: the same date and sport with the distance raised one step, where that finds listings.
   - **Any other date**: the picker stays open.
   Each alternative is labelled with what it changes, so the visitor always knows which date and area the results are for.
3. **Play (venues)**: a venue matches when its posted hours cover the picked weekday and time window (ADR 0043, read in the venue's own time zone). Venues with no posted hours are shown by default, labelled "Hours not listed" and counted apart ("14 places match. 40 more have no hours listed"). A toggle hides them (owner ruling 2026-12-09: show by default).
4. **Watch (events)**: an event matches when the date falls between its start and end dates. Events with no dates show only with "Dates not listed". Recurring social series match when the picked weekday is in `dw`, and the time window matches `hs` where stated; otherwise "Time not listed".
5. **Racket vacation**: the picker does not filter trips; each shows the operator contact line (see Vacations below).
6. **Every result says what it is based on**: "Posted hours: Sat 8am-9pm", "Event dates from the organiser". Vacations state nothing about dates (see Vacations below). No result implies a court is free or a booking is possible. Booking links go to the venue.
7. **Privacy**: dates are kept in the link and in the existing device store (`cc.start`), like the place. Nothing is sent to a server. Analytics record only the kind of date (`start-date/today|weekend|date|range`), never the date or the place.
8. **Time zone**: each venue or series uses its own zone (`z`, inferred; ADR 0043). The picker shows the zone when it differs from the visitor's.

## Vacations: no dates, the operator is the contact (owner ruling 2026-12-09)
Racket vacations carry no dates in our data, and we do not add any (no new seed, no date columns on `racket_vacations.csv`, ADR 0036). The date picker does not filter vacations, and the page states nothing about a trip's dates or availability. Each trip shows its operator's link with a friendly line such as:

> For dates and availability, please contact this trip's organiser directly. Their details are on their page.

This is the honest answer and costs no data work. A later ADR can revisit it if a traveller need shows up often enough to justify verified rows.

## Consequences
- The picker works for Play, Watch and the group court with data that already exists. Coverage is thin where posted hours are thin (204 hours rows; most venues have none), so the page says so and counts the gap.
- Vacations carry no date data and get none: zero data work, and the operator stays the source for dates and availability.
- Nothing new is stored or sent. Dates stay on the device and in the link.

## Phases (for the later build, not now)
1. No-hours venues: decided, shown by default with a hide toggle (owner 2026-12-09). Vacations are decided (no dates; contact the operator).
2. Build the picker on Play and Watch from existing hours, events and series data, with the "based on" labels and the "Nothing listed" rule.
3. Add the operator contact line to vacation results. No seed work.
4. Add `start-date` events to the usage dashboard (`dashboard` skill).
