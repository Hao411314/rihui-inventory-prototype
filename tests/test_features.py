"""Feature tests for the modules added for the defense: authentication,
document library, report downloads and the technology-stack page.

Run with::

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

os.environ['RIHUI_DB_TYPE'] = 'sqlite'
import config  # noqa: E402
_TMP_DB = os.path.join(tempfile.mkdtemp(prefix='rihui-feature-test-'), 'test.db')
config.SQLITE_PATH = _TMP_DB

import app.utils.db as db  # noqa: E402
db.SQLITE_PATH = _TMP_DB

from app import create_app  # noqa: E402


class FeatureTestCase(unittest.TestCase):
    """Checks for the login, document and report features."""

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = cls.app.test_client()

    def test_01_pages_require_login(self):
        resp = self.client.get('/products')
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login', resp.headers['Location'])
        api = self.client.get('/api/products')
        self.assertEqual(api.status_code, 401)

    def test_02_health_probe_is_public(self):
        resp = self.client.get('/api/health')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json()['status'], 'ok')

    def test_03_login_with_demo_account(self):
        resp = self.client.post('/login', data={
            'username': 'admin', 'password': 'admin123'})
        self.assertEqual(resp.status_code, 302)

    def test_04_new_pages_are_reachable(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'admin'
        for path in ('/', '/documents', '/reports', '/technology'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_05_upload_read_and_download(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'admin'
        payload = {
            'file': (io.BytesIO(b'Rihui inventory weekly report\nLine two'),
                     'weekly.txt'),
            'description': 'Weekly inventory report',
        }
        resp = self.client.post('/documents/upload', data=payload,
                                content_type='multipart/form-data',
                                follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

        docs = db.query_all('SELECT id FROM document ORDER BY id')
        self.assertTrue(docs)
        doc_id = docs[-1]['id']
        self.assertEqual(self.client.get(f'/documents/{doc_id}/view').status_code, 200)
        download = self.client.get(f'/documents/{doc_id}/download')
        self.assertEqual(download.status_code, 200)
        self.assertIn(b'weekly report', download.data)

    def test_06_report_downloads(self):
        with self.client.session_transaction() as sess:
            sess['user_id'] = 1
            sess['username'] = 'admin'
        html_report = self.client.get('/reports/download/inventory-summary.html')
        self.assertEqual(html_report.status_code, 200)
        self.assertIn(b'Inventory Summary Report', html_report.data)
        csv_report = self.client.get('/reports/download/inventory-summary.csv')
        self.assertEqual(csv_report.status_code, 200)
        self.assertIn(b'Product', csv_report.data)


if __name__ == '__main__':
    unittest.main(verbosity=2)
