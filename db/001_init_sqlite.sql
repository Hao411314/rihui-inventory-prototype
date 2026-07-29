-- Rihui Inventory -- SQLite schema (zero-install fallback)
-- Same logical model as the MySQL schema; dates are stored as TEXT (YYYY-MM-DD).

CREATE TABLE IF NOT EXISTS supplier (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    contact_person TEXT,
    phone          TEXT,
    address        TEXT
);

CREATE TABLE IF NOT EXISTS customer (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    contact_person TEXT,
    phone          TEXT,
    address        TEXT
);

CREATE TABLE IF NOT EXISTS product (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    specification  TEXT,
    unit           TEXT    NOT NULL DEFAULT 'piece',
    purchase_price REAL    NOT NULL DEFAULT 0,
    selling_price  REAL    NOT NULL DEFAULT 0,
    supplier_id    INTEGER,
    is_active      INTEGER NOT NULL DEFAULT 1,
    created_at     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (supplier_id) REFERENCES supplier(id)
);

CREATE TABLE IF NOT EXISTS inventory (
    product_id       INTEGER PRIMARY KEY,
    current_quantity INTEGER NOT NULL DEFAULT 0,
    safety_threshold INTEGER NOT NULL DEFAULT 0,
    last_updated     TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES product(id)
);

CREATE TABLE IF NOT EXISTS inbound_record (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id   INTEGER NOT NULL,
    supplier_id  INTEGER,
    quantity     INTEGER NOT NULL,
    unit_price   REAL    NOT NULL DEFAULT 0,
    inbound_date TEXT    NOT NULL,
    operator     TEXT    NOT NULL,
    FOREIGN KEY (product_id)  REFERENCES product(id),
    FOREIGN KEY (supplier_id) REFERENCES supplier(id)
);

CREATE TABLE IF NOT EXISTS outbound_record (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id    INTEGER NOT NULL,
    customer_id   INTEGER,
    quantity      INTEGER NOT NULL,
    unit_price    REAL    NOT NULL DEFAULT 0,
    outbound_date TEXT    NOT NULL,
    operator      TEXT    NOT NULL,
    FOREIGN KEY (product_id)  REFERENCES product(id),
    FOREIGN KEY (customer_id) REFERENCES customer(id)
);
