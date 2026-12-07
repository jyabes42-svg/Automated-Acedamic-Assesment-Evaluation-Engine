from functools import wraps
from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, current_app)
from authlib.integrations.flask_client import OAuth

from models.db import get_db

auth_bp = Blueprint('auth', __name__)
oauth = OAuth()


def setup_oauth(app):
    oauth.init_app(app)
    if app.config.get('GOOGLE_CLIENT_ID'):
        oauth.register(
            name='google',
            client_id=app.config['GOOGLE_CLIENT_ID'],
            client_secret=app.config['GOOGLE_CLIENT_SECRET'],
            server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
            client_kwargs={'scope': 'openid email profile'}
        )


def login_required(role=None):
    # Use as @login_required('teacher') or @login_required('student')
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login first.')
                return redirect(url_for('auth.role_select'))
            if role and session.get('role') != role:
                flash('You do not have access to that page.')
                return redirect(url_for('auth.role_select'))
            return view(*args, **kwargs)
        return wrapped
    return decorator


def finish_login(google_id, email, name, role):
    # Find the user or create a new one, then start the session
    db = get_db()
    email = email.lower()
    user = db.execute(
        'SELECT * FROM user WHERE email = ? AND role = ?', (email, role)
    ).fetchone()

    if user is None:
        cursor = db.execute(
            'INSERT INTO user (google_id, email, display_name, role) '
            'VALUES (?, ?, NULL, ?)',
            (google_id, email, role)
        )
        db.commit()
        user_id = cursor.lastrowid
        saved_name = None
    else:
        user_id = user['user_id']
        saved_name = user['display_name']

    session['user_id'] = user_id
    session['role'] = role
    session['email'] = email
    session['suggested_name'] = name

    # New users must set a display name first
    if saved_name is None or saved_name == '':
        return redirect(url_for('auth.display_name'))

    session['display_name'] = saved_name
    return redirect(url_for(role + '.home'))


@auth_bp.route('/')
def role_select():
    if 'user_id' in session:
        return redirect(url_for(session['role'] + '.home'))
    return render_template('auth/role_select.html')


@auth_bp.route('/login/<role>')
def login(role):
    if role not in ('teacher', 'student'):
        return redirect(url_for('auth.role_select'))
    session['chosen_role'] = role
    return render_template('auth/login.html', role=role)


@auth_bp.route('/auth/google')
def google_login():
    if 'chosen_role' not in session:
        return redirect(url_for('auth.role_select'))

    if not current_app.config.get('GOOGLE_CLIENT_ID'):
        flash('Google login is not set up. Please use the simple login below.')
        return redirect(url_for('auth.login', role=session['chosen_role']))

    redirect_uri = url_for('auth.google_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@auth_bp.route('/auth/callback')
def google_callback():
    role = session.get('chosen_role')
    if role is None:
        return redirect(url_for('auth.role_select'))

    try:
        token = oauth.google.authorize_access_token()
        info = token.get('userinfo')
        if not info:
            info = oauth.google.userinfo(token=token)
    except Exception:
        flash('Google login failed. Please try again or use the simple login.')
        return redirect(url_for('auth.login', role=role))

    return finish_login(info['sub'], info['email'], info.get('name', ''), role)


@auth_bp.route('/auth/fallback', methods=['POST'])
def fallback_login():
    role = session.get('chosen_role')
    if role is None:
        return redirect(url_for('auth.role_select'))

    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()

    if name == '' or '@' not in email:
        flash('Please enter your name and a valid email.')
        return redirect(url_for('auth.login', role=role))

    return finish_login('fallback-' + email, email, name, role)


@auth_bp.route('/auth/display-name', methods=['GET', 'POST'])
def display_name():
    if 'user_id' not in session:
        return redirect(url_for('auth.role_select'))

    if request.method == 'POST':
        name = request.form.get('display_name', '').strip()
        if name == '':
            flash('Display name cannot be empty.')
            return redirect(url_for('auth.display_name'))
        if len(name) > 50:
            flash('Display name must be 50 characters or less.')
            return redirect(url_for('auth.display_name'))

        db = get_db()
        db.execute('UPDATE user SET display_name = ? WHERE user_id = ?',
                   (name, session['user_id']))
        db.commit()
        session['display_name'] = name
        return redirect(url_for(session['role'] + '.home'))

    current_name = session.get('display_name') or session.get('suggested_name', '')
    return render_template('auth/display_name.html', current_name=current_name)


@auth_bp.route('/auth/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.role_select'))