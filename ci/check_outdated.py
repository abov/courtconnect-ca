"""Weekly "what is behind" check for the two things Dependabot cannot see (docs/dependency_watch.md).

1. Libraries loaded from a CDN with a pinned version in `app/*.html` (unpkg / jsDelivr `name@x.y.z`): compared with the latest npm release.
2. The deliberately held-back Python majors (dbt-core and dbt-duckdb are capped `<2`, duckdb `<3`, in requirements.txt, and Dependabot ignores their majors):
   compared with the latest PyPI release.
Exit 0 always; prints a markdown report, and with --post opens one GitHub issue only when something is behind (skips if an open issue with the same title exists).
"""
import argparse, json, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ingestion"))
from useragent import HEADERS  # noqa: E402

CDN = re.compile(r"https://(?:unpkg\.com|cdn\.jsdelivr\.net/npm)/((?:@[\w.-]+/)?[\w.-]+)@(\d+\.\d+\.\d+)/")
HELD_BACK = ["dbt-core", "dbt-duckdb", "duckdb"]
TITLE = "Dependencies behind: CDN pins and held-back majors"


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
        return json.load(r)


def major(v):
    return int(v.split(".")[0])


def cdn_pins():
    pins = {}
    for f in sorted((ROOT / "app").glob("*.html")):
        for name, ver in CDN.findall(f.read_text(encoding="utf-8", errors="replace")):
            pins.setdefault((name, ver), set()).add(f.name)
    return pins


def pinned_cap(pkg):
    m = re.search(rf"^{re.escape(pkg)}[^\n]*?<\s*([\d.]+)", (ROOT / "requirements.txt").read_text(), re.M)
    return m.group(1) if m else None


def build():
    rows = []
    for (name, ver), files in cdn_pins().items():
        latest = get_json(f"https://registry.npmjs.org/{name}/latest")["version"]
        if latest != ver:
            kind = "MAJOR" if major(latest) > major(ver) else "minor/patch"
            rows.append(f"- **{name}** pinned {ver} in {', '.join(sorted(files))}; latest {latest} ({kind}). Needs a new `integrity` hash and a look at the map.")
    for pkg in HELD_BACK:
        cap, latest = pinned_cap(pkg), get_json(f"https://pypi.org/pypi/{pkg}/json")["info"]["version"]
        if cap and major(latest) >= int(cap.split(".")[0]):
            rows.append(f"- **{pkg}** capped `<{cap}` in requirements.txt; latest {latest}. Retest the cap (see the comment next to it).")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--post", action="store_true", help="open a GitHub issue when something is behind (needs issues: write)")
    args = ap.parse_args()
    rows = build()
    text = "\n".join(rows) if rows else "Nothing behind."
    print(text)
    if rows and args.post:
        gh = lambda a: subprocess.run(["gh", *a], capture_output=True, text=True, cwd=ROOT, timeout=120)
        open_ = json.loads(gh(["issue", "list", "--state", "open", "--search", f'"{TITLE}" in:title', "--json", "title"]).stdout or "[]")
        if any(i["title"] == TITLE for i in open_):
            print("Open issue already exists; not posting again.")
        else:
            print(gh(["issue", "create", "--title", TITLE, "--body", text + "\n\nWeekly `ci/check_outdated.py`; close this when handled (it reopens next week if still behind)."]).stdout.strip())


if __name__ == "__main__":
    main()
