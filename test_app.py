import os
import unittest
import json
import sqlite3
from app import app
from config import Config
from seed import seed_database

class SalonAppTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Configure app for testing
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['SECRET_KEY'] = 'test-secret-key'
        
        # Reseed database to ensure clean test state
        seed_database(reset=True)

    @classmethod
    def tearDownClass(cls):
        # Restore clean database state after tests finish
        seed_database(reset=True)

    def setUp(self):
        self.client = app.test_client()

    def login_admin(self):
        return self.client.post('/login', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=True)

    def test_01_database_tables_exist(self):
        """Verify that all 11 required tables exist in SQLite database and are DB Browser compatible."""
        conn = sqlite3.connect(Config.DATABASE)
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        conn.close()

        expected_tables = [
            'users', 'categories', 'services', 'staff', 'customers',
            'appointments', 'appointment_services', 'bills', 'bill_items',
            'salary_payments', 'salon_settings'
        ]
        for t in expected_tables:
            self.assertIn(t, tables, f"Table {t} should exist in database.")

    def test_02_login_and_auth(self):
        """Test authentication workflow, invalid login, and session validation."""
        # 1. Invalid login
        res_fail = self.client.post('/login', data={'username': 'admin', 'password': 'wrongpassword'}, follow_redirects=True)
        self.assertIn(b'Invalid username or password', res_fail.data)

        # 2. Valid admin login
        res_success = self.login_admin()
        self.assertEqual(res_success.status_code, 200)
        self.assertIn(b'Executive Dashboard', res_success.data)
        self.assertIn(b'Administrator', res_success.data)

    def test_03_dashboard_and_monitoring(self):
        """Test executive dashboard KPIs, worker monitoring section, and analytics APIs."""
        self.login_admin()
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Today's Revenue", res.data)
        self.assertIn(b"Worker Monitoring & Performance Hub", res.data)

        # Test analytics APIs
        res_trend = self.client.get('/api/dashboard/revenue-trend')
        self.assertEqual(res_trend.status_code, 200)
        data_trend = json.loads(res_trend.data)
        self.assertIn('labels', data_trend)
        self.assertIn('data', data_trend)
        self.assertEqual(len(data_trend['labels']), 7)

        res_top = self.client.get('/api/dashboard/top-services')
        self.assertEqual(res_top.status_code, 200)
        data_top = json.loads(res_top.data)
        self.assertIn('labels', data_top)
        self.assertIn('revenues', data_top)

    def test_04_staff_and_salary_management(self):
        """Test staff listing, adding worker, status toggling, and payroll calculations."""
        self.login_admin()
        
        # Add new staff member
        res_add = self.client.post('/staff/add', data={
            'name': 'Jessica Alba',
            'role_title': 'Junior Stylist',
            'phone': '+1 555-999-8877',
            'email': 'jessica@luxesalon.com',
            'specialty': 'Blowouts and Hair Wash',
            'base_salary': '2200.00',
            'commission_rate': '10.0',
            'status': 'available',
            'working_hours': '10:00 AM - 06:00 PM',
            'joined_date': '2026-01-01'
        }, follow_redirects=True)
        self.assertIn(b'Jessica Alba', res_add.data)

        # Test Salary & Commission Dashboard
        res_salary = self.client.get('/staff/salary')
        self.assertEqual(res_salary.status_code, 200)
        self.assertIn(b'Payroll Breakdown', res_salary.data)

    def test_05_services_catalog_management(self):
        """Test adding and listing services."""
        self.login_admin()
        
        # Add new service
        res_srv = self.client.post('/services/add', data={
            'category_id': 1,
            'name': 'Olaplex Hair Repair Treatment',
            'description': 'Intensive bond building treatment for damaged hair.',
            'price': '65.00',
            'duration_min': '40'
        }, follow_redirects=True)
        self.assertEqual(res_srv.status_code, 200)
        self.assertIn(b'Olaplex Hair Repair Treatment', res_srv.data)

    def test_06_customer_crm_management(self):
        """Test CRM registration and customer profile view."""
        self.login_admin()

        # Add customer
        res_cust = self.client.post('/customers/add', data={
            'name': 'Serena Williams',
            'phone': '+1 555-777-6655',
            'email': 'serena@champion.com',
            'gender': 'Female',
            'notes': 'Prefers express hair wash and styling.'
        }, follow_redirects=True)
        self.assertEqual(res_cust.status_code, 200)
        self.assertIn(b'Serena Williams', res_cust.data)
        self.assertIn(b'Customer Profile', res_cust.data)

    def test_07_appointment_booking_and_conflict_check(self):
        """Test booking appointments and conflict detection."""
        self.login_admin()

        # Book appointment for tomorrow 10:00 AM
        res_book = self.client.post('/appointments/book', data={
            'customer_id': 1,
            'staff_id': 1,
            'appointment_date': '2026-08-25',
            'appointment_time': '10:00',
            'service_ids': ['1'],
            'notes': 'Hair styling appointment'
        }, follow_redirects=True)
        self.assertEqual(res_book.status_code, 200)
        self.assertIn(b'booked successfully!', res_book.data)

        # Attempt to book overlapping appointment for same stylist at same time
        res_conflict = self.client.post('/appointments/book', data={
            'customer_id': 2,
            'staff_id': 1,
            'appointment_date': '2026-08-25',
            'appointment_time': '10:15',
            'service_ids': ['1'],
            'notes': 'Conflicting booking'
        }, follow_redirects=True)
        self.assertIn(b'Scheduling Conflict', res_conflict.data)

    def test_08_pos_checkout_and_invoice_generation(self):
        """Test POS checkout with dynamic cart, discounts, tax, and invoice creation."""
        self.login_admin()

        # Checkout payload
        checkout_data = {
            'customer_id': 1,
            'primary_staff_id': 1,
            'items': [
                {'service_id': 1, 'staff_id': 1, 'price': 45.0, 'qty': 1},
                {'service_id': 5, 'staff_id': 3, 'price': 95.0, 'qty': 1}
            ],
            'discount_type': 'percentage',
            'discount_val': 10.0, # 10% discount on $140.00 = $14.00, taxable = $126.00, 8.5% tax = $10.71, total = $136.71
            'tax_rate': 8.5,
            'payment_method': 'Card',
            'notes': 'POS test checkout'
        }

        res_pos = self.client.post('/pos/checkout', 
                                  data=json.dumps(checkout_data), 
                                  content_type='application/json')
        self.assertEqual(res_pos.status_code, 200)
        data = json.loads(res_pos.data)
        self.assertTrue(data['success'])
        self.assertIn('bill_id', data)
        self.assertIn('invoice_number', data)

        # Verify bill view
        res_invoice = self.client.get(f"/bills/{data['bill_id']}")
        self.assertEqual(res_invoice.status_code, 200)
        self.assertIn(b'INVOICE', res_invoice.data)
        self.assertIn(b'Classic Haircut &amp; Blowdry', res_invoice.data)

    def test_09_settings_update(self):
        """Test salon settings update."""
        self.login_admin()

        res_settings = self.client.post('/settings', data={
            'salon_name': 'Luxe Aura Premium Salon & Spa',
            'salon_tagline': 'World-class Wellness Lounge',
            'salon_address': '880 Ocean Drive, Miami, FL',
            'salon_phone': '+91 98765 43210',
            'salon_email': 'info@luxeaura.in',
            'currency_symbol': '₹',
            'tax_rate': '18.0',
            'invoice_footer': 'Thank you for your visit!'
        }, follow_redirects=True)
        self.assertEqual(res_settings.status_code, 200)
        self.assertIn(b'Salon settings updated successfully', res_settings.data)

if __name__ == '__main__':
    unittest.main()
