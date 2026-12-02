/* صفحة الفاتورة: بعد "حفظ وطباعة إيصال" في شاشة البيع (pos.js يضع علامة في sessionStorage قبل الإرسال)
 * يُحمَّل الإيصال 80mm في iframe مخفي، وصفحته تفتح نافذة الطباعة بنفسها (print.js). العلامة تُقرأ مرة واحدة،
 * وصالحة دقيقتين فقط، فلا تطبع فاتورة أخرى تُفتح لاحقًا. */
(function () {
  'use strict';
  const KEY = 'pos:print-receipt-after-save';
  const MAX_AGE_MS = 2 * 60 * 1000;
  const page = document.getElementById('content-main');
  if (!page || !page.dataset.receiptUrl) return;

  let stamp = null;
  try {
    stamp = sessionStorage.getItem(KEY);
    sessionStorage.removeItem(KEY);
  } catch (err) {
    return;
  }
  if (!stamp || Date.now() - Number(stamp) > MAX_AGE_MS) return;

  const notice = document.getElementById('print-notice');
  if (notice) notice.hidden = false;
  const frame = document.createElement('iframe');
  frame.src = page.dataset.receiptUrl;
  frame.title = 'إيصال للطباعة';
  frame.setAttribute('aria-hidden', 'true');
  frame.tabIndex = -1;
  frame.style.cssText = 'position:fixed;width:0;height:0;border:0;visibility:hidden;';
  document.body.appendChild(frame);
})();
