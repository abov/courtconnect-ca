"""Which untagged OSM racket pitches sit INSIDE a mapped building (indoor INFERRED, never confirmed).

Indoor courts are often drawn as a plain pitch inside a building outline, with no indoor=* tag on the pitch, so they read as
'likely_outdoor'. This pass finds, per tile, pitches with no indoor / covered / building tag, the building ways near them, and
keeps a pitch when its centre lies inside a building polygon. dbt (stg_osm_courts) then calls it 'likely_indoor'.

    python ingestion/extract_osm_court_buildings.py --area california   [--resume]
Output: data/raw/osm_court_buildings.csv (osm_court_buildings_<code>.csv for another state; load_raw appends them)

Rules: building=roof / carport (covered, not enclosed), building=no and ruins are left out. Only closed building WAYS are tested:
multipolygon building relations are rare around courts and skipped (a pitch inside one stays likely_outdoor). The smallest
containing building wins. Pitches are matched by the same sport list as extract_osm_courts.py.
"""
from __future__ import annotations

import argparse
import csv
import time
from datetime import datetime, timezone
from pathlib import Path

import overpass
from extract_osm_courts import SPORT_KEYS
from rawdir import raw_path

NOT_ENCLOSED = "roof|carport|no|ruins"
SEARCH_M = 60   # building outlines within this many metres of the pitch geometry are fetched, then tested exactly
FIELDS = ["osm_type", "osm_id", "lat", "lon", "building_osm_id", "building", "building_area_m2", "extracted_at", "region"]


def build_query(bbox) -> str:
    sport_re = f"(^|;)({'|'.join(SPORT_KEYS)})($|;)"
    return f"""
    {overpass.header(bbox)}
    nwr["leisure"="pitch"]["sport"~"{sport_re}"][!"indoor"][!"covered"][!"building"]->.p;
    way["building"]["building"!~"^({NOT_ENCLOSED})$"](around.p:{SEARCH_M})->.b;
    .p out center;
    .b out geom;
    """


def inside(lat: float, lon: float, ring: list[tuple[float, float]]) -> bool:
    """Ray casting; ring is [(lat, lon), ...], closed or not."""
    hit, j = False, len(ring) - 1
    for i in range(len(ring)):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def area_m2(ring: list[tuple[float, float]]) -> float:
    """Shoelace on a local equirectangular projection (good enough to rank buildings by size)."""
    import math
    lat0 = sum(p[0] for p in ring) / len(ring)
    kx, ky = 111_320 * math.cos(math.radians(lat0)), 110_540
    s = 0.0
    for (y1, x1), (y2, x2) in zip(ring, ring[1:] + ring[:1]):
        s += (x1 * kx) * (y2 * ky) - (x2 * kx) * (y1 * ky)
    return abs(s) / 2


def match(els: list[dict]) -> list[dict]:
    """One row per pitch whose centre is inside a building way (smallest building wins)."""
    pitches, buildings = [], []
    for e in els:
        if e["type"] == "way" and "geometry" in e and "building" in e.get("tags", {}):
            ring = [(g["lat"], g["lon"]) for g in e["geometry"]]
            if len(ring) >= 4 and ring[0] == ring[-1]:
                b = e.get("bounds") or {"minlat": min(p[0] for p in ring), "maxlat": max(p[0] for p in ring),
                                        "minlon": min(p[1] for p in ring), "maxlon": max(p[1] for p in ring)}
                buildings.append((e["id"], e["tags"]["building"], ring, b))
        else:
            lat, lon = e.get("lat", e.get("center", {}).get("lat")), e.get("lon", e.get("center", {}).get("lon"))
            if lat is not None and lon is not None and "building" not in e.get("tags", {}):
                pitches.append((e["type"], e["id"], lat, lon))
    out = []
    for typ, pid, lat, lon in pitches:
        best = None
        for bid, bval, ring, b in buildings:
            if b["minlat"] <= lat <= b["maxlat"] and b["minlon"] <= lon <= b["maxlon"] and inside(lat, lon, ring):
                a = area_m2(ring)
                if best is None or a < best[2]:
                    best = (bid, bval, a)
        if best:
            out.append({"osm_type": typ, "osm_id": pid, "lat": lat, "lon": lon, "building_osm_id": best[0],
                        "building": best[1], "building_area_m2": round(best[2])})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", choices=[*overpass.BBOXES, *overpass.STATE_AREAS], default="la")
    ap.add_argument("--out", default=None, help="default: data/raw/osm_court_buildings.csv for California, osm_court_buildings_<code>.csv elsewhere")
    ap.add_argument("--resume", action="store_true", help="continue from <out>.progress.jsonl (tiles already fetched are skipped)")
    args = ap.parse_args()
    args.out = args.out or raw_path(overpass.out_name("osm_court_buildings", args.area))

    tiles = overpass.area_tiles(args.area)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    failed: list = []
    ck = overpass.Checkpoint(args.out, args.resume)
    seen = ck.seen
    if ck.done:
        print(f"resumed {len(ck.done)}/{len(tiles)} tiles, {len(seen):,} unique rows from {ck.path}")
    for i, bbox in enumerate(tiles, 1):
        if i in ck.done:
            continue
        nfail, tile_rows = len(failed), []
        els = overpass.fetch_adaptive(build_query, bbox, f"tile {i}/{len(tiles)}", failed)
        for row in match(els):
            if not overpass.keep(row["lat"], row["lon"], args.area):
                continue
            row |= {"extracted_at": ts, "region": overpass.region_at(row["lat"], row["lon"])}
            seen[(row["osm_type"], row["osm_id"])] = row
            tile_rows.append(row)
        if len(failed) == nfail:   # only fully fetched tiles are checkpointed, so --resume retries failed ones
            ck.add(i, tile_rows)
        print(f"tile {i}/{len(tiles)} {bbox}: {len(els):>6,} elements, {len(tile_rows)} pitches in buildings (running: {len(seen):,})", flush=True)
        time.sleep(2)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(seen.values())
    print(f"Wrote {len(seen):,} rows to {out}")
    if failed:
        print(f"WARNING: {len(failed)} tile(s) failed and are MISSING from the output: {failed}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
