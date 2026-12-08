-- Rihui Inventory -- MySQL 8.0 migration: application accounts
-- Passwords are stored as salted hashes produced by Werkzeug, never in plain text.

CREATE TABLE IF NOT EXISTS app_user (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    username       VARCHAR(60)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    full_name      VARCHAR(120),
    role           VARCHAR(30)  NOT NULL DEFAULT 'staff',
    is_active      TINYINT(1)   NOT NULL DEFAULT 1,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
