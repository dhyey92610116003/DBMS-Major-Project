import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'salon-mgmt-super-secret-key-2026-lux'
    DATABASE = os.path.join(BASE_DIR, 'salon.db')
    DEBUG = True
    SALON_NAME = 'Luxe Aura Salon & Spa'
    DEFAULT_CURRENCY = '₹'
    DEFAULT_TAX_RATE = 18.0
