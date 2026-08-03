"""Product master-data endpoints (Create / Read / Update / Delete)."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.utils.db import cursor_execute, execute, get_connection, query_all, query_one

bp = Blueprint('products', __name__, url_prefix='/api')

# Columns returned by every read operation.
_SELECT = """
    SELECT p.id, p.name, p.specification, p.unit,
           p.purchase_price, p.selling_price, p.is_active, p.created_at,
           s.name AS supplier_name,
           COALESCE(i.current_quantity, 0) AS current_quantity,
           COALESCE(i.safety_threshold, 0) AS safety_threshold
    FROM product p
    LEFT JOIN supplier  s ON p.supplier_id = s.id
    LEFT JOIN inventory i ON p.id = i.product_id
"""


def _bad(message: str, status: int = 400):
    """Return a consistent JSON error envelope."""
    return jsonify({'error': message}), status


def _as_float(value, default=0.0):
    """Coerce a value to float, falling back to ``default`` when impossible."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------
@bp.route('/products', methods=['GET'])
def list_products():
    """Return every active product, optionally filtered by name or supplier."""
    name = (request.args.get('name') or '').strip()
    supplier_id = request.args.get('supplier_id')
    page = max(int(request.args.get('page', 1) or 1), 1)
    per_page = min(max(int(request.args.get('per_page', 20) or 20), 1), 200)

    where, params = ['p.is_active = 1'], []
    if name:
        where.append('p.name LIKE %s')
        params.append(f'%{name}%')
    if supplier_id:
        where.append('p.supplier_id = %s')
        params.append(int(supplier_id))

    sql = (_SELECT + ' WHERE ' + ' AND '.join(where) +
           ' ORDER BY p.id LIMIT %s OFFSET %s')
    params.extend([per_page, (page - 1) * per_page])

    rows = query_all(sql, tuple(params))
    return jsonify({'items': rows, 'page': page, 'per_page': per_page,
                    'total': len(rows)})


@bp.route('/products/<int:product_id>', methods=['GET'])
def get_product(product_id: int):
    """Return a single product together with its recent movements."""
    row = query_one(_SELECT + ' WHERE p.id = %s', (product_id,))
    if not row:
        return _bad('product not found', 404)

    movements = query_all(
        """SELECT 'IN'  AS kind, inbound_date  AS date, quantity, unit_price, operator
           FROM inbound_record  WHERE product_id = %s
           UNION ALL
           SELECT 'OUT' AS kind, outbound_date AS date, quantity, unit_price, operator
           FROM outbound_record WHERE product_id = %s
           ORDER BY date DESC LIMIT 20""",
        (product_id, product_id),
    )
    row['movements'] = movements
    return jsonify(row)


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------
@bp.route('/products', methods=['POST'])
def create_product():
    """Create a product and its accompanying inventory row in one transaction."""
    data = request.get_json(silent=True) or request.form or {}

    required = ['name', 'specification', 'unit', 'purchase_price']
    for field in required:
        if not data.get(field):
            return _bad(f'{field} is required', 400)

    name = str(data['name']).strip()
    specification = str(data.get('specification', '')).strip()
    unit = str(data.get('unit', 'piece')).strip()
    purchase_price = _as_float(data.get('purchase_price'))
    selling_price = _as_float(data.get('selling_price'), purchase_price)
    supplier_id = data.get('supplier_id') or None
    safety_threshold = int(data.get('safety_threshold') or 0)

    if purchase_price < 0 or selling_price < 0:
        return _bad('prices must not be negative', 400)

    try:
        with get_connection() as conn:
            cur = conn.cursor()
            cursor_execute(
                cur,
                'INSERT INTO product '
                '(name, specification, unit, purchase_price, selling_price, supplier_id) '
                'VALUES (%s, %s, %s, %s, %s, %s)',
                (name, specification, unit, purchase_price, selling_price, supplier_id),
            )
            product_id = cur.lastrowid
            cursor_execute(
                cur,
                'INSERT INTO inventory (product_id, current_quantity, safety_threshold) '
                'VALUES (%s, 0, %s)',
                (product_id, safety_threshold),
            )
            conn.commit()
    except Exception as exc:  # FK violation, duplicate ... surfaced as 400
        return _bad(f'could not create product: {exc}', 400)

    return jsonify({'id': product_id, 'status': 'created'}), 201


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------
@bp.route('/products/<int:product_id>', methods=['PUT'])
def update_product(product_id: int):
    """Update the master data of an existing product (history is preserved)."""
    data = request.get_json(silent=True) or request.form or {}
    row = query_one('SELECT id FROM product WHERE id = %s', (product_id,))
    if not row:
        return _bad('product not found', 404)

    fields, params = [], []
    mapping = {
        'name': str,
        'specification': str,
        'unit': str,
    }
    for key, _ in mapping.items():
        if key in data and data[key] is not None:
            fields.append(f'{key} = %s')
            params.append(str(data[key]).strip())

    if 'purchase_price' in data and data['purchase_price'] is not None:
        fields.append('purchase_price = %s')
        params.append(_as_float(data['purchase_price']))
    if 'selling_price' in data and data['selling_price'] is not None:
        fields.append('selling_price = %s')
        params.append(_as_float(data['selling_price']))
    if 'supplier_id' in data:
        fields.append('supplier_id = %s')
        params.append(data['supplier_id'] or None)

    if not fields:
        return _bad('no updatable field supplied', 400)

    params.append(product_id)
    execute(f'UPDATE product SET {", ".join(fields)} WHERE id = %s', tuple(params))

    # The safety threshold lives on the inventory row.
    if 'safety_threshold' in data:
        execute(
            'UPDATE inventory SET safety_threshold = %s WHERE product_id = %s',
            (int(data['safety_threshold'] or 0), product_id),
        )

    return jsonify({'id': product_id, 'status': 'updated'})


# ---------------------------------------------------------------------------
# Delete (soft)
# ---------------------------------------------------------------------------
@bp.route('/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id: int):
    """Soft-delete a product so that every historical movement stays intact."""
    row = query_one('SELECT id FROM product WHERE id = %s', (product_id,))
    if not row:
        return _bad('product not found', 404)

    execute('UPDATE product SET is_active = 0 WHERE id = %s', (product_id,))
    return jsonify({'id': product_id, 'status': 'deleted', 'mode': 'soft'})


# ---------------------------------------------------------------------------
# Reference data used by the HTML forms
# ---------------------------------------------------------------------------
@bp.route('/suppliers', methods=['GET'])
def list_suppliers():
    """Return every supplier (used to populate the product form)."""
    return jsonify(query_all('SELECT id, name FROM supplier ORDER BY id'))
