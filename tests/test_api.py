"""Integration tests for the Rihui Inventory REST API.

The suite exercises the same eight scenarios that are documented in Table 3.2
of the internship report.  Tests run against a throw-away SQLite database so
that the development data is never modified.

Run with::

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# Force the zero-install back-end onto a temporary file before importing the app.
os.environ['RIHUI_DB_TYPE'] = 'sqlite'
import config  # noqa: E402
_TMP_DB = os.path.join(tempfile.mkdtemp(prefix='rihui-test-'), 'test.db')
config.SQLITE_PATH = _TMP_DB

import app.utils.db as db  # noqa: E402
db.SQLITE_PATH = _TMP_DB

from app import create_app  # noqa: E402


class InventoryApiTestCase(unittest.TestCase):
    """End-to-end checks of every CRUD endpoint and business rule."""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()
        # Every route is now session-protected, so simulate a signed-in user.
        with cls.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'admin'
            sess['role'] = 'admin'

    # ------------------------------------------------------------------
    # IT-01 / IT-02 : product creation and validation
    # ------------------------------------------------------------------
    def test_it01_create_product_with_valid_data(self):
        resp = self.client.post('/api/products', json={
            'name': 'Test Commodity Alpha',
            'specification': 'test-spec',
            'unit': 'piece',
            'purchase_price': 12.5,
            'selling_price': 19.9,
            'safety_threshold': 5,
        })
        self.assertEqual(resp.status_code, 201)
        body = resp.get_json()
        self.assertIn('id', body)
        self.assertEqual(body['status'], 'created')

    def test_it02_create_product_without_name(self):
        resp = self.client.post('/api/products', json={
            'specification': 'no-name', 'unit': 'piece', 'purchase_price': 1.0})
        self.assertEqual(resp.status_code, 400)
        self.assertIn('error', resp.get_json())

    # ------------------------------------------------------------------
    # IT-03 / IT-04 : movement validation
    # ------------------------------------------------------------------
    def test_it03_inbound_for_unknown_product(self):
        resp = self.client.post('/api/inbound', json={
            'product_id': 999999, 'quantity': 5})
        self.assertEqual(resp.status_code, 404)

    def test_it04_outbound_exceeding_stock(self):
        resp = self.client.post('/api/outbound', json={
            'product_id': 1, 'quantity': 999999})
        self.assertEqual(resp.status_code, 409)
        self.assertIn('insufficient stock', resp.get_json()['error'])

    # ------------------------------------------------------------------
    # IT-05 : search
    # ------------------------------------------------------------------
    def test_it05_search_product_by_name(self):
        self.client.post('/api/products', json={
            'name': 'Zebra Marker Pen', 'specification': 'x', 'unit': 'piece',
            'purchase_price': 2.0})
        resp = self.client.get('/api/products?name=Zebra')
        self.assertEqual(resp.status_code, 200)
        items = resp.get_json()['items']
        self.assertTrue(any('Zebra' in item['name'] for item in items))

    # ------------------------------------------------------------------
    # IT-06 : reports
    # ------------------------------------------------------------------
    def test_it06_best_sellers_report(self):
        resp = self.client.get('/api/reports/best-sellers')
        self.assertEqual(resp.status_code, 200)
        items = resp.get_json()['items']
        self.assertTrue(len(items) > 0)
        # The list must be sorted by descending outbound quantity.
        totals = [item['total_outbound'] for item in items]
        self.assertEqual(totals, sorted(totals, reverse=True))

    # ------------------------------------------------------------------
    # IT-07 : soft delete keeps history
    # ------------------------------------------------------------------
    def test_it07_soft_delete_preserves_history(self):
        created = self.client.post('/api/products', json={
            'name': 'Discontinued Item Beta', 'specification': 'y', 'unit': 'box',
            'purchase_price': 3.0}).get_json()
        pid = created['id']

        self.client.post('/api/inbound', json={'product_id': pid, 'quantity': 10})

        resp = self.client.delete(f'/api/products/{pid}')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()['mode'], 'soft')

        # The commodity disappears from the active list ...
        listed = self.client.get('/api/products').get_json()['items']
        self.assertFalse(any(item['id'] == pid for item in listed))
        # ... but its movement history is still retrievable.
        detail = self.client.get(f'/api/products/{pid}')
        self.assertEqual(detail.status_code, 200)
        self.assertTrue(len(detail.get_json().get('movements', [])) >= 1)

    # ------------------------------------------------------------------
    # IT-08 : stock arithmetic
    # ------------------------------------------------------------------
    def test_it08_stock_arithmetic_is_consistent(self):
        created = self.client.post('/api/products', json={
            'name': 'Arithmetic Check Item', 'specification': 'z', 'unit': 'piece',
            'purchase_price': 1.0, 'selling_price': 2.0}).get_json()
        pid = created['id']

        self.client.post('/api/inbound', json={'product_id': pid, 'quantity': 100})
        self.client.post('/api/outbound', json={'product_id': pid, 'quantity': 30})

        stock = self.client.get(f'/api/inventory/{pid}').get_json()
        self.assertEqual(stock['current_quantity'], 70)

    # ------------------------------------------------------------------
    # Extra: health check must report the active back-end
    # ------------------------------------------------------------------
    def test_health_endpoint(self):
        resp = self.client.get('/api/health')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()['status'], 'ok')


if __name__ == '__main__':
    unittest.main(verbosity=2)
