/* صفحات الطباعة: زر الطباعة، وفتح نافذة الطباعة تلقائيًا عند التحميل. */
(function () {
  'use strict';
  const button = document.getElementById('print-now');
  if (button) button.addEventListener('click', () => window.print());
  const close = document.getElementById('print-close');
  if (close) close.addEventListener('click', () => window.close());
  window.addEventListener('load', () => setTimeout(() => window.print(), 150));
})();
