"""Refresh transform/seeds/search_interest.csv from the public Google Trends pages, no model needed.

    python ingestion/search_interest_refresh.py            # opens a browser window, rewrites the seed
    python ingestion/search_interest_refresh.py --dry-run  # read and print, write nothing

Needs once: pip install playwright && playwright install chromium. Run from a home connection:
Trends answers 429 to cloud/datacenter IPs. Read-only use of the public pages: no sign-in, no pytrends,
no download. Stops (exit 1, seed untouched) on 429, empty widgets or a changed layout; it never estimates.
Rows are matched to terms by the request's own keyword list, not by position.
"""
import argparse, csv, io, json, re, sys, time
from datetime import date
from pathlib import Path
from urllib.parse import urlparse, parse_qs

ROOT = Path(__file__).resolve().parent.parent
SEED = ROOT / "transform/seeds/search_interest.csv"
METROS = ROOT / "transform/seeds/search_metros.csv"


def parse_body(text):
    text = re.sub(r"^\)\]\}',?\s*", "", text.strip())
    return json.loads(text)


def capture(page, url, terms):
    """Return {term: {metro_code: (value, hasData)}} for one Trends URL."""
    got = []
    def on_resp(r):
        if "comparedgeo" in r.url:
            got.append(r)
    page.on("response", on_resp)
    resp = page.goto(url, wait_until="domcontentloaded")
    if resp is not None and resp.status == 429:
        raise RuntimeError("HTTP 429 from Trends (try again later or from another network)")
    page.wait_for_timeout(5000)
    for _ in range(3):
        page.mouse.wheel(0, 1500)
        page.wait_for_timeout(2500)
    page.remove_listener("response", on_resp)
    if any(r.status == 429 for r in got):
        raise RuntimeError("429 on a comparedgeo request")
    out = {}
    for r in got[-len(terms):]:
        if r.status != 200:
            continue
        try:
            body = parse_body(r.text())
            req = json.loads(parse_qs(urlparse(r.url).query).get("req", ["{}"])[0])
            kw = req["comparisonItem"][0]["complexKeywordsRestriction"]["keyword"][0]["value"]
        except Exception:
            continue
        if kw not in terms:
            continue
        rows = {}
        for g in body["default"]["geoMapData"]:
            code = re.sub(r"\D", "", g["geoCode"]) if re.search(r"\d", g["geoCode"]) else g["geoCode"]
            rows[code] = (g["value"][0], bool(g["hasData"][0]))
        out[kw] = rows
    missing = [t for t in terms if t not in out or not out[t]]
    if missing:
        raise RuntimeError(f"no comparedgeo data for {missing} (empty widgets or changed layout)")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--headless", action="store_true", help="more likely to be blocked")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright

    with open(SEED, newline="", encoding="utf-8") as f:
        old = list(csv.DictReader(f))
    fields = list(old[0].keys())
    sets = {}  # (geo, set) -> url, ordered terms
    for r in old:
        k = (r["query_geo"], r["query_set"])
        sets.setdefault(k, [r["source_url"], []])
        if r["term"] not in sets[k][1]:
            sets[k][1].append(r["term"])
    sport_of = {r["term"]: r["sport"] for r in old}
    with open(METROS, newline="", encoding="utf-8") as f:
        metros = [m["metro_code"] for m in csv.DictReader(f)]

    today = date.today().isoformat()
    new = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=a.headless)
            page = b.new_context(locale="en-US").new_page()
            for (geo, qs), (url, terms) in sets.items():
                data = capture(page, url, terms)
                for term in terms:
                    for code, (val, has) in data[term].items():
                        if code in metros:
                            new.append({"query_geo": geo, "metro_code": code, "sport": sport_of[term],
                                        "term": term, "index_value": str(val) if has else "",
                                        "query_set": qs, "period": f"past 12 months to {today}",
                                        "exported_on": today, "source_url": url})
                time.sleep(5)
            b.close()
    except Exception as e:
        print(f"STOP, seed untouched: {e}", file=sys.stderr)
        return 1
    if len(new) < 0.5 * len(old):
        print(f"STOP, seed untouched: only {len(new)} rows against {len(old)} before", file=sys.stderr)
        return 1
    print(f"{len(new)} rows (was {len(old)})")
    if a.dry_run:
        return 0
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\r\n")
    w.writeheader(); w.writerows(new)
    SEED.write_bytes(buf.getvalue().encode("utf-8"))
    print(f"wrote {SEED.relative_to(ROOT)}; next: dbt build --select search_metros search_interest "
          "int_search_interest mart_search_vs_coverage assert_search_interest_valid, then make interest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
