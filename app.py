import os
import datetime
import functools
import urllib.parse
import re
import secrets
import hmac
import time
import tempfile
from flask import (
    Flask, render_template, request, redirect, url_for, 
    flash, session, jsonify, g, abort, send_from_directory
)
import socket
from markupsafe import Markup
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from db import get_db, close_db, query_db, execute_db, get_setting, set_setting, get_all_settings, init_db

app = Flask(
    __name__,
    template_folder=os.path.join(Config.BASE_DIR, 'templates'),
    static_folder=os.path.join(Config.BASE_DIR, 'static'),
    static_url_path='/static'
)
app.config.from_object(Config)

# Register database teardown
app.teardown_appcontext(close_db)

# -------------------------------------------------------------
# Security Middleware: CSRF, Security Headers & Brute-Force Defense
# -------------------------------------------------------------
def generate_csrf_token():
    """Generates or retrieves cryptographically secure session CSRF token."""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

@app.before_request
def csrf_protect():
    """Validates CSRF tokens on all mutating HTTP methods (POST, PUT, DELETE, PATCH)."""
    if request.method in ('POST', 'PUT', 'DELETE', 'PATCH'):
        # Allow automated test cases to opt out via TESTING / CSRF_ENABLED config
        if app.config.get('TESTING') or not app.config.get('CSRF_ENABLED', True):
            return

        # Exempt unauthenticated login endpoint from CSRF checks
        if request.endpoint == 'login':
            return

        token = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token') or request.headers.get('X-CSRFToken')
        session_token = session.get('_csrf_token')
        if not session_token or not token or not hmac.compare_digest(session_token, token):
            abort(400, description="Security Error: CSRF token missing or invalid. Please refresh the page.")

@app.after_request
def add_security_headers(response):
    """Applies OWASP-recommended HTTP security headers to prevent Clickjacking, MIME sniffing, and XSS."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response

# In-memory sliding window rate limiter for login brute-force prevention
FAILED_LOGINS = {}

def is_ip_rate_limited(ip):
    now = time.time()
    attempts = [t for t in FAILED_LOGINS.get(ip, []) if now - t < 600] # 10-minute window
    FAILED_LOGINS[ip] = attempts
    return len(attempts) >= 5

def record_failed_login(ip):
    now = time.time()
    if ip not in FAILED_LOGINS:
        FAILED_LOGINS[ip] = []
    FAILED_LOGINS[ip].append(now)

def clear_failed_logins(ip):
    FAILED_LOGINS.pop(ip, None)

def get_local_ip():
    """Returns local LAN IP for mobile phone connectivity."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return '127.0.0.1'

# -------------------------------------------------------------
# Context Processors & Custom Template Filters
# -------------------------------------------------------------
@app.context_processor
def inject_global_settings():
    """Injects salon settings, current user, CSRF token, and local IP into all templates."""
    settings = {
        'salon_name': get_setting('salon_name', 'Royal Elegance Hair & Beauty'),
        'salon_tagline': get_setting('salon_tagline', 'Luxury Hair, Skin & Wellness'),
        'salon_address': get_setting('salon_address', '742 Evergreen Terrace, Suite 101'),
        'salon_phone': get_setting('salon_phone', '+91 98765 43210'),
        'salon_email': get_setting('salon_email', 'contact@royalelegance.in'),
        'currency_symbol': get_setting('currency_symbol', '₹'),
        'tax_rate': float(get_setting('tax_rate', '18.0') or 18.0),
        'invoice_footer': get_setting('invoice_footer', 'Thank you for choosing Royal Elegance!'),
        'salon_logo': get_setting('salon_logo', '')
    }
    
    current_user = None
    if 'user_id' in session:
        current_user = query_db("SELECT id, username, full_name, role, email FROM users WHERE id = ?", (session['user_id'],), one=True)
        
    return {
        'settings': settings,
        'current_user': current_user,
        'csrf_token': generate_csrf_token,
        'local_ip': get_local_ip(),
        'current_year': datetime.date.today().year,
        'today_date': datetime.date.today().strftime('%B %d, %Y')
    }

@app.template_filter('currency')
def currency_filter(value):
    """Format a number into currency with the configured symbol."""
    sym = get_setting('currency_symbol', '₹')
    try:
        val = float(value or 0.0)
        return f"{sym}{val:,.2f}"
    except (ValueError, TypeError):
        return f"{sym}0.00"

@app.template_filter('datetime_format')
def datetime_format_filter(value, format='%b %d, %Y %I:%M %p'):
    """Format string or datetime object."""
    if not value:
        return ''
    if isinstance(value, str):
        try:
            # Handle common SQLite datetime strings
            if ' ' in value:
                dt = datetime.datetime.strptime(value.split('.')[0], '%Y-%m-%d %H:%M:%S')
            else:
                dt = datetime.datetime.strptime(value, '%Y-%m-%d')
            return dt.strftime(format)
        except Exception:
            return value
    elif isinstance(value, (datetime.datetime, datetime.date)):
        return value.strftime(format)
    return str(value)

# -------------------------------------------------------------
# Authentication & Authorization Helpers
# -------------------------------------------------------------
def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if 'user_id' not in session:
            flash('Please sign in to access the system.', 'warning')
            return redirect(url_for('login', next=request.url))
        return view(**kwargs)
    return wrapped_view

def admin_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.url))
        if session.get('user_role') not in ['admin', 'manager']:
            flash('Access restricted to administrators.', 'danger')
            return redirect(url_for('dashboard'))
        return view(**kwargs)
    return wrapped_view

# -------------------------------------------------------------
# Auth Routes
# -------------------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        client_ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1').split(',')[0].strip()
        
        # Check brute force rate limit
        if is_ip_rate_limited(client_ip):
            flash('Too many failed login attempts. For security, please wait 10 minutes before trying again.', 'danger')
            return render_template('auth/login.html'), 429

        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = query_db("SELECT * FROM users WHERE username = ?", (username,), one=True)
        
        if user and check_password_hash(user['password_hash'], password):
            if user['status'] != 'active':
                flash('Your account has been deactivated. Please contact the administrator.', 'danger')
                return render_template('auth/login.html')
            
            # Successful authentication: reset failed attempts
            clear_failed_logins(client_ip)

            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['user_role'] = user['role']
            flash(f"Welcome back, {user['full_name']}!", 'success')
            
            next_page = request.args.get('next')
            # Security: Prevent open redirect, protocol-relative (//), or backslash evasions (/\)
            if next_page:
                if not next_page.startswith('/') or next_page.startswith('//') or next_page.startswith('/\\') or '\\' in next_page:
                    next_page = None
            return redirect(next_page or url_for('dashboard'))
        else:
            record_failed_login(client_ip)
            flash('Invalid username or password. Please try again.', 'danger')
            
    return render_template('auth/login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def user_profile():
    user = query_db("SELECT * FROM users WHERE id = ?", (session['user_id'],), one=True)
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not full_name:
            flash('Full name is required.', 'danger')
            return redirect(url_for('user_profile'))

        if new_password:
            if new_password != confirm_password:
                flash('Passwords do not match.', 'danger')
                return redirect(url_for('user_profile'))
            if len(new_password) < 6:
                flash('Password must be at least 6 characters long.', 'danger')
                return redirect(url_for('user_profile'))
            
            pwd_hash = generate_password_hash(new_password)
            execute_db("UPDATE users SET full_name = ?, email = ?, password_hash = ? WHERE id = ?", 
                       (full_name, email, pwd_hash, session['user_id']))
        else:
            execute_db("UPDATE users SET full_name = ?, email = ? WHERE id = ?", 
                       (full_name, email, session['user_id']))

        session['full_name'] = full_name
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user_profile'))

    return render_template('auth/profile.html', user=user)

# -------------------------------------------------------------
# Admin Dashboard & Worker Monitoring
# -------------------------------------------------------------
@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    today = datetime.date.today().strftime('%Y-%m-%d')
    first_day_month = datetime.date.today().replace(day=1).strftime('%Y-%m-%d')
    
    # 1. Executive KPIs
    # Today's Revenue
    rev_today = query_db("""
        SELECT COALESCE(SUM(total_amount), 0.0) as total 
        FROM bills 
        WHERE DATE(created_at) = ? AND payment_status = 'Paid'
    """, (today,), one=True)['total']

    # Monthly Revenue
    rev_month = query_db("""
        SELECT COALESCE(SUM(total_amount), 0.0) as total 
        FROM bills 
        WHERE DATE(created_at) >= ? AND payment_status = 'Paid'
    """, (first_day_month,), one=True)['total']

    # Appointments Today
    app_today = query_db("""
        SELECT COUNT(*) as count 
        FROM appointments 
        WHERE appointment_date = ?
    """, (today,), one=True)['count']

    # Pending / Scheduled appointments today
    app_pending_today = query_db("""
        SELECT COUNT(*) as count 
        FROM appointments 
        WHERE appointment_date = ? AND status IN ('scheduled', 'in_progress')
    """, (today,), one=True)['count']

    # Total Active Customers
    total_customers = query_db("SELECT COUNT(*) as count FROM customers", one=True)['count']

    # 2. Staff / Worker Monitoring Data
    # Collects live status, tasks assigned today, month's completed services & revenue generated
    staff_monitoring = query_db(f"""
        SELECT 
            s.id, s.name, s.role_title, s.specialty, s.status, s.working_hours, s.commission_rate,
            (SELECT COUNT(*) FROM appointments a WHERE a.staff_id = s.id AND a.appointment_date = '{today}' AND a.status = 'completed') as today_completed_appointments,
            (SELECT COUNT(*) FROM appointments a WHERE a.staff_id = s.id AND a.appointment_date = '{today}' AND a.status IN ('scheduled', 'in_progress')) as today_pending_appointments,
            (SELECT COALESCE(SUM(bi.total_price), 0.0) 
             FROM bill_items bi 
             JOIN bills b ON bi.bill_id = b.id 
             WHERE bi.staff_id = s.id AND DATE(b.created_at) >= '{first_day_month}' AND b.payment_status = 'Paid') as month_revenue,
            (SELECT COALESCE(SUM(bi.commission_earned), 0.0) 
             FROM bill_items bi 
             JOIN bills b ON bi.bill_id = b.id 
             WHERE bi.staff_id = s.id AND DATE(b.created_at) >= '{first_day_month}' AND b.payment_status = 'Paid') as month_commission,
            (SELECT a.notes || ' (' || a.appointment_time || ')' 
             FROM appointments a 
             WHERE a.staff_id = s.id AND a.appointment_date = '{today}' AND a.status = 'in_progress' 
             LIMIT 1) as current_active_task
        FROM staff s
        ORDER BY s.status ASC, s.name ASC
    """)

    # 3. Recent Appointments (Last 6)
    recent_appointments = query_db("""
        SELECT a.*, c.name as customer_name, c.phone as customer_phone, s.name as staff_name,
               (SELECT GROUP_CONCAT(srv.name, ', ') 
                FROM appointment_services asrv 
                JOIN services srv ON asrv.service_id = srv.id 
                WHERE asrv.appointment_id = a.id) as service_names
        FROM appointments a
        JOIN customers c ON a.customer_id = c.id
        JOIN staff s ON a.staff_id = s.id
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
        LIMIT 6
    """)

    # 4. Recent Bills / POS Transactions (Last 5)
    recent_bills = query_db("""
        SELECT b.*, c.name as customer_name, s.name as staff_name
        FROM bills b
        JOIN customers c ON b.customer_id = c.id
        LEFT JOIN staff s ON b.staff_id = s.id
        ORDER BY b.created_at DESC
        LIMIT 5
    """)

    return render_template('dashboard/index.html',
        rev_today=rev_today,
        rev_month=rev_month,
        app_today=app_today,
        app_pending_today=app_pending_today,
        total_customers=total_customers,
        staff_monitoring=staff_monitoring,
        recent_appointments=recent_appointments,
        recent_bills=recent_bills
    )

# -------------------------------------------------------------
# Analytics Chart APIs
# -------------------------------------------------------------
@app.route('/api/dashboard/revenue-trend')
@login_required
def api_revenue_trend():
    """Returns last 7 days revenue trend for Chart.js."""
    labels = []
    data = []
    today = datetime.date.today()
    for i in range(6, -1, -1):
        day = today - datetime.timedelta(days=i)
        day_str = day.strftime('%Y-%m-%d')
        row = query_db("""
            SELECT COALESCE(SUM(total_amount), 0.0) as total
            FROM bills 
            WHERE DATE(created_at) = ? AND payment_status = 'Paid'
        """, (day_str,), one=True)
        labels.append(day.strftime('%a (%b %d)'))
        data.append(round(row['total'], 2))
    
    return jsonify({'labels': labels, 'data': data})

@app.route('/api/dashboard/top-services')
@login_required
def api_top_services():
    """Returns top 5 services by revenue and count."""
    rows = query_db("""
        SELECT service_name, COUNT(*) as count, SUM(total_price) as revenue
        FROM bill_items
        GROUP BY service_name
        ORDER BY revenue DESC
        LIMIT 5
    """)
    labels = [r['service_name'] for r in rows]
    revenues = [round(r['revenue'], 2) for r in rows]
    counts = [r['count'] for r in rows]
    return jsonify({'labels': labels, 'revenues': revenues, 'counts': counts})

# -------------------------------------------------------------
# Staff & Salary Management
# -------------------------------------------------------------
@app.route('/staff')
@login_required
def staff_list():
    status_filter = request.args.get('status', 'all')
    if status_filter != 'all':
        staff = query_db("SELECT * FROM staff WHERE status = ? ORDER BY name ASC", (status_filter,))
    else:
        staff = query_db("SELECT * FROM staff ORDER BY status ASC, name ASC")
        
    return render_template('staff/index.html', staff=staff, current_filter=status_filter)

@app.route('/staff/add', methods=['GET', 'POST'])
@login_required
@admin_required
def staff_add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        role_title = request.form.get('role_title', '').strip()
        specialty = request.form.get('specialty', '').strip()
        base_salary = float(request.form.get('base_salary', 0.0) or 0.0)
        commission_rate = float(request.form.get('commission_rate', 0.0) or 0.0)
        status = request.form.get('status', 'available')
        working_hours = request.form.get('working_hours', '09:00 AM - 06:00 PM').strip()
        joined_date = request.form.get('joined_date', datetime.date.today().strftime('%Y-%m-%d'))

        if not name or not phone or not role_title:
            flash('Staff Name, Phone, and Role Title are required.', 'danger')
            return render_template('staff/form.html', staff=None)

        execute_db("""
            INSERT INTO staff (name, email, phone, role_title, specialty, base_salary, commission_rate, status, working_hours, joined_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, email, phone, role_title, specialty, base_salary, commission_rate, status, working_hours, joined_date))

        flash(f'Staff member {name} added successfully!', 'success')
        return redirect(url_for('staff_list'))

    return render_template('staff/form.html', staff=None)

@app.route('/staff/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def staff_edit(id):
    staff = query_db("SELECT * FROM staff WHERE id = ?", (id,), one=True)
    if not staff:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('staff_list'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        role_title = request.form.get('role_title', '').strip()
        specialty = request.form.get('specialty', '').strip()
        base_salary = float(request.form.get('base_salary', 0.0) or 0.0)
        commission_rate = float(request.form.get('commission_rate', 0.0) or 0.0)
        status = request.form.get('status', 'available')
        working_hours = request.form.get('working_hours', '').strip()
        joined_date = request.form.get('joined_date', '')

        if not name or not phone or not role_title:
            flash('Staff Name, Phone, and Role Title are required.', 'danger')
            return render_template('staff/form.html', staff=staff)

        execute_db("""
            UPDATE staff 
            SET name = ?, email = ?, phone = ?, role_title = ?, specialty = ?, 
                base_salary = ?, commission_rate = ?, status = ?, working_hours = ?, joined_date = ?
            WHERE id = ?
        """, (name, email, phone, role_title, specialty, base_salary, commission_rate, status, working_hours, joined_date, id))

        flash(f'Staff profile for {name} updated successfully!', 'success')
        return redirect(url_for('staff_list'))

    return render_template('staff/form.html', staff=staff)

@app.route('/staff/toggle-status/<int:id>', methods=['POST'])
@login_required
def staff_toggle_status(id):
    new_status = request.form.get('status')
    if new_status in ['available', 'busy', 'on_leave', 'inactive']:
        execute_db("UPDATE staff SET status = ? WHERE id = ?", (new_status, id))
        flash(f'Status updated to {new_status.replace("_", " ").title()}!', 'success')
    return redirect(request.referrer or url_for('staff_list'))

@app.route('/staff/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def staff_delete(id):
    # Check if staff has linked bills or appointments
    app_count = query_db("SELECT COUNT(*) as count FROM appointments WHERE staff_id = ?", (id,), one=True)['count']
    bill_count = query_db("SELECT COUNT(*) as count FROM bill_items WHERE staff_id = ?", (id,), one=True)['count']
    
    if app_count > 0 or bill_count > 0:
        # Soft delete / deactivate
        execute_db("UPDATE staff SET status = 'inactive' WHERE id = ?", (id,))
        flash('Staff member has existing bookings/bills and has been set to Inactive instead of deleted.', 'warning')
    else:
        execute_db("DELETE FROM staff WHERE id = ?", (id,))
        flash('Staff member deleted successfully.', 'success')
        
    return redirect(url_for('staff_list'))

@app.route('/staff/salary')
@login_required
@admin_required
def salary_dashboard():
    # Filter month and year (defaults to current month)
    selected_month = int(request.args.get('month', datetime.date.today().month))
    selected_year = int(request.args.get('year', datetime.date.today().year))

    # Calculate start and end date for that month
    start_date = f"{selected_year}-{selected_month:02d}-01"
    if selected_month == 12:
        next_month_start = f"{selected_year + 1}-01-01"
    else:
        next_month_start = f"{selected_year}-{selected_month + 1:02d}-01"

    # Fetch all active staff and their performance/commission in that selected month
    staff_members = query_db("SELECT * FROM staff WHERE status != 'inactive' ORDER BY name ASC")
    
    payroll_data = []
    for s in staff_members:
        # Sum commission earned in the selected month from bill_items
        comm_row = query_db("""
            SELECT 
                COALESCE(SUM(bi.commission_earned), 0.0) as total_comm,
                COALESCE(SUM(bi.total_price), 0.0) as total_sales,
                COUNT(bi.id) as service_count
            FROM bill_items bi
            JOIN bills b ON bi.bill_id = b.id
            WHERE bi.staff_id = ? AND b.created_at >= ? AND b.created_at < ? AND b.payment_status = 'Paid'
        """, (s['id'], start_date, next_month_start), one=True)
        
        # Check if a finalized payment record already exists
        payment_record = query_db("""
            SELECT * FROM salary_payments 
            WHERE staff_id = ? AND pay_month = ? AND pay_year = ?
        """, (s['id'], selected_month, selected_year), one=True)

        total_commission = round(comm_row['total_comm'], 2)
        total_sales = round(comm_row['total_sales'], 2)
        service_count = comm_row['service_count']
        
        base_sal = payment_record['base_salary'] if payment_record else s['base_salary']
        comm_amt = payment_record['commission_amount'] if payment_record else total_commission
        bonus = payment_record['bonus'] if payment_record else 0.0
        deductions = payment_record['deductions'] if payment_record else 0.0
        net_pay = payment_record['total_payout'] if payment_record else round(base_sal + comm_amt + bonus - deductions, 2)
        status = payment_record['status'] if payment_record else 'Unpaid'

        payroll_data.append({
            'staff': s,
            'service_count': service_count,
            'total_sales': total_sales,
            'base_salary': base_sal,
            'commission_amount': comm_amt,
            'bonus': bonus,
            'deductions': deductions,
            'net_pay': net_pay,
            'status': status,
            'payment_record': payment_record
        })

    # Available months/years for filter
    months = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
    ]
    years = [2024, 2025, 2026, 2027]

    return render_template('staff/salary.html',
        payroll_data=payroll_data,
        selected_month=selected_month,
        selected_year=selected_year,
        months=months,
        years=years
    )

@app.route('/staff/salary/record', methods=['POST'])
@login_required
@admin_required
def salary_record():
    staff_id = int(request.form.get('staff_id'))
    pay_month = int(request.form.get('pay_month'))
    pay_year = int(request.form.get('pay_year'))
    base_salary = float(request.form.get('base_salary', 0.0) or 0.0)
    commission_amount = float(request.form.get('commission_amount', 0.0) or 0.0)
    bonus = float(request.form.get('bonus', 0.0) or 0.0)
    deductions = float(request.form.get('deductions', 0.0) or 0.0)
    total_payout = round(base_salary + commission_amount + bonus - deductions, 2)
    payment_method = request.form.get('payment_method', 'Bank Transfer')
    payment_date = request.form.get('payment_date', datetime.date.today().strftime('%Y-%m-%d'))
    notes = request.form.get('notes', '')
    action_type = request.form.get('action_type', 'save')

    execute_db("""
        INSERT INTO salary_payments (staff_id, pay_month, pay_year, base_salary, commission_amount, bonus, deductions, total_payout, payment_date, payment_method, status, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Paid', ?)
        ON CONFLICT(staff_id, pay_month, pay_year) DO UPDATE SET
            base_salary = excluded.base_salary,
            commission_amount = excluded.commission_amount,
            bonus = excluded.bonus,
            deductions = excluded.deductions,
            total_payout = excluded.total_payout,
            payment_date = excluded.payment_date,
            payment_method = excluded.payment_method,
            status = 'Paid',
            notes = excluded.notes
    """, (staff_id, pay_month, pay_year, base_salary, commission_amount, bonus, deductions, total_payout, payment_date, payment_method, notes))

    rec = query_db("SELECT id FROM salary_payments WHERE staff_id = ? AND pay_month = ? AND pay_year = ?", (staff_id, pay_month, pay_year), one=True)
    flash('Salary payout recorded successfully!', 'success')

    if action_type == 'save_and_print' and rec:
        return redirect(url_for('payslip_view', id=rec['id']))

    return redirect(url_for('salary_dashboard', month=pay_month, year=pay_year))

@app.route('/staff/salary/print/<int:staff_id>')
@login_required
@admin_required
def salary_print_direct(staff_id):
    """Direct instant print helper for any staff member in the given month/year."""
    pay_month = int(request.args.get('month', datetime.date.today().month))
    pay_year = int(request.args.get('year', datetime.date.today().year))

    # Check if record already exists
    payment = query_db("""
        SELECT sp.*, s.name as staff_name, s.role_title, s.phone, s.email, s.commission_rate, s.joined_date
        FROM salary_payments sp
        JOIN staff s ON sp.staff_id = s.id
        WHERE sp.staff_id = ? AND sp.pay_month = ? AND sp.pay_year = ?
    """, (staff_id, pay_month, pay_year), one=True)

    if not payment:
        # Create a clean record on the fly so it can be printed immediately
        staff = query_db("SELECT * FROM staff WHERE id = ?", (staff_id,), one=True)
        if not staff:
            flash('Staff member not found.', 'danger')
            return redirect(url_for('salary_dashboard'))

        # Calculate month commission from bill_items
        start_date = f"{pay_year}-{pay_month:02d}-01"
        if pay_month == 12:
            next_month_start = f"{pay_year + 1}-01-01"
        else:
            next_month_start = f"{pay_year}-{pay_month + 1:02d}-01"

        comm_row = query_db("""
            SELECT COALESCE(SUM(bi.commission_earned), 0.0) as total_comm
            FROM bill_items bi
            JOIN bills b ON bi.bill_id = b.id
            WHERE bi.staff_id = ? AND b.created_at >= ? AND b.created_at < ? AND b.payment_status = 'Paid'
        """, (staff_id, start_date, next_month_start), one=True)

        comm_amt = round(comm_row['total_comm'], 2) if comm_row else 0.0
        base_sal = float(staff['base_salary'] or 0.0)
        total_p = round(base_sal + comm_amt, 2)

        execute_db("""
            INSERT INTO salary_payments (staff_id, pay_month, pay_year, base_salary, commission_amount, bonus, deductions, total_payout, payment_date, payment_method, status, notes)
            VALUES (?, ?, ?, ?, ?, 0.0, 0.0, ?, DATE('now'), 'Cash', 'Paid', 'Monthly salary and commission payout')
            ON CONFLICT(staff_id, pay_month, pay_year) DO UPDATE SET
                base_salary = excluded.base_salary,
                commission_amount = excluded.commission_amount,
                total_payout = excluded.total_payout
        """, (staff_id, pay_month, pay_year, base_sal, comm_amt, total_p))

        payment = query_db("""
            SELECT sp.*, s.name as staff_name, s.role_title, s.phone, s.email, s.commission_rate, s.joined_date
            FROM salary_payments sp
            JOIN staff s ON sp.staff_id = s.id
            WHERE sp.staff_id = ? AND sp.pay_month = ? AND sp.pay_year = ?
        """, (staff_id, pay_month, pay_year), one=True)

    return render_template('staff/payslip.html', payment=payment)

@app.route('/staff/salary/payslip/<int:id>')
@login_required
@admin_required
def payslip_view(id):
    payment = query_db("""
        SELECT sp.*, s.name as staff_name, s.role_title, s.phone, s.email, s.commission_rate, s.joined_date
        FROM salary_payments sp
        JOIN staff s ON sp.staff_id = s.id
        WHERE sp.id = ?
    """, (id,), one=True)

    if not payment:
        flash('Salary slip not found.', 'danger')
        return redirect(url_for('salary_dashboard'))

    return render_template('staff/payslip.html', payment=payment)

# -------------------------------------------------------------
# Services & Categories Management
# -------------------------------------------------------------
@app.route('/services')
@login_required
def services_list():
    category_id = request.args.get('category_id')
    categories = query_db("SELECT * FROM categories ORDER BY name ASC")
    
    if category_id and category_id.isdigit():
        services = query_db("""
            SELECT s.*, c.name as category_name, c.icon as category_icon
            FROM services s
            JOIN categories c ON s.category_id = c.id
            WHERE s.category_id = ?
            ORDER BY s.name ASC
        """, (int(category_id),))
    else:
        services = query_db("""
            SELECT s.*, c.name as category_name, c.icon as category_icon
            FROM services s
            JOIN categories c ON s.category_id = c.id
            ORDER BY c.name ASC, s.name ASC
        """)

    return render_template('services/index.html', services=services, categories=categories, current_cat=category_id)

@app.route('/services/add', methods=['GET', 'POST'])
@login_required
@admin_required
def service_add():
    categories = query_db("SELECT * FROM categories ORDER BY name ASC")
    if request.method == 'POST':
        category_id = request.form.get('category_id')
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price = float(request.form.get('price', 0.0) or 0.0)
        duration_min = int(request.form.get('duration_min', 30) or 30)

        if not name or not category_id or price < 0 or duration_min <= 0:
            flash('Please fill all required fields with valid values.', 'danger')
            return render_template('services/form.html', service=None, categories=categories)

        execute_db("""
            INSERT INTO services (category_id, name, description, price, duration_min)
            VALUES (?, ?, ?, ?, ?)
        """, (category_id, name, description, price, duration_min))

        flash(f'Service "{name}" added successfully!', 'success')
        return redirect(url_for('services_list'))

    return render_template('services/form.html', service=None, categories=categories)

@app.route('/services/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def service_edit(id):
    service = query_db("SELECT * FROM services WHERE id = ?", (id,), one=True)
    if not service:
        flash('Service not found.', 'danger')
        return redirect(url_for('services_list'))

    categories = query_db("SELECT * FROM categories ORDER BY name ASC")
    if request.method == 'POST':
        category_id = request.form.get('category_id')
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price = float(request.form.get('price', 0.0) or 0.0)
        duration_min = int(request.form.get('duration_min', 30) or 30)
        is_active = 1 if request.form.get('is_active') == '1' else 0

        if not name or not category_id or price < 0 or duration_min <= 0:
            flash('Please fill all required fields with valid values.', 'danger')
            return render_template('services/form.html', service=service, categories=categories)

        execute_db("""
            UPDATE services 
            SET category_id = ?, name = ?, description = ?, price = ?, duration_min = ?, is_active = ?
            WHERE id = ?
        """, (category_id, name, description, price, duration_min, is_active, id))

        flash(f'Service "{name}" updated successfully!', 'success')
        return redirect(url_for('services_list'))

    return render_template('services/form.html', service=service, categories=categories)

@app.route('/services/toggle/<int:id>', methods=['POST'])
@login_required
@admin_required
def service_toggle(id):
    service = query_db("SELECT is_active, name FROM services WHERE id = ?", (id,), one=True)
    if service:
        new_status = 0 if service['is_active'] == 1 else 1
        execute_db("UPDATE services SET is_active = ? WHERE id = ?", (new_status, id))
        status_text = 'activated' if new_status == 1 else 'deactivated'
        flash(f'Service "{service["name"]}" has been {status_text}.', 'info')
    return redirect(url_for('services_list'))

@app.route('/services/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def service_delete(id):
    try:
        execute_db("DELETE FROM services WHERE id = ?", (id,))
        flash('Service deleted successfully.', 'success')
    except Exception:
        # Fallback to deactivate if referenced in past appointments/bills
        execute_db("UPDATE services SET is_active = 0 WHERE id = ?", (id,))
        flash('Service is linked to historical bookings and has been marked Inactive instead.', 'warning')
    return redirect(url_for('services_list'))

@app.route('/categories', methods=['GET', 'POST'])
@login_required
@admin_required
def categories_manage():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            name = request.form.get('name', '').strip()
            desc = request.form.get('description', '').strip()
            icon = request.form.get('icon', 'bi-scissors').strip()
            if name:
                execute_db("INSERT OR IGNORE INTO categories (name, description, icon) VALUES (?, ?, ?)", (name, desc, icon))
                flash(f'Category "{name}" created.', 'success')
        elif action == 'delete':
            cat_id = request.form.get('category_id')
            execute_db("DELETE FROM categories WHERE id = ?", (cat_id,))
            flash('Category deleted.', 'info')
        return redirect(url_for('categories_manage'))

    categories = query_db("""
        SELECT c.*, COUNT(s.id) as service_count 
        FROM categories c 
        LEFT JOIN services s ON c.id = s.category_id 
        GROUP BY c.id 
        ORDER BY c.name ASC
    """)
    return render_template('services/categories.html', categories=categories)

# -------------------------------------------------------------
# Billing & Invoicing (POS)
# -------------------------------------------------------------
@app.route('/pos')
@login_required
def pos_checkout():
    # Pre-select appointment if requested (e.g. 1-click checkout from appointment page)
    appointment_id = request.args.get('appointment_id')
    preselected_appointment = None
    preselected_services = []
    
    if appointment_id:
        preselected_appointment = query_db("""
            SELECT a.*, c.name as customer_name, c.phone as customer_phone, c.id as customer_id,
                   s.id as staff_id, s.name as staff_name
            FROM appointments a
            JOIN customers c ON a.customer_id = c.id
            JOIN staff s ON a.staff_id = s.id
            WHERE a.id = ?
        """, (appointment_id,), one=True)

        if preselected_appointment:
            preselected_services = query_db("""
                SELECT s.id, s.name, asrv.price, s.category_id
                FROM appointment_services asrv
                JOIN services s ON asrv.service_id = s.id
                WHERE asrv.appointment_id = ?
            """, (appointment_id,))

    customers = query_db("SELECT id, name, phone, email FROM customers ORDER BY name ASC")
    staff = query_db("SELECT id, name, role_title, commission_rate FROM staff WHERE status != 'inactive' ORDER BY name ASC")
    categories = query_db("SELECT * FROM categories ORDER BY name ASC")
    services = query_db("""
        SELECT s.*, c.name as category_name 
        FROM services s 
        JOIN categories c ON s.category_id = c.id 
        WHERE s.is_active = 1 
        ORDER BY c.name ASC, s.name ASC
    """)
    
    tax_rate = float(get_setting('tax_rate', '8.5') or 8.5)

    return render_template('pos/index.html',
        customers=customers,
        staff=staff,
        categories=categories,
        services=services,
        tax_rate=tax_rate,
        preselected_appointment=preselected_appointment,
        preselected_services=preselected_services
    )

@app.route('/pos/checkout', methods=['POST'])
@login_required
def pos_process_checkout():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Invalid checkout data received.'}), 400

    customer_id = data.get('customer_id')
    items = data.get('items', []) # [{'service_id': 1, 'staff_id': 2, 'price': 45.0, 'qty': 1}]
    discount_type = data.get('discount_type', 'percentage')
    
    # Input validation & boundary hardening
    try:
        discount_val = max(0.0, float(data.get('discount_val', 0.0) or 0.0))
    except (ValueError, TypeError):
        discount_val = 0.0

    if discount_type == 'percentage':
        discount_val = min(100.0, discount_val)

    try:
        tax_rate = max(0.0, min(100.0, float(data.get('tax_rate', 8.5) or 0.0)))
    except (ValueError, TypeError):
        tax_rate = 0.0

    payment_method = data.get('payment_method', 'Cash')
    notes = data.get('notes', '')
    appointment_id = data.get('appointment_id')
    primary_staff_id = data.get('primary_staff_id')

    if not customer_id:
        return jsonify({'success': False, 'message': 'Please select a customer.'}), 400
    if not items or len(items) == 0:
        return jsonify({'success': False, 'message': 'Please add at least one service to the cart.'}), 400

    # Calculate Subtotal
    subtotal = 0.0
    processed_items = []
    for itm in items:
        s_id = itm.get('service_id')
        stf_id = itm.get('staff_id') or primary_staff_id
        
        # Enforce positive bounded quantity (1 to 100)
        try:
            qty = max(1, min(100, int(itm.get('qty', 1))))
        except (ValueError, TypeError):
            qty = 1
        
        service = query_db("SELECT name, price FROM services WHERE id = ?", (s_id,), one=True)
        if not service:
            continue
            
        try:
            unit_price = max(0.0, float(itm.get('price', service['price'])))
        except (ValueError, TypeError):
            unit_price = float(service['price'])

        total_p = round(unit_price * qty, 2)
        subtotal += total_p
        
        # Calculate staff commission
        comm_earned = 0.0
        if stf_id:
            stf = query_db("SELECT commission_rate FROM staff WHERE id = ?", (stf_id,), one=True)
            if stf:
                comm_earned = round(total_p * (stf['commission_rate'] / 100.0), 2)

        processed_items.append({
            'service_id': s_id,
            'staff_id': stf_id,
            'service_name': service['name'],
            'unit_price': unit_price,
            'quantity': qty,
            'total_price': total_p,
            'commission_earned': comm_earned
        })

    # Discount Calculation
    if discount_type == 'percentage':
        discount_amount = round(subtotal * (discount_val / 100.0), 2)
    else:
        discount_amount = round(min(discount_val, subtotal), 2)
    discount_amount = max(0.0, min(discount_amount, subtotal))

    taxable_amount = max(0.0, subtotal - discount_amount)
    tax_amount = round(taxable_amount * (tax_rate / 100.0), 2)
    total_amount = round(taxable_amount + tax_amount, 2)

    # Generate Unique Invoice Number
    now = datetime.datetime.now()
    date_prefix = now.strftime('%Y%m%d')
    bill_count_today = query_db("SELECT COUNT(*) as cnt FROM bills WHERE invoice_number LIKE ?", (f"INV-{date_prefix}-%",), one=True)['cnt']
    invoice_num = f"INV-{date_prefix}-{1001 + bill_count_today}"

    # Insert into bills table
    bill_id = execute_db("""
        INSERT INTO bills (
            invoice_number, customer_id, staff_id, appointment_id, subtotal, 
            discount_amount, discount_type, tax_rate, tax_amount, total_amount, 
            payment_method, payment_status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Paid', ?)
    """, (
        invoice_num, customer_id, primary_staff_id, appointment_id, subtotal, 
        discount_amount, discount_type, tax_rate, tax_amount, total_amount, 
        payment_method, notes
    ))

    # Insert bill items
    for pitm in processed_items:
        execute_db("""
            INSERT INTO bill_items (bill_id, service_id, staff_id, service_name, unit_price, quantity, total_price, commission_earned)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bill_id, pitm['service_id'], pitm['staff_id'], pitm['service_name'], 
            pitm['unit_price'], pitm['quantity'], pitm['total_price'], pitm['commission_earned']
        ))

    # Update customer lifetime stats
    execute_db("""
        UPDATE customers 
        SET total_visits = total_visits + 1,
            total_spent = total_spent + ?
        WHERE id = ?
    """, (total_amount, customer_id))

    # If linked to appointment, mark appointment completed
    if appointment_id:
        execute_db("UPDATE appointments SET status = 'completed' WHERE id = ?", (appointment_id,))

    return jsonify({
        'success': True,
        'bill_id': bill_id,
        'invoice_number': invoice_num,
        'redirect_url': url_for('bill_view', id=bill_id)
    })

@app.route('/bills')
@login_required
def bills_list():
    search = request.args.get('search', '').strip()
    payment_method = request.args.get('payment_method', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    query = """
        SELECT b.*, c.name as customer_name, c.phone as customer_phone, s.name as staff_name,
               (SELECT COUNT(*) FROM bill_items WHERE bill_id = b.id) as item_count
        FROM bills b
        JOIN customers c ON b.customer_id = c.id
        LEFT JOIN staff s ON b.staff_id = s.id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND (b.invoice_number LIKE ? OR c.name LIKE ? OR c.phone LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
    if payment_method:
        query += " AND b.payment_method = ?"
        params.append(payment_method)
    if start_date:
        query += " AND DATE(b.created_at) >= ?"
        params.append(start_date)
    if end_date:
        query += " AND DATE(b.created_at) <= ?"
        params.append(end_date)

    query += " ORDER BY b.created_at DESC"
    bills = query_db(query, params)

    # Summary totals for filtered view
    total_rev = sum(b['total_amount'] for b in bills)

    return render_template('pos/bills.html', 
        bills=bills, 
        total_rev=total_rev,
        search=search, 
        payment_method=payment_method,
        start_date=start_date,
        end_date=end_date
    )

@app.route('/bills/<int:id>')
@login_required
def bill_view(id):
    bill = query_db("""
        SELECT b.*, c.name as customer_name, c.phone as customer_phone, c.email as customer_email,
               s.name as staff_name, s.role_title as staff_role
        FROM bills b
        JOIN customers c ON b.customer_id = c.id
        LEFT JOIN staff s ON b.staff_id = s.id
        WHERE b.id = ?
    """, (id,), one=True)

    if not bill:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('bills_list'))

    items = query_db("""
        SELECT bi.*, st.name as performer_name
        FROM bill_items bi
        LEFT JOIN staff st ON bi.staff_id = st.id
        WHERE bi.bill_id = ?
    """, (id,))

    return render_template('pos/invoice_view.html', bill=bill, items=items)

@app.route('/bills/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def bill_delete(id):
    bill = query_db("SELECT * FROM bills WHERE id = ?", (id,), one=True)
    if bill:
        # Revert customer totals
        execute_db("""
            UPDATE customers 
            SET total_visits = MAX(0, total_visits - 1),
                total_spent = MAX(0.0, total_spent - ?)
            WHERE id = ?
        """, (bill['total_amount'], bill['customer_id']))
        
        execute_db("DELETE FROM bills WHERE id = ?", (id,))
        flash(f'Invoice {bill["invoice_number"]} deleted.', 'info')
    return redirect(url_for('bills_list'))

# -------------------------------------------------------------
# Customer Relationship Management (CRM)
# -------------------------------------------------------------
@app.route('/customers')
@login_required
def customers_list():
    search = request.args.get('search', '').strip()
    sort_by = request.args.get('sort', 'name') # 'name', 'spent', 'visits', 'recent'
    
    query = "SELECT * FROM customers WHERE 1=1"
    params = []
    
    if search:
        query += " AND (name LIKE ? OR phone LIKE ? OR email LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        
    if sort_by == 'spent':
        query += " ORDER BY total_spent DESC"
    elif sort_by == 'visits':
        query += " ORDER BY total_visits DESC"
    elif sort_by == 'recent':
        query += " ORDER BY created_at DESC"
    else:
        query += " ORDER BY name ASC"
        
    customers = query_db(query, params)
    return render_template('customers/index.html', customers=customers, search=search, sort_by=sort_by)

@app.route('/customers/add', methods=['GET', 'POST'])
@login_required
def customer_add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        gender = request.form.get('gender', 'Other')
        dob = request.form.get('dob') or None
        notes = request.form.get('notes', '').strip()

        if not name or not phone:
            flash('Customer Name and Phone Number are required.', 'danger')
            return render_template('customers/form.html', customer=None)

        existing = query_db("SELECT id FROM customers WHERE phone = ?", (phone,), one=True)
        if existing:
            flash(f'A customer with phone number {phone} already exists.', 'danger')
            return render_template('customers/form.html', customer=None)

        cid = execute_db("""
            INSERT INTO customers (name, phone, email, gender, dob, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, phone, email, gender, dob, notes))

        flash(f'Customer "{name}" registered successfully!', 'success')
        return redirect(url_for('customer_profile', id=cid))

    return render_template('customers/form.html', customer=None)

@app.route('/api/customers/quick-add', methods=['POST'])
@login_required
def api_customer_quick_add():
    """Allows rapid on-the-fly client creation from POS or booking modals."""
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()
    gender = data.get('gender', 'Other')
    notes = data.get('notes', '').strip()

    if not name or not phone:
        return jsonify({'success': False, 'message': 'Name and phone are required.'}), 400

    existing = query_db("SELECT id, name, phone FROM customers WHERE phone = ?", (phone,), one=True)
    if existing:
        return jsonify({'success': True, 'customer': dict(existing), 'is_existing': True})

    cid = execute_db("""
        INSERT INTO customers (name, phone, email, gender, notes)
        VALUES (?, ?, ?, ?, ?)
    """, (name, phone, email, gender, notes))

    new_cust = query_db("SELECT id, name, phone, email FROM customers WHERE id = ?", (cid,), one=True)
    return jsonify({'success': True, 'customer': dict(new_cust), 'is_existing': False})

@app.route('/customers/<int:id>')
@login_required
def customer_profile(id):
    customer = query_db("SELECT * FROM customers WHERE id = ?", (id,), one=True)
    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers_list'))

    # Appointment history
    appointments = query_db("""
        SELECT a.*, s.name as staff_name,
               (SELECT GROUP_CONCAT(srv.name, ', ') 
                FROM appointment_services asrv 
                JOIN services srv ON asrv.service_id = srv.id 
                WHERE asrv.appointment_id = a.id) as service_names
        FROM appointments a
        JOIN staff s ON a.staff_id = s.id
        WHERE a.customer_id = ?
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
    """, (id,))

    # Invoices / Billing history
    bills = query_db("""
        SELECT b.*, s.name as staff_name
        FROM bills b
        LEFT JOIN staff s ON b.staff_id = s.id
        WHERE b.customer_id = ?
        ORDER BY b.created_at DESC
    """, (id,))

    # Top availed services
    top_services = query_db("""
        SELECT bi.service_name, COUNT(*) as count, SUM(bi.total_price) as total_spent
        FROM bill_items bi
        JOIN bills b ON bi.bill_id = b.id
        WHERE b.customer_id = ?
        GROUP BY bi.service_name
        ORDER BY count DESC
        LIMIT 5
    """, (id,))

    return render_template('customers/profile.html', 
        customer=customer, 
        appointments=appointments, 
        bills=bills, 
        top_services=top_services
    )

@app.route('/customers/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def customer_edit(id):
    customer = query_db("SELECT * FROM customers WHERE id = ?", (id,), one=True)
    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers_list'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        gender = request.form.get('gender', 'Other')
        dob = request.form.get('dob') or None
        notes = request.form.get('notes', '').strip()

        if not name or not phone:
            flash('Customer Name and Phone Number are required.', 'danger')
            return render_template('customers/form.html', customer=customer)

        execute_db("""
            UPDATE customers 
            SET name = ?, phone = ?, email = ?, gender = ?, dob = ?, notes = ?
            WHERE id = ?
        """, (name, phone, email, gender, dob, notes, id))

        flash(f'Customer profile for "{name}" updated!', 'success')
        return redirect(url_for('customer_profile', id=id))

    return render_template('customers/form.html', customer=customer)

@app.route('/customers/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def customer_delete(id):
    execute_db("DELETE FROM customers WHERE id = ?", (id,))
    flash('Customer record deleted.', 'info')
    return redirect(url_for('customers_list'))

@app.route('/api/customers/search')
@login_required
def api_customers_search():
    q = request.args.get('q', '').strip()
    if not q:
        rows = query_db("SELECT id, name, phone, email FROM customers ORDER BY total_visits DESC LIMIT 10")
    else:
        rows = query_db("SELECT id, name, phone, email FROM customers WHERE name LIKE ? OR phone LIKE ? LIMIT 15", (f"%{q}%", f"%{q}%"))
    return jsonify([dict(r) for r in rows])

# -------------------------------------------------------------
# Appointment Booking System
# -------------------------------------------------------------
@app.route('/appointments')
@login_required
def appointments_list():
    view_mode = request.args.get('view', 'calendar') # 'calendar' or 'list'
    staff_id = request.args.get('staff_id')
    status = request.args.get('status')
    date_filter = request.args.get('date', datetime.date.today().strftime('%Y-%m-%d'))

    staff_list = query_db("SELECT id, name, role_title FROM staff WHERE status != 'inactive' ORDER BY name ASC")
    
    query = """
        SELECT a.*, c.name as customer_name, c.phone as customer_phone, s.name as staff_name, s.role_title as staff_role,
               (SELECT GROUP_CONCAT(srv.name, ', ') 
                FROM appointment_services asrv 
                JOIN services srv ON asrv.service_id = srv.id 
                WHERE asrv.appointment_id = a.id) as service_names
        FROM appointments a
        JOIN customers c ON a.customer_id = c.id
        JOIN staff s ON a.staff_id = s.id
        WHERE 1=1
    """
    params = []
    if staff_id and staff_id.isdigit():
        query += " AND a.staff_id = ?"
        params.append(int(staff_id))
    if status:
        query += " AND a.status = ?"
        params.append(status)
    if view_mode == 'list' and date_filter:
        query += " AND a.appointment_date = ?"
        params.append(date_filter)

    query += " ORDER BY a.appointment_date DESC, a.appointment_time ASC"
    appointments = query_db(query, params)

    return render_template('appointments/index.html',
        appointments=appointments,
        staff_list=staff_list,
        view_mode=view_mode,
        selected_staff=staff_id,
        selected_status=status,
        selected_date=date_filter
    )

@app.route('/appointments/book', methods=['GET', 'POST'])
@login_required
def appointment_book():
    customers = query_db("SELECT id, name, phone FROM customers ORDER BY name ASC")
    staff = query_db("SELECT id, name, role_title, status FROM staff WHERE status != 'inactive' ORDER BY name ASC")
    categories = query_db("SELECT * FROM categories ORDER BY name ASC")
    services = query_db("SELECT * FROM services WHERE is_active = 1 ORDER BY category_id ASC, name ASC")

    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        staff_id = request.form.get('staff_id')
        appointment_date = request.form.get('appointment_date')
        appointment_time = request.form.get('appointment_time')
        selected_service_ids = request.form.getlist('service_ids')
        notes = request.form.get('notes', '').strip()

        if not customer_id or not staff_id or not appointment_date or not appointment_time or not selected_service_ids:
            flash('Please fill all required appointment details.', 'danger')
            return render_template('appointments/form.html',
                appointment=None, customers=customers, staff=staff, categories=categories, services=services)

        # Calculate combined service duration and total price
        placeholders = ','.join('?' for _ in selected_service_ids)
        srv_rows = query_db(f"SELECT id, price, duration_min FROM services WHERE id IN ({placeholders})", selected_service_ids)
        
        total_duration = sum(s['duration_min'] for s in srv_rows)
        total_amount = sum(s['price'] for s in srv_rows)

        # Compute end time
        try:
            start_dt = datetime.datetime.strptime(f"{appointment_date} {appointment_time}", "%Y-%m-%d %H:%M")
            end_dt = start_dt + datetime.timedelta(minutes=total_duration)
            end_time = end_dt.strftime('%H:%M')
        except Exception:
            end_time = appointment_time

        # Check for slot conflicts with the selected staff member
        conflict = query_db("""
            SELECT id, appointment_time, end_time FROM appointments
            WHERE staff_id = ? AND appointment_date = ? AND status IN ('scheduled', 'in_progress')
            AND (
                (appointment_time <= ? AND end_time > ?) OR
                (appointment_time < ? AND end_time >= ?) OR
                (appointment_time >= ? AND end_time <= ?)
            )
        """, (staff_id, appointment_date, appointment_time, appointment_time, end_time, end_time, appointment_time, end_time), one=True)

        if conflict:
            flash(f'Scheduling Conflict! Stylist already has an active appointment from {conflict["appointment_time"]} to {conflict["end_time"]}. Please select another time or staff.', 'warning')
            return render_template('appointments/form.html',
                appointment=None, customers=customers, staff=staff, categories=categories, services=services)

        app_id = execute_db("""
            INSERT INTO appointments (customer_id, staff_id, appointment_date, appointment_time, end_time, status, notes, total_amount)
            VALUES (?, ?, ?, ?, ?, 'scheduled', ?, ?)
        """, (customer_id, staff_id, appointment_date, appointment_time, end_time, notes, total_amount))

        for srv in srv_rows:
            execute_db("INSERT INTO appointment_services (appointment_id, service_id, price) VALUES (?, ?, ?)",
                       (app_id, srv['id'], srv['price']))

        wa_url = generate_appointment_whatsapp_url(app_id)
        if wa_url:
            flash(Markup(f'Appointment #{app_id} booked successfully! <a href="{wa_url}" target="_blank" class="btn btn-sm btn-success fw-bold ms-2 shadow-sm"><i class="bi bi-whatsapp me-1"></i> Send WhatsApp Confirmation</a>'), 'success')
        else:
            flash('Appointment booked successfully!', 'success')
            
        return redirect(url_for('appointments_list'))

    return render_template('appointments/form.html',
        appointment=None, customers=customers, staff=staff, categories=categories, services=services)

def clean_phone_number(phone):
    """Clean phone number string for WhatsApp API (e.g. 919876543210)."""
    if not phone:
        return ''
    digits = re.sub(r'\D', '', str(phone))
    # If 10 digits (common mobile in India), prepend 91
    if len(digits) == 10:
        digits = '91' + digits
    return digits

def generate_appointment_whatsapp_url(app_id):
    """Generates pre-filled WhatsApp confirmation message URL."""
    app_data = query_db("""
        SELECT a.*, c.name as customer_name, c.phone as customer_phone,
               s.name as staff_name,
               (SELECT GROUP_CONCAT(srv.name, ', ') 
                FROM appointment_services asrv 
                JOIN services srv ON asrv.service_id = srv.id 
                WHERE asrv.appointment_id = a.id) as service_names
        FROM appointments a
        JOIN customers c ON a.customer_id = c.id
        JOIN staff s ON a.staff_id = s.id
        WHERE a.id = ?
    """, (app_id,), one=True)
    
    if not app_data:
        return None

    salon_name = get_setting('salon_name', 'Royal Elegance Hair & Beauty')
    salon_address = get_setting('salon_address', '742 Evergreen Terrace, Springfield')
    salon_phone = get_setting('salon_phone', '+91 98765 43210')
    currency_symbol = get_setting('currency_symbol', '₹')

    msg = (
        f"✨ *Appointment Confirmation - {salon_name}* ✨\n\n"
        f"Hello *{app_data['customer_name']}*,\n"
        f"Your appointment has been successfully scheduled! 🎉\n\n"
        f"📅 *Date:* {app_data['appointment_date']}\n"
        f"⏰ *Time:* {app_data['appointment_time']} to {app_data['end_time'] or '...'}\n"
        f"💇‍♀️ *Service(s):* {app_data['service_names'] or 'Salon Service'}\n"
        f"✂️ *Stylist:* {app_data['staff_name']}\n"
        f"💰 *Estimated Total:* {currency_symbol}{app_data['total_amount']:,.2f}\n\n"
        f"📍 *Address:* {salon_address}\n"
        f"📞 *Contact:* {salon_phone}\n\n"
        f"_Please arrive 5-10 minutes prior to your time. For queries or rescheduling, reply to this message._\n"
        f"Thank you for choosing {salon_name}! ✨"
    )

    phone_num = clean_phone_number(app_data['customer_phone'])
    encoded_text = urllib.parse.quote(msg)
    return f"https://api.whatsapp.com/send?phone={phone_num}&text={encoded_text}"

def generate_bill_whatsapp_url(bill_id):
    """Generates pre-filled WhatsApp digital invoice message URL."""
    bill = query_db("""
        SELECT b.*, c.name as customer_name, c.phone as customer_phone, s.name as staff_name
        FROM bills b
        JOIN customers c ON b.customer_id = c.id
        LEFT JOIN staff s ON b.staff_id = s.id
        WHERE b.id = ?
    """, (bill_id,), one=True)

    if not bill:
        return None

    items = query_db("SELECT service_name, quantity, total_price FROM bill_items WHERE bill_id = ?", (bill_id,))
    currency_symbol = get_setting('currency_symbol', '₹')
    item_lines = "\n".join([f"• {it['service_name']} (x{it['quantity']}) - {currency_symbol}{it['total_price']:,.2f}" for it in items])

    salon_name = get_setting('salon_name', 'Royal Elegance Hair & Beauty')

    msg = (
        f"🧾 *Digital Invoice Receipt - {salon_name}* 🧾\n\n"
        f"Dear *{bill['customer_name']}*,\n"
        f"Thank you for visiting us! Here is your bill summary:\n\n"
        f"📄 *Invoice #:* {bill['invoice_number']}\n"
        f"📅 *Date:* {bill['created_at']}\n"
        f"💳 *Payment Mode:* {bill['payment_method']} (PAID)\n\n"
        f"*Services Billed:*\n{item_lines}\n\n"
        f"💵 *Subtotal:* {currency_symbol}{bill['subtotal']:,.2f}\n"
        f"🏷️ *Discount:* -{currency_symbol}{bill['discount_amount']:,.2f}\n"
        f"📊 *Tax/GST ({bill['tax_rate']}%):* {currency_symbol}{bill['tax_amount']:,.2f}\n"
        f"✅ *Total Paid:* *{currency_symbol}{bill['total_amount']:,.2f}*\n\n"
        f"_{get_setting('invoice_footer', 'Thank you for choosing us!')}_\n"
        f"Have a wonderful day! 🌸"
    )

    phone_num = clean_phone_number(bill['customer_phone'])
    encoded_text = urllib.parse.quote(msg)
    return f"https://api.whatsapp.com/send?phone={phone_num}&text={encoded_text}"

@app.route('/appointments/whatsapp/<int:id>')
@login_required
def appointment_whatsapp_send(id):
    """Direct WhatsApp link for appointment confirmation."""
    url = generate_appointment_whatsapp_url(id)
    if not url:
        flash('Appointment or customer phone number not found.', 'danger')
        return redirect(url_for('appointments_list'))
    return redirect(url)

@app.route('/bills/whatsapp/<int:id>')
@login_required
def bill_whatsapp_send(id):
    """Direct WhatsApp link for digital invoice receipt."""
    url = generate_bill_whatsapp_url(id)
    if not url:
        flash('Invoice or customer phone number not found.', 'danger')
        return redirect(url_for('bills_list'))
    return redirect(url)

@app.route('/appointments/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def appointment_edit(id):
    appointment = query_db("SELECT * FROM appointments WHERE id = ?", (id,), one=True)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('appointments_list'))

    customers = query_db("SELECT id, name, phone FROM customers ORDER BY name ASC")
    staff = query_db("SELECT id, name, role_title, status FROM staff WHERE status != 'inactive' ORDER BY name ASC")
    categories = query_db("SELECT * FROM categories ORDER BY name ASC")
    services = query_db("SELECT * FROM services WHERE is_active = 1 ORDER BY category_id ASC, name ASC")
    
    current_services = query_db("SELECT service_id FROM appointment_services WHERE appointment_id = ?", (id,))
    current_service_ids = [s['service_id'] for s in current_services]

    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        staff_id = request.form.get('staff_id')
        appointment_date = request.form.get('appointment_date')
        appointment_time = request.form.get('appointment_time')
        status = request.form.get('status', 'scheduled')
        selected_service_ids = request.form.getlist('service_ids')
        notes = request.form.get('notes', '').strip()

        if not customer_id or not staff_id or not appointment_date or not appointment_time or not selected_service_ids:
            flash('Please fill all required appointment details.', 'danger')
            return render_template('appointments/form.html',
                appointment=appointment, current_service_ids=current_service_ids, customers=customers, staff=staff, categories=categories, services=services)

        placeholders = ','.join('?' for _ in selected_service_ids)
        srv_rows = query_db(f"SELECT id, price, duration_min FROM services WHERE id IN ({placeholders})", selected_service_ids)
        total_duration = sum(s['duration_min'] for s in srv_rows)
        total_amount = sum(s['price'] for s in srv_rows)

        try:
            start_dt = datetime.datetime.strptime(f"{appointment_date} {appointment_time}", "%Y-%m-%d %H:%M")
            end_dt = start_dt + datetime.timedelta(minutes=total_duration)
            end_time = end_dt.strftime('%H:%M')
        except Exception:
            end_time = appointment_time

        execute_db("""
            UPDATE appointments 
            SET customer_id = ?, staff_id = ?, appointment_date = ?, appointment_time = ?, end_time = ?, status = ?, notes = ?, total_amount = ?
            WHERE id = ?
        """, (customer_id, staff_id, appointment_date, appointment_time, end_time, status, notes, total_amount, id))

        # Refresh services junction
        execute_db("DELETE FROM appointment_services WHERE appointment_id = ?", (id,))
        for srv in srv_rows:
            execute_db("INSERT INTO appointment_services (appointment_id, service_id, price) VALUES (?, ?, ?)",
                       (id, srv['id'], srv['price']))

        flash('Appointment updated successfully!', 'success')
        return redirect(url_for('appointments_list'))

    return render_template('appointments/form.html',
        appointment=appointment, current_service_ids=current_service_ids, customers=customers, staff=staff, categories=categories, services=services)

@app.route('/appointments/update-status/<int:id>', methods=['POST'])
@login_required
def appointment_update_status(id):
    new_status = request.form.get('status')
    if new_status in ['scheduled', 'in_progress', 'completed', 'cancelled', 'no_show']:
        execute_db("UPDATE appointments SET status = ? WHERE id = ?", (new_status, id))
        flash(f'Appointment status updated to {new_status.replace("_", " ").title()}.', 'info')
    return redirect(request.referrer or url_for('appointments_list'))

@app.route('/appointments/delete/<int:id>', methods=['POST'])
@login_required
def appointment_delete(id):
    execute_db("DELETE FROM appointments WHERE id = ?", (id,))
    flash('Appointment deleted.', 'info')
    return redirect(url_for('appointments_list'))

@app.route('/api/appointments/events')
@login_required
def api_appointment_events():
    """FullCalendar JSON Feed."""
    events = query_db("""
        SELECT a.id, a.appointment_date, a.appointment_time, a.end_time, a.status, a.notes,
               c.name as customer_name, s.name as staff_name,
               (SELECT GROUP_CONCAT(srv.name, ', ') 
                FROM appointment_services asrv 
                JOIN services srv ON asrv.service_id = srv.id 
                WHERE asrv.appointment_id = a.id) as service_names
        FROM appointments a
        JOIN customers c ON a.customer_id = c.id
        JOIN staff s ON a.staff_id = s.id
        WHERE a.status != 'cancelled'
    """)

    color_map = {
        'scheduled': '#3b82f6',   # Blue
        'in_progress': '#f59e0b', # Amber
        'completed': '#10b981',   # Emerald Green
        'no_show': '#ef4444'      # Red
    }

    event_list = []
    for ev in events:
        start_iso = f"{ev['appointment_date']}T{ev['appointment_time']}:00"
        end_time_val = ev['end_time'] or ev['appointment_time']
        end_iso = f"{ev['appointment_date']}T{end_time_val}:00"
        
        event_list.append({
            'id': ev['id'],
            'title': f"{ev['customer_name']} - {ev['service_names'] or 'Service'} ({ev['staff_name']})",
            'start': start_iso,
            'end': end_iso,
            'backgroundColor': color_map.get(ev['status'], '#6b7280'),
            'borderColor': color_map.get(ev['status'], '#6b7280'),
            'extendedProps': {
                'customer': ev['customer_name'],
                'staff': ev['staff_name'],
                'services': ev['service_names'],
                'status': ev['status'],
                'notes': ev['notes']
            }
        })

    return jsonify(event_list)

# -------------------------------------------------------------
# Salon Settings
# -------------------------------------------------------------
@app.route('/settings', methods=['GET', 'POST'])
@login_required
@admin_required
def settings_page():
    if request.method == 'POST':
        set_setting('salon_name', request.form.get('salon_name', '').strip())
        set_setting('salon_tagline', request.form.get('salon_tagline', '').strip())
        set_setting('salon_address', request.form.get('salon_address', '').strip())
        set_setting('salon_phone', request.form.get('salon_phone', '').strip())
        set_setting('salon_email', request.form.get('salon_email', '').strip())
        set_setting('currency_symbol', request.form.get('currency_symbol', '$').strip())
        set_setting('tax_rate', str(float(request.form.get('tax_rate', 8.5) or 0.0)))
        set_setting('invoice_footer', request.form.get('invoice_footer', '').strip())

        # Handle Logo upload or removal
        if request.form.get('remove_logo') == '1':
            current_logo = get_setting('salon_logo', '')
            if current_logo:
                try:
                    old_path = os.path.join(app.root_path, 'static', 'uploads', current_logo)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                except Exception:
                    pass
            set_setting('salon_logo', '')
        elif 'salon_logo' in request.files:
            logo_file = request.files['salon_logo']
            if logo_file and logo_file.filename:
                ext = os.path.splitext(logo_file.filename)[1].lower()
                # Security: Disallow SVG to prevent Stored XSS via XML script injection
                ALLOWED_IMAGE_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.webp']
                if ext in ALLOWED_IMAGE_EXTENSIONS:
                    try:
                        from PIL import Image
                        # Verify image integrity and magic headers
                        img = Image.open(logo_file.stream)
                        img.verify()
                        logo_file.stream.seek(0)

                        if os.environ.get('VERCEL') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
                            upload_dir = os.path.join(tempfile.gettempdir(), 'uploads')
                        else:
                            upload_dir = os.path.join(Config.BASE_DIR, 'static', 'uploads')
                        os.makedirs(upload_dir, exist_ok=True)
                        filename = f"salon_logo{ext}"
                        filepath = os.path.join(upload_dir, filename)
                        logo_file.save(filepath)
                        set_setting('salon_logo', filename)
                    except Exception:
                        flash('Corrupt or invalid image content detected. Please upload a genuine image file.', 'danger')
                else:
                    flash('Invalid file format. Only PNG, JPG, JPEG, and WEBP images are allowed. SVG and executable formats are restricted for security.', 'danger')

        flash('Salon settings updated successfully!', 'success')
        return redirect(url_for('settings_page'))

    settings = get_all_settings()
    return render_template('settings/index.html', settings=settings)

@app.route('/static/uploads/<path:filename>')
def serve_uploaded_logo(filename):
    """Serve uploaded logo files dynamically in both local and serverless environments."""
    if os.environ.get('VERCEL') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME'):
        tmp_dir = os.path.join(tempfile.gettempdir(), 'uploads')
        if os.path.exists(os.path.join(tmp_dir, filename)):
            return send_from_directory(tmp_dir, filename)
    return send_from_directory(os.path.join(Config.BASE_DIR, 'static', 'uploads'), filename)

@app.route('/settings/clear-all-data', methods=['POST'])
@login_required
@admin_required
def settings_clear_data():
    from reset_db import clear_all_data
    clear_all_data()
    flash('All customer records, appointments, bills, staff, and transaction data have been completely cleared.', 'warning')
    return redirect(url_for('dashboard'))

# -------------------------------------------------------------
# Application Initializer
# -------------------------------------------------------------
if __name__ == '__main__':
    # Initialize DB if not exists
    if not os.path.exists(Config.DATABASE):
        import seed
        seed.seed_database()
        
    app.run(host='0.0.0.0', port=5000, debug=True)
