# Handover Notes (v1.0.0)

Rihui Inventory - Product Information and Inventory Management Prototype.

## What is included
- Flask application factory with blueprints for products, inventory,
  inbound and outbound registration, plus page routes.
- MySQL 8.0 back-end (PyMySQL) with an automatic SQLite fallback.
- Versioned SQL schema and sample data in `db/`.
- Integration tests in `tests/test_api.py`.
- ER diagram and architecture diagram in `docs/` (SVG + PNG).
- UI screenshots in `screenshots/`.

## How to run
1. `pip install -r requirements.txt`
2. `copy config.py.example config.py` (Windows) and fill in your DB password.
3. `python run.py --init-db` then `python run.py`.
4. Open http://127.0.0.1:5000

For a zero-install demo: `RIHUI_DB_TYPE=sqlite python run.py`.

## Credentials
No credentials are committed. Copy `config.py.example` to `config.py` locally;
`config.py` is git-ignored.

Author: Hao ManRu (ESE23D053), Software Engineering intern.
Host: Sanhe City Rihui Trading Co., Ltd. Supervisor: Yang Liu.
