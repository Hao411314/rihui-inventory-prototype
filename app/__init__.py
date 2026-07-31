"""Flask application factory for the Rihui Inventory prototype."""

from __future__ import annotations

import os

from flask import Flask

from app.utils.db import init_db

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

try:  # Flask >= 2.3
    _JSON_ENSURE_ASCII = 'app.json.ensure_ascii'
except AttributeError:  # pragma: no cover - very old Flask
    _JSON_ENSURE_ASCII = None


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
    app.config['SECRET_KEY'] = os.environ.get('RIHUI_SECRET_KEY', 'rihui-internship-dev-key')
    app.config['JSON_SORT_KEYS'] = False
    # Keep Chinese characters readable in JSON responses.
    try:
        app.json.ensure_ascii = False
    except AttributeError:  # pragma: no cover
        app.config['JSON_AS_ASCII'] = False

    # Prepare the schema before serving any request.
    init_db(seed=True)

    from app.blueprints.inbound import bp as inbound_bp
    from app.blueprints.inventory import bp as inventory_bp
    from app.blueprints.outbound import bp as outbound_bp
    from app.blueprints.pages import bp as pages_bp
    from app.blueprints.products import bp as products_bp

    app.register_blueprint(products_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(inbound_bp)
    app.register_blueprint(outbound_bp)
    app.register_blueprint(pages_bp)

    @app.route('/api/health')
    def health():
        from app.utils.db import active_db_type
        return {'status': 'ok', 'database': active_db_type()}

    return app
