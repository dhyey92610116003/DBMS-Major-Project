import os
import datetime

import shutil
import tempfile

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

def get_database_path():
    """Returns database path, copying bundled DB to writable temp dir in serverless environments."""
    if os.environ.get('VERCEL') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
        tmp_db = os.path.join(tempfile.gettempdir(), 'salon.db')
        if not os.path.exists(tmp_db):
            bundled_db = os.path.join(BASE_DIR, 'salon.db')
            if os.path.exists(bundled_db):
                try:
                    shutil.copy2(bundled_db, tmp_db)
                except Exception:
                    pass
        return tmp_db
    return os.path.join(BASE_DIR, 'salon.db')

class Config:
    BASE_DIR = BASE_DIR
    # Security: Use environment secret key if set, or a consistent fallback for local dev
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'salon-mgmt-super-secret-key-2026-lux'
    DATABASE = get_database_path()
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() in ('true', '1')
    SALON_NAME = 'Royal Elegance Hair & Beauty'
    DEFAULT_CURRENCY = '₹'
    DEFAULT_TAX_RATE = 18.0

    # Cookie & Session Hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = datetime.timedelta(hours=8)

    # Denial of Service Protection: Limit uploads to 5MB max
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

