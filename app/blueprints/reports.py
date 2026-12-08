"""Report centre: build and download inventory summary reports.

Two downloadable formats are produced from live database queries:
* a formatted HTML report (can be printed to PDF from the browser),
* a CSV workbook-friendly data export.
Both are generated on demand, so the figures always match the dashboard.
"""

from __future__ import annotations

import csv
import html
import io
from datetime import datetime

from flask import Blueprint, Response, render_template

from app.utils.db import active_db_type, query_all, query_one

bp = Blueprint('reports', __name__)


def _data() -> dict:
    stats = {
        'products': (query_one('SELECT COUNT(*) AS c FROM product WHERE is_active = 1') or {'c': 0})['c'],
        'stock': (query_one('SELECT COALESCE(SUM(current_quantity),0) AS c FROM inventory i '
                            'JOIN product p ON p.id=i.product_id WHERE p.is_active=1') or {'c': 0})['c'],
        'low': (query_one('SELECT COUNT(*) AS c FROM inventory i '
                          'JOIN product p ON p.id=i.product_id '
                          'WHERE p.is_active=1 AND i.current_quantity<i.safety_threshold') or {'c': 0})['c'],
        'inbound': (query_one('SELECT COUNT(*) AS c FROM inbound_record') or {'c': 0})['c'],
        'outbound': (query_one('SELECT COUNT(*) AS c FROM outbound_record') or {'c': 0})['c'],
    }
    low = query_all(
        'SELECT p.name, i.current_quantity, i.safety_threshold '
        'FROM inventory i JOIN product p ON p.id = i.product_id '
        'WHERE p.is_active = 1 AND i.current_quantity < i.safety_threshold '
        'ORDER BY (i.safety_threshold - i.current_quantity) DESC')
    best = query_all(
        'SELECT p.name, SUM(o.quantity) AS total_outbound, '
        'SUM(o.quantity * o.unit_price) AS total_amount '
        'FROM outbound_record o JOIN product p ON p.id = o.product_id '
        'GROUP BY p.id, p.name ORDER BY total_outbound DESC LIMIT 10')
    products = query_all(
        'SELECT p.name, p.specification, p.unit, '
        'COALESCE(i.current_quantity,0) AS current_quantity, '
        'COALESCE(i.safety_threshold,0) AS safety_threshold '
        'FROM product p LEFT JOIN inventory i ON p.id = i.product_id '
        'WHERE p.is_active = 1 ORDER BY p.id')
    return {'stats': stats, 'low': low, 'best': best, 'products': products,
            'generated': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'backend': active_db_type()}


@bp.route('/reports')
def index():
    """Show the available report downloads."""
    return render_template('reports.html', data=_data())


@bp.route('/reports/download/inventory-summary.html')
def download_html_report():
    """Download a formatted, self-contained HTML inventory report."""
    d = _data()
    s = d['stats']
    e = html.escape

    def table(headers, rows):
        head = ''.join(f'<th>{e(str(h))}</th>' for h in headers)
        body = ''.join('<tr>' + ''.join(f'<td>{e(str(c))}</td>' for c in row) + '</tr>'
                       for row in rows)
        return f'<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'

    low_tbl = table(['Product', 'Current stock', 'Safety threshold', 'Shortfall'],
                    [(r['name'], r['current_quantity'], r['safety_threshold'],
                      r['safety_threshold'] - r['current_quantity']) for r in d['low']])
    best_tbl = table(['Product', 'Outbound quantity', 'Outbound amount'],
                      [(r['name'], r['total_outbound'], r['total_amount']) for r in d['best']])
    stock_tbl = table(['Product', 'Specification', 'Unit', 'Current stock', 'Safety threshold'],
                       [(r['name'], r['specification'] or '', r['unit'],
                         r['current_quantity'], r['safety_threshold']) for r in d['products']])

    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Rihui Inventory - Inventory Summary Report</title>
<style>
 body {{ font-family: "Times New Roman", serif; margin: 40px; color: #1a1a1a; }}
 h1 {{ font-size: 22pt; }} h2 {{ font-size: 15pt; margin-top: 28px; }}
 table {{ border-collapse: collapse; width: 100%; margin: 10px 0 20px 0; }}
 th, td {{ border: 1px solid #888; padding: 6px 9px; font-size: 11pt; text-align: left; }}
 th {{ background: #eef3fa; }}
 .meta {{ color: #555; font-size: 10.5pt; }}
</style></head><body>
<h1>Inventory Summary Report</h1>
<p class="meta">Sanhe City Rihui Trading Co., Ltd. &middot; Generated: {e(d['generated'])}
 &middot; Database: {e(d['backend'])} &middot; Rihui Inventory prototype</p>
<h2>1. Headline figures</h2>
<table><tbody>
<tr><th>Active products</th><td>{s['products']}</td></tr>
<tr><th>Total stock</th><td>{s['stock']}</td></tr>
<tr><th>Below safety threshold</th><td>{s['low']}</td></tr>
<tr><th>Inbound records</th><td>{s['inbound']}</td></tr>
<tr><th>Outbound records</th><td>{s['outbound']}</td></tr>
</tbody></table>
<h2>2. Stock alerts</h2>{low_tbl}
<h2>3. Best sellers (top 10)</h2>{best_tbl}
<h2>4. Current stock by product</h2>{stock_tbl}
<h2>5. Technology stack</h2>
<p>Programming language: Python 3 &middot; Web framework: Flask &middot;
Database driver: PyMySQL &middot; Database: MySQL 8.0 (SQLite fallback) &middot;
Front end: HTML5, CSS3, JavaScript &middot; Testing: unittest &middot;
Diagrams: Draw.io &middot; Version control: Git / GitHub.</p>
</body></html>"""

    return Response(document, mimetype='text/html; charset=utf-8', headers={
        'Content-Disposition': 'attachment; filename=inventory-summary-report.html'})


@bp.route('/reports/download/inventory-summary.csv')
def download_csv_report():
    """Download the current stock table as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['Product', 'Specification', 'Unit', 'Current stock', 'Safety threshold'])
    for r in _data()['products']:
        writer.writerow([r['name'], r['specification'] or '', r['unit'],
                         r['current_quantity'], r['safety_threshold']])
    return Response('\ufeff' + buf.getvalue(),
                    mimetype='text/csv; charset=utf-8', headers={
                        'Content-Disposition': 'attachment; filename=inventory-summary.csv'})
