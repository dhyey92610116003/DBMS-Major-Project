# Luxe Aura Salon & Spa - Management Web Application

A full-stack, responsive Salon Management Web Application built with **Python (Flask)**, **SQLite3** (compatible with *DB Browser for SQLite*), **HTML5**, **CSS3 (Bootstrap 5)**, and **JavaScript (ES6+)**.

---

## 🌟 Key Features

### 1. Executive Admin Dashboard & Worker Monitoring
- **Executive KPIs**: Real-time overview of today's revenue, month-to-date income, today's appointments, pending bookings, and active customer count.
- **Worker Monitoring & Performance Hub**:
  - Live status tracking of all staff members (`Available`, `Busy / In Service`, `On Leave`, `Inactive`).
  - Active task tracker showing the ongoing appointment for each worker.
  - Completed appointments today, month's service sales generated, and commissions accrued.
- **Interactive Visualizations (Chart.js)**:
  - 7-day revenue trend line chart with smooth gradients.
  - Top revenue-generating services bar chart.
- **Recent Activity Center**: Direct action links to recent appointments and invoices.

### 2. Staff & Salary Management (Payroll & Commission)
- **Worker Profiles**: Manage stylists, roles, specialties, phone, email, working hours/shifts, base salaries, and individual commission percentages.
- **Automated Commission Engine**: Calculates commission earned from completed POS bills for any chosen month and year.
- **Payroll Payout Records**: Record base pay + commissions + bonuses - deductions with payment methods.
- **Printable Salary Slip**: View and print official staff salary slips (`/staff/salary/payslip/<id>`).

### 3. Services Management
- **Categorized Catalogue**: Hair Care & Styling, Skin Care & Facials, Massage & Spa, Nails & Manicure, Bridal & Make-up.
- **Service CRUD**: Add, edit, toggle active status, and delete services.
- **Pricing & Time Tracking**: Set service duration in minutes and prices for calendar slot computation.
- **Category Manager**: Add, customize icons, and manage service categories.

### 4. Billing & Invoicing (Point of Sale - POS)
- **Interactive POS Counter**:
  - Fast category filtering and live search across services.
  - Dynamic cart with quantity adjustments and line-item stylist assignment.
  - Quick customer selection or instant walk-in registration modal.
  - Real-time calculations: Subtotal, Custom Discount (% or fixed amount), Tax/VAT (configurable %), and Grand Total.
  - Payment options: Cash, Credit/Debit Card, UPI / QR Code, Online Transfer.
- **Invoice & Thermal Receipt System**:
  - Auto-generated unique invoice codes (`INV-YYYYMMDD-XXXX`).
  - Print-ready A4 invoice & POS receipt formats with salon branding.
  - Complete transaction log with date range filters, search, and reprint capability.

### 5. Customer Relationship Management (CRM)
- **Client Directory**: Search by name, phone number, or email; sort by lifetime spend or visit frequency.
- **Customer 360 Profile**:
  - Total visits, lifetime spend, average ticket size.
  - Complete history of past appointments and invoices.
  - Personal preferences, skin/hair allergy notes, birthday tracking.

### 6. Appointment Booking System
- **Interactive Calendar & Table Views**: FullCalendar week/day view with color-coded appointment statuses.
- **Conflict Prevention Engine**: Automatically checks for stylist schedule overlap before confirming bookings.
- **Multi-Service Selection**: Automatically sums service durations to calculate slot end times.
- **1-Click Convert to POS**: Easily bill and checkout completed appointments in the POS register.

### 7. Salon Business Settings
- Configure Salon Name, Tagline, Physical Address, Telephone, Email, Currency Symbol (`$`, `€`, `£`, `₹`, etc.), Default Tax Rate (%), and Invoice Footer Policies.

---

## 🗄️ Database Architecture (SQLite)

The system uses `salon.db`, which is 100% compatible with **DB Browser for SQLite**.

### Schema Tables:
1. `users` — Admin, manager, and receptionist user accounts with secure password hashing (`werkzeug.security`).
2. `categories` — Service categories with Bootstrap icons.
3. `services` — Service catalog with pricing, duration in minutes, and active flags.
4. `staff` — Worker directory with base salaries, commission rates, shifts, and live statuses.
5. `customers` — CRM client database with lifetime visits and spend counters.
6. `appointments` — Booking schedule with date, start time, end time, and status.
7. `appointment_services` — Junction table for multi-service bookings.
8. `bills` — POS transactions and invoices.
9. `bill_items` — Line items on each bill with recorded stylist commission.
10. `salary_payments` — Monthly payroll payment records and salary slips.
11. `salon_settings` — Key-value store for salon metadata and billing defaults.

---

## 🚀 Getting Started

1. Open a terminal or VS Code in the project directory:
   ```bash
   cd d:\clg\prectis\salon
   ```
2. Start the application:
   ```bash
   python run.py
   ```
3. Open your browser and navigate to:
   ```
   http://127.0.0.1:5000
   ```

### Default Login Credentials
| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin (Director)** | `admin` | `admin123` |
| **Receptionist** | `reception` | `reception123` |
| **Manager** | `manager` | `manager123` |

---

## 🧪 Running Automated Tests

Run the built-in test suite:
```bash
python test_app.py
```
All 9 end-to-end unit tests will verify database integrity, authentication, POS calculations, worker commissions, conflict detection, and settings.
