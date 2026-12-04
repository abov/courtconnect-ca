"""Offline test for ci/check_venue_drop.py: the 2026-11-15 drop is caught, normal changes pass."""
import sys
sys.path.insert(0, "ci")
from collections import Counter
from check_venue_drop import counts, drops

old = Counter({"CA": 10065, "TX": 5526, "AZ": 2096, "NM": 532, "NV": 547, "HI": 452, "XX": 10})
bad = Counter({"CA": 10064, "TX": 185, "AZ": 164, "NM": 50, "NV": 547, "HI": 76})
assert len(drops(old, bad)) == 5, drops(old, bad)   # total + TX, AZ, NM, HI (XX is under 50 venues: ignored)
assert not drops(old, Counter({"CA": 10100, "TX": 5400, "AZ": 2096, "NM": 532, "NV": 547, "HI": 452, "XX": 0}))
assert counts('{"meta":{}}\n{"i":"a","r":"CA"},\n{"i":"b"}\n"sports":[\n')["CA"] == 1
print("check_venue_drop: ok")

# --base-file: plain and gzip baselines, run as the CLI in a scratch folder (no git, no network)
import gzip, subprocess, tempfile
from pathlib import Path


def export_text(n_ca, n_tx):
    rows = [f'{{"i":"ca{i}","r":"CA"}}' for i in range(n_ca)] + [f'{{"i":"tx{i}","r":"TX"}}' for i in range(n_tx)]
    return '{"meta":{}}\n"venues":[\n' + ",\n".join(rows) + "\n]\n"


def run_cli(base_bytes, new_text, name):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "app" / "data").mkdir(parents=True)
        (d / "app" / "data" / "venues.json").write_text(new_text, encoding="utf-8")
        if base_bytes is not None:
            (d / name).write_bytes(base_bytes)
        r = subprocess.run([sys.executable, str(Path("ci/check_venue_drop.py").resolve()), "--base-file", name], cwd=d, capture_output=True, text=True)
        return r.returncode, r.stdout


base = export_text(100, 100).encode()
for payload, name in ((base, "base.json"), (gzip.compress(base), "base.json.gz")):
    assert run_cli(payload, export_text(100, 95), name)[0] == 0          # 2.5% fewer: fine
    code, out = run_cli(payload, export_text(100, 60), name)
    assert code == 1 and "TX: 100 -> 60" in out, out                      # 20% fewer overall, 40% of TX: fails
code, out = run_cli(None, export_text(1, 1), "missing.json")
assert code == 0 and "skipped" in out                                     # no baseline yet (first release): skipped, not failed
print("check_venue_drop --base-file: ok")
