"""Inventory endpoints: current stock, manual adjustment and reports."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.utils.db import execute, query_all, query_one

bp = Blueprint('inventory', __name__, url_prefix='/api')


def _bad(message: str, status: int = 400):
    """Return a consistent JSON error envelope."""
    return jsonify({'error': message}), status


@bp.route('/inventory', methods=['GET'])
def list_inventory():
    """Return the current stock of every active product."""
    rows = query_all(
        """SELECT p.id AS product_id, p.name, p.specification, p.unit,
                  i.current_quantity, i.safety_threshold, i.last_updated,
                  CASE WHEN i.current_quantity < i.safety_threshold
                       THEN 1 ELSE 0 END AS below_threshold
           FROM inventory i
           JOIN product p ON p.id = i.product_id
           WHERE p.is_active = 1
           ORDER BY p.id"""
    )
    return jsonify({'items': rows, 'total': len(rows)})


@bp.route('/inventory/<int:product_id>', methods=['GET'])
def get_inventory(product_id: int):
    """Return the stock row of a single product."""
    row = query_one(
        """SELECT i.product_id, p.name, i.current_quantity, i.safety_threshold
           FROM inventory i JOIN product p ON p.id = i.product_id
           WHERE i.product_id = %s""",
        (product_id,),
    )
    if not row:
        return _bad('inventory record not found', 404)
    return jsonify(row)


@bp.route('/inventory/<int:product_id>', methods=['PATCH'])
def adjust_inventory(product_id: int):
    """Adjust the stock manually (stock-taking correction or delta update).

    ``{"quantity": 80}`` sets an absolute value (physical count).
    ``{"adjust": -5}``  applies a relative delta.
    """
    data = request.get_json(silent=True) or request.form or {}
    product = query_one('SELECT id FROM product WHERE id = %s AND is_active = 1',
                        (product_id,))
    if not product:
        return _bad('product not found', 404)

    if 'quantity' in data and data['quantity'] is not None:
        try:
            target = int(data['quantity'])
        except (TypeError, ValueError):
            return _bad('quantity must be an integer', 400)
        if target < 0:
            return _bad('quantity must not be negative', 400)
        execute('UPDATE inventory SET current_quantity = %s WHERE product_id = %s',
                (target, product_id))
    elif 'adjust' in data and data['adjust'] is not None:
        try:
            delta = int(data['adjust'])
        except (TypeError, ValueError):
            return _bad('adjust must be an integer', 400)
        row = query_one('SELECT current_quantity FROM inventory WHERE product_id = %s',
                        (product_id,))
        if row and row['current_quantity'] + delta < 0:
            return _bad('insufficient stock for this adjustment', 409)
        execute(
            'UPDATE inventory SET current_quantity = current_quantity + %s '
            'WHERE product_id = %s',
            (delta, product_id),
        )
    else:
        return _bad('provide either "quantity" or "adjust"', 400)

    updated = query_one(
        'SELECT current_quantity, safety_threshold FROM inventory WHERE product_id = %s',
        (product_id,),
    )
    return jsonify({'product_id': product_id, 'status': 'updated', **(updated or {})})


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
@bp.route('/reports/low-stock', methods=['GET'])
def low_stock_report():
    """List every active product whose stock is below its safety threshold."""
    rows = query_all(
        """SELECT p.id AS product_id, p.name, p.unit,
                  i.current_quantity, i.safety_threshold,
                  (i.safety_threshold - i.current_quantity) AS shortfall
           FROM inventory i
           JOIN product p ON p.id = i.product_id
           WHERE p.is_active = 1 AND i.current_quantity < i.safety_threshold
           ORDER BY shortfall DESC"""
    )
    return jsonify({'items': rows, 'total': len(rows)})


@bp.route('/reports/best-sellers', methods=['GET'])
def best_sellers_report():
    """Return the top ten products by total outbound quantity."""
    limit = min(max(int(request.args.get('limit', 10) or 10), 1), 50)
    rows = query_all(
        """SELECT p.id AS product_id, p.name, p.unit,
                  SUM(o.quantity) AS total_outbound,
                  SUM(o.quantity * o.unit_price) AS total_amount
           FROM outbound_record o
           JOIN product p ON p.id = o.product_id
           GROUP BY p.id, p.name, p.unit
           ORDER BY total_outbound DESC
           LIMIT %s""",
        (limit,),
    )
    return jsonify({'items': rows, 'total': len(rows)})
