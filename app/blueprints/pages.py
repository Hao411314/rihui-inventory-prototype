"""HTML view layer.

Pages are rendered server-side with Jinja2 for fast, reliable reading, while
every write operation (create / update / delete / inbound / outbound) is sent to
the JSON API with ``fetch``.  This mirrors the three-tier architecture described
in the internship report: browser -> Flask REST API -> MySQL.
"""

from __future__ import annotations

from datetime import date

from flask import Blueprint, render_template, request

from app.utils.db import query_all, query_one

bp = Blueprint('pages', __name__)


@bp.app_context_processor
def inject_globals():
    """Expose today's date to every template (used as the default in date pickers)."""
    return {'today': date.today().isoformat()}


def _stats() -> dict:
    """Return the headline figures shown on the dashboard."""
    total_products = query_one(
        'SELECT COUNT(*) AS c FROM product WHERE is_active = 1') or {'c': 0}
    total_stock = query_one(
        'SELECT COALESCE(SUM(current_quantity), 0) AS c FROM inventory i '
        'JOIN product p ON p.id = i.product_id WHERE p.is_active = 1') or {'c': 0}
    low_stock = query_one(
        'SELECT COUNT(*) AS c FROM inventory i '
        'JOIN product p ON p.id = i.product_id '
        'WHERE p.is_active = 1 AND i.current_quantity < i.safety_threshold') or {'c': 0}
    total_inbound = query_one('SELECT COUNT(*) AS c FROM inbound_record') or {'c': 0}
    total_outbound = query_one('SELECT COUNT(*) AS c FROM outbound_record') or {'c': 0}
    return {
        'products': total_products['c'],
        'stock': total_stock['c'],
        'low_stock': low_stock['c'],
        'inbound': total_inbound['c'],
        'outbound': total_outbound['c'],
    }


@bp.route('/')
def dashboard():
    """Stock overview: headline figures, low-stock alerts and best sellers."""
    low = query_all(
        """SELECT p.id AS product_id, p.name, p.unit,
                  i.current_quantity, i.safety_threshold,
                  (i.safety_threshold - i.current_quantity) AS shortfall
           FROM inventory i
           JOIN product p ON p.id = i.product_id
           WHERE p.is_active = 1 AND i.current_quantity < i.safety_threshold
           ORDER BY shortfall DESC""")
    best = query_all(
        """SELECT p.id AS product_id, p.name, p.unit,
                  SUM(o.quantity) AS total_outbound,
                  SUM(o.quantity * o.unit_price) AS total_amount
           FROM outbound_record o
           JOIN product p ON p.id = o.product_id
           GROUP BY p.id, p.name, p.unit
           ORDER BY total_outbound DESC LIMIT 10""")
    return render_template('dashboard.html', stats=_stats(), low=low, best=best)


@bp.route('/products')
def products_page():
    """Commodity list with optional name search."""
    name = (request.args.get('name') or '').strip()
    sql = ("""SELECT p.id, p.name, p.specification, p.unit,
                     p.purchase_price, p.selling_price,
                     s.name AS supplier_name,
                     COALESCE(i.current_quantity, 0) AS current_quantity,
                     COALESCE(i.safety_threshold, 0) AS safety_threshold,
                     CASE WHEN COALESCE(i.current_quantity, 0) < COALESCE(i.safety_threshold, 0)
                          THEN 1 ELSE 0 END AS below_threshold
              FROM product p
              LEFT JOIN supplier  s ON p.supplier_id = s.id
              LEFT JOIN inventory i ON p.id = i.product_id
              WHERE p.is_active = 1""")
    params: tuple = ()
    if name:
        sql += ' AND p.name LIKE %s'
        params = (f'%{name}%',)
    sql += ' ORDER BY p.id'
    suppliers = query_all('SELECT id, name FROM supplier ORDER BY id')
    return render_template('products.html', items=query_all(sql, params),
                           suppliers=suppliers, keyword=name)


@bp.route('/products/new')
def product_new():
    """Commodity creation form."""
    suppliers = query_all('SELECT id, name FROM supplier ORDER BY id')
    return render_template('product_form.html', product=None, suppliers=suppliers)


@bp.route('/products/<int:product_id>')
def product_detail(product_id: int):
    """Commodity detail page with its complete movement history."""
    row = query_one(
        """SELECT p.id, p.name, p.specification, p.unit,
                  p.purchase_price, p.selling_price, p.created_at,
                  s.name AS supplier_name,
                  COALESCE(i.current_quantity, 0) AS current_quantity,
                  COALESCE(i.safety_threshold, 0) AS safety_threshold
           FROM product p
           LEFT JOIN supplier  s ON p.supplier_id = s.id
           LEFT JOIN inventory i ON p.id = i.product_id
           WHERE p.id = %s""",
        (product_id,))
    if not row:
        return render_template('404.html', message='Commodity not found'), 404

    movements = query_all(
        """SELECT 'IN'  AS kind, inbound_date  AS date, quantity, unit_price, operator,
                  NULL AS party
           FROM inbound_record WHERE product_id = %s
           UNION ALL
           SELECT 'OUT' AS kind, outbound_date AS date, quantity, unit_price, operator,
                  NULL AS party
           FROM outbound_record WHERE product_id = %s
           ORDER BY date DESC, kind DESC LIMIT 30""",
        (product_id, product_id))
    return render_template('product_detail.html', product=row, movements=movements)


@bp.route('/products/<int:product_id>/edit')
def product_edit(product_id: int):
    """Commodity edit form."""
    row = query_one(
        """SELECT p.*, COALESCE(i.safety_threshold, 0) AS safety_threshold
           FROM product p
           LEFT JOIN inventory i ON p.id = i.product_id
           WHERE p.id = %s""",
        (product_id,))
    if not row:
        return render_template('404.html', message='Commodity not found'), 404
    suppliers = query_all('SELECT id, name FROM supplier ORDER BY id')
    return render_template('product_form.html', product=row, suppliers=suppliers)


@bp.route('/inbound')
def inbound_page():
    """Inbound history plus the form used to register a new receipt."""
    records = query_all(
        """SELECT r.id, p.name AS product_name, p.unit, s.name AS supplier_name,
                  r.quantity, r.unit_price, r.inbound_date, r.operator
           FROM inbound_record r
           JOIN product p ON p.id = r.product_id
           LEFT JOIN supplier s ON s.id = r.supplier_id
           ORDER BY r.inbound_date DESC, r.id DESC LIMIT 100""")
    products = query_all(
        'SELECT id, name, unit FROM product WHERE is_active = 1 ORDER BY id')
    suppliers = query_all('SELECT id, name FROM supplier ORDER BY id')
    return render_template('movements.html', mode='inbound', records=records,
                           products=products, parties=suppliers)


@bp.route('/outbound')
def outbound_page():
    """Outbound history plus the form used to register a new sale."""
    records = query_all(
        """SELECT r.id, p.name AS product_name, p.unit, c.name AS customer_name,
                  r.quantity, r.unit_price, r.outbound_date, r.operator
           FROM outbound_record r
           JOIN product p ON p.id = r.product_id
           LEFT JOIN customer c ON c.id = r.customer_id
           ORDER BY r.outbound_date DESC, r.id DESC LIMIT 100""")
    products = query_all(
        """SELECT p.id, p.name, p.unit, COALESCE(i.current_quantity, 0) AS current_quantity
           FROM product p
           LEFT JOIN inventory i ON p.id = i.product_id
           WHERE p.is_active = 1 ORDER BY p.id""")
    customers = query_all('SELECT id, name FROM customer ORDER BY id')
    return render_template('movements.html', mode='outbound', records=records,
                           products=products, parties=customers)


@bp.route('/technology')
def technology():
    """Show the software languages, frameworks and database used by the system."""
    from app.utils.db import active_db_type
    stack = [
        ('Programming language', 'Python 3', 'Back-end logic, REST API, automated tests'),
        ('Web framework', 'Flask 3.x', 'Blueprints, routing, templates, signed sessions'),
        ('Database driver', 'PyMySQL 1.x', 'Parameterised SQL against MySQL'),
        ('Database', 'MySQL 8.0', 'Six business tables plus account and document tables'),
        ('Fallback database', 'SQLite 3', 'Zero-install demonstration mode'),
        ('Front end', 'HTML5 / CSS3 / JavaScript', 'Responsive pages and the online file reader'),
        ('Testing', 'unittest', 'Integration and feature tests'),
        ('Diagrams', 'Draw.io', 'ER diagram and three-tier architecture diagram'),
        ('Version control', 'Git / GitHub', 'Commit history and the v1.0.0 tag'),
    ]
    return render_template('technology.html', stack=stack,
                           backend=active_db_type())
