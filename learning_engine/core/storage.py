"""SQLite storage layer: connection, WAL, row mapping, transactions, backup."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import SCHEMA_VERSION, get_config
from .schema import apply_schema, read_version, version_tuple


class Database:
    """Thin sqlite3 wrapper with WAL mode and dict rows."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else get_config().db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.last_backup: Path | None = None
        self.migrations_applied: list[str] = []

    def init_schema(self) -> None:
        """Migrate the DB to the current schema, backing up first on a version
        mismatch so an upgrade is always recoverable."""
        stored = read_version(self.conn)
        if stored is not None and version_tuple(stored) < version_tuple(SCHEMA_VERSION):
            self.last_backup = self.backup()
        self.migrations_applied = apply_schema(self.conn)

    def backup(self, dest: str | Path | None = None) -> Path:
        """Consistent online backup of the DB. Default destination is
        '<db>.db-bak-<stored-version>-<utc-stamp>' next to the DB.

        The '.db-*' suffix keeps backups under the same gitignore rule as the
        live DB so they are never committed.
        """
        if dest is None:
            stored = read_version(self.conn) or "unknown"
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            dest = self.db_path.with_name(f"{self.db_path.name}-bak-{stored}-{stamp}")
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(dest)) as target:
            self.conn.backup(target)
        return dest

    @staticmethod
    def restore(backup_path: str | Path, db_path: str | Path) -> Path:
        """Restore a backup over a (possibly missing) DB file. Returns db_path.

        Removes stale WAL/SHM sidecars so the restored file is authoritative.
        """
        backup_path = Path(backup_path)
        db_path = Path(db_path)
        if not backup_path.exists():
            raise FileNotFoundError(f"backup not found: {backup_path}")
        db_path.parent.mkdir(parents=True, exist_ok=True)
        for sidecar in (db_path.with_name(db_path.name + "-wal"),
                        db_path.with_name(db_path.name + "-shm")):
            if sidecar.exists():
                sidecar.unlink()
        src = sqlite3.connect(str(backup_path))
        try:
            with sqlite3.connect(str(db_path)) as target:
                src.backup(target)
        finally:
            src.close()
        return db_path

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self.conn.execute(sql, params)

    def executemany(self, sql: str, seq: list[tuple]) -> sqlite3.Cursor:
        return self.conn.executemany(sql, seq)

    def commit(self) -> None:
        self.conn.commit()

    def rollback(self) -> None:
        self.conn.rollback()

    def rows(self, sql: str, params: tuple = ()) -> list[dict]:
        cur = self.execute(sql, params)
        return [dict(r) for r in cur.fetchall()]

    def one(self, sql: str, params: tuple = ()) -> dict | None:
        cur = self.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
