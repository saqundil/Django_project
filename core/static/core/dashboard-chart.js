/* رسم "مبيعات آخر 30 يومًا" في الرئيسية: أعمدة مكدّسة (كاش أسفل، على الحساب فوق) بـ Chart.js المضمّن في unfold.
 * الألوان مُتحقَّق منها (فحص التباين وعمى الألوان) لكل وضع على حدة، لا قلب تلقائي:
 *   فاتح (سطح #fff):      كاش #0e8fa3  على الحساب #d97706
 *   داكن (سطح base-900):  كاش #159fb3  على الحساب #d98a1a
 * الأعمدة ≤ 24px، زاوية 4px عند طرف القيمة فقط، وفجوة 2px بلون السطح بين الجزأين. المفتاح HTML فوق الرسم،
 * وتلميح واحد يعرض الجزأين والمجموع، والقيم كلها في "عرض كجدول". الوقت يجري من اليمين لليسار (RTL). */
(function () {
  'use strict';
  const canvas = document.getElementById('kpi-chart');
  const source = document.getElementById('kpi-chart-data');
  if (!canvas || !source || typeof window.Chart === 'undefined') return;

  const data = JSON.parse(source.textContent);
  const PALETTE = {
    light: { cash: '#0e8fa3', credit: '#d97706' },
    dark: { cash: '#159fb3', credit: '#d98a1a' },
  };
  const money = new Intl.NumberFormat('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 });
  const compact = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1, notation: 'compact' });
  const dayLabel = (iso) => { const [, m, d] = iso.split('-'); return `${Number(d)}/${Number(m)}`; };

  function css(name, fallback) {
    const value = getComputedStyle(canvas).getPropertyValue(name).trim();
    return value || fallback;
  }

  let chart = null;

  function build() {
    const dark = document.documentElement.classList.contains('dark');
    const colors = PALETTE[dark ? 'dark' : 'light'];
    const surface = getComputedStyle(canvas.closest('.kpi-panel')).backgroundColor;
    const grid = css('--dash-line', '#e5e7eb');
    const ink = css('--dash-muted', '#6b7280');
    const font = { family: getComputedStyle(document.body).fontFamily, size: 12 };
    const top = (ctx) => (ctx.datasetIndex === 1 ? data.credit[ctx.dataIndex] > 0
      : data.credit[ctx.dataIndex] <= 0);   // الجزء العلوي الظاهر يأخذ الزاوية
    const radius = (ctx) => (top(ctx) ? { topLeft: 4, topRight: 4, bottomLeft: 0, bottomRight: 0 } : 0);

    if (chart) chart.destroy();
    chart = new window.Chart(canvas, {
      type: 'bar',
      data: {
        labels: data.labels,
        datasets: [
          { label: 'كاش', data: data.cash, backgroundColor: colors.cash, hoverBackgroundColor: colors.cash,
            // فجوة 2px بلون السطح فوق الكاش حين يعلوه جزء "على الحساب"
            borderColor: surface, borderWidth: (ctx) => (data.credit[ctx.dataIndex] > 0 ? { top: 2 } : 0),
            borderSkipped: 'start', borderRadius: radius, maxBarThickness: 24 },
          { label: 'على الحساب', data: data.credit, backgroundColor: colors.credit, hoverBackgroundColor: colors.credit,
            borderWidth: 0, borderSkipped: 'start', borderRadius: radius, maxBarThickness: 24 },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
        interaction: { mode: 'index', intersect: true },
        plugins: {
          legend: { display: false },   // المفتاح HTML فوق الرسم (.kpi-legend)
          tooltip: {
            rtl: true, textDirection: 'rtl', bodyFont: font, titleFont: { ...font, weight: '600' },
            backgroundColor: dark ? '#1f2937' : '#111827', padding: 10, boxPadding: 4, usePointStyle: true,
            callbacks: {
              title: (items) => items[0].label,
              label: (item) => ` ${item.dataset.label}: ${money.format(item.raw)}`,
              footer: (items) => `المجموع: ${money.format(items.reduce((s, i) => s + i.raw, 0))}`,
              labelPointStyle: () => ({ pointStyle: 'line', rotation: 0 }),
            },
          },
        },
        scales: {
          x: {
            stacked: true, reverse: true, grid: { display: false }, border: { color: grid },
            ticks: { color: ink, font, maxRotation: 0, autoSkip: true, maxTicksLimit: 10,
                     callback(value) { return dayLabel(this.getLabelForValue(value)); } },
          },
          y: {
            stacked: true, position: 'right', beginAtZero: true,
            grid: { color: grid, lineWidth: 1 }, border: { display: false },
            ticks: { color: ink, font, maxTicksLimit: 5, callback: (v) => compact.format(v) },
          },
        },
      },
    });
  }

  build();
  // تبديل الوضع الفاتح/الداكن من زر unfold: ألوان الوضع الآخر (لا قلب تلقائي)
  let wasDark = document.documentElement.classList.contains('dark');
  new MutationObserver(() => {
    const isDark = document.documentElement.classList.contains('dark');
    if (isDark !== wasDark) { wasDark = isDark; build(); }
  }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
})();
