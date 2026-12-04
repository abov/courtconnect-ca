"""Offline test for ingestion/export_summary.py (the per-region added/removed table on the export run page)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import export_summary as s  # noqa: E402


def doc(ids, events=()):
    return {"meta": {"generated": "2026-12-04"}, "venues": [{"i": i, "r": i[:2].upper()} for i in ids], "events": [{"n": e} for e in events]}


out = s.summary(doc(["ca1", "ca2", "tx1"], ["E1"]), doc(["ca1", "ca3", "ca4", "tx1"], ["E1", "E2"]), "origin/main")
assert "+2 added, -1 removed" in out and "| CA | 2 | 3 | +2 | -1 |" in out and "| TX" not in out and "(1 new)" in out, out
assert "No venue was added" in s.summary(doc(["ca1"]), doc(["ca1"]), "x")
assert "No baseline" in s.summary(None, doc(["ca1"]), "x")
print("export_summary: ok")
