# Rihui Inventory — Product Information and Inventory Management Prototype

A lightweight three-tier web prototype built during **Programming Internship I** at
**Sanhe City Rihui Trading Co., Ltd.** (三河市日辉商贸有限公司). It replaces the
company's paper-based purchase orders and hand-written stock ledgers with a small,
auditable information system.

| | |
|---|---|
| **Intern** | Hao ManRu (ESE23D053) |
| **University** | Etugen University — School of Engineering and Technology |
| **Major** | Software Engineering |
| **Position** | Software Assistant Intern |
| **Host organisation** | Sanhe City Rihui Trading Co., Ltd. |
| **Company supervisor** | Yang Liu |
| **Internship period** | 2026-07-20 → 2026-08-21 (5 weeks) |

---

## 1. Features

- **Commodity master data** with full Create / Read / Update / Delete (CRUD).
- **Inventory ledger** that stores the current stock and a safety threshold per commodity.
- **Inbound registration** — receiving goods increases the stock and writes an immutable record.
- **Outbound registration** — selling goods decreases the stock; a request that exceeds
  the available quantity is rejected with HTTP 409, so stock can never go negative.
- **Soft delete** — deactivating a commodity keeps every historical movement intact for auditing.
- **Search** by commodity name, with pagination.
- **Reports** — stock-alert list (below safety threshold) and best sellers (top ten by
  outbound quantity).
- **Stock-taking correction** — `PATCH /api/inventory/<id>` sets an absolute counted value.

## 2. Technology stack

| Layer | Technology |
|---|---|
| Presentation | HTML5, Bootstrap 5.3, vanilla JavaScript (`fetch`) |
| Application | Python 3.11, Flask 3 |
| Data | MySQL 8.0 (PyMySQL) — SQLite 3 fallback for zero-install demos |
| Version control | Git / GitHub |
| Documentation | Draw.io (SVG), this README, the internship report |

## 3. Project structure

```
rihui-inventory-prototype/
├── app/
│   ├── __init__.py              # Flask application factory
│   ├── blueprints/
│   │   ├── products.py          # commodity CRUD endpoints
│   │   ├── inventory.py         # stock, adjustment, reports
│   │   ├── inbound.py           # inbound movements (stock +)
│   │   ├── outbound.py          # outbound movements (stock −)
│   │   └── pages.py             # HTML view layer
│   └── utils/db.py              # connection layer, placeholder adaptation
├── db/
│   ├── 001_init_mysql.sql       # MySQL schema  (initial migration)
│   ├── 001_init_sqlite.sql      # SQLite schema (fallback)
│   ├── 002_sample_data_mysql.sql
│   └── 002_sample_data_sqlite.sql
├── templates/                   # Jinja2 pages
├── static/
│   ├── css/bootstrap.min.css    # vendored so the UI works offline
│   ├── css/style.css
│   └── js/bootstrap.bundle.min.js
├── tests/test_api.py            # integration tests (IT-01 … IT-08)
├── docs/
│   ├── er_diagram.svg / .png
│   └── architecture.svg / .png
├── screenshots/                 # screenshots used in the internship report
├── config.py.example            # copy to config.py; real config.py is git-ignored
├── run.py
├── requirements.txt
└── README.md
```

## 4. Installation

```bash
# 1. (optional but recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. install the dependencies
pip install -r requirements.txt

# 3. create your local config (contains your own DB credentials)
copy config.py.example config.py     # Windows
# cp config.py.example config.py      # macOS / Linux
```

## 5. Running the prototype

### Option A — SQLite (no database server needed)

```bash
# Windows (PowerShell)
$env:RIHUI_DB_TYPE="sqlite"; python run.py

# macOS / Linux
RIHUI_DB_TYPE=sqlite python run.py
```

The schema and the sample data are created automatically on the first start.

### Option B — MySQL 8.0 (production mode, as described in the report)

```sql
CREATE DATABASE rihui_inventory CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

```bash
# adjust the credentials through environment variables if necessary
set RIHUI_DB_TYPE=mysql           # Windows
export RIHUI_DB_TYPE=mysql        # macOS / Linux

python run.py --init-db           # create the schema and load the sample data
python run.py
```

Environment variables: `RIHUI_DB_TYPE`, `RIHUI_DB_HOST`, `RIHUI_DB_PORT`,
`RIHUI_DB_USER`, `RIHUI_DB_PASSWORD`, `RIHUI_DB_NAME`, `RIHUI_HOST`, `RIHUI_PORT`.

Then open <http://127.0.0.1:5000>.

## 6. REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/products` | List active commodities (`?name=`, `?page=`, `?per_page=`) |
| POST | `/api/products` | Create a commodity (also creates its inventory row) |
| GET | `/api/products/<id>` | Commodity detail incl. the last 20 movements |
| PUT | `/api/products/<id>` | Update commodity master data |
| DELETE | `/api/products/<id>` | Soft delete (`is_active = 0`), history preserved |
| GET | `/api/inventory` | Current stock of every commodity |
| GET | `/api/inventory/<id>` | Stock of one commodity |
| PATCH | `/api/inventory/<id>` | `{"quantity": n}` absolute, or `{"adjust": ±n}` relative |
| GET | `/api/inbound` | Inbound history |
| POST | `/api/inbound` | Register a receipt — increases the stock |
| GET | `/api/outbound` | Outbound history |
| POST | `/api/outbound` | Register a sale — decreases the stock (409 if insufficient) |
| GET | `/api/reports/low-stock` | Commodities below their safety threshold |
| GET | `/api/reports/best-sellers` | Top ten by outbound quantity |
| GET | `/api/suppliers` | Supplier reference data |
| GET | `/api/health` | Health check, reports the active back-end |

Example:

```bash
curl -X POST http://127.0.0.1:5000/api/products \
     -H "Content-Type: application/json" \
     -d '{"name":"Cable Tie 200mm","specification":"nylon","unit":"pack",
          "purchase_price":6.5,"selling_price":9.9,"safety_threshold":20}'
```

## 7. Tests

```bash
python -m unittest discover -s tests -v
```

The suite covers the eight scenarios documented in Table 3.2 of the internship report
(IT-01 … IT-08): creation, validation, unknown references, insufficient stock, search,
report ordering, soft delete with history preservation and stock arithmetic.
Tests run on a temporary SQLite database, so the development data is never touched.

## 8. Screenshots

| File | Page |
|---|---|
| `screen-01-dashboard-stock-alert.png` | Dashboard with stock alerts and best sellers |
| `screen-02-products-list.png` | Commodity list |
| `screen-03-product-create.png` | Commodity creation form |
| `screen-04-product-detail.png` | Commodity detail with movement history |
| `screen-05-product-edit.png` | Commodity edit form |
| `screen-06-search-results.png` | Search results |
| `screen-07-inbound-registration.png` | Inbound registration |
| `screen-08-outbound-registration.png` | Outbound registration |
| `screen-09-er-diagram.png` | Entity-relationship diagram |
| `screen-10-architecture.png` | Three-tier architecture diagram |

## 9. Security notes

- Every SQL statement is **parameterised**; user input is never concatenated into a query.
- Every write endpoint validates its input and returns meaningful HTTP status codes
  (400 validation, 404 not found, 409 conflict, 201 created).
- Commodity deletion is **soft**, which keeps the audit trail required by the Accounting
  department.

## 10. Licence

MIT — see [LICENSE](LICENSE).
