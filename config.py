import os
import datetime

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # Security: Use environment secret key if set, or a consistent fallback for local dev
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'salon-mgmt-super-secret-key-2026-lux'
    DATABASE = os.path.join(BASE_DIR, 'salon.db')
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() in ('true', '1')
    SALON_NAME = 'Luxe Aura Salon & Spa'
    DEFAULT_CURRENCY = '₹'
    DEFAULT_TAX_RATE = 18.0

    # Cookie & Session Hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = datetime.timedelta(hours=8)

    # Denial of Service Protection: Limit uploads to 5MB max
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

