-- Rihui Inventory -- MySQL 8.0 schema (initial migration)
-- Third Normal Form: master data, current stock and movements are kept apart so
-- that every historical inbound / outbound record stays immutable.

CREATE TABLE IF NOT EXISTS supplier (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(120) NOT NULL,
    contact_person VARCHAR(60),
    phone          VARCHAR(30),
    address        VARCHAR(200)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS customer (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(120) NOT NULL,
    contact_person VARCHAR(60),
    phone          VARCHAR(30),
    address        VARCHAR(200)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS product (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(120) NOT NULL,
    specification  VARCHAR(120),
    unit           VARCHAR(30)  NOT NULL DEFAULT 'piece',
    purchase_price DECIMAL(10,2) NOT NULL DEFAULT 0,
    selling_price  DECIMAL(10,2) NOT NULL DEFAULT 0,
    supplier_id    INT NULL,
    is_active      TINYINT(1)  NOT NULL DEFAULT 1,
    created_at     DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_product_name (name),
    CONSTRAINT fk_product_supplier FOREIGN KEY (supplier_id) REFERENCES supplier(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS inventory (
    product_id       INT PRIMARY KEY,
    current_quantity INT NOT NULL DEFAULT 0,
    safety_threshold INT NOT NULL DEFAULT 0,
    last_updated     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                              ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_inventory_product FOREIGN KEY (product_id) REFERENCES product(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS inbound_record (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    product_id   INT NOT NULL,
    supplier_id  INT NULL,
    quantity     INT NOT NULL,
    unit_price   DECIMAL(10,2) NOT NULL DEFAULT 0,
    inbound_date DATE NOT NULL,
    operator     VARCHAR(60) NOT NULL,
    KEY idx_inbound_date (inbound_date),
    CONSTRAINT fk_inbound_product  FOREIGN KEY (product_id)  REFERENCES product(id),
    CONSTRAINT fk_inbound_supplier FOREIGN KEY (supplier_id) REFERENCES supplier(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS outbound_record (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    product_id    INT NOT NULL,
    customer_id   INT NULL,
    quantity      INT NOT NULL,
    unit_price    DECIMAL(10,2) NOT NULL DEFAULT 0,
    outbound_date DATE NOT NULL,
    operator      VARCHAR(60) NOT NULL,
    KEY idx_outbound_date (outbound_date),
    CONSTRAINT fk_outbound_product  FOREIGN KEY (product_id)  REFERENCES product(id),
    CONSTRAINT fk_outbound_customer FOREIGN KEY (customer_id) REFERENCES customer(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
