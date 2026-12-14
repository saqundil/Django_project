/* شاشة البيع — JavaScript عادي بلا مكتبات.
 * قواعد ثابتة:
 *  - كل نص قادم من البيانات يُعرض عبر textContent فقط، لا innerHTML.
 *  - Enter لا يحفظ أبدًا: ينقل للحقل التالي. الحفظ عبر F9 أو زر "حفظ الفاتورة" ثم تأكيد صريح.
 *  - الأرقام هنا للعرض فقط؛ الخادم يعيد حساب كل شيء.
 *  - "حفظ وطباعة إيصال" (Shift+F9) نفس الحفظ تمامًا؛ الفرق علامة في sessionStorage تقرؤها صفحة الفاتورة
 *    بعد التحويل إليها (sales/static/sales/detail.js) فتطبع الإيصال. لا تغيير في ما يُرسل للخادم.
 */
(function () {
  'use strict';

  const state = JSON.parse(document.getElementById('pos-state').textContent);
  const urls = JSON.parse(document.getElementById('pos-urls').textContent);
  const $ = (id) => document.getElementById(id);

  const el = {
    branch: $('branch'), kindBtns: Array.from(document.querySelectorAll('.kind-btn')),
    customerInput: $('customer-input'), customerResults: $('customer-results'),
    customerClear: $('customer-clear'), customerNew: $('customer-new'),
    customerInfo: $('customer-info'), customerPhone: $('customer-phone'), customerBalance: $('customer-balance'),
    customerHint: $('customer-hint'),
    date: $('sale-date'), body: $('items-body'), rowTemplate: $('row-template'), addRow: $('add-row'),
    subtotal: $('subtotal'), discount: $('discount'), total: $('total'),
    creditBlock: $('credit-block'), paid: $('paid'), remaining: $('remaining'), balanceAfter: $('balance-after'),
    save: $('save-btn'), savePrint: $('save-print-btn'), nonField: $('non-field-errors'),
    printNote: $('cf-print-note'), keysDialog: $('keys-dialog'), keysOpen: $('pos-keys-open'), keysClose: $('keys-close'),
    confirm: $('confirm-dialog'), cfConfirm: $('cf-confirm'), cfBack: $('cf-back'),
    ncDialog: $('customer-dialog'), ncName: $('nc-name'), ncPhone: $('nc-phone'),
    ncSave: $('nc-save'), ncCancel: $('nc-cancel'),
    form: $('sale-form'), hidden: $('hidden-fields'),
  };

  // ------------------------------------------------------------ أرقام (بالألف: 1.250 → 1250)

  const ARABIC_DIGITS = '٠١٢٣٤٥٦٧٨٩';
  const EXT_DIGITS = '۰۱۲۳۴۵۶۷۸۹';

  function normalizeNumber(text) {
    let out = '';
    for (const ch of String(text == null ? '' : text).trim()) {
      let i = ARABIC_DIGITS.indexOf(ch);
      if (i < 0) i = EXT_DIGITS.indexOf(ch);
      if (i >= 0) out += String(i);
      else if (ch === '٫') out += '.';
      else if (ch === ',' || ch === '٬' || ch === ' ') continue;
      else out += ch;
    }
    return out;
  }

  /** نص → عدد صحيح بالألف، أو null إن كان فارغًا، أو NaN إن كان غير صالح. */
  function toMilli(text) {
    const s = normalizeNumber(text);
    if (s === '') return null;
    if (!/^-?\d*\.?\d*$/.test(s) || s === '.' || s === '-') return NaN;
    return Math.round(parseFloat(s) * 1000);
  }

  function fmt(milli) {
    if (milli == null || Number.isNaN(milli)) return '—';
    const neg = milli < 0;
    const abs = Math.abs(Math.round(milli));
    const intPart = Math.floor(abs / 1000).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    const frac = (abs % 1000).toString().padStart(3, '0');
    return (neg ? '-' : '') + intPart + '.' + frac;
  }

  function fmtQty(milli) {
    if (milli == null || Number.isNaN(milli)) return '—';
    return fmt(milli).replace(/\.?0+$/, '');
  }

  const lineMilli = (qty, price) => (qty == null || price == null || Number.isNaN(qty) || Number.isNaN(price))
    ? 0 : Math.round((qty * price) / 1000);

  // ------------------------------------------------------------ الشبكة

  async function getJSON(url, params) {
    const query = new URLSearchParams();
    for (const [key, value] of Object.entries(params || {})) {
      if (Array.isArray(value)) value.forEach((v) => query.append(key, v));
      else if (value != null && value !== '') query.append(key, value);
    }
    const response = await fetch(url + '?' + query.toString(), {
      headers: { Accept: 'application/json' }, credentials: 'same-origin',
    });
    return readJSON(response);
  }

  const SESSION_EXPIRED = 'انتهت الجلسة، سجّل الدخول';

  async function readJSON(response) {
    const type = response.headers.get('Content-Type') || '';
    if (response.status === 401) {
      // L1: روابط api/ ترجع 401 JSON لمن انتهت جلسته، ومعه رابط الدخول
      const data = type.includes('application/json') ? await response.json() : {};
      const error = new Error(SESSION_EXPIRED);
      error.loginUrl = data.login_url || null;
      throw error;
    }
    if (response.redirected || !type.includes('application/json')) {
      throw new Error(response.status === 403 ? 'لا تملك صلاحية هذه العملية.' : SESSION_EXPIRED);
    }
    const data = await response.json();
    return { ok: response.ok, status: response.status, data };
  }

  function showGlobalError(message, loginUrl) {
    el.nonField.replaceChildren();
    const li = document.createElement('li');
    li.textContent = message;
    if (loginUrl) {
      // نافذة جديدة حتى لا تضيع الفاتورة المفتوحة؛ بعد الدخول تُعاد المحاولة هنا
      const link = document.createElement('a');
      link.href = loginUrl;
      link.target = '_blank';
      link.rel = 'noopener';
      link.textContent = 'فتح صفحة الدخول';
      li.append(' — ', link);
    }
    el.nonField.appendChild(li);
    el.nonField.hidden = false;
  }

  function clearGlobalErrors() {
    el.nonField.replaceChildren();
    el.nonField.hidden = true;
  }

  // ------------------------------------------------------------ قائمة بحث (combobox)

  let comboCounter = 0;

  /**
   * opts.search(q) → Promise<items>, opts.renderItem(item, li), opts.onPick(item)
   * يرجع كائنًا فيه handleKey(e) → true إن تعامل مع المفتاح.
   */
  function makeCombo(input, list, opts) {
    const id = 'combo-' + (++comboCounter);
    list.id = list.id || id;
    input.setAttribute('aria-controls', list.id);
    let items = [];
    let active = -1;
    let seq = 0;
    let timer = null;
    let pending = false;

    function close() {
      list.hidden = true;
      list.replaceChildren();
      items = [];
      active = -1;
      input.setAttribute('aria-expanded', 'false');
      input.removeAttribute('aria-activedescendant');
    }

    function setActive(index) {
      const lis = list.children;
      if (active >= 0 && lis[active]) lis[active].classList.remove('active');
      active = index;
      if (active >= 0 && lis[active]) {
        lis[active].classList.add('active');
        lis[active].scrollIntoView({ block: 'nearest' });
        input.setAttribute('aria-activedescendant', lis[active].id);
      }
    }

    function show(results) {
      list.replaceChildren();
      items = results;
      if (!results.length) {
        const li = document.createElement('li');
        li.className = 'empty';
        li.textContent = 'لا نتائج';
        list.appendChild(li);
      }
      results.forEach((item, index) => {
        const li = document.createElement('li');
        li.id = list.id + '-opt-' + index;
        li.setAttribute('role', 'option');
        opts.renderItem(item, li);
        li.addEventListener('mousedown', (e) => { e.preventDefault(); pick(index); });
        list.appendChild(li);
      });
      list.hidden = false;
      input.setAttribute('aria-expanded', 'true');
      setActive(results.length ? 0 : -1);
    }

    function pick(index) {
      const item = items[index];
      close();
      if (item) opts.onPick(item);
    }

    async function run(now) {
      clearTimeout(timer);
      const q = input.value.trim();
      if (!q) { close(); return; }
      const mySeq = ++seq;
      pending = true;
      const go = async () => {
        try {
          const results = await opts.search(q);
          if (mySeq === seq && document.activeElement === input) show(results);
        } catch (err) {
          showGlobalError(err.message, err.loginUrl);
        } finally {
          if (mySeq === seq) pending = false;
        }
      };
      if (now) await go(); else timer = setTimeout(go, 180);
    }

    input.addEventListener('input', () => run(false));
    input.addEventListener('blur', () => setTimeout(close, 120));

    return {
      close,
      isOpen: () => !list.hidden,
      /** Enter والأسهم و Escape داخل النتائج. */
      handleKey(e) {
        const open = !list.hidden;
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
          if (!open) { if (input.value.trim()) run(true); e.preventDefault(); return true; }
          if (items.length) {
            const step = e.key === 'ArrowDown' ? 1 : -1;
            setActive((active + step + items.length) % items.length);
          }
          e.preventDefault();
          return true;
        }
        if (e.key === 'Escape' && open) { close(); e.preventDefault(); return true; }
        if (e.key === 'Enter') {
          if (open && active >= 0) { e.preventDefault(); pick(active); return true; }
          if (open && !items.length) { e.preventDefault(); return true; }
          if (opts.hasText() && !opts.hasSelection()) {
            // نص مكتوب بلا اختيار: نبحث فورًا ونعرض النتائج، ولا ننتقل قبل الاختيار
            e.preventDefault();
            if (!pending) run(true);
            return true;
          }
        }
        return false;
      },
    };
  }

  // ------------------------------------------------------------ رأس الفاتورة

  let customer = state.customer;  // {id, name, phone, balance}

  function branchName() {
    const option = el.branch.selectedOptions[0];
    return option && option.value ? option.textContent : '';
  }

  function setKind(kind, focusIt) {
    state.kind = kind;
    el.kindBtns.forEach((btn) => {
      const on = btn.dataset.kind === kind;
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
      btn.classList.toggle('on', on);
      btn.tabIndex = on ? 0 : -1;
      if (on && focusIt) btn.focus();
    });
    const credit = kind === 'credit';
    el.creditBlock.hidden = !credit;
    el.customerHint.textContent = credit ? '(مطلوب في بيع الحساب)' : '(اختياري في الكاش)';
    document.body.classList.toggle('is-credit', credit);
    recalc();
  }

  function renderCustomer() {
    if (customer) {
      el.customerInput.value = customer.name;
      el.customerInfo.hidden = false;
      el.customerPhone.textContent = customer.phone || '';
      el.customerBalance.textContent = fmt(toMilli(customer.balance));
      el.customerClear.hidden = false;
      el.customerInput.classList.add('has-value');
    } else {
      el.customerInfo.hidden = true;
      el.customerClear.hidden = true;
      el.customerInput.classList.remove('has-value');
    }
  }

  function setCustomer(value) {
    const changed = (customer && customer.id) !== (value && value.id);
    customer = value;
    renderCustomer();
    setError('customer', []);
    if (changed) refreshRows();
    recalc();
  }

  const customerCombo = makeCombo(el.customerInput, el.customerResults, {
    search: async (q) => (await getJSON(urls.customers, { q })).data.results,
    renderItem(item, li) {
      const name = document.createElement('b');
      name.textContent = item.name;
      const phone = document.createElement('span');
      phone.className = 'muted';
      phone.dir = 'ltr';
      phone.textContent = item.phone || '';
      const balance = document.createElement('span');
      balance.className = 'res-extra';
      balance.textContent = 'الرصيد: ' + fmt(toMilli(item.balance));
      li.append(name, ' ', phone, balance);
    },
    onPick(item) {
      setCustomer(item);
      focusRowField(rows[0] || addRow(), 'product');
    },
    hasText: () => el.customerInput.value.trim() !== '',
    hasSelection: () => !!customer && el.customerInput.value === customer.name,
  });

  el.customerInput.addEventListener('input', () => {
    if (customer) setCustomer(null);
  });
  el.customerClear.addEventListener('click', () => {
    el.customerInput.value = '';
    setCustomer(null);
    el.customerInput.focus();
  });

  el.branch.addEventListener('change', () => {
    setError('branch', []);
    el.branch.classList.toggle('empty', !el.branch.value);
    refreshRows();
  });

  el.kindBtns.forEach((btn) => {
    btn.addEventListener('click', () => setKind(btn.dataset.kind, false));
  });

  // ------------------------------------------------------------ البنود

  const rows = [];

  function addRow(data) {
    const tr = el.rowTemplate.content.firstElementChild.cloneNode(true);
    const row = {
      tr,
      product: null, priceEdited: false,
      inProduct: tr.querySelector('.in-product'), inQty: tr.querySelector('.in-qty'),
      inPrice: tr.querySelector('.in-price'), list: tr.querySelector('.combo-results'),
      unit: tr.querySelector('.c-unit'), avail: tr.querySelector('.c-avail'),
      total: tr.querySelector('.c-total'), warn: tr.querySelector('.stock-warn'),
      num: tr.querySelector('.c-num'),
    };
    row.combo = makeCombo(row.inProduct, row.list, {
      search: async (q) => (await getJSON(urls.products, { q, branch: el.branch.value })).data.results,
      renderItem(item, li) {
        const name = document.createElement('b');
        name.textContent = item.name;
        const unit = document.createElement('span');
        unit.className = 'muted';
        unit.textContent = item.unit;
        const extra = document.createElement('span');
        extra.className = 'res-extra';
        extra.textContent = 'المتوفر: ' + fmtQty(toMilli(item.available)) + ' · السعر: ' + fmt(toMilli(item.default_price));
        if (item.available != null && toMilli(item.available) <= 0) extra.classList.add('neg');
        li.append(name, ' ', unit, extra);
      },
      onPick(item) { pickProduct(row, item); focusRowField(row, 'qty'); },
      hasText: () => row.inProduct.value.trim() !== '',
      hasSelection: () => !!row.product && row.inProduct.value === row.product.name,
    });

    row.inProduct.addEventListener('input', () => {
      if (row.product) {
        row.product = null;
        renderRow(row);
        recalc();
      }
    });
    row.inQty.addEventListener('input', () => { setRowError(row, 'qty', []); recalc(); });
    row.inPrice.addEventListener('input', () => {
      row.priceEdited = true;
      setRowError(row, 'unit_price', []);
      recalc();
    });
    tr.querySelector('.del-row').addEventListener('click', () => deleteRow(row, 'product'));
    [row.inProduct, row.inQty, row.inPrice].forEach((input) => {
      input.addEventListener('focus', () => {
        rows.forEach((r) => r.tr.classList.toggle('current', r === row));
        if (input !== row.inProduct) input.select();
      });
    });

    if (data) {
      row.product = data.product;
      row.inProduct.value = data.product ? data.product.name : '';
      row.inQty.value = data.qty || '';
      row.inPrice.value = data.unit_price || '';
      row.priceEdited = !!data.price_edited;
    }
    rows.push(row);
    el.body.appendChild(tr);
    renumber();
    renderRow(row);
    if (data && data.errors) {
      for (const [field, messages] of Object.entries(data.errors)) setRowError(row, field, messages);
    }
    return row;
  }

  function renumber() {
    rows.forEach((row, index) => { row.num.textContent = String(index + 1); });
  }

  function renderRow(row) {
    const p = row.product;
    row.unit.textContent = p ? p.unit : '';
    row.avail.textContent = p && p.available != null ? fmtQty(toMilli(p.available)) : (p ? '—' : '');
    row.avail.classList.toggle('neg', !!(p && p.available != null && toMilli(p.available) <= 0));
    row.inProduct.classList.toggle('picked', !!p);
  }

  async function pickProduct(row, item) {
    row.product = item;
    row.inProduct.value = item.name;
    row.priceEdited = false;
    row.inPrice.value = item.default_price;
    setRowError(row, 'product', []);
    renderRow(row);
    recalc();
    if (customer) {
      const customerId = customer.id;
      try {
        const { data } = await getJSON(urls.prices, { customer: customerId, product: item.id });
        const price = data.prices && data.prices[String(item.id)];
        // الرد قد يتأخر: لا نكتب فوق سعر عدّله الموظف، ولا نطبّقه إن تغيّر الصنف أو الزبون
        if (price != null && row.product === item && !row.priceEdited && customer && customer.id === customerId) {
          row.inPrice.value = price;
          recalc();
        }
      } catch (err) { showGlobalError(err.message, err.loginUrl); }
    }
  }

  /** بعد تغيير الفرع أو الزبون: المتوفر في كل السطور، والسعر المقترح في السطور غير المعدّلة يدويًا. */
  let refreshSeq = 0;
  async function refreshRows() {
    const picked = rows.filter((r) => r.product);
    if (!picked.length) { recalc(); return; }
    const mySeq = ++refreshSeq;
    const ids = Array.from(new Set(picked.map((r) => r.product.id)));
    try {
      const [products, prices] = await Promise.all([
        getJSON(urls.products, { ids: ids.join(','), branch: el.branch.value }),
        getJSON(urls.prices, { customer: customer ? customer.id : '', product: ids }),
      ]);
      if (mySeq !== refreshSeq) return;
      const byId = new Map(products.data.results.map((p) => [p.id, p]));
      for (const row of rows) {
        if (!row.product) continue;
        const fresh = byId.get(row.product.id);
        if (fresh) row.product = fresh;
        const price = prices.data.prices && prices.data.prices[String(row.product.id)];
        if (!row.priceEdited && price != null) row.inPrice.value = price;
        renderRow(row);
      }
      recalc();
    } catch (err) { showGlobalError(err.message, err.loginUrl); }
  }

  function deleteRow(row, focusField) {
    const index = rows.indexOf(row);
    if (index < 0) return;
    if (rows.length === 1) {
      // آخر سطر: نفرّغه بدل حذفه
      row.product = null; row.priceEdited = false;
      row.inProduct.value = ''; row.inQty.value = ''; row.inPrice.value = '';
      ['product', 'qty', 'unit_price'].forEach((f) => setRowError(row, f, []));
      renderRow(row);
      recalc();
      focusRowField(row, 'product');
      return;
    }
    row.combo.close();
    rows.splice(index, 1);
    row.tr.remove();
    renumber();
    recalc();
    focusRowField(rows[Math.min(index, rows.length - 1)], focusField || 'product');
  }

  function focusRowField(row, field) {
    const input = field === 'qty' ? row.inQty : field === 'price' ? row.inPrice : row.inProduct;
    input.focus();
    if (field !== 'product') input.select();
  }

  function isEmptyRow(row) {
    return !row.product && !row.inProduct.value.trim() && !row.inQty.value.trim();
  }

  el.addRow.addEventListener('click', () => focusRowField(addRow(), 'product'));

  // ------------------------------------------------------------ الحساب والتحذيرات

  function totals() {
    let subtotal = 0;
    for (const row of rows) {
      if (!row.product) continue;
      subtotal += lineMilli(toMilli(row.inQty.value), toMilli(row.inPrice.value));
    }
    const discount = toMilli(el.discount.value) || 0;
    const total = subtotal - discount;
    const credit = state.kind === 'credit';
    const paid = credit ? (toMilli(el.paid.value) || 0) : 0;
    const remaining = total - paid;
    const balanceAfter = credit && customer ? toMilli(customer.balance) + remaining : null;
    return { subtotal, discount, total, paid, remaining, balanceAfter };
  }

  /** تحذيرات المخزون: مجموع كمية الصنف في كل السطور مقابل المتوفر في الفرع المختار. */
  function stockWarnings() {
    const sums = new Map();
    for (const row of rows) {
      if (!row.product || row.product.available == null) continue;
      const qty = toMilli(row.inQty.value);
      if (qty == null || Number.isNaN(qty)) continue;
      sums.set(row.product.id, (sums.get(row.product.id) || 0) + qty);
    }
    const over = new Map();
    for (const row of rows) {
      if (!row.product || row.product.available == null) continue;
      const available = toMilli(row.product.available);
      const sum = sums.get(row.product.id) || 0;
      if (sum > available) over.set(row.product.id, { product: row.product, sum, available });
    }
    return over;
  }

  function recalc() {
    const over = stockWarnings();
    for (const row of rows) {
      const qty = toMilli(row.inQty.value);
      const price = toMilli(row.inPrice.value);
      row.total.textContent = row.product && qty != null && price != null && !Number.isNaN(qty) && !Number.isNaN(price)
        ? fmt(lineMilli(qty, price)) : '';
      const warning = row.product && over.get(row.product.id);
      row.tr.classList.toggle('over-stock', !!warning);
      row.warn.hidden = !warning;
      row.warn.replaceChildren();
      if (warning) {
        const n = document.createElement('bdi');
        n.className = 'n';
        n.textContent = fmtQty(warning.available);
        row.warn.append('⚠ أكثر من المتوفر (', n, ')');
      }
    }
    const t = totals();
    el.subtotal.textContent = fmt(t.subtotal);
    el.total.textContent = fmt(t.total);
    el.total.classList.toggle('neg', t.total < 0);
    el.remaining.textContent = fmt(t.remaining);
    el.balanceAfter.textContent = t.balanceAfter == null ? '—' : fmt(t.balanceAfter);
  }

  el.discount.addEventListener('input', () => { setError('discount', []); recalc(); });
  el.paid.addEventListener('input', () => { setError('paid_at_sale', []); recalc(); });

  // ------------------------------------------------------------ رسائل الأخطاء

  function fillErrors(box, messages) {
    box.replaceChildren();
    (messages || []).forEach((m, i) => {
      if (i) box.appendChild(document.createElement('br'));
      box.appendChild(document.createTextNode(m));
    });
    box.classList.toggle('shown', !!(messages && messages.length));
  }

  function setError(field, messages) {
    const box = document.querySelector('[data-error-for="' + field + '"]');
    if (box) fillErrors(box, messages);
  }

  function setRowError(row, field, messages) {
    const box = row.tr.querySelector('[data-row-error="' + field + '"]');
    if (box) fillErrors(box, messages);
    row.tr.classList.toggle('has-error', !!row.tr.querySelector('.error.shown'));
  }

  /** فحص سريع قبل نافذة التأكيد؛ الخادم يتحقق من جديد بقواعد الموديلات. */
  function validate() {
    let first = null;
    const fail = (target) => { if (!first) first = target; };
    clearGlobalErrors();
    setError('items', []);
    if (!el.branch.value) { setError('branch', ['اختر الفرع.']); fail(el.branch); }
    if (state.kind === 'credit' && !customer) {
      setError('customer', ['بيع الحساب يحتاج زبونًا.']);
      fail(el.customerInput);
    }
    let count = 0;
    for (const row of rows) {
      if (isEmptyRow(row)) continue;
      ['product', 'qty', 'unit_price'].forEach((f) => setRowError(row, f, []));
      if (!row.product) { setRowError(row, 'product', ['اختر الصنف من نتائج البحث.']); fail(row.inProduct); }
      const qty = toMilli(row.inQty.value);
      if (qty == null) { setRowError(row, 'qty', ['أدخل الكمية.']); fail(row.inQty); }
      else if (Number.isNaN(qty) || qty <= 0) { setRowError(row, 'qty', ['الكمية يجب أن تكون أكبر من صفر.']); fail(row.inQty); }
      const price = toMilli(row.inPrice.value);
      if (price == null) { setRowError(row, 'unit_price', ['أدخل السعر.']); fail(row.inPrice); }
      else if (Number.isNaN(price) || price < 0) { setRowError(row, 'unit_price', ['السعر غير صحيح.']); fail(row.inPrice); }
      count++;
    }
    if (!count) {
      setError('items', ['أضف بندًا واحدًا على الأقل.']);
      fail(rows[0] ? rows[0].inProduct : el.addRow);
    }
    const discount = toMilli(el.discount.value);
    if (discount != null && (Number.isNaN(discount) || discount < 0)) { setError('discount', ['الخصم غير صحيح.']); fail(el.discount); }
    const paid = toMilli(el.paid.value);
    if (state.kind === 'credit' && paid != null && (Number.isNaN(paid) || paid < 0)) {
      setError('paid_at_sale', ['المدفوع غير صحيح.']);
      fail(el.paid);
    }
    if (first) first.focus();
    return !first;
  }

  // ------------------------------------------------------------ التأكيد والحفظ

  let confirmOpenedAt = 0;
  let submitting = false;
  let printAfterSave = false;
  // تقرؤها صفحة الفاتورة مرة واحدة بعد الحفظ (detail.js). صالحة دقيقتين حتى لا تطبع فاتورة لاحقة بالخطأ.
  const PRINT_FLAG = 'pos:print-receipt-after-save';

  function openConfirm(printAfter) {
    if (submitting || el.confirm.open) return;
    printAfterSave = printAfter === true;
    rows.forEach((r) => r.combo.close());
    customerCombo.close();
    if (!validate()) return;
    const t = totals();
    const credit = state.kind === 'credit';
    $('cf-branch').textContent = branchName();
    $('cf-kind').textContent = credit ? 'على الحساب' : 'كاش';
    $('cf-customer').textContent = customer ? customer.name + (customer.phone ? ' — ' + customer.phone : '') : '—';
    $('cf-count').textContent = String(rows.filter((r) => !isEmptyRow(r)).length);
    $('cf-total').textContent = fmt(t.total);
    $('cf-credit').hidden = !credit;
    $('cf-paid').textContent = fmt(t.paid);
    $('cf-remaining').textContent = fmt(t.remaining);
    $('cf-balance').textContent = t.balanceAfter == null ? '—' : fmt(t.balanceAfter);
    const list = $('cf-warnings');
    list.replaceChildren();
    for (const w of stockWarnings().values()) {
      const li = document.createElement('li');
      li.textContent = '⚠ "' + w.product.name + '": المطلوب ' + fmtQty(w.sum) + ' والمتوفر ' + fmtQty(w.available)
        + ' في ' + branchName() + '. سيصبح الرصيد سالبًا.';
      list.appendChild(li);
    }
    if (t.total < 0) {
      const li = document.createElement('li');
      li.textContent = '⚠ الخصم أكبر من مجموع البنود.';
      list.appendChild(li);
    }
    list.hidden = !list.children.length;
    el.printNote.hidden = !printAfterSave;
    el.cfConfirm.textContent = printAfterSave ? 'تأكيد الحفظ والطباعة (F9)' : 'تأكيد الحفظ (F9)';
    confirmOpenedAt = performance.now();
    el.confirm.showModal();
    el.cfBack.focus();
  }

  function closeConfirm() {
    if (submitting) return;
    el.confirm.close();
  }

  function addHidden(name, value) {
    const input = document.createElement('input');
    input.type = 'hidden';
    input.name = name;
    input.value = value == null ? '' : String(value);
    el.hidden.appendChild(input);
  }

  function submitSale() {
    if (submitting) return;
    submitting = true;
    el.cfConfirm.disabled = true;
    el.cfBack.disabled = true;
    el.save.disabled = true;
    el.savePrint.disabled = true;
    el.cfConfirm.textContent = 'جارٍ الحفظ…';
    try {
      if (printAfterSave) sessionStorage.setItem(PRINT_FLAG, String(Date.now()));
      else sessionStorage.removeItem(PRINT_FLAG);
    } catch (err) { /* التخزين معطّل: يُحفظ دون طباعة تلقائية */ }
    el.hidden.replaceChildren();
    const credit = state.kind === 'credit';
    addHidden('branch', el.branch.value);
    addHidden('kind', state.kind);
    addHidden('customer', customer ? customer.id : '');
    addHidden('date', el.date.value);
    addHidden('discount', normalizeNumber(el.discount.value));
    addHidden('paid_at_sale', credit ? normalizeNumber(el.paid.value) : '0');
    for (const row of rows) {
      if (isEmptyRow(row)) continue;
      addHidden('item_product', row.product ? row.product.id : '');
      addHidden('item_qty', normalizeNumber(row.inQty.value));
      addHidden('item_price', normalizeNumber(row.inPrice.value));
      addHidden('item_price_edited', row.priceEdited ? '1' : '0');
    }
    el.form.submit();
  }

  el.save.addEventListener('click', () => openConfirm(false));
  el.savePrint.addEventListener('click', () => openConfirm(true));
  el.cfConfirm.addEventListener('click', submitSale);
  el.cfBack.addEventListener('click', closeConfirm);
  el.confirm.addEventListener('cancel', (e) => { if (submitting) e.preventDefault(); });
  el.confirm.addEventListener('keydown', (e) => {
    // Enter داخل نافذة التأكيد لا يؤكد أبدًا؛ على زر الرجوع فقط يرجع
    if (e.key === 'Enter') {
      e.preventDefault();
      if (document.activeElement === el.cfBack) closeConfirm();
    }
  });

  // الرجوع للصفحة بعد الحفظ (من ذاكرة المتصفح) يعيد تحميلها فارغة برمز جديد
  window.addEventListener('pageshow', (e) => { if (e.persisted) window.location.reload(); });

  // ------------------------------------------------------------ زبون جديد

  if (el.ncDialog) {
    const ncError = (field, messages) => {
      const box = el.ncDialog.querySelector('[data-nc-error="' + field + '"]');
      if (box) fillErrors(box, messages);
    };
    const openNew = () => {
      el.ncName.value = customer ? '' : el.customerInput.value.trim();
      el.ncPhone.value = '';
      ['name', 'phone', '__all__'].forEach((f) => ncError(f, []));
      el.ncSave.disabled = false;
      customerCombo.close();
      el.ncDialog.showModal();
      el.ncName.focus();
    };
    el.customerNew.addEventListener('click', openNew);
    el.ncCancel.addEventListener('click', () => { el.ncDialog.close(); el.customerInput.focus(); });
    el.ncName.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); el.ncPhone.focus(); } });
    el.ncPhone.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); el.ncSave.focus(); } });
    el.ncSave.addEventListener('click', async () => {
      if (el.ncSave.disabled) return;
      el.ncSave.disabled = true;
      ['name', 'phone', '__all__'].forEach((f) => ncError(f, []));
      const body = new FormData();
      body.append('name', el.ncName.value);
      body.append('phone', el.ncPhone.value);
      try {
        const response = await fetch(urls.add_customer, {
          method: 'POST', body, credentials: 'same-origin',
          headers: { 'X-CSRFToken': csrfToken(), Accept: 'application/json' },
        });
        const { ok, data } = await readJSON(response);
        if (ok) {
          el.ncDialog.close();
          setCustomer(data.customer);
          focusRowField(rows[0] || addRow(), 'product');
          return;
        }
        for (const [field, messages] of Object.entries(data.errors || {})) ncError(field, messages);
        (data.errors && data.errors.phone ? el.ncPhone : el.ncName).focus();
      } catch (err) {
        ncError('__all__', [err.message]);
      }
      el.ncSave.disabled = false;
    });
  }

  function csrfToken() {
    return el.form.querySelector('[name=csrfmiddlewaretoken]').value;
  }

  // ------------------------------------------------------------ لوحة المفاتيح

  function nextAfterRow(row) {
    const index = rows.indexOf(row);
    const next = rows[index + 1] || addRow();
    focusRowField(next, 'product');
  }

  function rowOf(target) {
    return rows.find((r) => r.tr.contains(target));
  }

  function anyDialogOpen() {
    return el.confirm.open || (el.ncDialog && el.ncDialog.open) || el.keysDialog.open;
  }

  // F2: بحث صنف في السطر الحالي إن كان صنفه فارغًا، وإلا أول سطر فارغ، وإلا سطر جديد
  function focusProductSearch() {
    const current = rowOf(document.activeElement);
    const target = (current && !current.product) ? current : (rows.find((r) => !r.product) || addRow());
    focusRowField(target, 'product');
  }

  function openKeys() {
    if (anyDialogOpen()) return;
    rows.forEach((r) => r.combo.close());
    customerCombo.close();
    el.keysDialog.showModal();
    el.keysClose.focus();
  }
  el.keysOpen.addEventListener('click', openKeys);
  el.keysClose.addEventListener('click', () => el.keysDialog.close());

  // مفتاح [ (إظهار القائمة في unfold) يعمل خارج حقول الإدخال فقط. unfold يستثني input و textarea وحدهما،
  // فكان [ على قائمة الفرع (select) يبدّل القائمة الجانبية. هنا يتوقف عند الحقل فلا يصل لمعالج unfold على window.
  function isFormField(node) {
    return !!node && (['INPUT', 'SELECT', 'TEXTAREA'].includes(node.tagName) || node.isContentEditable);
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === '[' && isFormField(e.target)) { e.stopPropagation(); return; }
    // F9: نافذة التأكيد، وداخلها التأكيد نفسه (مع تجاهل الضغط المطوّل أو المزدوج السريع).
    // Shift+F9: مثلها مع طباعة الإيصال بعد الحفظ.
    if (e.key === 'F9') {
      e.preventDefault();
      if (e.repeat) return;
      if ((el.ncDialog && el.ncDialog.open) || el.keysDialog.open) return;
      if (el.confirm.open) {
        if (e.shiftKey) printAfterSave = true;
        if (performance.now() - confirmOpenedAt > 400) submitSale();
      } else {
        openConfirm(e.shiftKey);
      }
      return;
    }
    if (e.key === 'F1') {
      e.preventDefault();
      if (el.keysDialog.open) el.keysDialog.close(); else openKeys();
      return;
    }
    if (anyDialogOpen()) return;
    if (e.key === 'F2') { e.preventDefault(); focusProductSearch(); return; }
    if (e.key === 'F4') { e.preventDefault(); focusRowField(addRow(), 'product'); return; }

    const t = e.target;

    if (t === el.customerInput) {
      if (customerCombo.handleKey(e)) return;
      if (e.key === 'Enter') { e.preventDefault(); focusRowField(rows[0] || addRow(), 'product'); }
      return;
    }

    const row = rowOf(t);
    if (row && (t === row.inProduct || t === row.inQty || t === row.inPrice)) {
      if (t === row.inProduct && row.combo.handleKey(e)) return;
      if (e.key === 'Enter') {
        e.preventDefault();
        if (t === row.inProduct) {
          if (isEmptyRow(row)) el.discount.focus();   // صنف فارغ: انتهت البنود، إلى الخصم
          else focusRowField(row, 'qty');
        } else if (t === row.inQty) {
          focusRowField(row, 'price');
        } else {
          nextAfterRow(row);
        }
        return;
      }
      if (e.key === 'Delete' && (e.ctrlKey || t.value === '')) {
        e.preventDefault();
        deleteRow(row, t === row.inQty ? 'qty' : t === row.inPrice ? 'price' : 'product');
      }
      return;
    }

    if (e.key !== 'Enter') {
      if (el.kindBtns.includes(t) && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) {
        e.preventDefault();
        setKind(state.kind === 'cash' ? 'credit' : 'cash', true);
      }
      return;
    }

    // Enter في بقية الحقول: الحقل التالي، ولا حفظ أبدًا
    if (t === el.branch) { e.preventDefault(); el.kindBtns.find((b) => b.dataset.kind === state.kind).focus(); }
    else if (el.kindBtns.includes(t)) { e.preventDefault(); setKind(t.dataset.kind, false); el.customerInput.focus(); }
    else if (t === el.date) { e.preventDefault(); focusRowField(rows[0] || addRow(), 'product'); }
    else if (t === el.discount) { e.preventDefault(); (state.kind === 'credit' ? el.paid : el.save).focus(); }
    else if (t === el.paid) { e.preventDefault(); el.save.focus(); }
    else if (t.tagName === 'INPUT' || t.tagName === 'SELECT') { e.preventDefault(); }
    // على الأزر (حفظ الفاتورة، + سطر، ...) يعمل Enter كنقرة عادية؛ زر الحفظ يفتح التأكيد فقط
  });

  // ------------------------------------------------------------ البداية

  // ------------------------------------------------------------ وضع التركيز: القائمة الجانبية

  // على الشاشة العريضة (> 1280) القائمة مخفية افتراضيًا هنا، والاختيار محفوظ لهذه الشاشة وحدها
  // (localStorage.posSidebarOpen)، فلا يتغيّر مفتاح unfold العام (sidebarOpen) ولا بقية صفحات اللوحة.
  // الإخفاء بصنف على body (pos.css: .pos-sidebar-hidden) لا بحالة Alpine، لأن unfold يعيد ضبط حالته من مفتاحه
  // العام. زر "القائمة" وأيقونة الرأس ومفتاح [ كلها تستدعي sidebarToggle، فيُستبدل هنا.
  // على التابلت (≤ 1280) unfold يخفيها أصلًا، والزر يفتحها مؤقتًا فوق الصفحة كعادته.
  const POS_SIDEBAR_KEY = 'posSidebarOpen';
  const WIDE = 1280;

  function posSidebarWanted() {
    try { return localStorage.getItem(POS_SIDEBAR_KEY) === '1'; } catch (err) { return false; }
  }

  function applyPosSidebar(show) {
    document.body.classList.toggle('pos-sidebar-hidden', !show);
    document.body.classList.toggle('pos-sidebar-shown', show);
    const button = $('pos-sidebar-toggle');
    if (button) button.setAttribute('aria-pressed', show ? 'true' : 'false');
  }

  function setupFocusMode(data) {
    const unfoldToggle = data.sidebarToggle;
    data.sidebarToggle = function () {
      if (window.innerWidth <= WIDE) { unfoldToggle.call(this); return; }
      const show = !document.body.classList.contains('pos-sidebar-shown');
      try { localStorage.setItem(POS_SIDEBAR_KEY, show ? '1' : '0'); } catch (err) { /* لا حفظ */ }
      applyPosSidebar(show);
    };
  }

  function withThemeData(fn) {
    const run = () => {
      const data = window.Alpine && window.Alpine.$data(document.documentElement);
      if (data && 'sidebarToggle' in data) fn(data);
    };
    if (document.documentElement._x_dataStack) run();
    else document.addEventListener('alpine:initialized', run, { once: true });
  }

  applyPosSidebar(posSidebarWanted());   // قبل أول رسم قدر الإمكان

  function start() {
    // نموذج رجع بخطأ (400): لا طباعة معلّقة من محاولة سابقة
    try { sessionStorage.removeItem(PRINT_FLAG); } catch (err) { /* لا شيء */ }
    withThemeData(setupFocusMode);
    if (state.branch) el.branch.value = String(state.branch);
    el.branch.classList.toggle('empty', !el.branch.value);
    el.date.value = state.date || '';
    el.discount.value = state.discount || '';
    el.paid.value = state.paid || '';
    (state.items || []).forEach((item) => addRow(item));
    if (!rows.length) addRow();
    renderCustomer();
    if (!customer && state.customer === null) el.customerInput.value = '';
    setKind(state.kind || 'cash', false);

    for (const [field, messages] of Object.entries(state.errors || {})) setError(field, messages);
    if ((state.non_field_errors || []).length) {
      el.nonField.replaceChildren();
      state.non_field_errors.forEach((m) => {
        const li = document.createElement('li');
        li.textContent = m;
        el.nonField.appendChild(li);
      });
      el.nonField.hidden = false;
    }
    recalc();

    const firstError = document.querySelector('.error.shown');
    if (firstError) {
      const scope = firstError.closest('td, .field, .totals');
      const input = scope && scope.querySelector('input, select');
      (input || el.customerInput).focus();
    } else if (!el.branch.value) {
      el.branch.focus();
    } else {
      el.customerInput.focus();
    }
  }

  start();
})();
