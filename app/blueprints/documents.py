"""Document library: upload a file, read it online and download it again.

Files are stored on disk under ``uploads/`` (git-ignored) while their searchable
metadata lives in the ``document`` table, so the feature uses the same MySQL /
SQLite data layer as the rest of the prototype.
"""

from __future__ import annotations

import os
import uuid

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, send_file, session, url_for)
from werkzeug.utils import secure_filename

from app.utils.db import execute, query_all, query_one

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')

ALLOWED_EXTENSIONS = {
    'pdf', 'png', 'jpg', 'jpeg', 'gif', 'bmp',
    'txt', 'md', 'csv', 'log', 'html', 'htm',
    'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
}
TEXT_EXTENSIONS = {'txt', 'md', 'csv', 'log', 'html', 'htm'}
IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

bp = Blueprint('documents', __name__)


def _path_of(stored_name: str) -> str:
    return os.path.join(UPLOAD_DIR, stored_name)


def _extension(name: str) -> str:
    return name.rsplit('.', 1)[-1].lower() if '.' in name else ''


@bp.route('/documents')
def list_documents():
    """List every uploaded document, newest first."""
    docs = query_all('SELECT * FROM document ORDER BY id DESC')
    return render_template('documents.html', docs=docs)


@bp.route('/documents/upload', methods=['POST'])
def upload_document():
    """Validate and store an uploaded file plus its metadata."""
    uploaded = request.files.get('file')
    if uploaded is None or not uploaded.filename:
        flash('Please choose a file before uploading.', 'warning')
        return redirect(url_for('documents.list_documents'))

    original = secure_filename(uploaded.filename)
    ext = _extension(original)
    if ext not in ALLOWED_EXTENSIONS:
        flash('That file type is not allowed.', 'danger')
        return redirect(url_for('documents.list_documents'))

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    stored = f'{uuid.uuid4().hex[:12]}_{original}'
    destination = _path_of(stored)
    uploaded.save(destination)

    size = os.path.getsize(destination)
    if size > MAX_FILE_SIZE:
        os.remove(destination)
        flash('The file is larger than the 20 MB limit.', 'danger')
        return redirect(url_for('documents.list_documents'))

    execute(
        'INSERT INTO document '
        '(original_name, stored_name, file_size, mime_type, description, uploaded_by) '
        'VALUES (%s, %s, %s, %s, %s, %s)',
        (original, stored, size,
         uploaded.mimetype or 'application/octet-stream',
         (request.form.get('description') or '').strip(),
         session.get('username', 'unknown')),
    )
    flash('File uploaded successfully. You can now read it online.', 'success')
    return redirect(url_for('documents.list_documents'))


@bp.route('/documents/<int:doc_id>/view')
def view_document(doc_id: int):
    """Render an in-browser reader for PDF, image and text files."""
    doc = query_one('SELECT * FROM document WHERE id = %s', (doc_id,))
    if not doc or not os.path.exists(_path_of(doc['stored_name'])):
        abort(404)

    ext = _extension(doc['original_name'])
    text = None
    if ext in TEXT_EXTENSIONS:
        with open(_path_of(doc['stored_name']), 'r',
                  encoding='utf-8', errors='replace') as handle:
            text = handle.read(30000)
    return render_template('document_view.html', doc=doc, ext=ext,
                           text=text, image_exts=IMAGE_EXTENSIONS)


@bp.route('/documents/<int:doc_id>/raw')
def raw_document(doc_id: int):
    """Serve the file inline for the PDF/image reader."""
    doc = query_one('SELECT * FROM document WHERE id = %s', (doc_id,))
    if not doc or not os.path.exists(_path_of(doc['stored_name'])):
        abort(404)
    return send_file(_path_of(doc['stored_name']),
                      mimetype=doc['mime_type'] or 'application/octet-stream',
                      as_attachment=False)


@bp.route('/documents/<int:doc_id>/download')
def download_document(doc_id: int):
    """Download the original file as an attachment."""
    doc = query_one('SELECT * FROM document WHERE id = %s', (doc_id,))
    if not doc or not os.path.exists(_path_of(doc['stored_name'])):
        abort(404)
    return send_file(_path_of(doc['stored_name']), as_attachment=True,
                     download_name=doc['original_name'])


@bp.route('/documents/<int:doc_id>/delete', methods=['POST'])
def delete_document(doc_id: int):
    """Remove both the metadata row and the file on disk."""
    doc = query_one('SELECT * FROM document WHERE id = %s', (doc_id,))
    if doc:
        path = _path_of(doc['stored_name'])
        if os.path.exists(path):
            os.remove(path)
        execute('DELETE FROM document WHERE id = %s', (doc_id,))
        flash('Document deleted.', 'success')
    return redirect(url_for('documents.list_documents'))
