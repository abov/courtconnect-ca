"""Offline test for ingestion/fetch_export.py: the downloaded pair is checked and installed (venues.json un-gzipped, byte for byte),
and a missing, empty or corrupt asset installs nothing. No network. Run: python ci/test_fetch_export.py"""
import gzip
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import fetch_export as f  # noqa: E402

VENUES = '{"meta":{"generated":"2026-12-04","venues":1},\n"sports":[\n{"n":"Tennis"}\n],\n"venues":[\n{"i":"a","n":"A"}\n]}\n'.encode()
CHANGES = b'{"meta":{},"changes":[]}'


def stage(root, venues_gz=None, changes=CHANGES):
    src = Path(tempfile.mkdtemp(dir=root))
    if venues_gz is not None:
        (src / "venues.json.gz").write_bytes(venues_gz)
    if changes is not None:
        (src / "changes.json").write_bytes(changes)
    return src


def fails(exc, root, **kw):
    dest = Path(root) / "dest"
    try:
        f.install(stage(root, **kw), dest)
    except exc:
        assert not dest.exists() or not any(dest.iterdir()), "a failed fetch must not leave files in dest"
        return
    raise AssertionError(f"expected {exc.__name__}")


with tempfile.TemporaryDirectory() as root:
    dest = Path(root) / "app" / "data"
    meta = f.install(stage(root, gzip.compress(VENUES)), dest)
    assert meta["generated"] == "2026-12-04" and meta["venues"] == 1
    assert (dest / "venues.json").read_bytes() == VENUES and (dest / "changes.json").read_bytes() == CHANGES   # byte for byte
    fails(f.Missing, root, venues_gz=None)                                   # no venues asset
    fails(f.Missing, root, venues_gz=gzip.compress(VENUES), changes=None)    # assets come as a pair
    fails(f.Missing, root, venues_gz=b"", changes=CHANGES)                   # empty file
    fails(RuntimeError, root, venues_gz=b"not gzip at all")
    fails(RuntimeError, root, venues_gz=gzip.compress(b'{"venues":[]}\n'))   # gzip, but not an export (no meta line)
    fails(ValueError, root, venues_gz=gzip.compress(VENUES), changes=b"{broken")   # changes.json must parse
print("fetch_export: ok")
