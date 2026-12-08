-- Rihui Inventory -- SQLite migration: uploaded document library
-- Files live on disk under uploads/; this table keeps the searchable metadata.

CREATE TABLE IF NOT EXISTS document (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name  TEXT    NOT NULL,
    stored_name    TEXT    NOT NULL UNIQUE,
    file_size      INTEGER NOT NULL DEFAULT 0,
    mime_type      TEXT,
    description    TEXT,
    uploaded_by    TEXT,
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
