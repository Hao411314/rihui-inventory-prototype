-- Rihui Inventory -- SQLite migration: application accounts
-- Passwords are stored as salted hashes produced by Werkzeug, never in plain text.

CREATE TABLE IF NOT EXISTS app_user (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    username       TEXT    NOT NULL UNIQUE,
    password_hash  TEXT    NOT NULL,
    full_name      TEXT,
    role           TEXT    NOT NULL DEFAULT 'staff',
    is_active      INTEGER NOT NULL DEFAULT 1,
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
