"""Is a diff docs-only? Reads changed paths (one per line) on stdin; exit 0 if every path is a markdown file under docs/ or at the repo root.

    git diff --name-only HEAD^1 HEAD | python ci/docs_only.py      (ci.yml: skips the heavy steps)
    git diff --name-only origin/main...HEAD | python ci/docs_only.py   (.githooks/pre-push)

Conservative on purpose: docs/ also holds data the checks read (docs/*.csv, docs/*.json, docs/decisions is fine as .md), so only .md counts.
An empty diff or any other path (code, seeds, workflows, app, .claude/) exits 1, which means "run everything".
"""
import re
import sys

DOCS = re.compile(r"^(docs/.+|[^/]+)\.md$")


def docs_only(paths: list[str]) -> bool:
    paths = [p.strip() for p in paths if p.strip()]
    return bool(paths) and all(DOCS.match(p) for p in paths)


if __name__ == "__main__":
    sys.exit(0 if docs_only(sys.stdin.read().splitlines()) else 1)
