// Luxe Aura - Point of Sale (POS) Module

let cart = [];
let currencySymbol = '₹';

document.addEventListener('DOMContentLoaded', () => {
    // Read global settings
    const currencyEl = document.getElementById('currencySymbol');
    if (currencyEl) currencySymbol = currencyEl.value || '₹';

    // 1. Category Filter in POS
    const catButtons = document.querySelectorAll('.cat-filter-btn');
    const serviceItems = document.querySelectorAll('.pos-service-item');

    catButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            catButtons.forEach(b => b.classList.remove('active', 'btn-primary'));
            catButtons.forEach(b => b.classList.add('btn-outline-secondary'));
            
            btn.classList.add('active', 'btn-primary');
            btn.classList.remove('btn-outline-secondary');

            const catId = btn.getAttribute('data-cat-id');
            serviceItems.forEach(item => {
                if (catId === 'all' || item.getAttribute('data-category') === catId) {
                    item.style.display = 'block';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    });

    // 2. Service Search Filter
    const searchInput = document.getElementById('serviceSearchInput');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const query = e.target.value.toLowerCase().trim();
            serviceItems.forEach(item => {
                const name = item.getAttribute('data-name').toLowerCase();
                if (name.includes(query)) {
                    item.style.display = 'block';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    }

    // 3. Discount and Tax Event Listeners
    const discountValInput = document.getElementById('discountValue');
    const discountTypeSelect = document.getElementById('discountType');
    const taxRateInput = document.getElementById('taxRate');

    if (discountValInput) discountValInput.addEventListener('input', updateCartTotals);
    if (discountTypeSelect) discountTypeSelect.addEventListener('change', updateCartTotals);
    if (taxRateInput) taxRateInput.addEventListener('input', updateCartTotals);

    // 4. Quick Add Customer Modal AJAX Handler
    const quickCustomerForm = document.getElementById('quickCustomerForm');
    if (quickCustomerForm) {
        quickCustomerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const name = document.getElementById('qc_name').value.trim();
            const phone = document.getElementById('qc_phone').value.trim();
            const email = document.getElementById('qc_email').value.trim();
            const gender = document.getElementById('qc_gender').value;
            const notes = document.getElementById('qc_notes').value.trim();

            if (!name || !phone) {
                alert('Please enter both name and phone number.');
                return;
            }

            try {
                const res = await fetch('/api/customers/quick-add', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, phone, email, gender, notes })
                });
                const data = await res.json();
                if (data.success) {
                    const cust = data.customer;
                    // Add customer to select dropdown and select it
                    const customerSelect = document.getElementById('customerSelect');
                    const opt = document.createElement('option');
                    opt.value = cust.id;
                    opt.textContent = `${cust.name} (${cust.phone})`;
                    opt.selected = true;
                    customerSelect.appendChild(opt);

                    // Close modal
                    const modalEl = document.getElementById('quickCustomerModal');
                    const modal = bootstrap.Modal.getInstance(modalEl);
                    if (modal) modal.hide();
                    quickCustomerForm.reset();
                    showToast(`Customer ${cust.name} selected!`, 'success');
                } else {
                    alert(data.message || 'Failed to add customer.');
                }
            } catch (err) {
                console.error(err);
                alert('An error occurred while adding customer.');
            }
        });
    }

    // 5. Checkout Form Submission
    const checkoutBtn = document.getElementById('checkoutBtn');
    if (checkoutBtn) {
        checkoutBtn.addEventListener('click', handleCheckout);
    }

    // Check if preselected items exist (from appointment)
    if (window.INITIAL_POS_ITEMS && window.INITIAL_POS_ITEMS.length > 0) {
        window.INITIAL_POS_ITEMS.forEach(item => {
            addToCart(item.id, item.name, item.price, item.staffId || null);
        });
    }
});

// Add service to Cart
function addToCart(serviceId, serviceName, price, staffId = null) {
    const existingIndex = cart.findIndex(item => item.service_id === serviceId);
    
    // Default staff from primary staff select if not specified
    const primaryStaffSelect = document.getElementById('primaryStaffSelect');
    const defaultStaff = staffId || (primaryStaffSelect ? primaryStaffSelect.value : '');

    if (existingIndex > -1) {
        cart[existingIndex].qty += 1;
    } else {
        cart.push({
            service_id: serviceId,
            service_name: serviceName,
            price: parseFloat(price),
            qty: 1,
            staff_id: defaultStaff
        });
    }

    renderCart();
}

// Remove from Cart
function removeFromCart(index) {
    cart.splice(index, 1);
    renderCart();
}

// Change Quantity
function updateQty(index, delta) {
    cart[index].qty += delta;
    if (cart[index].qty <= 0) {
        removeFromCart(index);
    } else {
        renderCart();
    }
}

// Change Assigned Staff for specific item
function updateItemStaff(index, staffId) {
    cart[index].staff_id = staffId;
}

// Clear Cart
function clearCart() {
    if (cart.length === 0) return;
    if (confirm('Are you sure you want to clear the current cart?')) {
        cart = [];
        renderCart();
    }
}

// Render Cart Table & Computations
function renderCart() {
    const tbody = document.getElementById('cartTableBody');
    const emptyMsg = document.getElementById('emptyCartMessage');
    const staffOptionsHtml = window.STAFF_OPTIONS_HTML || '';

    if (!tbody) return;

    if (cart.length === 0) {
        tbody.innerHTML = '';
        if (emptyMsg) emptyMsg.style.display = 'block';
        updateCartTotals();
        return;
    }

    if (emptyMsg) emptyMsg.style.display = 'none';

    let html = '';
    cart.forEach((item, index) => {
        const itemTotal = (item.price * item.qty).toFixed(2);
        html += `
            <tr>
                <td class="align-middle">
                    <div class="fw-bold text-dark">${item.service_name}</div>
                    <small class="text-muted">${currencySymbol}${item.price.toFixed(2)} each</small>
                </td>
                <td class="align-middle" style="width: 140px;">
                    <select class="form-select form-select-sm" onchange="updateItemStaff(${index}, this.value)">
                        <option value="">Attending Staff...</option>
                        ${renderStaffOptions(item.staff_id)}
                    </select>
                </td>
                <td class="align-middle text-center" style="width: 120px;">
                    <div class="input-group input-group-sm">
                        <button class="btn btn-outline-secondary btn-sm px-2" onclick="updateQty(${index}, -1)">-</button>
                        <input type="text" class="form-control text-center px-1" value="${item.qty}" readonly>
                        <button class="btn btn-outline-secondary btn-sm px-2" onclick="updateQty(${index}, 1)">+</button>
                    </div>
                </td>
                <td class="align-middle text-end fw-bold text-dark">
                    ${currencySymbol}${itemTotal}
                </td>
                <td class="align-middle text-center" style="width: 40px;">
                    <button class="btn btn-sm text-danger p-0" onclick="removeFromCart(${index})" title="Remove item">
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
    updateCartTotals();
}

function renderStaffOptions(selectedStaffId) {
    if (!window.ALL_STAFF || window.ALL_STAFF.length === 0) return '';
    return window.ALL_STAFF.map(stf => `
        <option value="${stf.id}" ${String(stf.id) === String(selectedStaffId) ? 'selected' : ''}>
            ${stf.name}
        </option>
    `).join('');
}

// Calculate and update Totals
function updateCartTotals() {
    let subtotal = 0;
    cart.forEach(item => {
        subtotal += item.price * item.qty;
    });

    const discountVal = parseFloat(document.getElementById('discountValue')?.value || 0) || 0;
    const discountType = document.getElementById('discountType')?.value || 'percentage';
    const taxRate = parseFloat(document.getElementById('taxRate')?.value || 0) || 0;

    let discountAmount = 0;
    if (discountType === 'percentage') {
        discountAmount = subtotal * (discountVal / 100);
    } else {
        discountAmount = Math.min(discountVal, subtotal);
    }

    const taxable = Math.max(0, subtotal - discountAmount);
    const taxAmount = taxable * (taxRate / 100);
    const grandTotal = taxable + taxAmount;

    // Update UI elements
    const subtotalEl = document.getElementById('cartSubtotal');
    const discountEl = document.getElementById('cartDiscount');
    const taxEl = document.getElementById('cartTax');
    const grandTotalEl = document.getElementById('cartGrandTotal');
    const checkoutTotalEl = document.getElementById('modalCheckoutTotal');

    if (subtotalEl) subtotalEl.textContent = `${currencySymbol}${subtotal.toFixed(2)}`;
    if (discountEl) discountEl.textContent = `-${currencySymbol}${discountAmount.toFixed(2)}`;
    if (taxEl) taxEl.textContent = `${currencySymbol}${taxAmount.toFixed(2)}`;
    if (grandTotalEl) grandTotalEl.textContent = `${currencySymbol}${grandTotal.toFixed(2)}`;
    if (checkoutTotalEl) checkoutTotalEl.textContent = `${currencySymbol}${grandTotal.toFixed(2)}`;
}

// Process Checkout Submission
async function handleCheckout() {
    const customerId = document.getElementById('customerSelect')?.value;
    const paymentMethod = document.getElementById('paymentMethod')?.value || 'Cash';
    const primaryStaffId = document.getElementById('primaryStaffSelect')?.value;
    const discountVal = document.getElementById('discountValue')?.value || 0;
    const discountType = document.getElementById('discountType')?.value || 'percentage';
    const taxRate = document.getElementById('taxRate')?.value || 8.5;
    const notes = document.getElementById('invoiceNotes')?.value || '';
    const appointmentId = document.getElementById('appointmentId')?.value || null;

    if (!customerId) {
        alert('Please select or add a customer for this bill.');
        return;
    }

    if (cart.length === 0) {
        alert('Cart is empty. Please add at least one service to checkout.');
        return;
    }

    const checkoutBtn = document.getElementById('checkoutBtn');
    checkoutBtn.disabled = true;
    checkoutBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span> Processing...';

    const payload = {
        customer_id: customerId,
        primary_staff_id: primaryStaffId || null,
        appointment_id: appointmentId,
        items: cart,
        discount_val: discountVal,
        discount_type: discountType,
        tax_rate: taxRate,
        payment_method: paymentMethod,
        notes: notes
    };

    try {
        const response = await fetch('/pos/checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();
        if (data.success) {
            window.location.href = data.redirect_url;
        } else {
            alert(data.message || 'Checkout failed.');
            checkoutBtn.disabled = false;
            checkoutBtn.innerHTML = '<i class="bi bi-check-circle me-1"></i> Complete & Print Invoice';
        }
    } catch (err) {
        console.error(err);
        alert('An unexpected error occurred during checkout.');
        checkoutBtn.disabled = false;
        checkoutBtn.innerHTML = '<i class="bi bi-check-circle me-1"></i> Complete & Print Invoice';
    }
}
