"""Schema DDL and forward-only migrations for the learning-engine DB.

Migrations are an ordered list of (version, [SQL statements]). The runner reads
the DB's stored schema_version and applies every migration whose version is
greater than it, in order, up to config.SCHEMA_VERSION. A fresh DB (no stored
version) gets all migrations from the start. Downgrades are refused. Before an
existing DB is upgraded, a backup copy is written (see storage.Database).
"""

from __future__ import annotations

from .config import SCHEMA_VERSION

# --- v1.0.0: initial schema -------------------------------------------------
_V1_0_0 = [
    """
    CREATE TABLE IF NOT EXISTS meta (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS findings (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        finding_id  TEXT NOT NULL UNIQUE,
        target      TEXT NOT NULL,
        vuln_class  TEXT NOT NULL,
        title       TEXT NOT NULL,
        severity    TEXT NOT NULL DEFAULT 'medium',
        confidence  REAL NOT NULL DEFAULT 0.5,
        evidence    TEXT,
        signals     TEXT,
        source      TEXT,
        created_at  TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS triage (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        finding_id  TEXT NOT NULL,
        verdict     TEXT NOT NULL,
        reason      TEXT,
        reviewer    TEXT,
        created_at  TEXT NOT NULL,
        FOREIGN KEY (finding_id) REFERENCES findings (finding_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS lessons (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        vuln_class  TEXT NOT NULL,
        lesson      TEXT NOT NULL,
        source      TEXT,
        support     INTEGER NOT NULL DEFAULT 1,
        created_at  TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS patterns (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        pattern     TEXT NOT NULL,
        description TEXT,
        fp_rate     REAL NOT NULL DEFAULT 0.0,
        sample_size INTEGER NOT NULL DEFAULT 0,
        updated_at  TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS signals_meta (
        key         TEXT PRIMARY KEY,
        weight      REAL NOT NULL,
        description TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_findings_target   ON findings (target)",
    "CREATE INDEX IF NOT EXISTS idx_findings_class    ON findings (vuln_class)",
    "CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings (severity)",
    "CREATE INDEX IF NOT EXISTS idx_triage_finding    ON triage (finding_id)",
    "CREATE INDEX IF NOT EXISTS idx_lessons_class     ON lessons (vuln_class)",
]

# --- v1.1.0: dedupe signature + calibration tuning --------------------------
_V1_1_0 = [
    # Canonical signature for dedupe (nullable so existing rows migrate cleanly).
    "ALTER TABLE findings ADD COLUMN signature TEXT",
    "CREATE INDEX IF NOT EXISTS idx_findings_signature ON findings (signature)",
    # Per-signal calibration counters + adjusted weight.
    """
    CREATE TABLE IF NOT EXISTS tuning (
        signal          TEXT PRIMARY KEY,
        base_weight     REAL NOT NULL,
        adjusted_weight REAL NOT NULL,
        confirmed       INTEGER NOT NULL DEFAULT 0,
        false_positive  INTEGER NOT NULL DEFAULT 0,
        updated_at      TEXT NOT NULL
    )
    """,
]

# Ordered. Each tuple: (version, statements run when upgrading PAST that version).
MIGRATIONS: list[tuple[str, list[str]]] = [
    ("1.0.0", _V1_0_0),
    ("1.1.0", _V1_1_0),
]

# FTS tables are rebuilt on every init so schema changes and backfills are
# always reflected; the corpus is small, so rebuild is cheap.
FTS_PRELUDE = """
DROP TRIGGER IF EXISTS findings_fts_ai;
DROP TRIGGER IF EXISTS lessons_fts_ai;
DROP TABLE IF EXISTS findings_fts;
DROP TABLE IF EXISTS lessons_fts;
"""

FTS_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS findings_fts USING fts5 (
    title, target, vuln_class, signals
);
CREATE VIRTUAL TABLE IF NOT EXISTS lessons_fts USING fts5 (
    lesson, vuln_class
);
CREATE TRIGGER IF NOT EXISTS findings_fts_ai AFTER INSERT ON findings BEGIN
    INSERT INTO findings_fts (rowid, title, target, vuln_class, signals)
    VALUES (new.id, new.title, new.target, new.vuln_class, new.signals);
END;
CREATE TRIGGER IF NOT EXISTS lessons_fts_ai AFTER INSERT ON lessons BEGIN
    INSERT INTO lessons_fts (rowid, lesson, vuln_class)
    VALUES (new.id, new.lesson, new.vuln_class);
END;
"""


def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in str(v).split("."))


def read_version(conn) -> str | None:
    """Stored schema version, or None for a DB with no meta row yet."""
    try:
        row = conn.execute(
            "SELECT value FROM meta WHERE key = 'schema_version'"
        ).fetchone()
    except Exception:  # noqa: BLE001 - meta table may not exist yet
        return None
    if not row:
        return None
    return row[0]


def pending_migrations(stored: str | None) -> list[tuple[str, list[str]]]:
    """Migrations that must run to reach SCHEMA_VERSION from `stored`."""
    if stored is None:
        return list(MIGRATIONS)
    sv = version_tuple(stored)
    return [(v, s) for (v, s) in MIGRATIONS if version_tuple(v) > sv]


def migrate(conn) -> list[str]:
    """Apply forward-only migrations. Returns the list of versions applied.

    Raises RuntimeError on a downgrade (stored version newer than the code).
    Does NOT back up — storage.Database.init_schema() handles the backup
    decision before calling this, since it owns the file path.
    """
    stored = read_version(conn)
    if stored is not None and version_tuple(stored) > version_tuple(SCHEMA_VERSION):
        raise RuntimeError(
            f"DB schema {stored} is newer than code {SCHEMA_VERSION}; "
            "refusing to downgrade"
        )
    applied: list[str] = []
    for version, statements in pending_migrations(stored):
        for stmt in statements:
            conn.execute(stmt)
        applied.append(version)
    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)",
        (SCHEMA_VERSION,),
    )
    conn.commit()
    return applied


def _backfill_fts(conn) -> None:
    conn.execute("DELETE FROM findings_fts")
    conn.execute("DELETE FROM lessons_fts")
    for row in conn.execute("SELECT id, title, target, vuln_class, signals FROM findings"):
        conn.execute(
            "INSERT INTO findings_fts (rowid, title, target, vuln_class, signals) VALUES (?, ?, ?, ?, ?)",
            tuple(row),
        )
    for row in conn.execute("SELECT id, lesson, vuln_class FROM lessons"):
        conn.execute(
            "INSERT INTO lessons_fts (rowid, lesson, vuln_class) VALUES (?, ?, ?)",
            tuple(row),
        )


def apply_schema(conn) -> list[str]:
    """Run migrations, (re)build FTS, record version. Returns versions applied."""
    applied = migrate(conn)
    conn.executescript(FTS_PRELUDE)
    conn.executescript(FTS_SCHEMA)
    _backfill_fts(conn)
    conn.commit()
    return applied
