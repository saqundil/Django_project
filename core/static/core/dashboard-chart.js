/* رسم "مبيعات آخر 30 يومًا" في الرئيسية: أعمدة مكدّسة (كاش أسفل، على الحساب فوق) والمرتجعات أعمدة تحت الصفر،
 * بـ Chart.js المضمّن في unfold. الصافي = المبيعات − المرتجعات (يظهر في التلميح وفي "عرض كجدول").
 * الألوان مُتحقَّق منها (فحص التباين وعمى الألوان) لكل وضع على حدة، لا قلب تلقائي:
 *   فاتح (سطح #fff):      كاش #0e8fa3  على الحساب #d97706  مرتجعات #7c3aed
 *   داكن (سطح base-900):  كاش #159fb3  على الحساب #d98a1a  مرتجعات #9d7bf5
 * الأعمدة ≤ 24px، زاوية 4px عند طرف القيمة فقط، وفجوة 2px بلون السطح بين الجزأين. المفتاح HTML فوق الرسم،
 * وتلميح واحد يعرض الأجزاء والمجموع، والقيم كلها في "عرض كجدول". الوقت يجري من اليمين لليسار (RTL). */
(function () {
  'use strict';
  const canvas = document.getElementById('kpi-chart');
  const source = document.getElementById('kpi-chart-data');
  if (!canvas || !source || typeof window.Chart === 'undefined') return;

  const data = JSON.parse(source.textContent);
  const returns = data.returns || data.labels.map(() => 0);   // قيم سالبة (تحت الصفر)
  const PALETTE = {
    light: { cash: '#0e8fa3', credit: '#d97706', returns: '#7c3aed' },
    dark: { cash: '#159fb3', credit: '#d98a1a', returns: '#9d7bf5' },
  };
  const money = new Intl.NumberFormat('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 });
  const compact = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1, notation: 'compact' });
  const dayLabel = (iso) => { const [, m, d] = iso.split('-'); return `${Number(d)}/${Number(m)}`; };

  function css(name, fallback) {
    const value = getComputedStyle(canvas).getPropertyValue(name).trim();
    return value || fallback;
  }

  // الألوان الحالية للوضع (فاتح/داكن): تُقرأ من دوال الرسم، فتبديل الوضع يغيّرها ثم يعيد الرسم دون هدم الرسم
  const theme = {};
  function readTheme() {
    theme.dark = document.documentElement.classList.contains('dark');
    theme.colors = PALETTE[theme.dark ? 'dark' : 'light'];
    theme.surface = getComputedStyle(canvas.closest('.kpi-panel')).backgroundColor;
    theme.grid = css('--dash-line', '#e5e7eb');
    theme.ink = css('--dash-muted', '#6b7280');
  }
  readTheme();

  const font = { family: getComputedStyle(document.body).fontFamily, size: 12 };
  const top = (ctx) => (ctx.datasetIndex === 1 ? data.credit[ctx.dataIndex] > 0
    : data.credit[ctx.dataIndex] <= 0);   // الجزء العلوي الظاهر يأخذ الزاوية
  const radius = (ctx) => (top(ctx) ? { topLeft: 4, topRight: 4, bottomLeft: 0, bottomRight: 0 } : 0);
  // عمود المرتجعات ينزل من الصفر: الزاوية عند طرفه السفلي
  const downRadius = { topLeft: 0, topRight: 0, bottomLeft: 4, bottomRight: 4 };
  const fill = (key) => () => theme.colors[key];

  const chart = new window.Chart(canvas, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [
        { label: 'كاش', data: data.cash, backgroundColor: fill('cash'), hoverBackgroundColor: fill('cash'),
          // فجوة 2px بلون السطح فوق الكاش حين يعلوه جزء "على الحساب"
          borderColor: () => theme.surface, borderWidth: (ctx) => (data.credit[ctx.dataIndex] > 0 ? { top: 2 } : 0),
          borderSkipped: 'start', borderRadius: radius, maxBarThickness: 24 },
        { label: 'على الحساب', data: data.credit, backgroundColor: fill('credit'), hoverBackgroundColor: fill('credit'),
          borderWidth: 0, borderSkipped: 'start', borderRadius: radius, maxBarThickness: 24 },
        { label: 'مرتجعات', data: returns, backgroundColor: fill('returns'), hoverBackgroundColor: fill('returns'),
          borderWidth: 0, borderSkipped: false, borderRadius: downRadius, maxBarThickness: 24 },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
      interaction: { mode: 'index', intersect: true },
      plugins: {
        legend: { display: false },   // المفتاح HTML فوق الرسم (.kpi-legend)
        tooltip: {
          rtl: true, textDirection: 'rtl', bodyFont: font, titleFont: { ...font, weight: '600' },
          backgroundColor: () => (theme.dark ? '#1f2937' : '#111827'), padding: 10, boxPadding: 4,
          usePointStyle: true, filter: (item) => item.raw !== 0,
          callbacks: {
            title: (items) => items[0].label,
            label: (item) => ` ${item.dataset.label}: ${money.format(Math.abs(item.raw))}`,
            footer: (items) => {
              const i = items[0].dataIndex;
              const sales = data.cash[i] + data.credit[i];
              const back = -returns[i];
              return back > 0
                ? [`المبيعات: ${money.format(sales)}`, `المرتجعات: ${money.format(back)}`,
                   `الصافي: ${money.format(sales - back)}`]
                : `المجموع: ${money.format(sales)}`;
            },
            labelPointStyle: () => ({ pointStyle: 'line', rotation: 0 }),
          },
        },
      },
      scales: {
        x: {
          stacked: true, reverse: true, grid: { display: false }, border: { color: () => theme.grid },
          ticks: { color: () => theme.ink, font, maxRotation: 0, autoSkip: true, maxTicksLimit: 10,
                   callback(value) { return dayLabel(this.getLabelForValue(value)); } },
        },
        y: {
          stacked: true, position: 'right', beginAtZero: true,
          grid: { color: (c) => (c.tick.value === 0 ? theme.ink : theme.grid), lineWidth: 1 },
          border: { display: false },
          ticks: { color: () => theme.ink, font, maxTicksLimit: 6,
                   callback: (v) => '\u200E' + compact.format(v) },   // علامة LTR: "-100" لا "100-"
        },
      },
    },
  });

  // تبديل الوضع الفاتح/الداكن من زر unfold: ألوان الوضع الآخر (لا قلب تلقائي)، على نفس الرسم دون إعادة إنشائه.
  let wasDark = theme.dark;
  new MutationObserver(() => {
    const isDark = document.documentElement.classList.contains('dark');
    if (isDark !== wasDark) { wasDark = isDark; readTheme(); chart.update('none'); }
  }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
})();
