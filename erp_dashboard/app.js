/**
 * BHARAT ENTERPRISE ERP - INDUSTRIAL DESKTOP SUITE
 * Enterprise Logic & Interactive Controller
 * Traditional Business Software Architecture (Zero AI futuristic gimmicks)
 */

(function () {
  'use strict';

  // =========================================================================
  // 1. DATA MODELS & STATE
  // =========================================================================

  const APP_STATE = {
    currentBranch: 'Unit 2 - Pune (Chakan)',
    currentPeriod: 'month',
    chartView: 'monthly',
    searchQuery: '',
    statusFilter: 'ALL',
    selectedInvoices: new Set(),
    selectedInvoiceDetail: null,
  };

  // Indian B2B Sales Invoices (Realistic GST, HSN, Indian Manufacturers)
  const SALES_INVOICES = [
    {
      id: 1,
      invNo: 'INV/26-27/1048',
      date: '02 Oct 2026, 09:45 AM',
      dateShort: '02-Oct-2026',
      customer: 'Apex Precision Tools Ltd',
      city: 'Pune',
      gstin: '27AAACT9812G1ZF',
      stateCode: '27',
      hsn: '8481, 8483',
      taxable: 245000.00,
      cgst: 22050.00,
      sgst: 22050.00,
      igst: 0.00,
      total: 289100.00,
      status: 'PAID',
      eway: '241088492019',
      vehicle: 'MH-14-BT-9102',
      items: [
        { desc: 'Industrial High Pressure Control Valve DN50', hsn: '8481', qty: 10, unit: 'Nos', rate: 14500.00, taxable: 145000.00 },
        { desc: 'Precision Hardened Helical Pinion Shaft 45mm', hsn: '8483', qty: 20, unit: 'Nos', rate: 5000.00, taxable: 100000.00 }
      ]
    },
    {
      id: 2,
      invNo: 'INV/26-27/1047',
      date: '01 Oct 2026, 04:30 PM',
      dateShort: '01-Oct-2026',
      customer: 'Mahindra Auto Components Div',
      city: 'Nashik',
      gstin: '27AABCM2291F1Z2',
      stateCode: '27',
      hsn: '8708',
      taxable: 480000.00,
      cgst: 43200.00,
      sgst: 43200.00,
      igst: 0.00,
      total: 566400.00,
      status: 'PARTIAL',
      eway: '241088481028',
      vehicle: 'MH-15-EG-4481',
      items: [
        { desc: 'Machined Cast Iron Steering Knuckle Assembly', hsn: '8708', qty: 80, unit: 'Sets', rate: 6000.00, taxable: 480000.00 }
      ]
    },
    {
      id: 3,
      invNo: 'INV/26-27/1046',
      date: '30 Sep 2026, 11:20 AM',
      dateShort: '30-Sep-2026',
      customer: 'Tata Motors Transmission Division',
      city: 'Pune',
      gstin: '27AAACT2727Q1ZW',
      stateCode: '27',
      hsn: '8483',
      taxable: 890000.00,
      cgst: 80100.00,
      sgst: 80100.00,
      igst: 0.00,
      total: 1050200.00,
      status: 'PAID',
      eway: '241088390184',
      vehicle: 'MH-12-RN-1205',
      items: [
        { desc: 'Synchronizer Ring Set for Commercial Gearboxes', hsn: '8483', qty: 250, unit: 'Sets', rate: 3560.00, taxable: 890000.00 }
      ]
    },
    {
      id: 4,
      invNo: 'INV/26-27/1045',
      date: '28 Sep 2026, 02:15 PM',
      dateShort: '28-Sep-2026',
      customer: 'Kores Industrial Automation Ltd',
      city: 'Thane',
      gstin: '27AAACK1104M1Z4',
      stateCode: '27',
      hsn: '8504',
      taxable: 175000.00,
      cgst: 15750.00,
      sgst: 15750.00,
      igst: 0.00,
      total: 206500.00,
      status: 'OVERDUE',
      eway: '241088210984',
      vehicle: 'MH-04-AX-8910',
      items: [
        { desc: 'Step-down Dry Type Industrial Transformer 15kVA', hsn: '8504', qty: 2, unit: 'Nos', rate: 87500.00, taxable: 175000.00 }
      ]
    },
    {
      id: 5,
      invNo: 'INV/26-27/1044',
      date: '27 Sep 2026, 05:40 PM',
      dateShort: '27-Sep-2026',
      customer: 'Thermax Boiler Auxiliaries Pvt Ltd',
      city: 'Pune',
      gstin: '27AAACT0529H1Z0',
      stateCode: '27',
      hsn: '8404',
      taxable: 620000.00,
      cgst: 55800.00,
      sgst: 55800.00,
      igst: 0.00,
      total: 731600.00,
      status: 'PAID',
      eway: '241088102931',
      vehicle: 'MH-14-GA-6190',
      items: [
        { desc: 'High Pressure Economizer Coil Modules Grade SA210', hsn: '8404', qty: 4, unit: 'Sets', rate: 155000.00, taxable: 620000.00 }
      ]
    },
    {
      id: 6,
      invNo: 'INV/26-27/1043',
      date: '26 Sep 2026, 10:10 AM',
      dateShort: '26-Sep-2026',
      customer: 'Larsen & Toubro Heavy Eng Div',
      city: 'Mumbai',
      gstin: '27AAACL0149Q1ZG',
      stateCode: '27',
      hsn: '7308',
      taxable: 1240000.00,
      cgst: 111600.00,
      sgst: 111600.00,
      igst: 0.00,
      total: 1463200.00,
      status: 'PAID',
      eway: '241088019284',
      vehicle: 'MH-02-CP-3319',
      items: [
        { desc: 'Structural Fabricated Steel Brackets IS2062 E250', hsn: '7308', qty: 15500, unit: 'Kg', rate: 80.00, taxable: 1240000.00 }
      ]
    },
    {
      id: 7,
      invNo: 'INV/26-27/1042',
      date: '25 Sep 2026, 03:00 PM',
      dateShort: '25-Sep-2026',
      customer: 'Gabriel India Suspension Works',
      city: 'Chakan',
      gstin: '27AABCG1820E1Z6',
      stateCode: '27',
      hsn: '8714',
      taxable: 315000.00,
      cgst: 28350.00,
      sgst: 28350.00,
      igst: 0.00,
      total: 371700.00,
      status: 'OVERDUE',
      eway: '241087901824',
      vehicle: 'MH-14-EM-5120',
      items: [
        { desc: 'Chrome Plated Piston Rods Dia 12.5mm x 220mm', hsn: '8714', qty: 1500, unit: 'Pcs', rate: 210.00, taxable: 315000.00 }
      ]
    },
    {
      id: 8,
      invNo: 'INV/26-27/1041',
      date: '24 Sep 2026, 12:45 PM',
      dateShort: '24-Sep-2026',
      customer: 'Bharat Forge Precision Forgings',
      city: 'Mundhwa',
      gstin: '27AAACB0128B1ZQ',
      stateCode: '27',
      hsn: '7326',
      taxable: 560000.00,
      cgst: 50400.00,
      sgst: 50400.00,
      igst: 0.00,
      total: 660800.00,
      status: 'PARTIAL',
      eway: '241087819028',
      vehicle: 'MH-12-FC-7019',
      items: [
        { desc: 'Closed Die Hot Forged Flange Blanks Class 300', hsn: '7326', qty: 700, unit: 'Nos', rate: 800.00, taxable: 560000.00 }
      ]
    }
  ];

  // Low-Stock Inventory Master Records
  const LOW_STOCK_ITEMS = [
    {
      sku: 'MEC-BRG-6204-2RS',
      desc: 'Deep Groove Ball Bearing 20x47x14mm',
      category: 'Bearings & Bushings',
      warehouse: 'Chakan WH-A2',
      current: 42,
      min: 150,
      unit: 'Pcs',
      preferredSupplier: 'Balaji Industrial Hardware, Mumbai',
      leadDays: '2 Days',
      rate: 340.00
    },
    {
      sku: 'STL-ROD-EN8D-40',
      desc: 'EN8D Cold Rolled Bright Bar Dia 40mm',
      category: 'Raw Material Steel',
      warehouse: 'Chakan Yard-1',
      current: 180,
      min: 800,
      unit: 'Kg',
      preferredSupplier: 'Rajesh Steels & Alloys Pvt Ltd, Pune',
      leadDays: '4 Days',
      rate: 76.50
    },
    {
      sku: 'FAS-HEX-M12X50',
      desc: 'High Tensile Hex Bolt Grade 8.8 M12x50',
      category: 'Fasteners & Studs',
      warehouse: 'Chakan Bin-C4',
      current: 120,
      min: 500,
      unit: 'Pcs',
      preferredSupplier: 'Balaji Industrial Hardware, Mumbai',
      leadDays: '2 Days',
      rate: 18.50
    },
    {
      sku: 'HYD-SEAL-NBR-70',
      desc: 'Hydraulic Cylinder Piston Seal NBR 70',
      category: 'Seals & Gaskets',
      warehouse: 'Pune Store-B',
      current: 15,
      min: 80,
      unit: 'Pcs',
      preferredSupplier: 'SKF India Bearing Depot, Pune',
      leadDays: '5 Days',
      rate: 245.00
    },
    {
      sku: 'CUT-TOOL-CNMG',
      desc: 'Sandvik Carbide Inserts CNMG 120408',
      category: 'Machining Consumables',
      warehouse: 'Tool Crib #1',
      current: 8,
      min: 40,
      unit: 'Pcs',
      preferredSupplier: 'Kirloskar Pneumatic Co, Pune',
      leadDays: '3 Days',
      rate: 480.00
    }
  ];

  // Vendor Bills Due This Week
  const VENDOR_PAYABLES = [
    {
      vendor: 'Rajesh Steels & Alloys Pvt Ltd',
      billRef: 'BILL/26-27/0892',
      poRef: 'PO-26-0481',
      dueText: 'Due Tomorrow',
      isUrgent: true,
      amount: '₹ 4,85,600.00'
    },
    {
      vendor: 'Balaji Industrial Hardware',
      billRef: 'BILL/26-27/1102',
      poRef: 'PO-26-0489',
      dueText: 'Due in 2 Days',
      isUrgent: true,
      amount: '₹ 1,92,300.00'
    },
    {
      vendor: 'Kirloskar Pneumatic Co Ltd',
      billRef: 'BILL/26-27/0744',
      poRef: 'PO-26-0492',
      dueText: 'Due in 4 Days',
      isUrgent: false,
      amount: '₹ 3,45,800.00'
    },
    {
      vendor: 'SKF India Bearing Distribution',
      billRef: 'BILL/26-27/0411',
      poRef: 'PO-26-0497',
      dueText: 'Overdue 2 Days',
      isUrgent: true,
      amount: '₹ 82,400.00'
    },
    {
      vendor: 'Hindustan Petroleum Industrial Lubricants',
      billRef: 'BILL/26-27/0219',
      poRef: 'PO-26-0499',
      dueText: 'Due in 6 Days',
      isUrgent: false,
      amount: '₹ 1,42,150.00'
    }
  ];

  // Monthly Sales vs Collection Realization Data (in ₹ Lakhs)
  const MONTHLY_CHART_DATA = [
    { month: 'May 2026', sales: 48.5, collected: 44.2, target: 55.0 },
    { month: 'Jun 2026', sales: 52.8, collected: 50.1, target: 55.0 },
    { month: 'Jul 2026', sales: 56.4, collected: 53.0, target: 55.0 },
    { month: 'Aug 2026', sales: 61.2, collected: 58.6, target: 55.0 },
    { month: 'Sep 2026', sales: 64.8, collected: 59.5, target: 55.0 },
    { month: 'Oct 2026 (MTD)', sales: 58.4, collected: 53.2, target: 55.0 }
  ];

  const QUARTERLY_CHART_DATA = [
    { month: 'Q1 FY26 (Apr-Jun)', sales: 154.2, collected: 142.0, target: 165.0 },
    { month: 'Q2 FY26 (Jul-Sep)', sales: 182.4, collected: 171.1, target: 165.0 },
    { month: 'Q3 FY26 (Oct-Dec Est)', sales: 116.8, collected: 106.4, target: 165.0 }
  ];

  // =========================================================================
  // 2. DOM INITIALIZATION & EVENT BINDINGS
  // =========================================================================

  document.addEventListener('DOMContentLoaded', () => {
    initInvoicesTable();
    initLowStockTable();
    initPayablesList();
    initCanvasChart();
    initPeriodFilter();
    initTableFilters();
    initModals();
    initCommandPalette();
    initBranchSwitcher();
    initNotificationFlyout();
    initQuickActions();

    // Convenience handler for URL hash inspection
    if (window.location.hash === '#preview-invoice') {
      openInvoiceModal(SALES_INVOICES[0]);
    } else if (window.location.hash === '#preview-po') {
      openCreatePoModal(LOW_STOCK_ITEMS[0]);
    }
  });

  // =========================================================================
  // 3. TABLE RENDERING & FILTERING
  // =========================================================================

  function formatCurrencyINR(amount) {
    return '₹ ' + Number(amount).toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
  }

  function initInvoicesTable() {
    renderInvoicesTable(SALES_INVOICES);

    // Master checkbox
    const checkAll = document.getElementById('checkAllInvoices');
    if (checkAll) {
      checkAll.addEventListener('change', (e) => {
        const isChecked = e.target.checked;
        const rowChecks = document.querySelectorAll('.invoice-row-check');
        rowChecks.forEach(ch => {
          ch.checked = isChecked;
          const tr = ch.closest('tr');
          if (isChecked) {
            tr.classList.add('row-selected');
            APP_STATE.selectedInvoices.add(ch.dataset.id);
          } else {
            tr.classList.remove('row-selected');
            APP_STATE.selectedInvoices.delete(ch.dataset.id);
          }
        });
      });
    }
  }

  function renderInvoicesTable(invoices) {
    const tbody = document.getElementById('invoicesTableBody');
    if (!tbody) return;

    tbody.innerHTML = '';

    if (invoices.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="11" class="text-center" style="padding: 24px; color: var(--text-secondary);">
            No sales invoices match the selected filter criteria.
          </td>
        </tr>`;
      return;
    }

    invoices.forEach(inv => {
      const tr = document.createElement('tr');
      tr.dataset.invId = inv.id;

      // Status pill class
      let statusClass = 'paid';
      let statusLabel = 'PAID';
      if (inv.status === 'PARTIAL') {
        statusClass = 'partial';
        statusLabel = 'PARTIAL';
      } else if (inv.status === 'OVERDUE') {
        statusClass = 'overdue';
        statusLabel = 'OVERDUE';
      } else if (inv.status === 'UNPAID') {
        statusClass = 'unpaid';
        statusLabel = 'UNPAID';
      }

      tr.innerHTML = `
        <td class="text-center">
          <input type="checkbox" class="invoice-row-check" data-id="${inv.id}">
        </td>
        <td>
          <a href="javascript:void(0)" class="voucher-link invoice-view-trigger" data-id="${inv.id}">${inv.invNo}</a>
        </td>
        <td class="date" style="font-size: 11px;">${inv.date}</td>
        <td>
          <div class="customer-cell">
            <span class="customer-name">${inv.customer}</span>
            <span class="customer-gstin">${inv.gstin} &bull; ${inv.city}</span>
          </div>
        </td>
        <td class="code" style="font-size: 11px;">${inv.hsn}</td>
        <td class="text-right num">${formatCurrencyINR(inv.taxable).replace('₹ ', '')}</td>
        <td class="text-right num" style="color: var(--text-secondary);">${formatCurrencyINR(inv.cgst + inv.sgst).replace('₹ ', '')}</td>
        <td class="text-right num" style="font-weight: 700; color: var(--text-main);">${formatCurrencyINR(inv.total)}</td>
        <td class="text-center">
          <span class="status-pill ${statusClass}">${statusLabel}</span>
        </td>
        <td class="text-center">
          <span class="status-pill eway-active" title="NIC E-Way Bill Number">${inv.eway}</span>
        </td>
        <td class="text-right">
          <div class="row-actions" style="justify-content: flex-end;">
            <button type="button" class="btn-table-action invoice-view-trigger" data-id="${inv.id}" title="View Detailed GST Invoice">
              View
            </button>
            <button type="button" class="btn-table-action" onclick="window.printInvoiceId(${inv.id})" title="Print Voucher">
              Print
            </button>
          </div>
        </td>
      `;

      // Checkbox click highlight
      const chk = tr.querySelector('.invoice-row-check');
      chk.addEventListener('change', (e) => {
        if (e.target.checked) {
          tr.classList.add('row-selected');
          APP_STATE.selectedInvoices.add(String(inv.id));
        } else {
          tr.classList.remove('row-selected');
          APP_STATE.selectedInvoices.delete(String(inv.id));
        }
      });

      // View triggers
      tr.querySelectorAll('.invoice-view-trigger').forEach(el => {
        el.addEventListener('click', () => openInvoiceModal(inv));
      });

      tbody.appendChild(tr);
    });

    const badge = document.getElementById('invoiceRowCountBadge');
    if (badge) {
      badge.textContent = `${invoices.length} of 194 Vouchers`;
    }
  }

  function initTableFilters() {
    const searchInput = document.getElementById('invoiceTableSearch');
    const statusSelect = document.getElementById('invoiceStatusFilter');

    function applyFilter() {
      const q = (searchInput?.value || '').toLowerCase().trim();
      const status = statusSelect?.value || 'ALL';

      const filtered = SALES_INVOICES.filter(inv => {
        const matchesQuery = !q ||
          inv.invNo.toLowerCase().includes(q) ||
          inv.customer.toLowerCase().includes(q) ||
          inv.gstin.toLowerCase().includes(q) ||
          inv.city.toLowerCase().includes(q);

        const matchesStatus = (status === 'ALL') || (inv.status === status);

        return matchesQuery && matchesStatus;
      });

      renderInvoicesTable(filtered);
    }

    if (searchInput) {
      searchInput.addEventListener('input', applyFilter);
    }
    if (statusSelect) {
      statusSelect.addEventListener('change', applyFilter);
    }
  }

  // =========================================================================
  // 4. LOW-STOCK INVENTORY TABLE RENDERING
  // =========================================================================

  function initLowStockTable() {
    const tbody = document.getElementById('lowStockTableBody');
    if (!tbody) return;

    tbody.innerHTML = '';

    LOW_STOCK_ITEMS.forEach(item => {
      const deficit = item.min - item.current;
      const pct = Math.round((item.current / item.min) * 100);
      const fillClass = pct <= 20 ? 'crit' : (pct <= 50 ? 'warn' : 'good');

      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><span class="sku-badge">${item.sku}</span></td>
        <td style="font-weight: 500; color: var(--text-main);">${item.desc}</td>
        <td style="color: var(--text-secondary); font-size: 11px;">${item.category}</td>
        <td><span style="font-size: 11px; background-color: #f1f5f9; padding: 2px 5px; border-radius: 2px;">${item.warehouse}</span></td>
        <td class="text-right num" style="font-weight: 600; color: ${pct <= 20 ? '#dc2626' : '#d97706'};">
          ${item.current} ${item.unit}
        </td>
        <td class="text-right num" style="color: var(--text-secondary);">${item.min} ${item.unit}</td>
        <td class="text-center">
          <div class="stock-meter-wrap" style="justify-content: center;">
            <div class="stock-meter-bar" title="${pct}% of safety buffer">
              <div class="stock-meter-fill ${fillClass}" style="width: ${Math.min(pct, 100)}%;"></div>
            </div>
            <span class="reorder-qty-pill">-${deficit}</span>
          </div>
        </td>
        <td style="font-size: 11px; max-width: 170px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
          ${item.preferredSupplier}
        </td>
        <td class="text-right" style="font-size: 11px; color: var(--text-secondary);">${item.leadDays}</td>
        <td class="text-center">
          <button type="button" class="btn-reorder-action" data-sku="${item.sku}">
            + Create PO
          </button>
        </td>
      `;

      // Trigger Create PO Modal for this specific item
      tr.querySelector('.btn-reorder-action').addEventListener('click', () => {
        openCreatePoModal(item);
      });

      tbody.appendChild(tr);
    });

    // Bulk Reorder button
    const btnBulk = document.getElementById('btnBulkReorder');
    if (btnBulk) {
      btnBulk.addEventListener('click', () => {
        showToast('Bulk PO generation queued for 5 low-stock SKUs (Est. ₹ 4,12,800.00).');
      });
    }
  }

  // =========================================================================
  // 5. VENDOR PAYABLES LIST
  // =========================================================================

  function initPayablesList() {
    const container = document.getElementById('payablesListContainer');
    if (!container) return;

    container.innerHTML = '';

    VENDOR_PAYABLES.forEach(p => {
      const div = document.createElement('div');
      div.className = 'payable-row-item';
      div.innerHTML = `
        <div class="payable-vendor-info">
          <span class="payable-vendor-name" title="${p.vendor}">${p.vendor}</span>
          <span class="payable-po-ref">${p.billRef} &bull; Ref: ${p.poRef}</span>
        </div>
        <div class="payable-amount-side">
          <div class="payable-figure num">${p.amount}</div>
          <span class="payable-due-badge ${p.isUrgent ? 'urgent' : 'upcoming'}">${p.dueText}</span>
        </div>
      `;
      container.appendChild(div);
    });

    const btnSchedule = document.getElementById('btnPaymentSchedule');
    if (btnSchedule) {
      btnSchedule.addEventListener('click', () => {
        showToast('HDFC & SBI RTGS payment batch file generated for vendor clearance.');
      });
    }
  }

  // =========================================================================
  // 6. CANVAS DUAL-SERIES BUSINESS CHART
  // Traditional, clean corporate accounting chart (no neon, no gradient curves)
  // =========================================================================

  function initCanvasChart() {
    const canvas = document.getElementById('salesCollectionCanvas');
    if (!canvas) return;

    const btnMonthly = document.getElementById('btnChartMonthly');
    const btnQuarterly = document.getElementById('btnChartQuarterly');

    function drawChart() {
      const data = APP_STATE.chartView === 'monthly' ? MONTHLY_CHART_DATA : QUARTERLY_CHART_DATA;
      renderEnterpriseCanvasChart(canvas, data);
    }

    if (btnMonthly && btnQuarterly) {
      btnMonthly.addEventListener('click', () => {
        APP_STATE.chartView = 'monthly';
        btnMonthly.classList.add('active');
        btnQuarterly.classList.remove('active');
        drawChart();
      });

      btnQuarterly.addEventListener('click', () => {
        APP_STATE.chartView = 'quarterly';
        btnQuarterly.classList.add('active');
        btnMonthly.classList.remove('active');
        drawChart();
      });
    }

    // Window resize observer
    window.addEventListener('resize', drawChart);
    drawChart();
  }

  function renderEnterpriseCanvasChart(canvas, data) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.parentElement.getBoundingClientRect();
    const width = rect.width;
    const height = 200;

    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';

    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, width, height);

    // Padding
    const padLeft = 45;
    const padRight = 20;
    const padTop = 18;
    const padBottom = 28;
    const chartW = width - padLeft - padRight;
    const chartH = height - padTop - padBottom;

    // Scale calculation
    const maxVal = APP_STATE.chartView === 'monthly' ? 80 : 200; // in Lakhs
    const steps = 4;

    // Draw horizontal grid lines
    ctx.strokeStyle = '#e2e8f0';
    ctx.lineWidth = 1;
    ctx.fillStyle = '#64748b';
    ctx.font = '10px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';

    for (let i = 0; i <= steps; i++) {
      const val = (maxVal / steps) * i;
      const y = padTop + chartH - (i / steps) * chartH;

      ctx.beginPath();
      ctx.moveTo(padLeft, y);
      ctx.lineTo(width - padRight, y);
      ctx.stroke();

      ctx.fillText(`₹ ${val}L`, padLeft - 6, y);
    }

    // Target reference line
    const targetVal = APP_STATE.chartView === 'monthly' ? 55.0 : 165.0;
    const targetY = padTop + chartH - (targetVal / maxVal) * chartH;
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = '#d97706';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(padLeft, targetY);
    ctx.lineTo(width - padRight, targetY);
    ctx.stroke();
    ctx.restore();

    // Bar clusters
    const count = data.length;
    const slotW = chartW / count;
    const barW = Math.min(slotW * 0.28, 22);
    const gap = 3;

    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';

    data.forEach((d, idx) => {
      const centerX = padLeft + idx * slotW + slotW / 2;

      // Sales Bar (Navy Blue)
      const salesH = (d.sales / maxVal) * chartH;
      const salesY = padTop + chartH - salesH;
      const salesX = centerX - barW - gap / 2;

      ctx.fillStyle = '#1e3a5f'; // Navy primary
      ctx.fillRect(salesX, salesY, barW, salesH);

      // Collections Bar (Forest Green)
      const collH = (d.collected / maxVal) * chartH;
      const collY = padTop + chartH - collH;
      const collX = centerX + gap / 2;

      ctx.fillStyle = '#2b8240'; // Corporate green
      ctx.fillRect(collX, collY, barW, collH);

      // Value label on top of sales bar
      ctx.fillStyle = '#1e293b';
      ctx.font = '9.5px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
      ctx.fillText(`₹${d.sales}`, salesX + barW / 2, salesY - 11);

      // X-axis label
      ctx.fillStyle = '#475569';
      ctx.font = '10.5px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
      ctx.fillText(d.month, centerX, padTop + chartH + 7);
    });
  }

  // =========================================================================
  // 7. PERIOD FILTERING & DYNAMIC KPI RECALCULATION
  // =========================================================================

  function initPeriodFilter() {
    const pillButtons = document.querySelectorAll('.period-pill-btn');
    pillButtons.forEach(btn => {
      btn.addEventListener('click', () => {
        pillButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        const period = btn.dataset.period;
        APP_STATE.currentPeriod = period;
        updateKpiMetricsForPeriod(period);
      });
    });
  }

  function updateKpiMetricsForPeriod(period) {
    const kpiSales = document.getElementById('kpiSalesVal');
    const kpiOrders = document.getElementById('kpiOrdersVal');
    const kpiReceivables = document.getElementById('kpiReceivablesVal');
    const kpiInventory = document.getElementById('kpiInventoryVal');
    const timestamp = document.getElementById('lastUpdatedTimestamp');

    const now = new Date();
    const timeStr = now.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) +
      ', ' + now.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });

    if (timestamp) {
      timestamp.textContent = `Last updated: ${timeStr}`;
    }

    if (period === 'today') {
      if (kpiSales) kpiSales.textContent = '₹ 2,89,100.00';
      if (kpiOrders) kpiOrders.textContent = '18 Orders Today';
      if (kpiReceivables) kpiReceivables.textContent = '₹ 18,65,420.00';
      showToast('Accounting filter updated: Showing Today\'s Real-Time Dispatches.');
    } else if (period === 'week') {
      if (kpiSales) kpiSales.textContent = '₹ 14,82,400.00';
      if (kpiOrders) kpiOrders.textContent = '54 Orders This Week';
      if (kpiReceivables) kpiReceivables.textContent = '₹ 18,65,420.00';
      showToast('Accounting filter updated: Showing Current Week Operations.');
    } else if (period === 'month') {
      if (kpiSales) kpiSales.textContent = '₹ 58,42,850.00';
      if (kpiOrders) kpiOrders.textContent = '216 Orders';
      if (kpiReceivables) kpiReceivables.textContent = '₹ 18,65,420.00';
      if (kpiInventory) kpiInventory.textContent = '₹ 89,20,500.00';
      showToast('Accounting filter updated: Showing Month-To-Date (MTD).');
    } else if (period === 'fytd') {
      if (kpiSales) kpiSales.textContent = '₹ 3,42,10,000.00';
      if (kpiOrders) kpiOrders.textContent = '1,142 Orders';
      if (kpiReceivables) kpiReceivables.textContent = '₹ 18,65,420.00';
      showToast('Accounting filter updated: Showing Full FY 2026-27 Till Date.');
    }
  }

  // =========================================================================
  // 8. MODAL CONTROLS (INVOICE VIEWER, CREATE PO, SEARCH PALETTE)
  // =========================================================================

  function initModals() {
    // Invoice Modal
    const invModal = document.getElementById('taxInvoiceModal');
    const btnCloseInv = document.getElementById('btnCloseInvModal');
    const btnCloseInvSec = document.getElementById('btnModalCloseSecondary');
    const btnPrintInv = document.getElementById('btnModalPrintInvoice');

    if (btnCloseInv) btnCloseInv.addEventListener('click', () => closeModal(invModal));
    if (btnCloseInvSec) btnCloseInvSec.addEventListener('click', () => closeModal(invModal));

    if (btnPrintInv) {
      btnPrintInv.addEventListener('click', () => {
        window.print();
      });
    }

    // Create PO Modal
    const poModal = document.getElementById('createPoModal');
    const btnClosePo = document.getElementById('btnClosePoModal');
    const btnCancelPo = document.getElementById('btnCancelPoModal');
    const formPo = document.getElementById('createPoForm');

    if (btnClosePo) btnClosePo.addEventListener('click', () => closeModal(poModal));
    if (btnCancelPo) btnCancelPo.addEventListener('click', () => closeModal(poModal));

    if (formPo) {
      formPo.addEventListener('submit', (e) => {
        e.preventDefault();
        const poNum = document.getElementById('poNumberInput').value;
        const supplier = document.getElementById('poSupplierSelect').value;
        const sku = document.getElementById('poSkuInput').value;
        const qty = document.getElementById('poQtyInput').value;
        const rate = document.getElementById('poRateInput').value;
        const total = (Number(qty) * Number(rate) * 1.18).toFixed(2);

        closeModal(poModal);
        showToast(`Purchase Order ${poNum} issued to ${supplier.split(',')[0]} for ${qty} units (₹ ${total} incl. GST).`);
      });
    }

    // Global Modal Backdrop click and Esc key
    document.querySelectorAll('.modal-overlay').forEach(modal => {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) {
          closeModal(modal);
        }
      });
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-overlay.active').forEach(m => closeModal(m));
        const notif = document.getElementById('notificationsFlyout');
        if (notif) notif.classList.remove('active');
      }
    });
  }

  function openModal(modalEl) {
    if (!modalEl) return;
    modalEl.classList.add('active');
    document.body.style.overflow = 'hidden';
  }

  function closeModal(modalEl) {
    if (!modalEl) return;
    modalEl.classList.remove('active');
    document.body.style.overflow = '';
  }

  function openInvoiceModal(inv) {
    APP_STATE.selectedInvoiceDetail = inv;
    const modal = document.getElementById('taxInvoiceModal');
    if (!modal) return;

    document.getElementById('invModalNo').textContent = inv.invNo;
    document.getElementById('invModalDate').textContent = inv.dateShort;
    document.getElementById('invModalEway').textContent = inv.eway;

    // Billed to
    const billedToDiv = document.getElementById('invModalBilledTo');
    billedToDiv.innerHTML = `
      <strong>${inv.customer}</strong><br>
      Industrial Zone &bull; ${inv.city} - Maharashtra<br>
      <strong>GSTIN:</strong> ${inv.gstin}<br>
      <strong>State Code:</strong> ${inv.stateCode} (Maharashtra)
    `;

    // Items Table
    const tbody = document.getElementById('invModalItemsTbody');
    tbody.innerHTML = '';

    inv.items.forEach((item, idx) => {
      const tr = document.createElement('tr');
      const itemCgst = (item.taxable * 0.09).toFixed(2);
      const itemSgst = (item.taxable * 0.09).toFixed(2);
      const itemTotal = (item.taxable + Number(itemCgst) + Number(itemSgst)).toFixed(2);

      tr.innerHTML = `
        <td class="text-center">${idx + 1}</td>
        <td>${item.desc}</td>
        <td class="code text-center">${item.hsn}</td>
        <td class="text-right num">${item.qty} ${item.unit}</td>
        <td class="text-right num">${formatCurrencyINR(item.rate).replace('₹ ', '')}</td>
        <td class="text-right num">${formatCurrencyINR(item.taxable).replace('₹ ', '')}</td>
        <td class="text-right num" style="font-size: 10px;">${formatCurrencyINR(itemCgst).replace('₹ ', '')} (9%)</td>
        <td class="text-right num" style="font-size: 10px;">${formatCurrencyINR(itemSgst).replace('₹ ', '')} (9%)</td>
        <td class="text-right num" style="font-weight: 600;">${formatCurrencyINR(itemTotal)}</td>
      `;
      tbody.appendChild(tr);
    });

    // Summary Totals
    document.getElementById('invModalSubtotal').textContent = formatCurrencyINR(inv.taxable);
    document.getElementById('invModalCgst').textContent = formatCurrencyINR(inv.cgst);
    document.getElementById('invModalSgst').textContent = formatCurrencyINR(inv.sgst);
    document.getElementById('invModalGrandTotal').textContent = formatCurrencyINR(inv.total);

    openModal(modal);
  }

  function openCreatePoModal(item) {
    const modal = document.getElementById('createPoModal');
    if (!modal) return;

    // Generate random PO number suffix
    const poNum = `PO/26-27/${Math.floor(1000 + Math.random() * 9000)}`;
    document.getElementById('poNumberInput').value = poNum;

    if (item) {
      document.getElementById('poSkuInput').value = item.sku;
      document.getElementById('poWarehouseInput').value = item.warehouse;
      document.getElementById('poItemDescInput').value = item.desc;
      document.getElementById('poQtyInput').value = (item.min - item.current) > 0 ? (item.min - item.current) * 2 : 100;
      document.getElementById('poRateInput').value = item.rate.toFixed(2);

      const supplierSelect = document.getElementById('poSupplierSelect');
      if (supplierSelect) {
        let found = false;
        for (let opt of supplierSelect.options) {
          if (opt.value.includes(item.preferredSupplier)) {
            supplierSelect.value = opt.value;
            found = true;
            break;
          }
        }
        if (!found) {
          supplierSelect.selectedIndex = 0;
        }
      }
    }

    openModal(modal);
  }

  // Global helper for print
  window.printInvoiceId = function (id) {
    const inv = SALES_INVOICES.find(i => i.id === id);
    if (inv) {
      openInvoiceModal(inv);
      setTimeout(() => {
        window.print();
      }, 300);
    }
  };

  // =========================================================================
  // 9. COMMAND PALETTE (CTRL + K) SEARCH
  // =========================================================================

  function initCommandPalette() {
    const modal = document.getElementById('cmdPaletteModal');
    const input = document.getElementById('cmdPaletteSearch');
    const resultsList = document.getElementById('cmdResultsList');
    const headerInput = document.getElementById('globalSearchInput');

    const searchEntries = [
      { type: 'Invoice', label: 'INV/26-27/1048 - Apex Precision Tools (₹ 2,89,100)', action: () => openInvoiceModal(SALES_INVOICES[0]) },
      { type: 'Invoice', label: 'INV/26-27/1047 - Mahindra Auto Components (₹ 5,66,400)', action: () => openInvoiceModal(SALES_INVOICES[1]) },
      { type: 'Invoice', label: 'INV/26-27/1046 - Tata Motors Transmission (₹ 10,50,200)', action: () => openInvoiceModal(SALES_INVOICES[2]) },
      { type: 'Customer', label: 'Apex Precision Tools Ltd &bull; GSTIN: 27AAACT9812G1ZF', action: () => showToast('Opening Customer Ledger: Apex Precision Tools Ltd') },
      { type: 'Supplier', label: 'Rajesh Steels & Alloys Pvt Ltd &bull; Bal: ₹ 4,85,600', action: () => showToast('Opening Supplier Statement: Rajesh Steels') },
      { type: 'Inventory', label: 'SKU: MEC-BRG-6204-2RS &bull; Ball Bearing 20x47x14mm', action: () => openCreatePoModal(LOW_STOCK_ITEMS[0]) },
      { type: 'Report', label: 'GSTR-1 Monthly Return Summary &bull; Sep 2026', action: () => showToast('Navigating to GSTR-1 Outward Return Report') },
      { type: 'Report', label: 'Profit & Loss Statement &bull; FY 2026-27 Q2', action: () => showToast('Generating Financial P&L Statement') }
    ];

    function renderResults(query) {
      resultsList.innerHTML = '';
      const q = (query || '').toLowerCase().trim();

      const matched = searchEntries.filter(e => !q || e.label.toLowerCase().includes(q) || e.type.toLowerCase().includes(q));

      if (matched.length === 0) {
        resultsList.innerHTML = '<li style="padding: 12px; color: var(--text-muted); text-align: center;">No ERP entries found.</li>';
        return;
      }

      matched.forEach(item => {
        const li = document.createElement('li');
        li.className = 'cmd-result-item';
        li.innerHTML = `
          <div class="cmd-item-left">
            <span class="cmd-type-tag">${item.type}</span>
            <span style="font-size: 12px; color: var(--text-main); font-weight: 500;">${item.label}</span>
          </div>
          <span style="font-size: 10px; color: var(--text-muted); font-family: var(--font-mono);">↵ Select</span>
        `;
        li.addEventListener('click', () => {
          closeModal(modal);
          item.action();
        });
        resultsList.appendChild(li);
      });
    }

    function openPalette() {
      openModal(modal);
      input.value = '';
      renderResults('');
      setTimeout(() => input.focus(), 50);
    }

    // Ctrl + K shortcut
    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        openPalette();
      }
    });

    if (headerInput) {
      headerInput.addEventListener('click', (e) => {
        e.preventDefault();
        openPalette();
      });
      headerInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          openPalette();
        }
      });
    }

    if (input) {
      input.addEventListener('input', (e) => {
        renderResults(e.target.value);
      });
    }
  }

  // =========================================================================
  // 10. NOTIFICATION FLYOUT & TOAST MESSAGES
  // =========================================================================

  function initNotificationFlyout() {
    const btnBell = document.getElementById('btnNotificationBell');
    const flyout = document.getElementById('notificationsFlyout');
    const btnClear = document.getElementById('btnClearNotifs');
    const badge = document.getElementById('notifBadgeCount');

    if (btnBell && flyout) {
      btnBell.addEventListener('click', (e) => {
        e.stopPropagation();
        flyout.classList.toggle('active');
      });

      document.addEventListener('click', (e) => {
        if (!flyout.contains(e.target) && e.target !== btnBell) {
          flyout.classList.remove('active');
        }
      });
    }

    if (btnClear && badge) {
      btnClear.addEventListener('click', () => {
        badge.style.display = 'none';
        showToast('All compliance alerts marked as acknowledged.');
        flyout.classList.remove('active');
      });
    }
  }

  function showToast(message) {
    const toast = document.getElementById('erpToast');
    const toastMsg = document.getElementById('erpToastMsg');
    if (!toast || !toastMsg) return;

    toastMsg.textContent = message;
    toast.classList.add('active');

    clearTimeout(toast._timeout);
    toast._timeout = setTimeout(() => {
      toast.classList.remove('active');
    }, 3600);
  }

  // =========================================================================
  // 11. BRANCH SWITCHER & UTILITY ACTIONS
  // =========================================================================

  function initBranchSwitcher() {
    const btnBranch = document.getElementById('btnBranchSelect');
    const branchText = document.getElementById('activeBranchText');
    const sidebarBranch = document.getElementById('currentBranchDisplay');

    const branches = [
      'Chakan Unit 2 (Pune)',
      'Bhiwandi Central Depot (MH)',
      'Peenya Industrial Hub (Bengaluru)',
      'Sanand Facility (Gujarat)'
    ];

    let currentIdx = 0;

    if (btnBranch) {
      btnBranch.addEventListener('click', () => {
        currentIdx = (currentIdx + 1) % branches.length;
        const selected = branches[currentIdx];
        if (branchText) branchText.textContent = selected.split(' (')[0];
        if (sidebarBranch) sidebarBranch.textContent = selected;
        showToast(`Switched active factory/depot ledger to: ${selected}`);
      });
    }
  }

  function initQuickActions() {
    // Quick Create Button
    const btnQuickCreate = document.getElementById('btnQuickCreate');
    if (btnQuickCreate) {
      btnQuickCreate.addEventListener('click', () => {
        openCreatePoModal(LOW_STOCK_ITEMS[0]);
      });
    }

    // New Invoice Button in Table
    const btnNewInv = document.getElementById('btnNewInvoiceAction');
    if (btnNewInv) {
      btnNewInv.addEventListener('click', () => {
        openInvoiceModal(SALES_INVOICES[0]);
        showToast('Opening GST Tax Invoice form generator.');
      });
    }

    // Refresh Data Button
    const btnRefresh = document.getElementById('btnRefreshData');
    if (btnRefresh) {
      btnRefresh.addEventListener('click', () => {
        showToast('Syncing ledgers with Central SQL server and GST portal...');
        setTimeout(() => {
          updateKpiMetricsForPeriod(APP_STATE.currentPeriod);
          showToast('Data refreshed. All 194 invoices and stock meters synchronized.');
        }, 500);
      });
    }

    // Print Executive Report
    const btnPrintReport = document.getElementById('btnPrintDashboard');
    if (btnPrintReport) {
      btnPrintReport.addEventListener('click', () => {
        window.print();
      });
    }

    // Export CSV Utility
    const btnExport = document.getElementById('btnExportData');
    const btnExportInv = document.getElementById('btnExportInvoiceList');

    function exportToCsv() {
      const headers = ['Invoice No', 'Date', 'Customer Name', 'City', 'GSTIN', 'HSN', 'Taxable (INR)', 'CGST', 'SGST', 'Total Amount', 'Status', 'E-Way Bill'];
      const rows = SALES_INVOICES.map(i => [
        `"${i.invNo}"`,
        `"${i.date}"`,
        `"${i.customer}"`,
        `"${i.city}"`,
        `"${i.gstin}"`,
        `"${i.hsn}"`,
        i.taxable.toFixed(2),
        i.cgst.toFixed(2),
        i.sgst.toFixed(2),
        i.total.toFixed(2),
        `"${i.status}"`,
        `"${i.eway}"`
      ]);

      const csvContent = 'data:text/csv;charset=utf-8,' +
        [headers.join(','), ...rows.map(r => r.join(','))].join('\n');

      const encodedUri = encodeURI(csvContent);
      const link = document.createElement('a');
      link.setAttribute('href', encodedUri);
      link.setAttribute('download', `BharatDynamics_Sales_Ledger_${new Date().toISOString().slice(0, 10)}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      showToast('Exported sales voucher register to CSV file.');
    }

    if (btnExport) btnExport.addEventListener('click', exportToCsv);
    if (btnExportInv) btnExportInv.addEventListener('click', exportToCsv);

    // Bank reconcile button
    const btnReconcile = document.getElementById('btnReconcileBank');
    if (btnReconcile) {
      btnReconcile.addEventListener('click', () => {
        showToast('Automated BRS: 42 transactions matched with HDFC & SBI API feeds. 0 discrepancies.');
      });
    }

    // Sidebar navigation simulation
    document.querySelectorAll('.sidebar-nav .nav-link').forEach(link => {
      link.addEventListener('click', (e) => {
        document.querySelectorAll('.sidebar-nav .nav-link').forEach(l => l.classList.remove('active'));
        link.classList.add('active');
        const modName = link.querySelector('.nav-label')?.textContent || 'Dashboard';
        const breadcrumb = document.getElementById('breadcrumbModule');
        if (breadcrumb) {
          breadcrumb.textContent = `${modName} Overview`;
        }
      });
    });
  }

})();
