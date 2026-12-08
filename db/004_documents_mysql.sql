-- Rihui Inventory -- MySQL 8.0 migration: uploaded document library
-- Files live on disk under uploads/; this table keeps the searchable metadata.

CREATE TABLE IF NOT EXISTS document (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    original_name  VARCHAR(255) NOT NULL,
    stored_name    VARCHAR(255) NOT NULL UNIQUE,
    file_size      INT          NOT NULL DEFAULT 0,
    mime_type      VARCHAR(120),
    description    VARCHAR(255),
    uploaded_by    VARCHAR(60),
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
