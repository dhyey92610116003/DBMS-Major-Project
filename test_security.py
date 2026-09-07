import unittest
import json
import io
import time
from app import app
from config import Config
from seed import seed_database

class SalonSecurityTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['SECRET_KEY'] = 'security-test-key-32bytes-long-super'
        seed_database(reset=True)

    @classmethod
    def tearDownClass(cls):
        from app import FAILED_LOGINS
        FAILED_LOGINS.clear()
        seed_database(reset=True)

    def setUp(self):
        from app import FAILED_LOGINS
        FAILED_LOGINS.clear()
        self.client = app.test_client()

    def login(self, username, password):
        return self.client.post('/login', data={
            'username': username,
            'password': password
        }, follow_redirects=True)

    def test_01_access_control_payroll_idor(self):
        """Test that receptionists cannot access payslips or payroll print routes."""
        # Login as receptionist
        self.login('reception', 'reception123')

        # Try to access salary payslip directly
        res_slip = self.client.get('/staff/salary/payslip/1', follow_redirects=True)
        self.assertIn(b'Access restricted to administrators', res_slip.data,
                      "Receptionist should be blocked from viewing staff payslips.")

        # Try to access direct salary print
        res_print = self.client.get('/staff/salary/print/1', follow_redirects=True)
        self.assertIn(b'Access restricted to administrators', res_print.data,
                      "Receptionist should be blocked from staff salary printing.")

    def test_02_open_redirect_protection(self):
        """Test that protocol-relative and malicious next URLs are blocked."""
        # Attempt login with protocol-relative URL: //evil.com
        res = self.client.post('/login?next=//evil.com', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        location = res.headers.get('Location', '')
        self.assertFalse(location.startswith('//'), "Redirect must not follow protocol-relative URLs.")
        self.assertFalse('evil.com' in location, "Redirect must not send user to external domain.")

        # Attempt login with backslash URL: /\\evil.com
        res2 = self.client.post('/login?next=/\\\\evil.com', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=False)
        location2 = res2.headers.get('Location', '')
        self.assertFalse('evil.com' in location2, "Redirect must not follow backslash evasion URLs.")

    def test_03_file_upload_security_disallow_svg(self):
        """Test that SVG files and executable formats are rejected during logo upload."""
        self.login('admin', 'admin123')

        # Try uploading a malicious SVG file
        svg_content = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        data = {
            'salon_name': 'Test Salon',
            'currency_symbol': '\u20b9',
            'tax_rate': '18.0',
            'salon_logo': (io.BytesIO(svg_content), 'malicious.svg')
        }
        res = self.client.post('/settings', data=data, content_type='multipart/form-data', follow_redirects=True)
        # Should reject SVG
        self.assertNotIn(b'salon_logo.svg', res.data, "SVG uploads must not be accepted.")

    def test_04_pos_input_validation_tampering(self):
        """Test that negative quantities and out-of-bound discounts cannot be submitted."""
        self.login('admin', 'admin123')

        # Checkout with negative quantity (-5) and out-of-bounds discount (150%)
        bad_payload = {
            'customer_id': 1,
            'items': [{'service_id': 1, 'qty': -5, 'price': 450.0}],
            'discount_type': 'percentage',
            'discount_val': 150.0,  # Invalid: > 100%
            'tax_rate': 18.0,
            'payment_method': 'Cash'
        }
        res = self.client.post('/pos/checkout', data=json.dumps(bad_payload), content_type='application/json')
        data = json.loads(res.data)
        self.assertTrue(data.get('success'), "Checkout should succeed after normalizing input boundaries.")
        bill_id = data['bill_id']
        
        from db import query_db
        with app.app_context():
            b = query_db("SELECT total_amount, subtotal, discount_amount FROM bills WHERE id = ?", (bill_id,), one=True)
            self.assertGreaterEqual(b['total_amount'], 0.0, "Total amount must never be negative.")
            self.assertGreaterEqual(b['subtotal'], 0.0, "Subtotal must never be negative.")
            self.assertLessEqual(b['discount_amount'], b['subtotal'], "Discount must not exceed subtotal.")
            
            itm = query_db("SELECT quantity, unit_price FROM bill_items WHERE bill_id = ?", (bill_id,), one=True)
            self.assertEqual(itm['quantity'], 1, "Negative quantity must be normalized to minimum 1.")

    def test_05_http_security_headers(self):
        """Test that essential OWASP security headers are present on responses."""
        res = self.client.get('/login')
        self.assertEqual(res.headers.get('X-Frame-Options'), 'SAMEORIGIN', "X-Frame-Options should be SAMEORIGIN.")
        self.assertEqual(res.headers.get('X-Content-Type-Options'), 'nosniff', "X-Content-Type-Options should be nosniff.")
        self.assertEqual(res.headers.get('X-XSS-Protection'), '1; mode=block')

    def test_06_brute_force_login_throttling(self):
        """Test that 5 consecutive failed logins trigger rate-limiting lockout."""
        # 5 failed login attempts
        for _ in range(5):
            self.client.post('/login', data={'username': 'admin', 'password': 'wrongpassword'})

        # 6th attempt should be blocked with 429
        res_blocked = self.client.post('/login', data={'username': 'admin', 'password': 'wrongpassword'})
        self.assertEqual(res_blocked.status_code, 429, "Excessive failed logins must be rate limited with HTTP 429.")
        self.assertIn(b'Too many failed login attempts', res_blocked.data)

    def test_07_csrf_protection_validation(self):
        """Test that CSRF protection intercepts and rejects forged POST requests when enabled."""
        app.config['CSRF_ENABLED'] = True
        app.config['TESTING'] = False
        try:
            # Attempt POST without CSRF token
            res = self.client.post('/staff/toggle-status/1', data={'status': 'busy'})
            self.assertEqual(res.status_code, 400, "Mutating POST without CSRF token must be rejected with HTTP 400.")
        finally:
            app.config['TESTING'] = True
            app.config['CSRF_ENABLED'] = False

if __name__ == '__main__':
    unittest.main()
