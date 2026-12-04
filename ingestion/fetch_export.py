"""Download the published export (the `export` release of this repo) into app/data/: venues.json (un-gzipped) + changes.json.

    python ingestion/fetch_export.py                        # latest export release -> app/data/
    python ingestion/fetch_export.py --tag export-2026-12-04-a1b2c3d   # a dated copy (rollback / pinning)
    python ingestion/fetch_export.py --dest DIR             # somewhere else

The release is written by .github/workflows/export-venues.yml (docs/export_workflow.md, "Export release"): the assets are always a pair,
venues.json.gz and changes.json. Tries `gh api` first (REST only, so it also works in Claude Code sessions, where GraphQL is blocked),
then plain public HTTPS (the repo is public, no login needed). Both files are checked before either is moved into place, so a half
download never replaces a good copy. Exit 1 with the reason when the release or an asset is missing. Outside requests send the project
User-Agent only (ingestion/useragent.py).
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from useragent import HEADERS

ROOT = Path(__file__).resolve().parents[1]
REPO = os.environ.get("GITHUB_REPOSITORY", "abov/courtconnect-ca")
ASSETS = ("venues.json.gz", "changes.json")


class Missing(Exception):
    """The release or one of its assets does not exist (as opposed to a transient failure)."""


def via_gh(repo: str, tag: str, out: Path) -> None:
    r = subprocess.run(["gh", "api", f"repos/{repo}/releases/tags/{tag}", "--jq", r'.assets[] | "\(.id) \(.name)"'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip() or "gh api failed")
    ids = dict(reversed(ln.split(" ", 1)) for ln in r.stdout.splitlines() if " " in ln)
    for name in ASSETS:
        if name not in ids:
            raise Missing(f"release {tag} has no asset {name}")
        with open(out / name, "wb") as f:
            p = subprocess.run(["gh", "api", f"repos/{repo}/releases/assets/{ids[name]}", "-H", "Accept: application/octet-stream"],
                               stdout=f, stderr=subprocess.PIPE)
        if p.returncode != 0:
            raise RuntimeError(f"gh api could not download {name}: {p.stderr.decode(errors='replace').strip()}")


def via_https(repo: str, tag: str, out: Path, tries: int = 3) -> None:
    for name in ASSETS:
        url = f"https://github.com/{repo}/releases/download/{tag}/{name}"
        for i in range(tries):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=120) as r, open(out / name, "wb") as f:
                    shutil.copyfileobj(r, f)   # honours HTTPS_PROXY and SSL_CERT_FILE; TLS stays verified
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    raise Missing(f"{url} not found (404)") from e
                if i == tries - 1:
                    raise RuntimeError(f"{url}: HTTP {e.code}") from e
            except (urllib.error.URLError, OSError) as e:
                if i == tries - 1:
                    raise RuntimeError(f"{url}: {e}") from e
            time.sleep(2 ** i)


def install(src: Path, dest: Path) -> dict:
    """Check the downloaded pair in `src` and move it into `dest` (venues.json un-gzipped). Returns the export meta."""
    for name in ASSETS:
        if not (src / name).is_file() or (src / name).stat().st_size == 0:
            raise Missing(f"asset {name} is missing or empty")
    try:
        with gzip.open(src / "venues.json.gz", "rb") as zin, open(src / "venues.json", "wb") as out:
            shutil.copyfileobj(zin, out)
    except (OSError, EOFError) as e:
        raise RuntimeError(f"venues.json.gz is not a valid gzip file: {e}") from e
    first = (src / "venues.json").open(encoding="utf-8").readline().rstrip()
    try:
        meta = json.loads(first.rstrip(",") + ("}" if first.endswith(",") else ""))["meta"]
    except (ValueError, KeyError) as e:
        raise RuntimeError("venues.json does not start with the meta line (not an export)") from e
    json.loads((src / "changes.json").read_text(encoding="utf-8"))   # must parse
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("venues.json", "changes.json"):
        shutil.move(str(src / name), dest / name)
    return meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="export", help="release tag: `export` (latest, default) or a dated export-YYYY-MM-DD-<sha7>")
    ap.add_argument("--dest", default=str(ROOT / "app" / "data"), help="folder for venues.json and changes.json (default app/data)")
    ap.add_argument("--repo", default=REPO)
    a = ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="export-") as tmp:
        tmp = Path(tmp)
        problems = []
        for how in (via_gh, via_https):
            try:
                if how is via_gh and not shutil.which("gh"):
                    problems.append("gh: not installed")
                    continue
                how(a.repo, a.tag, tmp)
                meta = install(tmp, Path(a.dest))
                print(f"fetched {a.repo} release {a.tag} ({how.__name__[4:]}): {meta.get('venues', '?')} venues, generated {meta.get('generated', '?')} -> {a.dest}")
                return 0
            except Missing as e:
                problems.append(f"{how.__name__[4:]}: {e}")
            except RuntimeError as e:
                problems.append(f"{how.__name__[4:]}: {e}")
    print(f"export release {a.tag!r} of {a.repo} not available:\n  " + "\n  ".join(problems)
          + "\nIt is published by the export-venues workflow (Actions tab > export-venues > Run workflow); until then use `make app-data` or the committed app/data files.",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
