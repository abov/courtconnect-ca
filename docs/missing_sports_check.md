# Sports missing from the sheet (checked 2026-12-07)

Found by the BC every-sport pass (`public_facility_scan.md`). Nothing here is on the Google Sheet yet: **the owner picks, then rows are pasted into the Sheet** and `make sync-sports` brings them in. Sources: standard web search and public pages (mostly Wikipedia and governing-body home pages). Blank cells were not checked; popularity class and blurbs are our judgement.

## What the project does today

- "Handball" is not a listed sport. OSM handball walls are on the map as wall pins (478 in the 2026-12-07 export: CA, OR, WA, TX, AZ, NV), and `wall_type_sports.csv` offers those walls to paddle sports.
- None of the nine names has a `sport_aliases.csv` row.

## Recommendation

| Sport | Verdict | Where to play in covered regions |
|---|---|---|
| American handball (1/3/4-wall) | **Add**, three rows like paddleball | Handball wall pins (above), handball leads in `venue_leads.csv`, BC: `bc-vancouver-4wall-handball`. 4-wall is played on racquetball-size courts; mapping every racquetball venue would be inferred. |
| Wallball | Alias of 1-wall Handball, no row | Same as 1-wall |
| Gaelic handball | Skip for now (shares 1-wall and 40x20 courts) | No club or court found |
| Racquets | Add if the list should be complete | None found; the 8 North American courts listed (Aug 2021) are in Chicago, Boston, Detroit, Montreal, New York, Philadelphia, Tuxedo |
| Eton fives | Optional (hand sport) | One lead: a court being built in Oaxaca, MX (2021 post) |
| Rugby fives | Optional (hand sport) | None found |
| Racketlon | Skip: a format over four listed sports; list its events if one appears | No event found; the North American ones found are in Massachusetts |
| Stické | Optional, very low | None; Wikipedia lists no playable court in the Americas |
| Peteca | Skip: hand-hit, not a racket sport (Indiaca Tennis is already listed) | No group found |

"None found" means a short search, not proof of absence.

## Ready-to-paste rows

`Hand` would be a new `sport_type` value (today: `Racket`, `Racket/Hand`). Wallball's row is only for the case where the owner wants it listed separately.

```csv
sport_type,sport,players,popularity_class,org,year_origin,active_loc,court_dim,court_surface,base_gear,net_type,net_ht,gear_avail_ao,competing,url,blurb,learn_url,rules_url,court_url,gear_url
Hand,1-wall Handball,2-4,Subculture,USHA,,,34x20,"Concrete, wood","Gloves, rubber ball",,,,Competitive,https://www.ushandball.org/,"Hand-hit rubber ball against a single wall, mostly outdoors. Also called wallball.",https://en.wikipedia.org/wiki/American_handball,https://www.ushandball.org/?p=68,,
Hand,3-wall Handball,2-4,Subculture,USHA,,,40x20,"Concrete, wood","Gloves, rubber ball",,,,Competitive,https://www.ushandball.org/,Hand-hit rubber ball on a court with a front wall and two side walls.,https://en.wikipedia.org/wiki/American_handball,https://www.ushandball.org/?p=68,,
Hand,4-wall Handball,2-4,Subculture,USHA,,,40x20,"Concrete, wood","Gloves, rubber ball",,,,Competitive,https://www.ushandball.org/,Hand-hit rubber ball in an enclosed court the size of a racquetball court.,https://en.wikipedia.org/wiki/American_handball,https://www.ushandball.org/?p=68,,
Hand,Gaelic Handball,2-4,,GAA Handball,,Ireland,40x20 / 60x30,,Rubber ball,,,,Competitive,https://www.gaahandball.ie/,"Irish handball, played against one wall or in four-wall courts of two sizes.",https://en.wikipedia.org/wiki/GAA_Handball,,,
Hand,Wallball,2-4,,,,,,,,,,,Competitive,https://www.ushandball.org/,Another name for one-wall handball.,https://en.wikipedia.org/wiki/Wallball,,,
Racket,Racquets,2-4,Subculture,,,"UK, USA, Canada",60x30,,"Racket, hard ball",,,,Competitive,https://en.wikipedia.org/wiki/Rackets_(sport),Very fast racket and ball game in a large enclosed four-wall court. Also called hard rackets; not squash or racquetball.,https://en.wikipedia.org/wiki/Rackets_(sport),,https://en.wikipedia.org/wiki/Rackets_(sport)#Court_locations,
Hand,Eton Fives,4,Subculture,Eton Fives Association,1877,UK,,,"Gloves, ball",,,,Competitive,https://www.etonfives.com/,Gloved-hand doubles game in a three-walled court with ledges and a buttress.,https://en.wikipedia.org/wiki/Eton_fives,,,
Hand,Rugby Fives,2-4,Subculture,Rugby Fives Association,,UK,28x18,Concrete,"Gloves, ball",,,,Competitive,https://therfa.uk/,"Gloved-hand game in a four-walled court, a little like squash without a racket.",https://en.wikipedia.org/wiki/Rugby_fives,,,
Racket,Racketlon,2-4,,FIR,,,,,,,,,Competitive,https://www.racketlon.net/,"Combined event: table tennis, badminton, squash and tennis played in turn.",https://en.wikipedia.org/wiki/Racketlon,,,
Racket,Stické,2-4,Subculture,,1870s,UK,78x27,,"Tennis racket, low-pressure ball",,,,Competitive,https://en.wikipedia.org/wiki/Stick%C3%A9,"Tennis in a small walled court with sloping roofs in play, a relative of real tennis.",https://en.wikipedia.org/wiki/Stick%C3%A9,,,
Hand,Peteca,2-4,,,,Brazil,49x25 (15 x 7.5 m doubles),"Wood, cement, clay",Hand shuttlecock,High,7ft 11in / 7ft 4in,,Competitive,https://en.wikipedia.org/wiki/Peteca,Brazilian net game: a feathered shuttlecock hit with the hand.,https://en.wikipedia.org/wiki/Peteca,,,
```

## If handball is added

1. `sport_aliases.csv`: `1-wall Handball,Wallball`.
2. `wall_type_sports.csv`: `one_wall` and `three_wall` rows for the handball sports.
3. Decide how 4-wall maps (`sport_also_played.csv` from Racquetball, or only confirmed venues).
