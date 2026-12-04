"""ci/docs_only.py decides which CI steps are skipped: pin the cases (offline)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docs_only import docs_only  # noqa: E402

CASES = [
    (["docs/status.md"], True),
    (["README.md", "CLAUDE.md", "docs/decisions/0044-x.md"], True),
    ([], False),                                          # unknown diff: run everything
    (["docs/status.md", "transform/seeds/venue_leads.csv"], False),
    (["docs/event_sources.csv"], False),                  # data the checks read
    (["docs/data_quality_trend.csv"], False),
    ([".claude/skills/ship-pr/SKILL.md"], False),
    ([".github/workflows/ci.yml"], False),
    (["app/how-its-built.html"], False),
    (["transform/README.md"], False),                     # md next to code stays conservative
]
bad = [(p, w) for p, w in CASES if docs_only(p) != w]
if bad:
    sys.exit(f"docs_only wrong for: {bad}")
print(f"docs_only: {len(CASES)} cases ok")
