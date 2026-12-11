"""Where the DuckDB file lives: $RACKETCONNECT_DB, else $COURTCONNECT_DB (old name), else <repo>/racketconnect.duckdb.
Falls back to an existing <repo>/courtconnect.duckdb while the new file is absent (ADR 0052); dbt itself always uses the new name
(transform/profiles.yml), so rename the old file or run `python ingestion/fresh_db.py` once per checkout."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "racketconnect.duckdb"
OLD_NAME = "courtconnect.duckdb"


def db_path() -> Path:
    env = os.environ.get("RACKETCONNECT_DB") or os.environ.get("COURTCONNECT_DB")
    if env:
        return Path(env)
    new, old = ROOT / NAME, ROOT / OLD_NAME
    return old if (not new.exists() and old.exists()) else new


if __name__ == "__main__":
    print(db_path().as_posix())
