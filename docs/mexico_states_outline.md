# Mexico by federal entity: outline

Mexico has 32 federal entities: 31 free and sovereign states (estados) and 1 autonomous entity, Mexico City (Ciudad de México, CDMX). This page is the checklist for covering them. Scope, region shape and effort are in [ADR 0034](decisions/0034-mexico-scope.md): one `MX` region, hand-built parity per metro (not per state), automatic OSM + Overture pins everywhere else, English UI. Entities are keyed by ISO 3166-2 code, the value of the `subregion` column.

Pins are counted from `mart_mx_entity_coverage` (2026-12-02 build, 3,153 Mexican pins): hand = pins from a seed row a person added, auto = OSM or Overture alone, labelled inferred. Status words come from ADR 0034 and `docs/mexico_metro_trial.md`. Each pin's entity is `dim_venue.subregion`, looked up by `python ingestion/subregion_from_boundaries.py` into `transform/seeds/venue_subregion.csv`; rerun it after adding or moving Mexican pins and after every Mexican extract; nothing runs it automatically (the warn-level test `assert_mx_pins_have_subregion` lists any pin it missed). Entities with 0 pins have none yet.

## Map outline (light lines)

The map draws a light line around each of the 32 entities, under the pins, from `app/data/mx_state_outline.json` (51 KB; Overture divisions `region` polygons, CDLA-Permissive, simplified to about 3 km, islands under about 200 km2 dropped). Each feature has `name` and the ISO code. Rebuild with `python ingestion/build_mx_state_outline.py`; it warns if the count is not 32. The line is lighter than the covered-state lines (`state_outline.json`, which keeps the single country outline for Mexico).

## Outline

| # | ISO | Entity | Type | Pins (hand / auto) | Status (from ADR 0034) |
|---|---|---|---|---|---|
| 1 | MX-AGU | Aguascalientes | State | 40 (3 / 37) | automatic layer (OSM + Overture) plus a few hand pins |
| 2 | MX-BCN | Baja California | State | 107 (20 / 87) | border pilot (Tijuana, Mexicali, Ensenada, Tecate); Rosarito pickleball and El Dorado Ranch (San Felipe) added 2026-11-13; Ensenada padel (Costa Pádel, Coral y Marina) and Campestre padel added 2026-11-16 |
| 3 | MX-BCS | Baja California Sur | State | 89 (14 / 75) | Los Cabos, East Cape, Todos Santos, La Paz and Loreto boxes extracted 2026-11-13, plus Santa Rosalia, Mulege, San Ignacio, Guerrero Negro and Ciudad Insurgentes boxes 2026-11-16 (3 unnamed OSM pitch pins; Overture already covered the country: Club Racquetbol Guerrero Negro); hand pins in La Paz, Los Barriles, Loreto and El Pescadero; web search for courts in the north found none |
| 4 | MX-CAM | Campeche | State | 18 (3 / 15) | automatic layer (OSM + Overture) plus a few hand pins |
| 5 | MX-CHP | Chiapas | State | 39 (0 / 39) | automatic layer (OSM + Overture) only |
| 6 | MX-CHH | Chihuahua | State | 103 (23 / 80) | walled sports pass (Chihuahua City, Ciudad Juárez); FitMax pinned |
| 7 | MX-CMX | Ciudad de México | Autonomous entity | 393 (65 / 328) | Phase 3 metro, parts 1-4 done (padel, pickleball, squash, table tennis, frontón) |
| 8 | MX-COA | Coahuila | State | 71 (14 / 57) | walled sports pass (Torreón, Saltillo) |
| 9 | MX-COL | Colima | State | 42 (4 / 38) | walled sports pass (OSM frontones) |
| 10 | MX-DUR | Durango | State | 24 (3 / 21) | automatic layer (OSM + Overture) plus a few hand pins |
| 11 | MX-GUA | Guanajuato | State | 99 (12 / 87) | walled sports pass (Irapuato) |
| 12 | MX-GRO | Guerrero | State | 36 (2 / 34) | automatic layer (OSM + Overture) plus a few hand pins |
| 13 | MX-HID | Hidalgo | State | 89 (14 / 75) | automatic layer (OSM + Overture) plus a few hand pins |
| 14 | MX-JAL | Jalisco | State | 268 (43 / 225) | Phase 3 metro Guadalajara done; Puerto Vallarta, Autlán walled pins |
| 15 | MX-MEX | México (Estado de México) | State | 415 (71 / 344) | CDMX metro suburbs pinned; east and north are leads |
| 16 | MX-MIC | Michoacán | State | 89 (12 / 77) | walled sports pass (Morelia, Moroleón, Zitácuaro) |
| 17 | MX-MOR | Morelos | State | 61 (5 / 56) | automatic layer (OSM + Overture) plus a few hand pins |
| 18 | MX-NAY | Nayarit | State | 48 (3 / 45) | lead only (Tepic Centro de Raqueta) |
| 19 | MX-NLE | Nuevo León | State | 140 (38 / 102) | Phase 3 metro Monterrey done, plus automatic layer |
| 20 | MX-OAX | Oaxaca | State | 40 (3 / 37) | walled sports pass (one pin) |
| 21 | MX-PUE | Puebla | State | 101 (12 / 89) | walled sports pass; Club Britania lead |
| 22 | MX-QUE | Querétaro | State | 117 (14 / 103) | Phase 3 metro done |
| 23 | MX-ROO | Quintana Roo | State | 207 (23 / 184) | Phase 3 metro Cancún / Riviera Maya done, resorts pinned |
| 24 | MX-SLP | San Luis Potosí | State | 41 (10 / 31) | walled sports pass (La Loma, Lomas Raquet Club, Club Deportivo Potosino) |
| 25 | MX-SIN | Sinaloa | State | 83 (24 / 59) | automatic layer (OSM + Overture) plus a few hand pins |
| 26 | MX-SON | Sonora | State | 81 (14 / 67) | border pilot (Hermosillo, Nogales, San Luis Río Colorado); Navojoa pinned |
| 27 | MX-TAB | Tabasco | State | 16 (0 / 16) | automatic layer (OSM + Overture) plus a few hand pins |
| 28 | MX-TAM | Tamaulipas | State | 47 (7 / 40) | walled sports pass (Ciudad Victoria) |
| 29 | MX-TLA | Tlaxcala | State | 26 (2 / 24) | automatic layer (OSM + Overture) plus a few hand pins |
| 30 | MX-VER | Veracruz | State | 114 (19 / 95) | walled sports pass (Boca del Río racquetball and squash) |
| 31 | MX-YUC | Yucatán | State | 85 (9 / 76) | Phase 3 metro Mérida done |
| 32 | MX-ZAC | Zacatecas | State | 24 (2 / 22) | walled sports pass (Jerez) |

Status wording is from earlier passes; the pin counts are current.

## Per-entity checklist

Run this per entity, only where demand or an owner request says so (ADR 0034; hand parity is per metro):

1. Data layer: OSM courts and Overture places for the entity's metros; Spanish terms and aliases already apply.
2. Pins labelled inferred (one rule for every region, ADR 0034); no inferred street for home-like pins.
3. Padel (Playtomic public club pages), then tennis, pickleball, squash, racquetball, table tennis, frontenis and pelota, from public pages only.
4. Events, leagues and groups: state sports institute and federation pages; record searches in `docs/event_group_search.md`.
5. Leads that cannot be pinned go in `venue_leads.csv`.

## Open items

- The Phase 4 nationwide extract is what fills the "automatic layer only" rows; it is approved (2026-11-26). The first run (2026-11-26) died at tile 123/192 when Overpass blocked this IP and wrote nothing; `extract_osm_courts.py` now checkpoints each tile to `<out>.progress.jsonl`, so rerun with `--resume` (or `--finalize` to write a partial file) once Overpass answers.
- Demand threshold for starting a hand-built metro beyond the six core ones is not set (ADR 0034, "Still open").
