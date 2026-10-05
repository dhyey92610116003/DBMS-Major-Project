// Luxe Aura - Dashboard Analytics Visualizations

document.addEventListener('DOMContentLoaded', () => {
    initRevenueChart();
    initTopServicesChart();
});

async function initRevenueChart() {
    const canvas = document.getElementById('revenueTrendChart');
    if (!canvas) return;

    const currencySymbol = document.getElementById('currencySymbol')?.value || '₹';
    try {
        const response = await fetch('/api/dashboard/revenue-trend');
        const data = await response.json();

        const ctx = canvas.getContext('2d');
        const gradient = ctx.createLinearGradient(0, 0, 0, 300);
        gradient.addColorStop(0, 'rgba(184, 50, 96, 0.22)');
        gradient.addColorStop(1, 'rgba(184, 50, 96, 0.01)');

        new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Revenue',
                    data: data.data,
                    borderColor: '#b83260',
                    borderWidth: 3,
                    backgroundColor: gradient,
                    fill: true,
                    tension: 0.35,
                    pointBackgroundColor: '#5c1839',
                    pointBorderColor: '#ffffff',
                    pointBorderWidth: 2,
                    pointRadius: 5,
                    pointHoverRadius: 7
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#2b1721',
                        titleFont: { family: 'Plus Jakarta Sans', size: 13 },
                        bodyFont: { family: 'Plus Jakarta Sans', size: 14, weight: 'bold' },
                        padding: 12,
                        cornerRadius: 8,
                        callbacks: {
                            label: function(context) {
                                return ` Revenue: ${currencySymbol}${context.raw.toFixed(2)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { font: { family: 'Plus Jakarta Sans', size: 12 }, color: '#78626e' }
                    },
                    y: {
                        grid: { color: '#f5ebe8' },
                        ticks: {
                            font: { family: 'Plus Jakarta Sans', size: 12 },
                            color: '#78626e',
                            callback: function(val) { return currencySymbol + val; }
                        },
                        beginAtZero: true
                    }
                }
            }
        });
    } catch (err) {
        console.error('Error loading revenue chart:', err);
    }
}

async function initTopServicesChart() {
    const canvas = document.getElementById('topServicesChart');
    if (!canvas) return;

    const currencySymbol = document.getElementById('currencySymbol')?.value || '₹';
    try {
        const response = await fetch('/api/dashboard/top-services');
        const data = await response.json();

        const ctx = canvas.getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: `Total Revenue (${currencySymbol})`,
                    data: data.revenues,
                    backgroundColor: [
                        '#5c1839',
                        '#b83260',
                        '#ee6055',
                        '#b45309',
                        '#1e7e43',
                        '#0e7490'
                    ],
                    borderRadius: 6,
                    maxBarThickness: 32
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: '#1e293b',
                        padding: 10,
                        cornerRadius: 8,
                        callbacks: {
                            label: function(context) {
                                return ` Revenue: ${currencySymbol}${context.raw.toFixed(2)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: '#f1f5f9' },
                        ticks: {
                            font: { family: 'Plus Jakarta Sans', size: 11 },
                            callback: function(val) { return currencySymbol + val; }
                        },
                        beginAtZero: true
                    },
                    y: {
                        grid: { display: false },
                        ticks: { font: { family: 'Plus Jakarta Sans', size: 12, weight: '500' }, color: '#334155' }
                    }
                }
            }
        });
    } catch (err) {
        console.error('Error loading top services chart:', err);
    }
}
