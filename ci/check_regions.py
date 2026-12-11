"""Offline check of the border clip in ingestion/overpass.py (uses the cached border WKT files) and that the dbt `regions` var matches regions.json.

Run: python ci/check_regions.py   (fetches a border from Overpass only if its cache file is missing)
     python ci/check_regions.py --config-only   (offline, no shapely: only the dbt var / fips checks; this one runs in CI)
"""
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))
import overpass  # noqa: E402

# (lat, lon, expected region)
POINTS = [
    (38.9560, -119.9440, "CA"),   # South Lake Tahoe, CA side of Stateline
    (38.9680, -119.9420, "NV"),   # Stateline NV casino corridor
    (38.9500, -120.0300, "CA"),   # Lake Tahoe west shore, deep CA side
    (34.05, -118.25, "CA"),       # Los Angeles
    (36.17, -115.14, "NV"),       # Las Vegas
    (39.53, -119.81, "NV"),       # Reno
    (45.52, -122.68, "OR"),       # Portland
    (44.05, -123.09, "OR"),       # Eugene
    (44.06, -121.31, "OR"),       # Bend
    (42.19, -122.71, "OR"),       # Ashland, just north of the California line
    (41.73, -122.63, "CA"),       # Yreka, just south of it
    (42.22, -121.78, "OR"),       # Klamath Falls
    (44.03, -116.96, "OR"),       # Ontario, on the Idaho line
    (43.60, -116.20, "ID"),       # Boise, Idaho
    (45.64, -122.66, "WA"),       # Vancouver, across the Columbia from Portland
    (47.61, -122.33, "WA"),       # Seattle
    (47.66, -117.43, "WA"),       # Spokane, near the Idaho line
    (46.28, -119.28, "WA"),       # Richland (Tri-Cities)
    (48.75, -122.48, "WA"),       # Bellingham, near the Canadian border
    (48.43, -123.37, "BC"),       # Victoria, British Columbia (was None before BC)
    (47.67, -116.78, "ID"),       # Coeur d'Alene, Idaho
    (46.40, -116.99, "ID"),       # Lewiston, Idaho (Clarkston WA is across the Snake)
    (42.87, -112.45, "ID"),       # Pocatello, Idaho
    (40.76, -111.89, "UT"),       # Salt Lake City, Utah
    (21.31, -157.86, "HI"),       # Honolulu (Oahu)
    (19.72, -155.09, "HI"),       # Hilo (Hawaii island)
    (20.89, -156.47, "HI"),       # Kahului (Maui)
    (21.98, -159.37, "HI"),       # Lihue (Kauai)
    (19.64, -155.99, "HI"),       # Kailua-Kona (Hawaii island)
    (21.0, -158.9, None),         # open ocean between Oahu and Kauai
    (33.45, -112.07, "AZ"),       # Phoenix
    (32.22, -110.97, "AZ"),       # Tucson
    (35.20, -111.65, "AZ"),       # Flagstaff
    (36.91, -111.46, "AZ"),       # Page, near the Utah line
    (34.48, -114.32, "AZ"),       # Lake Havasu City, on the Colorado River
    (32.68, -114.40, "AZ"),       # Yuma area, across the river from California
    (31.34, -110.94, "AZ"),       # Nogales, Arizona
    (37.10, -113.58, "UT"),       # St. George, Utah
    (35.53, -108.74, "NM"),       # Gallup, New Mexico (was None before NM)
    (35.08, -106.65, "NM"),       # Albuquerque
    (35.69, -105.94, "NM"),       # Santa Fe
    (32.32, -106.76, "NM"),       # Las Cruces, near the Texas line
    (36.73, -108.22, "NM"),       # Farmington, Four Corners
    (33.39, -104.52, "NM"),       # Roswell
    (32.70, -103.14, "NM"),       # Hobbs, near the Texas line
    (35.17, -103.72, "NM"),       # Tucumcari
    (33.81, -109.31, "AZ"),       # near Springerville, Arizona (NM line)
    (37.17, -104.50, "CO"),       # Trinidad, Colorado
    (39.74, -104.99, "CO"),       # Denver
    (40.01, -105.27, "CO"),       # Boulder
    (38.83, -104.82, "CO"),       # Colorado Springs
    (40.59, -105.08, "CO"),       # Fort Collins, near the Wyoming line
    (39.06, -108.55, "CO"),       # Grand Junction, near the Utah line
    (37.28, -107.88, "CO"),       # Durango, near the New Mexico line
    (41.14, -104.82, None),       # Cheyenne, Wyoming
    (40.52, -101.65, None),       # Imperial, Nebraska, east of the Colorado line
    (36.80, -114.07, "NV"),       # Mesquite, Nevada, on the Arizona line
    (34.85, -114.61, "CA"),       # Needles, California, across the river from Arizona
    (32.5150, -117.0382, "MX"),   # Tijuana
    (32.5350, -117.0290, "MX"),   # Tijuana, just south of the San Ysidro crossing
    (32.5560, -117.0460, "CA"),   # San Ysidro, San Diego
    (32.6650, -115.4678, "MX"),   # Mexicali
    (32.6790, -115.4990, "CA"),   # Calexico
    (31.3040, -110.9440, "MX"),   # Nogales, Sonora (was None before MX)
    (32.4800, -114.7770, "MX"),   # San Luis Rio Colorado, Sonora
    (32.4870, -114.7820, "AZ"),   # San Luis, Arizona
    (31.7600, -106.4850, "TX"),   # El Paso, Texas (across the Rio Grande from Ciudad Juarez)
    (29.7604, -95.3698, "TX"),    # Houston
    (32.7767, -96.7970, "TX"),    # Dallas
    (30.2672, -97.7431, "TX"),    # Austin
    (29.4241, -98.4936, "TX"),    # San Antonio
    (26.2034, -98.2300, "TX"),    # McAllen (Rio Grande Valley)
    (35.2220, -101.8313, "TX"),   # Amarillo, Panhandle
    (25.9017, -97.4975, "TX"),    # Brownsville, on the Rio Grande
    (25.8690, -97.5030, "MX"),    # Matamoros, across the river from Brownsville
    (27.5036, -99.5075, "TX"),    # Laredo
    (27.4800, -99.5160, "MX"),    # Nuevo Laredo
    (32.7357, -97.1081, "TX"),    # Arlington (DFW)
    (30.0, -94.0, "TX"),          # Beaumont area, near the Louisiana line
    (32.5007, -93.7502, None),    # Shreveport, Louisiana
    (35.4676, -97.5164, None),    # Oklahoma City, Oklahoma
    (31.6900, -106.4250, "MX"),   # Ciudad Juarez
    (21.1619, -86.8515, "MX"),    # Cancun
    (20.9674, -89.5926, "MX"),    # Merida
    (19.4326, -99.1332, "MX"),    # Mexico City
    (49.28, -123.12, "BC"),       # Vancouver, British Columbia
    (49.02, -122.80, "BC"),       # White Rock, just north of the Washington line
    (48.99, -122.76, "WA"),       # Blaine, Washington, just south of it
    (49.88, -119.50, "BC"),       # Kelowna
    (50.67, -120.33, "BC"),       # Kamloops
    (53.92, -122.75, "BC"),       # Prince George
    (49.50, -117.29, "BC"),       # Castlegar, Kootenays
    (51.18, -115.57, None),       # Banff, Alberta, east of the Continental Divide
    (51.05, -114.07, None),       # Calgary, Alberta
    (60.72, -135.06, None),       # Whitehorse, Yukon
]


def check_dbt_var() -> int:
    """The dbt macros read the regions var in transform/dbt_project.yml; it must equal the boxes in regions.json (ADR 0028)."""
    var = yaml.safe_load((Path(__file__).resolve().parent.parent / "transform" / "dbt_project.yml").read_text(encoding="utf-8"))["vars"]["regions"]
    want = {code: dict(zip(("south", "west", "north", "east"), cfg["bbox"])) for code, cfg in overpass.REGIONS.items()}
    ok = var == want and list(var) == list(want)
    print(f"{'ok  ' if ok else 'FAIL'} dbt_project.yml vars.regions matches ingestion/regions.json")
    if not ok:
        print(f"  dbt: {var}\n  json: {want}")
    fips = [c["fips"] for c in overpass.REGIONS.values() if c["fips"]]   # blank = outside the US
    ok2 = all(len(f) == 2 and f.isdigit() for f in fips) and len(set(fips)) == len(fips)
    print(f"{'ok  ' if ok2 else 'FAIL'} Census fips codes are unique two-digit strings {fips}")
    return (not ok) + (not ok2)


def check_outlines() -> int:
    """Every state in regions.json needs its state line in app/data/state_outline.json (drawn under the pins). A new state fails CI
    until `python ingestion/add_state_outline.py` has added it."""
    fc = json.loads((Path(__file__).resolve().parent.parent / "app" / "data" / "state_outline.json").read_text(encoding="utf-8"))
    have = {f["properties"]["name"] for f in fc["features"]}
    code_to_name = {c: n.replace("_", " ").title() for n, c in overpass.STATE_AREAS.items()}
    missing = [code_to_name[c] for c in overpass.REGIONS if code_to_name[c] not in have]
    print(f"{'ok  ' if not missing else 'FAIL'} state_outline.json has a state line for every region in regions.json")
    if missing:
        print(f"  missing: {missing}; run python ingestion/add_state_outline.py (needs the cached data/raw/*_border.wkt) and commit app/data/state_outline.json")
    return bool(missing)


def main() -> int:
    bad = check_dbt_var() + check_outlines()
    if "--config-only" in sys.argv:
        return 1 if bad else 0
    for lat, lon, want in POINTS:
        got = overpass.region_at(lat, lon)
        ok = got == want
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} ({lat}, {lon}) want {want} got {got}")
    for area, pts in {"tahoe": [(38.9560, -119.9440), (38.9680, -119.9420)], "lv": [(36.17, -115.14)]}.items():
        for lat, lon in pts:
            ok = overpass.keep(lat, lon, area)
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} keep {area} ({lat}, {lon})")
    ok = not overpass.keep(36.17, -115.14, "california")
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} Las Vegas not kept for --area california")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
