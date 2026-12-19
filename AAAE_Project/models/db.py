import sqlite3
from flask import current_app, g


def get_db():
    # One database connection per request
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db


def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript('''
        CREATE TABLE IF NOT EXISTS user (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            google_id TEXT NOT NULL,
            email TEXT NOT NULL,
            display_name TEXT,
            role TEXT NOT NULL CHECK (role IN ('teacher', 'student')),
            UNIQUE (email, role)
        );

        CREATE TABLE IF NOT EXISTS class_cell (
            cell_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            cell_name TEXT NOT NULL,
            class_code TEXT NOT NULL UNIQUE,
            qr_code TEXT,
            banner_color TEXT NOT NULL DEFAULT '#cfe2ff',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES user(user_id)
        );
    ''')
    db.commit()
    print('Database initialized successfully')