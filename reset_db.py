import sqlite3
import os
from werkzeug.security import generate_password_hash
from config import Config
from db import init_db

def clear_all_data(db_path=None):
    """
    Clears all operational and sample data from the database.
    Resets tables, resets auto-increment IDs, and creates only:
    - Default admin user (admin / admin123)
    - Default receptionist user (reception / reception123)
    - Default salon settings
    """
    if db_path is None:
        db_path = Config.DATABASE

    print(f"Clearing all data from database at: {db_path}...")
    init_db(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF;")
    cur = conn.cursor()

    # List of all data tables to wipe
    tables = [
        'bill_items',
        'bills',
        'appointment_services',
        'appointments',
        'salary_payments',
        'customers',
        'staff',
        'services',
        'categories',
        'users',
        'salon_settings'
    ]

    for tbl in tables:
        cur.execute(f"DELETE FROM {tbl};")
        cur.execute(f"DELETE FROM sqlite_sequence WHERE name='{tbl}';")

    conn.commit()
    conn.execute("PRAGMA foreign_keys = ON;")

    # Re-insert essential admin and reception users so user can still log in
    users = [
        ('admin', generate_password_hash('admin123'), 'Administrator', 'admin@luxeaura.in', 'admin'),
        ('reception', generate_password_hash('reception123'), 'Reception Desk', 'reception@luxeaura.in', 'receptionist')
    ]
    for u in users:
        cur.execute("""
            INSERT INTO users (username, password_hash, full_name, email, role)
            VALUES (?, ?, ?, ?, ?)
        """, u)

    # Re-insert basic salon settings
    settings = [
        ('salon_name', 'Royal Elegance Hair & Beauty', 'Business display name'),
        ('salon_tagline', 'Luxury Hair, Skin & Wellness Experience', 'Tagline for invoices and headers'),
        ('salon_address', '742 Evergreen Terrace, Suite 101, Springfield', 'Physical address'),
        ('salon_phone', '+91 98765 43210', 'Contact telephone number'),
        ('salon_email', 'contact@royalelegance.in', 'Business email address'),
        ('currency_symbol', '₹', 'Currency symbol for display and billing'),
        ('tax_rate', '18.0', 'Default GST tax percentage (18%)'),
        ('invoice_footer', 'Thank you for visiting Royal Elegance! We look forward to serving you again.', 'Footer note on printed bills')
    ]
    for s in settings:
        cur.execute("""
            INSERT INTO salon_settings (setting_key, setting_value, description)
            VALUES (?, ?, ?)
        """, s)

    # Insert standard starter categories so services can be added immediately
    starter_categories = [
        ('Hair Care & Styling', 'Precision cuts, coloring, and styling.', 'bi-scissors'),
        ('Skin Care & Facials', 'Facials and skin treatments.', 'bi-stars'),
        ('Massage & Spa', 'Therapeutic body massages.', 'bi-heart-pulse'),
        ('Nails & Manicure', 'Manicures and pedicures.', 'bi-hand-index-thumb'),
        ('Bridal & Make-up', 'Bridal and event makeovers.', 'bi-gem')
    ]
    for cat in starter_categories:
        cur.execute("INSERT INTO categories (name, description, icon) VALUES (?, ?, ?)", cat)

    conn.commit()
    conn.close()
    print("[+] All customer, appointment, billing, staff, and service data cleared successfully!")
    print("[+] Admin account ready: admin / admin123")

if __name__ == '__main__':
    clear_all_data()
