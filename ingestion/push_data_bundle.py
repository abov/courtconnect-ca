"""Refresh the raw-data release of this repo from the shared raw folder (one command after extract + load).

    python ingestion/push_data_bundle.py            # dry run: lists what would change, uploads nothing
    python ingestion/push_data_bundle.py --push     # upload the changed files
    options: --repo OWNER/NAME  --force  --max-shrink 0.10

Cloud routines and the export-venues workflow build from the release `raw-data` of this repo (docs/cloud_routines.md,
"Raw data"; it replaced the second repo abov/courtconnect-data, owner 2026-12-02): one gzipped asset per raw CSV / WKT
(`name.gz`, or `name.gz.part00 ...` chunks of 80 MiB for anything bigger) plus `manifest.json` ({file: sha256, size} of the
UNPACKED content). A stale one made a cloud run commit a venues.json with 8,300 fewer venues (2026-11-15).
Only changed files are re-gzipped (make_data_bundle.bundle_file) and uploaded; old chunks of a changed file are deleted.
Refuses (exit 1) when a file is more than --max-shrink (10%) smaller than the release's copy, unless --force: a truncated
extract must not replace a good one. Files only the release has are left alone. Needs `gh` logged in (write access). Never reads .env.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from make_data_bundle import SKIP, bundle_file
from rawdir import raw_dir

REPO = "abov/courtconnect-ca"
TAG = "raw-data"
CHUNK = 80 * 1024 * 1024  # GitHub allows 2 GB per release asset; chunks keep each upload small and retryable
NOTES = ("Raw extract CSVs for cloud builds (ingestion/cloud_bootstrap.py). OSM data (c) OpenStreetMap contributors, ODbL; "
         "Overture Maps data under its licences (NOTICE.md). Refreshed by `make push-data`; do not edit by hand.")


def gh(*args: str, capture: bool = True, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], check=check, text=True, capture_output=capture)


def release_info(repo: str) -> dict | None:
    """The release object (REST: `gh release` goes through GraphQL, which Claude Code sessions block with a 403), None if absent."""
    r = gh("api", f"repos/{repo}/releases/tags/{TAG}", check=False)
    return json.loads(r.stdout) if r.returncode == 0 else None


def delete_asset(repo: str, asset_id: int) -> None:
    gh("api", "-X", "DELETE", f"repos/{repo}/releases/assets/{asset_id}")


def upload_asset(repo: str, rel: dict, path: Path) -> None:
    """Upload one file, replacing a same-named asset (what `gh release upload --clobber` did)."""
    for a_ in rel["assets"]:
        if a_["name"] == path.name:
            delete_asset(repo, a_["id"])
    url = f"https://uploads.github.com/repos/{repo}/releases/{rel['id']}/assets?name={path.name}"
    gh("api", "-X", "POST", url, "-H", "Content-Type: application/octet-stream", "--input", str(path))


def load_manifest(repo: str, tmp: Path) -> dict | None:
    """The release's manifest, {} when the release has none yet, None when there is no release."""
    rel = release_info(repo)
    if rel is None:
        return None
    for a_ in rel["assets"]:
        if a_["name"] == "manifest.json":
            r = subprocess.run(["gh", "api", f"repos/{repo}/releases/assets/{a_['id']}", "-H", "Accept: application/octet-stream"],
                               capture_output=True, text=True)
            return json.loads(r.stdout) if r.returncode == 0 else {}
    return {}


def local_copy(src: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    with open(src, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest(), src.stat().st_size


def plan(manifest: dict, local: Path, max_shrink: float) -> list[dict]:
    rows = []
    for src in sorted(local.iterdir()):
        if not src.is_file() or src.suffix not in (".csv", ".wkt") or src.name in SKIP:
            continue
        digest, size = local_copy(src)
        old = manifest.get(src.name)
        row = {"src": src, "new": size, "hash": digest, "old": old["size"] if old else None, "status": "new"}
        if old:
            row["status"] = "unchanged" if old["sha256"] == digest else "changed"
            if row["status"] == "changed" and old["size"] and size < old["size"] * (1 - max_shrink):
                row["status"] = "SHRANK"
        rows.append(row)
    return rows


def report(rows: list[dict], manifest: dict) -> None:
    print(f"{'file':34} {'local MB':>9} {'release MB':>10}  status")
    for r in rows:
        old = f"{r['old'] / 1e6:10.1f}" if r["old"] is not None else f"{'-':>10}"
        extra = f" ({(1 - r['new'] / r['old']) * 100:.0f}% smaller)" if r["status"] == "SHRANK" else ""
        print(f"{r['src'].name:34} {r['new'] / 1e6:9.1f} {old}  {r['status']}{extra}")
    for name in sorted(set(manifest) - {r["src"].name for r in rows}):
        print(f"{name:34} {'-':>9} {'':>10}  only in the release (left alone)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--push", action="store_true", help="upload (default: dry run)")
    ap.add_argument("--force", action="store_true", help="allow a file to shrink more than --max-shrink")
    ap.add_argument("--max-shrink", type=float, default=0.10)
    ap.add_argument("--repo", default=REPO)
    a = ap.parse_args()

    local = raw_dir()
    if not local.is_dir():
        sys.exit(f"{local} not found: run the extract + load first")
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        manifest = load_manifest(a.repo, tmp)
        print(f"local raw: {local}\nrelease:   {a.repo} tag {TAG}" + ("  (not created yet)" if manifest is None else ""))
        manifest = manifest or {}
        rows = plan(manifest, local, a.max_shrink)
        report(rows, manifest)
        todo = [r for r in rows if r["status"] != "unchanged"]
        shrank = [r["src"].name for r in rows if r["status"] == "SHRANK"]
        if shrank and not a.force:
            sys.exit(f"\nrefusing: {', '.join(shrank)} shrank more than {a.max_shrink:.0%} vs the release (truncated extract?). "
                     "Check the extract; --force only if the drop is real.")
        if not todo:
            print("\nrelease is up to date; nothing to upload.")
            return
        if not a.push:
            print(f"\ndry run: {len(todo)} file(s) would be uploaded. Re-run with --push (make push-data ARGS=--push).")
            return

        rel = release_info(a.repo)
        if rel is None:
            rel = json.loads(gh("api", "-X", "POST", f"repos/{a.repo}/releases", "-f", f"tag_name={TAG}",
                                "-f", "name=Raw data for cloud builds", "-f", f"body={NOTES}", "-F", "make_latest=false").stdout)
        names = {a_["name"]: a_["id"] for a_ in rel["assets"]}
        for r in todo:
            name = r["src"].name
            made = bundle_file(r["src"], tmp / "out", CHUNK)
            for stale in sorted(n for n in names if n == name + ".gz" or n.startswith(name + ".gz.part")):
                if stale not in {m.name for m in made}:
                    delete_asset(a.repo, names[stale])
            print(f"uploading {name} ({len(made)} file(s))")
            for m in made:
                upload_asset(a.repo, rel, m)
                rel = release_info(a.repo)
            for m in made:
                m.unlink()
            manifest[name] = {"sha256": r["hash"], "size": r["new"]}
        # manifest last: a run cut short leaves the old manifest, so the next run re-uploads what it did not record
        (tmp / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
        upload_asset(a.repo, release_info(a.repo), tmp / "manifest.json")
    print(f"\nuploaded {len(todo)} file(s) to the {TAG} release of {a.repo}")


if __name__ == "__main__":
    main()
