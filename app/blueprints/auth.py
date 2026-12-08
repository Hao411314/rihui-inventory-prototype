"""Authentication: login, logout and session-based access control.

Passwords are verified against salted Werkzeug hashes stored in ``app_user``.
Every page and every API endpoint except the health probe requires a session,
so the demonstration data cannot be modified by an anonymous visitor.
"""

from __future__ import annotations

from flask import (Blueprint, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash

from app.utils.db import query_one

bp = Blueprint('auth', __name__)


@bp.route('/login', methods=['GET', 'POST'])
def login():
    """Show the sign-in form and validate the submitted credentials."""
    error = None
    if request.method == 'POST':
        username = (request.form.get('username') or '').strip()
        password = request.form.get('password') or ''
        user = query_one(
            'SELECT id, username, password_hash, full_name, role '
            'FROM app_user WHERE username = %s AND is_active = 1',
            (username,),
        )
        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            target = request.args.get('next') or url_for('pages.dashboard')
            # Only allow local redirects, never an external URL.
            if not target.startswith('/'):
                target = url_for('pages.dashboard')
            return redirect(target)
        error = 'Invalid username or password. Please try again.'

    return render_template('login.html', error=error)


@bp.route('/logout')
def logout():
    """Clear the session and return to the sign-in page."""
    session.clear()
    return redirect(url_for('auth.login'))
