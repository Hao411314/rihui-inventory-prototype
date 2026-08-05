"""Inbound-movement endpoints.

Registering an inbound movement increases the current stock and appends an
immutable record, both inside a single transaction.
"""

from __future__ import annotations

from datetime import date

from flask import Blueprint, jsonify, request

from app.utils.db import cursor_execute, get_connection, query_all, query_one

from config import DEFAULT_OPERATOR

bp = Blueprint('inbound', __name__, url_prefix='/api')


def _bad(message: str, status: int = 400):
    """Return a consistent JSON error envelope."""
    return jsonify({'error': message}), status


@bp.route('/inbound', methods=['GET'])
def list_inbound():
    """Return inbound records, newest first, optionally limited to one product."""
    product_id = request.args.get('product_id')
    sql = ("""SELECT r.id, r.product_id, p.name AS product_name, p.unit,
                     r.supplier_id, s.name AS supplier_name,
                     r.quantity, r.unit_price, r.inbound_date, r.operator
              FROM inbound_record r
              JOIN product p ON p.id = r.product_id
              LEFT JOIN supplier s ON s.id = r.supplier_id""")
    params: tuple = ()
    if product_id:
        sql += ' WHERE r.product_id = %s'
        params = (int(product_id),)
    sql += ' ORDER BY r.inbound_date DESC, r.id DESC LIMIT 200'
    return jsonify({'items': query_all(sql, params)})


@bp.route('/inbound', methods=['POST'])
def create_inbound():
    """Register goods received from a supplier and increase the stock."""
    data = request.get_json(silent=True) or request.form or {}

    product_id = data.get('product_id')
    quantity = data.get('quantity')
    if not product_id:
        return _bad('product_id is required', 400)
    try:
        product_id = int(product_id)
        quantity = int(quantity)
    except (TypeError, ValueError):
        return _bad('product_id and quantity must be integers', 400)
    if quantity <= 0:
        return _bad('quantity must be greater than zero', 400)

    product = query_one('SELECT id, purchase_price FROM product WHERE id = %s AND is_active = 1',
                        (product_id,))
    if not product:
        return _bad('product not found', 404)

    supplier_id = data.get('supplier_id') or None
    unit_price = data.get('unit_price')
    try:
        unit_price = float(unit_price) if unit_price not in (None, '') \
            else float(product['purchase_price'] or 0)
    except (TypeError, ValueError):
        return _bad('unit_price must be numeric', 400)

    inbound_date = str(data.get('inbound_date') or date.today().isoformat())
    operator = str(data.get('operator') or DEFAULT_OPERATOR)

    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cursor_execute(
                cur,
                'INSERT INTO inbound_record '
                '(product_id, supplier_id, quantity, unit_price, inbound_date, operator) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                (product_id, supplier_id, quantity, unit_price, inbound_date, operator),
            )
            record_id = cur.lastrowid

            # Upsert the stock row without backend-specific SQL.
            cursor_execute(cur, 'SELECT product_id FROM inventory WHERE product_id = %s',
                           (product_id,))
            if cur.fetchone():
                cursor_execute(
                    cur,
                    'UPDATE inventory SET current_quantity = current_quantity + %s '
                    'WHERE product_id = %s',
                    (quantity, product_id),
                )
            else:
                cursor_execute(
                    cur,
                    'INSERT INTO inventory (product_id, current_quantity) VALUES (%s, %s)',
                    (product_id, quantity),
                )
            conn.commit()
    except Exception as exc:
        return _bad(f'could not register inbound movement: {exc}', 400)

    updated = query_one('SELECT current_quantity FROM inventory WHERE product_id = %s',
                        (product_id,))
    return jsonify({'id': record_id, 'status': 'created',
                    'current_quantity': (updated or {}).get('current_quantity')}), 201
