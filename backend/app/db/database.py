"""SQLite connection and schema initialization helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from backend.app.config import get_settings

SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_db_path(override: Path | None = None) -> Path:
    return override or get_settings().db_path


def init_schema(db_path: Path | None = None) -> None:
    target = get_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with sqlite3.connect(str(target)) as con:
        con.executescript(sql)
        # Safe column migrations for pre-existing DBs
        claim_cols = {row[1] for row in con.execute("PRAGMA table_info(claims)").fetchall()}
        if "damage_assessment_json" not in claim_cols:
            con.execute("ALTER TABLE claims ADD COLUMN damage_assessment_json TEXT")
        cust_cols = {row[1] for row in con.execute("PRAGMA table_info(customers)").fetchall()}
        if "email" not in cust_cols:
            con.execute("ALTER TABLE customers ADD COLUMN email TEXT")


@contextmanager
def db_session(db_path: Path | None = None) -> Generator[sqlite3.Connection, None, None]:
    target = get_db_path(db_path)
    if not target.exists():
        init_schema(target)
    con = sqlite3.connect(str(target), check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
