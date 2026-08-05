"""Outbound-movement endpoints.

Registering an outbound movement decreases the current stock and appends an
immutable record.  When the requested quantity exceeds the available stock the
request is rejected with HTTP 409 so that stock can never become negative.
"""

from __future__ import annotations

from datetime import date

from flask import Blueprint, jsonify, request

from app.utils.db import cursor_execute, get_connection, query_all, query_one

from config import DEFAULT_OPERATOR

bp = Blueprint('outbound', __name__, url_prefix='/api')


def _bad(message: str, status: int = 400):
    """Return a consistent JSON error envelope."""
    return jsonify({'error': message}), status


@bp.route('/outbound', methods=['GET'])
def list_outbound():
    """Return outbound records, newest first, optionally limited to one product."""
    product_id = request.args.get('product_id')
    sql = ("""SELECT r.id, r.product_id, p.name AS product_name, p.unit,
                     r.customer_id, c.name AS customer_name,
                     r.quantity, r.unit_price, r.outbound_date, r.operator
              FROM outbound_record r
              JOIN product p ON p.id = r.product_id
              LEFT JOIN customer c ON c.id = r.customer_id""")
    params: tuple = ()
    if product_id:
        sql += ' WHERE r.product_id = %s'
        params = (int(product_id),)
    sql += ' ORDER BY r.outbound_date DESC, r.id DESC LIMIT 200'
    return jsonify({'items': query_all(sql, params)})


@bp.route('/outbound', methods=['POST'])
def create_outbound():
    """Register goods sold to a customer and decrease the stock."""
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

    product = query_one('SELECT id, selling_price FROM product WHERE id = %s AND is_active = 1',
                        (product_id,))
    if not product:
        return _bad('product not found', 404)

    stock_row = query_one('SELECT current_quantity FROM inventory WHERE product_id = %s',
                          (product_id,))
    current = int((stock_row or {}).get('current_quantity') or 0)
    if current < quantity:
        return _bad(f'insufficient stock: {current} available, {quantity} requested', 409)

    customer_id = data.get('customer_id') or None
    unit_price = data.get('unit_price')
    try:
        unit_price = float(unit_price) if unit_price not in (None, '') \
            else float(product['selling_price'] or 0)
    except (TypeError, ValueError):
        return _bad('unit_price must be numeric', 400)

    outbound_date = str(data.get('outbound_date') or date.today().isoformat())
    operator = str(data.get('operator') or DEFAULT_OPERATOR)

    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cursor_execute(
                cur,
                'INSERT INTO outbound_record '
                '(product_id, customer_id, quantity, unit_price, outbound_date, operator) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                (product_id, customer_id, quantity, unit_price, outbound_date, operator),
            )
            record_id = cur.lastrowid
            cursor_execute(
                cur,
                'UPDATE inventory SET current_quantity = current_quantity - %s '
                'WHERE product_id = %s',
                (quantity, product_id),
            )
            conn.commit()
    except Exception as exc:
        return _bad(f'could not register outbound movement: {exc}', 400)

    updated = query_one('SELECT current_quantity FROM inventory WHERE product_id = %s',
                        (product_id,))
    return jsonify({'id': record_id, 'status': 'created',
                    'current_quantity': (updated or {}).get('current_quantity')}), 201
