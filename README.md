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
- **User login** — session-based sign-in for the company supervisor and the intern; every
  page and API route is protected, and passwords are stored as salted hashes.
- **Document library** — upload a report or business document, **read it online** in the
  browser (PDF / image / text) and **download** it again.
- **Report centre** — download a formatted **inventory summary report** (HTML, printable
  to PDF) or a **CSV stock export**, both generated from live database queries.
- **Technology stack page** — lists the programming languages, frameworks and the database
  used on each layer.

## 2. Technology stack

| Layer | Software language / tool |
|---|---|
| Programming language | **Python 3** |
| Web application | **Flask 3** (blueprints, Jinja2 templates, signed sessions) |
| Database driver | **PyMySQL** (parameterised SQL) |
| Database | **MySQL 8.0** — six business tables plus `app_user` and `document` |
| Fallback database | **SQLite 3** (zero-install demonstration mode) |
| Front end | **HTML5, CSS3, vanilla JavaScript** (`fetch` / REST API) |
| Testing | Python **unittest** |
| Diagrams | **Draw.io** (ER diagram, three-tier architecture) |
| Version control | **Git / GitHub** |

The same list is shown on the in-app **Technology** page and in Section 3.1 of the
internship report, and is embedded in the downloadable inventory summary report.

## 3. Project structure

```
rihui-inventory-prototype/
├── app/
│   ├── __init__.py              # Flask factory, blueprint registration, login guard
│   ├── blueprints/
│   │   ├── products.py          # commodity CRUD endpoints
│   │   ├── inventory.py         # stock, adjustment, low-stock / best-seller reports
│   │   ├── inbound.py           # inbound movements (stock +)
│   │   ├── outbound.py          # outbound movements (stock −)
│   │   ├── pages.py             # HTML view layer (incl. Technology page)
│   │   ├── auth.py              # login / logout / session
│   │   ├── documents.py         # upload, online reader, download, delete
│   │   └── reports.py           # HTML and CSV report generation
│   └── utils/db.py              # connection layer, migrations, account seeding
├── db/
│   ├── 001_init_mysql.sql       # MySQL schema  (initial migration)
│   ├── 001_init_sqlite.sql      # SQLite schema (fallback)
│   ├── 002_sample_data_mysql.sql
│   ├── 002_sample_data_sqlite.sql
│   ├── 003_auth_mysql.sql / 003_auth_sqlite.sql       # app_user table
│   └── 004_documents_mysql.sql / 004_documents_sqlite.sql  # document table
├── templates/                   # Jinja2 pages (incl. login, documents, reports, technology)
├── static/                      # vendored CSS / JS so the UI works offline
├── tests/
│   ├── test_api.py              # eight business scenarios IT-01 … IT-08 + health check
│   └── test_features.py         # login, document library, reports, technology page
├── docs/                        # ER diagram, architecture diagram
├── screenshots/                # screenshots used in the internship report
├── uploads/                     # uploaded documents (git-ignored)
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

`Flask>=3.0` and `PyMySQL>=1.1` are the only external dependencies. Password
hashing uses Werkzeug, which ships with Flask.

## 5. Running the prototype

### Option A — SQLite (no database server needed)

```bash
# Windows (PowerShell)
$env:RIHUI_DB_TYPE="sqlite"; python run.py

# macOS / Linux
RIHUI_DB_TYPE=sqlite python run.py
```

The schema, the sample data and the demonstration accounts are created automatically
on the first start.

### Option B — MySQL 8.0 (production mode, as described in the report)

```sql
CREATE DATABASE rihui_inventory CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

```bash
set RIHUI_DB_TYPE=mysql           # Windows
export RIHUI_DB_TYPE=mysql        # macOS / Linux

python run.py --init-db           # create the schema and load the sample data
python run.py
```

Environment variables: `RIHUI_DB_TYPE`, `RIHUI_DB_HOST`, `RIHUI_DB_PORT`,
`RIHUI_DB_USER`, `RIHUI_DB_PASSWORD`, `RIHUI_DB_NAME`, `RIHUI_HOST`, `RIHUI_PORT`.

Then open <http://127.0.0.1:5000> and sign in.

### Demonstration accounts

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Company supervisor (Yang Liu) |
| `intern` | `intern123` | Software assistant intern (Hao ManRu) |

These accounts are created only when the account table is empty, and their passwords
are stored as salted Werkzeug hashes. They are for the defense demonstration only.

### Suggested demonstration path

1. Sign in, then read the **Dashboard** (stock, alerts, best sellers).
2. **Commodities** — create, edit, search and soft-delete a product.
3. **Inbound / Outbound** — register movements; try an over-stock outbound to see the 409 rejection.
4. **Documents** — upload a report, open **Read online**, then **Download**.
5. **Reports** — download the HTML inventory summary and the CSV stock export.
6. **Technology** — show the programming languages and the database in use.
7. Show the **GitHub** repository and its commit history / `v1.0.0` tag.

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
| GET | `/api/health` | Public health check, reports the active back-end |

All API routes except `/api/health` require a signed-in session; an anonymous
request receives HTTP 401 with `{"error": "login required"}`.

Example:

```bash
curl -X POST http://127.0.0.1:5000/api/products \
     -H "Content-Type: application/json" \
     -d '{"name":"Cable Tie 200mm","specification":"nylon","unit":"pack",
          "purchase_price":6.5,"selling_price":9.9,"safety_threshold":20}'
```

### Page routes added for the defense

| Route | Page |
|---|---|
| `/login`, `/logout` | Sign in / sign out |
| `/documents` | Document library (upload, list, delete) |
| `/documents/<id>/view` | Online reader |
| `/documents/<id>/download` | Original file download |
| `/reports` | Report centre |
| `/reports/download/inventory-summary.html` | Formatted inventory report download |
| `/reports/download/inventory-summary.csv` | CSV stock export |
| `/technology` | Software languages and database in use |

## 7. Tests

```bash
python -m unittest discover -s tests -v
```

`test_api.py` covers the eight scenarios documented in Table 3.2 of the internship
report (IT-01 … IT-08) plus the health check: creation, validation, unknown references,
insufficient stock, search, report ordering, soft delete with history preservation and
stock arithmetic. `test_features.py` adds six checks for the login guard, the
demonstration account, the new pages, upload / online reading / download, and both
report formats. Tests run on temporary SQLite databases, so demonstration data is
never touched.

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
- Passwords are stored as **salted hashes** (Werkzeug PBKDF2), never in plain text, and
  all routes are protected by a signed session.
- Uploaded files are restricted to an **extension allow-list** and a 20 MB size limit;
  stored filenames are randomised and the `uploads/` directory is git-ignored.
- Every write endpoint validates its input and returns meaningful HTTP status codes
  (400 validation, 401 unauthenticated, 404 not found, 409 conflict, 201 created).
- Commodity deletion is **soft**, which keeps the audit trail required by the Accounting
  department.

## 10. Licence

MIT — see [LICENSE](LICENSE).
