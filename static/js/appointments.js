// Luxe Aura - Appointment Calendar & Form Interactivity

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize FullCalendar if element exists
    const calendarEl = document.getElementById('calendar');
    if (calendarEl) {
        const calendar = new FullCalendar.Calendar(calendarEl, {
            initialView: 'timeGridWeek',
            headerToolbar: {
                left: 'prev,next today',
                center: 'title',
                right: 'dayGridMonth,timeGridWeek,timeGridDay'
            },
            slotMinTime: '08:00:00',
            slotMaxTime: '21:00:00',
            allDaySlot: false,
            events: '/api/appointments/events',
            eventClick: function(info) {
                const props = info.event.extendedProps;
                const modalEl = document.getElementById('appointmentDetailModal');
                if (modalEl) {
                    document.getElementById('modalCustName').textContent = props.customer || 'N/A';
                    document.getElementById('modalStaffName').textContent = props.staff || 'N/A';
                    document.getElementById('modalServices').textContent = props.services || 'N/A';
                    document.getElementById('modalTime').textContent = info.event.start.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                    document.getElementById('modalNotes').textContent = props.notes || 'None';
                    
                    const statusBadge = document.getElementById('modalStatusBadge');
                    if (statusBadge) {
                        statusBadge.textContent = props.status.replace('_', ' ').toUpperCase();
                        statusBadge.className = `status-pill status-${props.status}`;
                    }

                    // Links
                    document.getElementById('modalEditLink').href = `/appointments/edit/${info.event.id}`;
                    document.getElementById('modalCheckoutLink').href = `/pos?appointment_id=${info.event.id}`;
                    const waBtn = document.getElementById('modalWhatsAppLink');
                    if (waBtn) waBtn.href = `/appointments/whatsapp/${info.event.id}`;

                    const modal = new bootstrap.Modal(modalEl);
                    modal.show();
                }
            }
        });
        calendar.render();
    }

    // 2. Booking Form: Multi-service dynamic duration & price calculation
    const serviceCheckboxes = document.querySelectorAll('.service-checkbox');
    if (serviceCheckboxes.length > 0) {
        serviceCheckboxes.forEach(cb => {
            cb.addEventListener('change', updateBookingSummary);
        });
        updateBookingSummary();
    }
});

function updateBookingSummary() {
    let totalMin = 0;
    let totalPrice = 0;
    let selectedCount = 0;

    const checkboxes = document.querySelectorAll('.service-checkbox:checked');
    checkboxes.forEach(cb => {
        selectedCount += 1;
        totalMin += parseInt(cb.getAttribute('data-duration') || 0);
        totalPrice += parseFloat(cb.getAttribute('data-price') || 0);
    });

    const countEl = document.getElementById('selectedServicesCount');
    const durationEl = document.getElementById('estimatedDuration');
    const totalEl = document.getElementById('estimatedTotal');

    const currencySymbol = document.getElementById('currencySymbol')?.value || '₹';
    if (countEl) countEl.textContent = selectedCount;
    if (durationEl) durationEl.textContent = `${totalMin} mins`;
    if (totalEl) totalEl.textContent = `${currencySymbol}${totalPrice.toFixed(2)}`;
}
