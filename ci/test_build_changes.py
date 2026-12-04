"""Offline test for ingestion/build_changes.py baselines: --base-file / --base-changes give the same feed as --base-ref (a throwaway git repo),
plain or gzipped, and keep the 180-day history. No network, no repo state. Run: python ci/test_build_changes.py"""
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "ingestion" / "build_changes.py")


def export(venues, events=()):
    return {"meta": {}, "sports": [{"n": "Tennis"}],
            "venues": [{"i": i, "n": n, "c": "Fresno", "x": -119.7, "y": 36.7, "p": [[0, 4, 0]], "cf": "v"} for i, n in venues],
            "events": list(events), "social": []}


OLD = export([("a", "Alpha"), ("b", "Beta"), ("c", "Gamma")])
NEW = export([("a", "Alpha"), ("c", "Gamma"), ("d", "Delta")])
HIST = {"meta": {}, "changes": [{"d": "2026-11-01", "k": "venue_new", "i": "z", "n": "Zeta", "c": "", "l": "inferred", "t": "Tennis"},
                                {"d": "2025-01-01", "k": "venue_new", "i": "y", "n": "Too old", "c": "", "l": "inferred", "t": ""}]}


def put(path, obj, gz=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, separators=(",", ":")).encode()
    path.write_bytes(gzip.compress(data) if gz else data)


def run(cwd, *args):
    r = subprocess.run([sys.executable, str(SCRIPT), "--date", "2026-12-04", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads((cwd / "app/data/changes.json").read_text(encoding="utf-8"))


def kinds(feed):
    return sorted((r["k"], r["n"]) for r in feed["changes"] if r["d"] == "2026-12-04")


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a], cwd=d, check=True, capture_output=True)
    git("init", "-q")
    put(d / "app/data/venues.json", OLD)
    put(d / "app/data/changes.json", HIST)
    git("add", "."); git("commit", "-qm", "base")
    put(d / "app/data/venues.json", NEW)

    via_ref = run(d, "--base-ref", "HEAD")
    assert kinds(via_ref) == [("venue_gone", "Beta"), ("venue_new", "Delta")], kinds(via_ref)
    assert any(r["n"] == "Zeta" for r in via_ref["changes"]) and not any(r["n"] == "Too old" for r in via_ref["changes"])  # history kept, 180-day cut

    for gz in (False, True):
        put(d / "prev_v", OLD, gz); put(d / "prev_c", HIST, gz)
        via_files = run(d, "--base-file", "prev_v", "--base-changes", "prev_c")
        assert via_files["changes"] == via_ref["changes"], "file baseline must give the same rows as the git ref"
        assert {k: v for k, v in via_files["meta"].items() if k != "base"} == {k: v for k, v in via_ref["meta"].items() if k != "base"}
        assert via_files["meta"]["base"] == "file:prev_v"

    # --base-file alone: no history is borrowed from any git ref
    alone = run(d, "--base-file", "prev_v")
    assert [r["n"] for r in alone["changes"]] == [r["n"] for r in alone["changes"] if r["d"] == "2026-12-04"]

    # --check with a file baseline: id drift is measured against it (a renamed id at the same name and spot is drift, 1 of 3 > 2%)
    drifted = export([("a", "Alpha"), ("b2", "Beta"), ("c", "Gamma")])
    put(d / "app/data/venues.json", drifted)
    run(d, "--base-file", "prev_v", "--base-changes", "prev_c")
    ok = subprocess.run([sys.executable, str(SCRIPT), "--check", "--base-file", "prev_v"], cwd=d, capture_output=True, text=True)
    assert ok.returncode == 1 and "id drift" in (ok.stdout + ok.stderr), ok.stdout + ok.stderr
    put(d / "app/data/venues.json", NEW)
    run(d, "--base-file", "prev_v", "--base-changes", "prev_c")
    ok = subprocess.run([sys.executable, str(SCRIPT), "--check", "--base-file", "prev_v"], cwd=d, capture_output=True, text=True)
    assert ok.returncode == 0, ok.stdout + ok.stderr
print("build_changes: base-ref, base-file and base-changes agree: ok")
