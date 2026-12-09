# 0046. "Find my court" first question: what are you here for?

Date: 2026-12-08. Status: proposed (owner asked for this to be written down for a later rebuild; nothing built). Amends step 1 of 0045; the rest of 0045 stands.

## Context
Step 1 of the question flow (0045) asks "what" on one screen with five cards: Play ("Find a court near me"), Watch, Try something new, Find people, Racket vacation. The owner's review on 2026-12-08:
- "Play" covers two needs: joining a game or event that is already on, and finding a court to play on with a group the visitor already has. The flow treats both the same, so a visitor with a group gets open-play results they did not ask for.
- "Find people" is the other side of the first need: someone who has a game and needs players. Today it only switches on open play, drop-in and leagues.
- Practice (hitting against a wall, lessons) has no card, although walls are venues (ADR 0032) and lessons are offered at some venues (ADR 0044).
- Travelling visitors want to know what is open to them at a place on specific dates. Today "where" is asked on step 2 after the sport, and "when" is only the "Open now" and "Open at a time" filters (ADR 0043), so a visitor planning a trip has to rebuild the question on the map.

The owner's proposed first question is "What are you here for?", with the answers below.

## Decision (proposed)
Step 1 opens with one single-choice question, "What are you here for?", one card per answer:

1. **Join a game or event that's on**: open play, drop-ins, leagues and tournaments to join. Opens Play with open play, drop-in and leagues on for step 3.
2. **I need players for my game or event**: the venues and series that run open play, drop-ins and leagues. Labelled "Venues and series that run open play. We don't list individual games or players."
3. **Practice**: somewhere to hit a wall or take lessons or clinics. Walls (ADR 0032) and venues with lessons (ADR 0044; "only what's listed").
4. **Watch a match or event**: the existing Watch & Social results.
5. **Find a court for my group**: courts to book or play on with a group the visitor already has. Court venues sorted by distance; bookings link out (`venue_actions.csv`). We have no live availability.

The first page also asks **where** and **when**, so the answers are known before any results show. They apply to **every path** (Play, Watch, Racket vacation, Find people, Practice and the group court), not only Play:
- **Where**: "Use my location", or a city, ZIP or venue name. A place name sets the map's centre, so a visitor travelling can ask about their destination. Nothing is preselected; no place means everywhere. The location stays on the device as today (never stored or sent).
- **When**: "Today", "This weekend", a date, or a date range (a trip), with an optional time window (for example 6-9 pm). Optional; no date means any time.

What "when" can honestly promise: results match the venue's posted weekly hours (ADR 0043, `venue_hours`) and the weekday or time of recurring series (Watch & Social). They do not check bookings or live availability, so a result for a date says "Posted hours: Sat 8am-9pm" and the booking link goes to the venue. A date with no posted hours says "Hours not listed" and is not dropped silently. Specific-date events (tournaments, `s`/`e` start and end dates in the data) show on their dates where the data lists them. Racket vacations have no date field in the data (ADR 0036), so they cannot be filtered by date: each trip shows "Dates not listed; check the operator's page" with its link. Where still applies to them through the destination (`d`, `co`, and the map position).

Where a distance is set, it limits every path. This reverses ADR 0045's rule that Events and vacations are sorted by distance but not limited.

Step 2 keeps the distance and the sport. The where and when answers shown on the first page carry through to the summary bar and the link (`near`, `mi`, plus new date and time params). The first page's answers are the only place these are asked; step 2 does not ask them again.

Under the five cards, the first page also has a **text field**, "Or ask in your own words", for a question that isn't on the list. Typed text is routed like a card:
- **Clearly one of the five** (for example "where can I hit against a wall", "I have 4 friends and need a court"): the page shows "Sounds like: Practice. Change?" and goes down that path. The visitor can change it to another card.
- **A racket question about places, gear or lessons** that doesn't fit a card: opens the chatbot (ADR 0033), which answers from our own data and is limited to racket sports.
- **Anything else**: "We can't answer that here. Pick one of the options above." The five cards stay visible; nothing is sent anywhere.

Routing in the first build is by keyword match on the page (no model call, no new data, no stored text). The typed text is not stored or sent except to the chatbot when the visitor chooses it.

The answer is a routing choice, not only a filter: each answer sends the visitor down its own path through the steps.
- **Join** and **I need players**: sport, where, then step 3 with open play, drop-in and leagues on.
- **Practice**: sport, where, then step 3 with walls and lessons or clinics on.
- **Group court**: sport, where, then step 3 with court-only options (no open play or leagues on by default).
- **Watch**: straight to Watch & Social, no step 3 (its filters are for places to play), as in 0045. Where and when still apply.
- **Racket vacation**: straight to vacations, no step 3, as in 0045. Where applies (destination); when is shown as "dates not listed". The distance step is kept, so a visitor can limit trips to a radius.

Each path ends on the same "Your map" step, and every path keeps its own "Skip, show me everything" and "See results now" rules.

Proposed for the owner to rule on (open questions):
- **Try something new** is not a first-screen card in this proposal. It moves to step 2 as "Not sure which sport? Show sports I haven't played". Recommended, because it is a sport choice, not an intent.
- **Racket vacation** stays a card on the first screen, because it skips steps 2 and 3 and has its own map mode.
- **Join** and **I need players** stay two answers, because they are opposite sides of a game (joining one that exists vs. finding players for one the visitor runs).
- **Vacation dates:** the data has no trip dates (ADR 0036). Adding a `dates` note per trip needs verified rows from the operator's page, one region at a time. Proposed: ship "Dates not listed" first.
- **Travel:** a dated trip to a place. Does it go to places near the destination with those dates (proposed), or to Racket vacation? Proposed: places, because vacations stay their own card for resorts and trips.
- **Date reach:** how far ahead may a date be picked? Proposed: any date, with the note that results use the posted weekly schedule, not a calendar of bookings.
- **Text field routing:** keyword match in the first build, or a call to the chatbot for every typed question? Recommended: keyword match first, chatbot only for racket questions that fit no card.

Rules:
- "Skip, show me everything" stays on every step, and the map link is still the only place venues are filtered.
- No new data or filter is needed for the rebuild. Practice relies on walls and the lesson rows already in the export, which are thin (ADR 0044), so the results must say so.
- No claims about game availability, player counts or court availability. Results say "venues and series", never "games".
- No account, no new stored answer. Answers stay in the existing `cc.start` store on the device, as in 0045.

Measurement: `start-intent/<answer>` on the first question, plus the step events from 0045 phase 4. For the text field: `start-typed/<cards|chatbot|none>` (where the typed question went), never the text itself.

## Consequences
- The first screen has six cards, up from five, so the mobile check needs a scroll-fit look before it ships.
- Practice results will mostly show walls until lesson coverage grows (ADR 0044).
- Visitors who want players and visitors who want to join a game land in different results, so the split can be measured on the dashboard.

## Phases (for the later rebuild, not now)
1. Owner rules on the five answers, the text field and the open questions above.
2. Rebuild the first page in `app/start.html` (intent, where, when, text field) and its link mapping, including the new date and time params (`date`, `from`, `to`, `time`, to be named when built), then add a line to the 0045 header that points here.
3. Add the `start-intent` events to the usage dashboard (`dashboard` skill).
