"""Database access layer for the Rihui Inventory prototype.

Design notes
------------
* Two back-ends are supported: MySQL 8.0 (through PyMySQL) and SQLite 3
  (through the standard library).  MySQL is the production target described in
  the internship report; SQLite is a zero-install fallback that lets the
  prototype run on any machine, even when no MySQL server is available.
* Every statement uses *parameterised* placeholders.  Application code always
  writes ``%s``; the layer rewrites them to ``?`` when running on SQLite.
  String concatenation of user input into SQL is never used.
* :func:`get_connection` is a context manager that yields a live connection,
  commits on success and rolls back on any exception.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager

from config import DB_TYPE, MYSQL_CONFIG, SQLITE_PATH

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_DIR = os.path.join(BASE_DIR, 'db')

# Resolved at first use: 'mysql' or 'sqlite'
_ACTIVE_TYPE: str | None = None


# ---------------------------------------------------------------------------
# Back-end resolution
# ---------------------------------------------------------------------------
def _mysql_available() -> bool:
    """Return True when a MySQL server can be reached with the current config."""
    try:
        import pymysql  # noqa: WPS433 (optional dependency)
    except ImportError:
        return False
    try:
        conn = pymysql.connect(connect_timeout=2, **MYSQL_CONFIG)
        conn.close()
        return True
    except Exception:
        return False


def resolve_db_type(force: str | None = None) -> str:
    """Resolve which back-end to use and cache the result."""
    global _ACTIVE_TYPE
    if force:
        _ACTIVE_TYPE = force
        return _ACTIVE_TYPE
    if _ACTIVE_TYPE:
        return _ACTIVE_TYPE

    if DB_TYPE == 'mysql':
        _ACTIVE_TYPE = 'mysql'
    elif DB_TYPE == 'sqlite':
        _ACTIVE_TYPE = 'sqlite'
    else:  # auto -- prefer MySQL, fall back to SQLite
        _ACTIVE_TYPE = 'mysql' if _mysql_available() else 'sqlite'
    return _ACTIVE_TYPE


def active_db_type() -> str:
    """Return the currently active back-end name."""
    return resolve_db_type()


def _adapt(sql: str) -> str:
    """Translate ``%s`` placeholders to ``?`` when running on SQLite."""
    if _ACTIVE_TYPE == 'sqlite':
        return sql.replace('%s', '?')
    return sql


def cursor_execute(cur, sql: str, params: tuple = ()):
    """Execute a statement on an *existing* cursor, adapting placeholders.

    Needed inside explicit transactions: the raw driver cursor does not know
    about the ``%s`` -> ``?`` translation, so calling ``cur.execute`` directly
    would break on SQLite.
    """
    return cur.execute(_adapt(sql), params)


# ---------------------------------------------------------------------------
# Connections
# ---------------------------------------------------------------------------
def _connect():
    if _ACTIVE_TYPE == 'mysql':
        import pymysql  # noqa: WPS433
        return pymysql.connect(**MYSQL_CONFIG)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    # Enforce foreign keys, which SQLite disables by default.
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


@contextmanager
def get_connection():
    """Yield a database connection, committing on success and rolling back on error."""
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query_all(sql: str, params: tuple = ()) -> list[dict]:
    """Execute a SELECT and return every row as a dict."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(_adapt(sql), params)
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        return [dict(zip(cols, row)) for row in rows]


def query_one(sql: str, params: tuple = ()) -> dict | None:
    """Execute a SELECT and return the first row as a dict (or None)."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: tuple = ()) -> int:
    """Execute an INSERT / UPDATE / DELETE and return the new primary key (0 if none)."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(_adapt(sql), params)
        return cur.lastrowid or 0


# ---------------------------------------------------------------------------
# Schema bootstrap
# ---------------------------------------------------------------------------
def _read_sql(filename: str) -> list[str]:
    """Read a .sql file and split it into individual statements."""
    path = os.path.join(DB_DIR, filename)
    with open(path, 'r', encoding='utf-8') as handle:
        raw = handle.read()
    # Strip full-line comments, then split on semicolons.
    lines = [ln for ln in raw.splitlines() if not ln.strip().startswith('--')]
    body = '\n'.join(lines)
    return [stmt.strip() for stmt in body.split(';') if stmt.strip()]


def _ensure_default_accounts() -> None:
    """Create the two demonstration accounts when the account table is empty.

    Passwords are hashed with Werkzeug's PBKDF2 implementation; no plain-text
    credential is ever written to the database.
    """
    row = query_one('SELECT COUNT(*) AS c FROM app_user')
    if not row or row['c'] > 0:
        return
    from werkzeug.security import generate_password_hash
    for username, password, full_name, role in (
        ('admin', 'admin123', 'Yang Liu (Company Supervisor)', 'admin'),
        ('intern', 'intern123', 'Hao ManRu (Software Assistant Intern)', 'intern'),
    ):
        execute(
            'INSERT INTO app_user (username, password_hash, full_name, role) '
            'VALUES (%s, %s, %s, %s)',
            (username, generate_password_hash(password), full_name, role),
        )


def init_db(seed: bool = True) -> None:
    """Apply every migration for the active back-end, then seed if needed.

    Migration files are named ``NNN_name_mysql.sql`` / ``NNN_name_sqlite.sql``
    and are applied in filename order.  Sample data (002) is only loaded when the
    commodity table is empty, so existing demonstration data is never overwritten.
    """
    resolve_db_type()
    suffix = 'mysql' if _ACTIVE_TYPE == 'mysql' else 'sqlite'
    migrations = sorted(
        name for name in os.listdir(DB_DIR)
        if name.endswith('_' + suffix + '.sql') and not name.startswith('002_')
    )
    for filename in migrations:
        for stmt in _read_sql(filename):
            execute(stmt)

    if seed:
        existing = query_one('SELECT COUNT(*) AS c FROM product')
        if existing and existing['c'] == 0:
            for stmt in _read_sql(f'002_sample_data_{suffix}.sql'):
                execute(stmt)

    _ensure_default_accounts()
