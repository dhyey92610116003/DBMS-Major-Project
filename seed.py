import sqlite3
import datetime
import random
from werkzeug.security import generate_password_hash
from config import Config
from db import init_db

def seed_database(db_path=None, reset=True):
    if db_path is None:
        db_path = Config.DATABASE

    print(f"Initializing and seeding database at: {db_path}...")
    init_db(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF;")
    cur = conn.cursor()

    if reset:
        for tbl in ['bill_items', 'bills', 'appointment_services', 'appointments', 'salary_payments', 'customers', 'staff', 'services', 'categories', 'users', 'salon_settings']:
            cur.execute(f"DELETE FROM {tbl};")
            cur.execute(f"DELETE FROM sqlite_sequence WHERE name='{tbl}';")
        conn.commit()

    conn.execute("PRAGMA foreign_keys = ON;")

    # 1. Seed Users
    users = [
        ('admin', generate_password_hash('admin123'), 'Administrator', 'admin@luxeaura.in', 'admin'),
        ('reception', generate_password_hash('reception123'), 'Reception Desk', 'reception@luxeaura.in', 'receptionist'),
        ('manager', generate_password_hash('manager123'), 'Manager', 'manager@luxeaura.in', 'manager')
    ]
    for u in users:
        cur.execute("""
            INSERT OR IGNORE INTO users (username, password_hash, full_name, email, role)
            VALUES (?, ?, ?, ?, ?)
        """, u)

    # 2. Seed Settings
    settings = [
        ('salon_name', 'Royal Elegance Hair & Beauty', 'Business display name'),
        ('salon_tagline', 'Luxury Hair, Skin & Wellness Experience', 'Tagline for invoices and headers'),
        ('salon_address', '742 Evergreen Terrace, Suite 101, Springfield', 'Physical address'),
        ('salon_phone', '+91 98765 43210', 'Contact telephone number'),
        ('salon_email', 'contact@royalelegance.in', 'Business email address'),
        ('currency_symbol', '₹', 'Currency symbol for display and billing'),
        ('tax_rate', '18.0', 'Default GST tax percentage'),
        ('invoice_footer', 'Thank you for choosing Royal Elegance! Follow us @royalelegance for styling tips.', 'Footer note on printed bills')
    ]
    for s in settings:
        cur.execute("""
            INSERT OR REPLACE INTO salon_settings (setting_key, setting_value, description)
            VALUES (?, ?, ?)
        """, s)

    # 3. Seed Categories
    categories = [
        ('Hair Care & Styling', 'Precision cuts, coloring, highlights, treatments, and styling.', 'bi-scissors'),
        ('Skin Care & Facials', 'Hydration, anti-aging, acne therapy, and glow facials.', 'bi-stars'),
        ('Massage & Spa', 'Therapeutic body massages, aromatherapy, and relaxation.', 'bi-heart-pulse'),
        ('Nails & Manicure', 'Gel polish, manicures, pedicures, and nail art sculpting.', 'bi-hand-index-thumb'),
        ('Bridal & Make-up', 'Bridal packages, evening glam, photoshoot makeup, and updos.', 'bi-gem')
    ]
    category_ids = {}
    for name, desc, icon in categories:
        cur.execute("INSERT OR IGNORE INTO categories (name, description, icon) VALUES (?, ?, ?)", (name, desc, icon))
        cur.execute("SELECT id FROM categories WHERE name = ?", (name,))
        category_ids[name] = cur.fetchone()[0]

    # 4. Seed Services
    services_data = [
        # Hair Care (cat 1)
        (category_ids['Hair Care & Styling'], 'Classic Haircut & Blowdry', 'Precision haircut tailored to face shape with wash and styling', 450.0, 45),
        (category_ids['Hair Care & Styling'], 'Beard Sculpting & Royal Shave', 'Beard trimming, shaping and hot towel razor shave', 300.0, 30),
        (category_ids['Hair Care & Styling'], 'Keratin Smoothening Treatment', 'Frizz-free protein hair therapy lasting up to 4 months', 3500.0, 120),
        (category_ids['Hair Care & Styling'], 'Balayage / Ombre Hair Colour', 'Hand-painted sun-kissed hair highlights with gloss toner', 4200.0, 150),
        (category_ids['Hair Care & Styling'], 'Moroccan Oil Deep Spa', 'Intense moisture hydration therapy for dry damaged hair', 1200.0, 60),
        # Skin Care (cat 2)
        (category_ids['Skin Care & Facials'], 'Hydra Glow Facial', 'Deep pore vacuum suction, exfoliation, and antioxidant serum infusion', 2200.0, 60),
        (category_ids['Skin Care & Facials'], 'Gold Radiance Facial', '24k gold leaf skin tightening, brightening and massage treatment', 1800.0, 60),
        (category_ids['Skin Care & Facials'], 'O3+ D-Tan Brightening Clean-up', 'Instant sun-tan removal, blackhead clearing, and soothing mask', 850.0, 35),
        (category_ids['Skin Care & Facials'], 'Acne Clear Treatment', 'Antibacterial tea tree high frequency therapy for acne-prone skin', 1500.0, 50),
        # Massage (cat 3)
        (category_ids['Massage & Spa'], 'Aroma Swedish Body Massage', 'Full body relaxing therapeutic oil massage with lavender aromas', 2500.0, 60),
        (category_ids['Massage & Spa'], 'Deep Tissue Muscle Relief', 'Deep pressure trigger point massage to relieve chronic stiffness', 2800.0, 75),
        (category_ids['Massage & Spa'], 'Head, Neck & Shoulder Therapy', 'Quick stress reliever targeting upper body tension knots', 750.0, 30),
        # Nails (cat 4)
        (category_ids['Nails & Manicure'], 'Deluxe Spa Pedicure', 'Herbal foot soak, exfoliating sugar scrub, callous buffing & mask', 800.0, 45),
        (category_ids['Nails & Manicure'], 'Classic Manicure', 'Hand soak, cuticle trimming, nail shaping, hand massage & buff', 600.0, 35),
        (category_ids['Nails & Manicure'], 'Gel Nail Extensions & Art', 'Full set UV-cured gel extensions with custom nail art styling', 1800.0, 75),
        # Bridal (cat 5)
        (category_ids['Bridal & Make-up'], 'HD Bridal Makeup & Hair Styling', 'Long-lasting high definition bridal makeup, lashes & floral hair styling', 8500.0, 180),
        (category_ids['Bridal & Make-up'], 'Party Glam Makeup', 'Evening party makeup with winged eyeliner, contouring & blowdry', 3000.0, 90),
        (category_ids['Bridal & Make-up'], 'Designer Saree Draping', 'Pleated professional saree/lehenga draping with pin support', 600.0, 30)
    ]
    service_ids = []
    for cat_id, name, desc, price, dur in services_data:
        cur.execute("""
            INSERT OR IGNORE INTO services (category_id, name, description, price, duration_min)
            VALUES (?, ?, ?, ?, ?)
        """, (cat_id, name, desc, price, dur))
        cur.execute("SELECT id FROM services WHERE name = ?", (name,))
        service_ids.append(cur.fetchone()[0])

    # 5. Seed Staff (5 Members)
    staff_data = [
        ('Rohan Sharma', 'rohan.sharma@luxeaura.in', '+91 98234 56781', 'Senior Hair Stylist', 'Haircut, Beard Styling & Keratin', 25000.0, 12.0, 'available', '09:00 AM - 07:00 PM', '2024-01-15'),
        ('Priya Patel', 'priya.patel@luxeaura.in', '+91 98765 12340', 'Skin & Aesthetic Specialist', 'Hydra Facial, Skin Whitening & Peels', 22000.0, 10.0, 'available', '10:00 AM - 07:00 PM', '2024-02-01'),
        ('Ananya Iyer', 'ananya.iyer@luxeaura.in', '+91 97123 45678', 'Bridal Makeup Artist', 'HD Bridal Makeup & Saree Draping', 28000.0, 15.0, 'available', '10:00 AM - 08:00 PM', '2024-01-10'),
        ('Kavita Mehta', 'kavita.mehta@luxeaura.in', '+91 99887 76655', 'Nail & Foot Spa Technician', 'Gel Nail Art, Acrylics & Pedicure', 20000.0, 10.0, 'available', '11:00 AM - 08:00 PM', '2024-03-01'),
        ('Vikram Malhotra', 'vikram.malhotra@luxeaura.in', '+91 98112 23344', 'Senior Hair Colour Specialist', 'Balayage, Highlights & Hair Botox', 26000.0, 12.0, 'available', '09:30 AM - 06:30 PM', '2024-02-15')
    ]
    staff_ids = []
    for name, email, phone, role, spec, salary, comm, status, hours, joined in staff_data:
        cur.execute("""
            INSERT OR IGNORE INTO staff (name, email, phone, role_title, specialty, base_salary, commission_rate, status, working_hours, joined_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, email, phone, role, spec, salary, comm, status, hours, joined))
        cur.execute("SELECT id FROM staff WHERE phone = ?", (phone,))
        staff_ids.append(cur.fetchone()[0])

    # 6. Seed Customers (CRM)
    customers_data = [
        ('Rahul Verma', '+91 98765 43211', 'rahul.verma@example.com', 'Male', '1992-05-14', 'Prefers classic fade and beard trim by Rohan Sharma.'),
        ('Sneha Gupta', '+91 98223 34455', 'sneha.gupta@example.com', 'Female', '1995-11-20', 'Sensitive skin, allergic to chemical bleach. Prefers Hydra Facial.'),
        ('Amit Patel', '+91 97112 23344', 'amit.patel@example.com', 'Male', '1988-03-10', 'Regular weekend visitor for Swedish massage & hair spa.'),
        ('Pooja Shah', '+91 99001 12233', 'pooja.shah@example.com', 'Female', '1996-08-25', 'Bridal package consultation for upcoming wedding season.'),
        ('Deepak Joshi', '+91 98334 45566', 'deepak.joshi@example.com', 'Male', '1990-12-05', 'Corporate regular for monthly haircut and clean-up.'),
        ('Meera Nair', '+91 97445 56677', 'meera.nair@example.com', 'Female', '1994-07-18', 'Prefers Kavita for gel nail art & pedicure.')
    ]
    customer_ids = []
    for name, phone, email, gender, dob, notes in customers_data:
        cur.execute("""
            INSERT OR IGNORE INTO customers (name, phone, email, gender, dob, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, phone, email, gender, dob, notes))
        cur.execute("SELECT id FROM customers WHERE phone = ?", (phone,))
        customer_ids.append(cur.fetchone()[0])

    # 7. Seed Appointments & POS Bills
    today = datetime.date.today()
    
    # We will generate a nice history over the last 10 days and for today and tomorrow
    appointments_seed = [
        # Past completed
        (customer_ids[0], staff_ids[0], today - datetime.timedelta(days=7), '10:00', '12:00', 'completed', 'Balayage session - customer loved the tone', [service_ids[1]]),
        (customer_ids[1], staff_ids[1], today - datetime.timedelta(days=5), '11:00', '11:30', 'completed', 'Fade and beard shaping', [service_ids[3]]),
        (customer_ids[2], staff_ids[2], today - datetime.timedelta(days=4), '14:00', '15:00', 'completed', 'Pre-wedding HydraFacial glow', [service_ids[4]]),
        (customer_ids[3], staff_ids[3], today - datetime.timedelta(days=3), '16:00', '17:30', 'completed', 'Deep tissue hot stone therapy', [service_ids[8]]),
        (customer_ids[4], staff_ids[3], today - datetime.timedelta(days=2), '13:00', '14:15', 'completed', 'Gel manicure with custom daisy nail art', [service_ids[9], service_ids[10]]),
        (customer_ids[5], staff_ids[0], today - datetime.timedelta(days=1), '10:30', '11:15', 'completed', 'Haircut and blowdry', [service_ids[0]]),
        # Today
        (customer_ids[0], staff_ids[2], today, '10:00', '11:15', 'completed', '24K Gold Facial', [service_ids[5]]),
        (customer_ids[2], staff_ids[4], today, '12:00', '15:00', 'in_progress', 'Bridal makeup trial session', [service_ids[11]]),
        (customer_ids[3], staff_ids[1], today, '15:30', '16:00', 'scheduled', 'Beard trim and quick cut', [service_ids[1]]),
        (customer_ids[5], staff_ids[3], today, '17:00', '18:00', 'scheduled', 'Gel manicure & pedicure', [service_ids[9]]),
        # Tomorrow
        (customer_ids[1], staff_ids[1], today + datetime.timedelta(days=1), '10:00', '10:30', 'scheduled', 'Routine cut', [service_ids[0]]),
        (customer_ids[3], staff_ids[2], today + datetime.timedelta(days=1), '14:00', '15:00', 'scheduled', 'Swedish massage', [service_ids[7]]),
        (customer_ids[4], staff_ids[0], today + datetime.timedelta(days=2), '11:00', '13:30', 'scheduled', 'Keratin treatment', [service_ids[2]])
    ]

    bill_counter = 1001
    for cust_id, stf_id, app_date, start_t, end_t, status, app_notes, s_ids in appointments_seed:
        # Calculate total
        cur.execute(f"SELECT SUM(price) FROM services WHERE id IN ({','.join(map(str, s_ids))})")
        total_srv_price = cur.fetchone()[0] or 0.0
        
        cur.execute("""
            INSERT INTO appointments (customer_id, staff_id, appointment_date, appointment_time, end_time, status, notes, total_amount)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (cust_id, stf_id, app_date.strftime('%Y-%m-%d'), start_t, end_t, status, app_notes, total_srv_price))
        app_id = cur.lastrowid

        for s_id in s_ids:
            cur.execute("SELECT price FROM services WHERE id = ?", (s_id,))
            p = cur.fetchone()[0]
            cur.execute("INSERT INTO appointment_services (appointment_id, service_id, price) VALUES (?, ?, ?)", (app_id, s_id, p))

        # If completed, create a bill & bill items
        if status == 'completed':
            inv_num = f"INV-{app_date.strftime('%Y%m%d')}-{bill_counter}"
            bill_counter += 1
            
            subtotal = total_srv_price
            discount = 0.0
            if subtotal > 100:
                discount = round(subtotal * 0.10, 2) # 10% discount on big bookings
            
            tax_rate = 8.5
            taxable = subtotal - discount
            tax_amt = round(taxable * (tax_rate / 100.0), 2)
            final_total = round(taxable + tax_amt, 2)
            
            pay_methods = ['Card', 'Cash', 'UPI', 'Card']
            pay_method = pay_methods[bill_counter % len(pay_methods)]
            
            bill_time = f"{app_date.strftime('%Y-%m-%d')} {start_t}:00"
            cur.execute("""
                INSERT INTO bills (invoice_number, customer_id, staff_id, appointment_id, subtotal, discount_amount, discount_type, tax_rate, tax_amount, total_amount, payment_method, payment_status, notes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Paid', ?, ?)
            """, (inv_num, cust_id, stf_id, app_id, subtotal, discount, 'percentage', tax_rate, tax_amt, final_total, pay_method, 'Paid at reception', bill_time))
            bill_id = cur.lastrowid

            # Bill items
            for s_id in s_ids:
                cur.execute("SELECT name, price FROM services WHERE id = ?", (s_id,))
                s_name, s_price = cur.fetchone()
                
                # Fetch staff commission rate
                cur.execute("SELECT commission_rate FROM staff WHERE id = ?", (stf_id,))
                c_rate = cur.fetchone()[0]
                comm_earned = round(s_price * (c_rate / 100.0), 2)

                cur.execute("""
                    INSERT INTO bill_items (bill_id, service_id, staff_id, service_name, unit_price, quantity, total_price, commission_earned)
                    VALUES (?, ?, ?, ?, ?, 1, ?, ?)
                """, (bill_id, s_id, stf_id, s_name, s_price, s_price, comm_earned))

            # Update customer visits & spend
            cur.execute("""
                UPDATE customers 
                SET total_visits = total_visits + 1, 
                    total_spent = total_spent + ?
                WHERE id = ?
            """, (final_total, cust_id))

    # 8. Seed Staff Salary Payouts (for last month)
    last_month_date = today.replace(day=1) - datetime.timedelta(days=1)
    pay_month = last_month_date.month
    pay_year = last_month_date.year
    
    for s_id in staff_ids:
        cur.execute("SELECT name, base_salary FROM staff WHERE id = ?", (s_id,))
        s_name, base_sal = cur.fetchone()
        
        # Calculate sample commission & payout
        sample_comm = round(random.uniform(250, 650), 2)
        bonus = 100.0 if sample_comm > 400 else 0.0
        deductions = 0.0
        net_pay = round(base_sal + sample_comm + bonus - deductions, 2)
        p_date = f"{pay_year}-{pay_month:02d}-28"
        
        cur.execute("""
            INSERT OR IGNORE INTO salary_payments (staff_id, pay_month, pay_year, base_salary, commission_amount, bonus, deductions, total_payout, payment_date, payment_method, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Bank Transfer', 'Paid', 'Regular monthly salary and earned commission')
        """, (s_id, pay_month, pay_year, base_sal, sample_comm, bonus, deductions, net_pay, p_date))

    conn.commit()
    conn.close()
    print("Database seeding completed successfully!")

if __name__ == '__main__':
    seed_database()
