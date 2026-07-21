"""Entry point: start the Rihui Inventory prototype.

Usage
-----
    python run.py                 # http://127.0.0.1:5000
    python run.py --port 8080
    RIHUI_DB_TYPE=sqlite python run.py
"""

from __future__ import annotations

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app  # noqa: E402
from app.utils.db import active_db_type, init_db  # noqa: E402
from config import HOST, PORT  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description='Run the Rihui Inventory prototype.')
    parser.add_argument('--host', default=HOST)
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--no-debug', action='store_true')
    parser.add_argument('--init-db', action='store_true',
                        help='create the schema and exit (no server started)')
    args = parser.parse_args()

    app = create_app()

    if args.init_db:
        init_db(seed=True)
        print(f'Database initialised on back-end: {active_db_type()}')
        return

    print('=' * 62)
    print('  Rihui Inventory -- Product & Inventory Management Prototype')
    print(f'  Database back-end : {active_db_type()}')
    print(f'  Listening on      : http://{args.host}:{args.port}')
    print('  Press CTRL+C to stop')
    print('=' * 62)

    app.run(host=args.host, port=args.port, debug=not args.no_debug)


if __name__ == '__main__':
    main()
