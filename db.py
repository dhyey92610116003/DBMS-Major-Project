import sqlite3
import os
from flask import g, current_app
from config import Config

def get_db():
    """Opens a new database connection if there is none yet for the current application context."""
    if 'db' not in g:
        db_path = current_app.config.get('DATABASE', Config.DATABASE)
        if (os.environ.get('VERCEL') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME')) and not os.path.exists(db_path):
            bundled_db = os.path.join(Config.BASE_DIR, 'salon.db')
            if os.path.exists(bundled_db):
                import shutil
                try:
                    shutil.copy2(bundled_db, db_path)
                except Exception:
                    pass
            else:
                init_db(db_path)
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        # Enable foreign key support in SQLite
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

def close_db(e=None):
    """Closes the database again at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db(db_path=None):
    """Initializes the database with schema.sql."""
    if db_path is None:
        db_path = Config.DATABASE
    
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

def query_db(query, args=(), one=False):
    """Convenience helper to query the database and return dictionary-like Row objects."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv

def execute_db(query, args=(), commit=True):
    """Convenience helper to execute an insert, update or delete command."""
    db = get_db()
    cur = db.execute(query, args)
    if commit:
        db.commit()
    last_id = cur.lastrowid
    row_count = cur.rowcount
    cur.close()
    return last_id if last_id else row_count

def get_setting(key, default=None):
    """Fetch setting value from salon_settings table."""
    row = query_db("SELECT setting_value FROM salon_settings WHERE setting_key = ?", (key,), one=True)
    return row['setting_value'] if row else default

def get_all_settings():
    """Fetch all salon settings as a key-value dictionary."""
    rows = query_db("SELECT setting_key, setting_value FROM salon_settings")
    settings = {}
    for r in rows:
        settings[r['setting_key']] = r['setting_value']
    return settings

def set_setting(key, value, description=None):
    """Create or update a salon setting."""
    existing = query_db("SELECT id FROM salon_settings WHERE setting_key = ?", (key,), one=True)
    if existing:
        execute_db(
            "UPDATE salon_settings SET setting_value = ?, updated_at = CURRENT_TIMESTAMP WHERE setting_key = ?",
            (value, key)
        )
    else:
        execute_db(
            "INSERT INTO salon_settings (setting_key, setting_value, description) VALUES (?, ?, ?)",
            (key, value, description or '')
        )
