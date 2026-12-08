"""Flask application factory for the Rihui Inventory prototype."""

from __future__ import annotations

import os

from flask import Flask, jsonify, redirect, request, session, url_for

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

    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.documents import bp as documents_bp
    from app.blueprints.inbound import bp as inbound_bp
    from app.blueprints.inventory import bp as inventory_bp
    from app.blueprints.outbound import bp as outbound_bp
    from app.blueprints.pages import bp as pages_bp
    from app.blueprints.products import bp as products_bp
    from app.blueprints.reports import bp as reports_bp

    for blueprint in (products_bp, inventory_bp, inbound_bp, outbound_bp,
                       pages_bp, auth_bp, documents_bp, reports_bp):
        app.register_blueprint(blueprint)

    @app.before_request
    def require_login():
        """Protect every page and API route behind a signed session."""
        public = {'auth.login', 'auth.logout', 'health', 'static'}
        if request.endpoint in public or session.get('user_id'):
            return None
        if request.path.startswith('/api/'):
            return jsonify({'error': 'login required'}), 401
        return redirect(url_for('auth.login', next=request.path))

    @app.route('/api/health')
    def health():
        from app.utils.db import active_db_type
        return {'status': 'ok', 'database': active_db_type()}

    return app
