"""Warn when a region's indoor / outdoor / unknown buckets moved a lot since the previous run (docs/setting_buckets_trend.csv).

    python ci/check_setting_swings.py            # print warnings, exit 0
    python ci/check_setting_swings.py --strict   # exit 1 when there are warnings

Compares each region's newest line with the one before it. Warns when the venue count moved by more than max(5, 5% of the
previous count), or the confirmed or unknown share moved by 5 points or more. Warnings only by default: a move can be a real
change (a new region's pins, a batch of seeds), so a person reads it in the refresh PR. Unlike the scorecard gate
(ci/check_scorecard_regression.py), nothing here blocks a merge unless --strict is given.
"""
import argparse
import csv
import sys
from pathlib import Path

TREND = Path(__file__).resolve().parents[1] / "docs" / "setting_buckets_trend.csv"


def num(row, col):
    try:
        return float(row.get(col, ""))
    except ValueError:
        return None


def swings(rows: list[dict]) -> list[str]:
    by_region: dict[str, list[dict]] = {}
    for r in rows:
        by_region.setdefault(r["region"], []).append(r)
    warnings = []
    for region, lines in sorted(by_region.items()):
        lines.sort(key=lambda r: r["date"])
        if len(lines) < 2:
            continue
        old, new = lines[-2], lines[-1]
        ov, nv = num(old, "venues"), num(new, "venues")
        if ov is not None and nv is not None and abs(nv - ov) >= max(5, 0.05 * ov):
            warnings.append(f"{region}: venues {ov:g} -> {nv:g} ({old['date']} -> {new['date']})")
        for col, label in (("confirmed_pct", "confirmed share"), ("unknown_pct", "unknown share")):
            a, b = num(old, col), num(new, col)
            if a is not None and b is not None and abs(b - a) >= 5:
                warnings.append(f"{region}: {label} {a:g}% -> {b:g}% ({old['date']} -> {new['date']})")
    return warnings


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="exit 1 when there are warnings")
    args = ap.parse_args()
    rows = list(csv.DictReader(TREND.open(encoding="utf-8", newline=""))) if TREND.exists() else []
    warnings = swings(rows)
    if not warnings:
        print("No region moved past the swing thresholds.")
        return
    print("Swing warnings (review in the refresh PR; not a merge block):")
    for w in warnings:
        print(f"  WARN {w}")
    if args.strict:
        sys.exit(1)


if __name__ == "__main__":
    main()
