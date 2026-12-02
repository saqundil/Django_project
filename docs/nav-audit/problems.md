# مشاكل التنقّل، مصنّفة حسب الأنواع السبعة

المصادر:
- `crawl_results.md` و`crawl.json`: الزاحف.
- `redirect_flows.md`: وجهات التحويل بعد العمليات.
- `screens/`: لقطات Edge على قاعدة الاختبار.
- قراءة الكود (الملف:السطر).

الأدوار: **superuser**، و**مدير** (كل الصلاحيات بلا superuser)، و**كاشير** (`sales.add_sale` و`sales.view_sale` و`catalog.add_customer`)، و**أمين مخزن** (كل صلاحيات `inventory`)، و**زائر**.

الإصلاحات المقترحة هنا موضعية. البنية الموحّدة التي تجمعها في `PROPOSAL.md`.

## الملخص

| # | النوع | المشكلة | الأدوار | الإثبات |
|---|---|---|---|---|
| 1.1 | رابط ميت | "عرض الموقع" في رأس كل صفحة أدمن → `/` → 404 | كل من يدخل اللوحة (46 صفحة للمدير) | الزاحف |
| 1.2 | رابط ميت / زر بلا صلاحية | حقول للقراءة فقط (الفرع، الزبون، الصنف) تظهر كروابط → 403 | كاشير، أمين مخزن | الزاحف |
| 1.3 | رابط ميت / زر بلا صلاحية | عمود "المستند" في حركات المخزون يربط للفاتورة → 403 | أمين مخزن | الزاحف |
| 2.1 | صفحة يتيمة | صفحة الفاتورة `/sales/<pk>/` وطباعتها A4 و80mm بلا أي رابط إليها | superuser، مدير، كاشير | الزاحف + الكود |
| 3.1 | طريق مسدود | صفحة طباعة تقرير المخزون: بلا أي رابط ولا زر إغلاق | أمين مخزن، مدير، superuser | الزاحف |
| 3.2 | طريق مسدود | صفحتا طباعة الفاتورة: زر "إغلاق" فقط (`window.close`) | من يطبع | الكود |
| 3.3 | طريق شبه مسدود | صفحة الفاتورة في شاشة البيع بلا رابط لقائمة الفواتير | كاشير | الكود + التحويل |
| 4.1 | وجهة غير منطقية | رقم الفاتورة في القائمة يفتح نموذج **تعديل** مستند مالي | مدير، superuser | التحويل |
| 4.2 | وجهة غير منطقية | الكاشير بعد الدخول يذهب للوحة الإدارة لا لشاشة البيع | كاشير | التحويل + الكود |
| 4.3 | وجهة غير منطقية | الخروج من شاشة البيع ينتهي بصفحة "تم الخروج" في الأدمن، ثم لوحة الإدارة | كاشير | التحويل |
| 4.4 | وجهة غير متّسقة | حفظ دفعة يعود للقائمة، وحفظ فاتورة أو سند يبقى في صفحته | مدير، superuser | التحويل |
| 5.1 | زر بلا صلاحية | = 1.2 و1.3 | كاشير، أمين مخزن | الزاحف |
| 5.2 | صلاحية بلا زر | = 2.1 | | |
| 5.3 | زر يعد بما لا يُتاح | "فتح في لوحة الإدارة (تعديل / إلغاء)" لمن يملك العرض فقط | كاشير | الكود (ورد في `docs/audit/REPORT.md` م5) |
| 6.1 | اتساق البنية | طريقتان لإنشاء فاتورة متجاورتان: `sales/new/` و`admin/sales/sale/add/` | كاشير، مدير، superuser | لقطة + الزاحف |
| 6.2 | اتساق البنية | صفحتان للفاتورة الواحدة: `sales/<pk>/` و`admin/sales/sale/<pk>/change/` | | الكود |
| 6.3 | اتساق البنية | `inventory/stock/` بشكل الأدمن لكن خارج `admin/`، و`sales/` بشكل مستقل | | الكود |
| 7.1 | العناوين | شاشة البيع بلا `<h1>` | كاشير | الزاحف |
| 7.2 | العناوين | عناوين القوائم من Django: "اختر صنف لتغييره"، "اختر دفعة لتغييره" | الكل | الزاحف |
| 7.3 | العناوين | صفحة الدخول عنوانها "ادخل" | زائر | الزاحف |

سلامة الزحف: 18 جدولًا بنفس عدد السجلات قبل الزحف وبعده (`crawl_results.md` قسم "سلامة البيانات"). لم يُتّبع أي رابط حذف أو إلغاء أو خروج، ولا أي نموذج POST. هذه سُجّلت فقط: 399 رابطًا للمدير، و46 للكاشير، و100 لأمين المخزن.

---

## 1. روابط ميتة

### 1.1 "عرض الموقع" → `/` → 404

- **الدور:** كل من يدخل اللوحة. **الرابط:** `/`. **جاء من:** رأس كل صفحة أدمن: 46 صفحة للمدير و superuser، و14 لأمين المخزن، و7 للكاشير.
- **الكود المسؤول:**
  - `config/urls.py:12-18`: لا نمط للجذر.
  - `admin.site.site_url` لم يُغيَّر، فقيمته الافتراضية `'/'` (`django/contrib/admin/sites.py:50`).
  - Django يعرض الرابط ما دام `site_url` غير فارغ:
    ```django
    {# django/contrib/admin/templates/admin/base.html:49-50 #}
    {% if site_url %}
        <a href="{{ site_url }}">{% translate 'View site' %}</a> /
    ```
- **الإصلاح الموضعي:** إن لم يُعتمد `/` الموحّد في `PROPOSAL.md`، يكفي إخفاء الرابط:
  ```python
  # config/urls.py
  admin.site.site_url = None   # يخفي "عرض الموقع"؛ لا موقع عام في المشروع
  ```

### 1.2 حقول للقراءة فقط تُعرض كروابط إلى صفحات ممنوعة (403)

- **الكاشير:**
  - **الرابط:** `admin/catalog/branch/<id>/change/` (نص الرابط: "المستودع")، و`admin/catalog/customer/<id>/change/` ("ورشة السلام") → **403**.
  - **جاء من:** صفحة عرض الفاتورة `/admin/sales/sale/<id>/change/`. الكاشير يملك `view_sale` فقط، فكل الحقول للقراءة.
- **أمين المخزن:**
  - **الرابط:** `admin/catalog/branch/<id>/change/` (من 4 صفحات: السند والتحويل الملغيان وحركة المخزون)، و`admin/catalog/product/<id>/change/` (من بنود السند أو التحويل الملغى، ومن صفحة حركة المخزون) → **403**.
- **الكود المسؤول:** Django يحوّل كل مفتاح أجنبي للقراءة فقط إلى رابط لصفحة الكائن المرتبط، **دون فحص صلاحية المستخدم عليه**:
  ```python
  # django/contrib/admin/helpers.py:254-265 (AdminReadonlyField.get_admin_url)
  url = reverse(url_name, args=[quote(remote_obj.pk)], current_app=...)
  return format_html('<a href="{}">{}</a>', url, remote_obj)
  ```
- **لماذا لا يُصلَح في الكود بسهولة:** Django لا يوفّر خيارًا لإيقاف هذا الرابط، و`AdminReadonlyField` يُنشأ من جديد في كل مرة يمر فيها القالب على الحقول، فلا يمكن تعديله من `render_change_form`.
- **الإصلاح (المرشَّح):** امنح الأدوار صلاحية **عرض** ما تراه أصلًا في صفحاتها. فيصبح الرابط صفحة عرض للقراءة لا 403:

  | الدور | يضاف | لماذا |
  |---|---|---|
  | كاشير | `catalog.view_branch`، `catalog.view_customer`، `catalog.view_product` | يرى الفرع والزبون والأصناف في الفاتورة. ويحتاج `view_customer` و`view_product` أصلًا لأي بحث في نموذج الأدمن (`docs/audit/REPORT.md` م3) |
  | أمين مخزن | `catalog.view_branch`، `catalog.view_product` | يرى الفروع والأصناف في السندات والتحويلات والحركات. ويحتاج `view_product` أصلًا لاختيار الصنف في السند (م3) |

  الأفضل تعريفها كمجموعات (Groups) بـ migration بيانات، على نمط `warehouse_viewer` (`inventory/migrations/0005_warehouse_viewer_group.py`، والقائمة في `core/permissions.py`):
  ```python
  # core/permissions.py
  CASHIER_GROUP = 'cashier'
  CASHIER_PERMISSIONS = (
      ('sales', 'add_sale'), ('sales', 'view_sale'), ('sales', 'add_saleitem'), ('sales', 'view_saleitem'),
      ('catalog', 'add_customer'), ('catalog', 'view_customer'),
      ('catalog', 'view_branch'), ('catalog', 'view_product'),
  )
  ```
- **البديل في الكود، إن كان الدور يجب ألا يرى صفحات الفروع والأصناف:** حقل عرض بلا رابط في كل ModelAdmin معني:
  ```python
  # sales/admin.py — SaleAdmin (ومثله للفرع والصنف في DocumentAdmin والبنود)
  @admin.display(description='الفرع')
  def branch_text(self, obj):
      return str(obj.branch) if obj and obj.branch_id else '-'

  def get_fields(self, request, obj=None):
      fields = list(super().get_fields(request, obj))
      if obj is not None and not self.has_change_permission(request, obj):
          fields = ['branch_text' if f == 'branch' else f for f in fields]
      return fields
  # مع إضافة 'branch_text' إلى get_readonly_fields
  ```

### 1.3 عمود "المستند" في حركات المخزون يربط للفاتورة → 403

- **الدور:** أمين مخزن. **الرابط:** `admin/sales/sale/<id>/change/` (نص الرابط: "فاتورة #2"، "فاتورة #4"). **جاء من:** `/admin/inventory/stockmovement/`.
- **الكود المسؤول:** العمود البديل بلا رابط موجود، لكنه يُستخدم لمشاهد المخزن فقط، لا لكل من لا يملك عرض الفواتير:
  ```python
  # inventory/admin.py:71-75
  def get_list_display(self, request):
      fields = list(super().get_list_display(request))
      if is_warehouse_viewer(request.user):
          fields = ['document_for_viewer' if f == 'document' else f for f in fields]
  ```
- **الإصلاح:** القرار حسب الصلاحية لا حسب المجموعة:
  ```python
  # inventory/admin.py — StockMovementAdmin
  def get_list_display(self, request):
      """العمود مبني لكل طلب (callable)، فلا يُخزَّن الطلب على الـ ModelAdmin المشترك بين الطلبات."""
      def document(obj):
          if obj.content_type_id is None or obj.source is None:
              return ''
          model_admin = self.admin_site._registry.get(obj.content_type.model_class())
          if model_admin is None or not model_admin.has_view_or_change_permission(request, obj.source):
              return str(obj.source)                  # نص بلا رابط لمن لا يستطيع فتحه
          return self.document(obj)                   # الرابط كما هو اليوم (inventory/admin.py:52-62)
      document.short_description = 'المستند'
      return [document if f == 'document' else f for f in super().get_list_display(request)]
  ```
  وبعدها يُحذف `document_for_viewer` (`inventory/admin.py:64-69`) والاستبدال الخاص بمشاهد المخزن (`:71-75`)، لأن الحالة العامة تشملهما.

---

## 2. صفحات يتيمة

قائمة كل الأنماط التي لم يصلها الزاحف بالنقر مع سببها في `crawl_results.md`، قسم "لم يُفتح بالنقر لأي دور". هي 41 نمطًا:
- **10** روابطها ظاهرة لكنها تغيّر البيانات فلم تُفتح عمدًا: الإلغاء، والحذف، والخروج.
- **11** تحويلات توافقية من Django (`admin/<model>/<id>/`).
- **8** ليست صفحات: 4 روابط api، و`jsi18n`، و`autocomplete`، و`view_on_site`، و catch-all.
- **1** يُوصَل إليه بعد POST فقط (`password_change_done`).
- **8** صفحات إضافة أو حذف ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود.
- **3 صفحات يتيمة فعلًا**، وهي المشكلة التالية.

### 2.1 صفحة الفاتورة وطباعتها بلا أي رابط إليها

- **الدور:** superuser، مدير، كاشير. كلهم يفتحونها مباشرة (200)، ولا رابط إليها في أي صفحة وصلوها.
- **الروابط:** `/sales/<pk>/` و`/sales/<pk>/print/a4/` و`/sales/<pk>/print/receipt/`.
- **الطريق الوحيد إليها:** التحويل التلقائي بعد حفظ فاتورة من شاشة البيع (`sales/views.py:324`، و`redirect_flows.md` الصف 1). بعد ذلك لا طريق لإعادة طباعة فاتورة قديمة إلا كتابة الرابط يدويًا.
- **الكود المسؤول:**
  ```django
  {# core/templates/admin/core/document_change_form.html:3-8 — صفحة الفاتورة في الأدمن: زر الإلغاء فقط #}
  {% block object-tools-items %}
    {% if cancel_url %}
      <li><a href="{{ cancel_url }}" class="cancel-document-link" ...>إلغاء المستند</a></li>
    {% endif %}
    {{ block.super }}
  {% endblock %}
  ```
  ```django
  {# sales/templates/admin/sales/sale/change_list.html:3-8 — قائمة الفواتير: زر "فاتورة جديدة" فقط #}
  ```
- **الإصلاح:**
  ```django
  {# sales/templates/admin/sales/sale/change_form.html (جديد) #}
  {% extends "admin/core/document_change_form.html" %}
  {% block object-tools-items %}
    {% if original.pk and perms.sales.view_sale %}
      <li><a href="{% url 'sales:detail' original.pk %}">صفحة الفاتورة</a></li>
      <li><a href="{% url 'sales:print_a4' original.pk %}" target="_blank" rel="noopener">طباعة A4</a></li>
      <li><a href="{% url 'sales:print_receipt' original.pk %}" target="_blank" rel="noopener">طباعة إيصال 80mm</a></li>
    {% endif %}
    {{ block.super }}
  {% endblock %}
  ```
  ```python
  # sales/admin.py — لازم، لأن CancellableAdminMixin يفرض قالبه (core/admin_mixins.py:135)
  class SaleAdmin(DocumentAdmin):
      change_form_template = 'admin/sales/sale/change_form.html'

      @admin.display(description='طباعة')
      def print_links(self, obj):
          return format_html('<a href="{}" target="_blank">A4</a> · <a href="{}" target="_blank">80mm</a>',
                             reverse('sales:print_a4', args=[obj.pk]), reverse('sales:print_receipt', args=[obj.pk]))

      list_display = [..., 'print_links']   # إعادة الطباعة من القائمة مباشرة
  ```
  الاختبار `test_finding_admin_sale_page_links_to_print` في `core/tests_url_audit.py` يتحقق من هذا الإصلاح.

---

## 3. طرق مسدودة

### 3.1 طباعة تقرير المخزون: لا رابط ولا زر إغلاق

- **الأدوار:** أمين مخزن، مدير، superuser. **الرابط:** `/inventory/stock/print/`. **جاء من:** زر "طباعة" في `/inventory/stock/`.
- **الإثبات:** الزاحف وجد **0** روابط فيها (`crawl_results.md`، "صفحات مسدودة"). الصفحة تُفتح في لسان جديد (`target="_blank"`، `inventory/templates/inventory/stock.html:22`)، وتفتح نافذة الطباعة تلقائيًا.
- **الكود المسؤول:**
  ```django
  {# inventory/templates/inventory/stock_print.html:21 #}
  <div class="no-print"><button type="button" onclick="window.print()">طباعة</button></div>
  ```
- **الإصلاح:**
  ```django
  <div class="no-print">
    <button type="button" onclick="window.print()">طباعة</button>
    <button type="button" onclick="window.close()">إغلاق</button>
    <a href="{% url 'inventory:stock' %}?{{ request.GET.urlencode }}">رجوع إلى الكميات المتوفرة</a>
  </div>
  ```

### 3.2 طباعة الفاتورة: "إغلاق" فقط

- **الرابط:** `/sales/<pk>/print/a4/` و`/print/receipt/`. **جاء من:** صفحة الفاتورة (`sales/templates/sales/detail.html:8-9`، `target="_blank"`).
- **الكود المسؤول:** `print_a4.html:10-13` و`print_receipt.html:10-13` فيهما زرا "طباعة" و"إغلاق" (`window.close()` في `sales/static/sales/print.js:7`). المتصفح لا يسمح بـ `window.close()` إلا لنافذة فيها صفحة واحدة في تاريخها. فإن فُتحت الطباعة في نفس اللسان (من إشارة مرجعية، أو نقر وسطي ثم تنقّل)، لا يعمل الزر ولا يوجد طريق آخر.
- **الإصلاح:** رابط احتياطي بجانب "إغلاق":
  ```django
  <a class="no-print" href="{% url 'sales:detail' sale.pk %}">رجوع إلى الفاتورة</a>
  ```

### 3.3 صفحة الفاتورة في شاشة البيع بلا رابط لقائمة الفواتير

- **الدور:** كاشير. **الرابط:** `/sales/<pk>/`. **جاء من:** التحويل بعد الحفظ.
- **روابطها الفعلية** (`redirect_flows.md` الصف 2): فاتورة جديدة، لوحة الإدارة، طباعة A4، طباعة إيصال، فاتورة جديدة بنفس الفرع، فتح في لوحة الإدارة. لا طريق إلى "فواتير اليوم" أو قائمة الفواتير إلا عبر لوحة الإدارة ثم التطبيق ثم القائمة.
- **الكود المسؤول:** `sales/templates/sales/base.html:13-18`، وفيه "فاتورة جديدة" و"لوحة الإدارة" و"خروج" فقط.
- **الإصلاح:**
  ```django
  {# sales/templates/sales/base.html — داخل <nav> #}
  {% if perms.sales.view_sale %}
    <a href="{% url 'admin:sales_sale_changelist' %}?date__gte={% now 'Y-m-d' %}">فواتير اليوم</a>
  {% endif %}
  ```

---

## 4. وجهات غير منطقية

### 4.1 رقم الفاتورة في القائمة يفتح نموذج تعديل

- **الدور:** مدير، superuser. **الرابط:** `/admin/sales/sale/<id>/change/`. **جاء من:** عمود "الرقم" في `/admin/sales/sale/`.
- **الإثبات:** `redirect_flows.md`، "رقم الفاتورة في القائمة". للكاشير تظهر "عرض فاتورة بيع" بلا زر حفظ، وهذا صحيح. للمدير تظهر "تعديل فاتورة بيع" **مع زر حفظ**: نقرة على رقم الفاتورة لقراءتها تفتح كل حقولها المالية للتعديل.
- **الكود المسؤول:** `inventory/admin.py:93` (`list_display_links = ['number']` في `DocumentAdmin`)، و`sales/admin.py:36` للدفعات. الحقول المالية قابلة للتعديل بعد الحفظ (`sales/admin.py:24-25`).
- **الإصلاح:** الفاتورة المحفوظة للقراءة، فيصبح الرابط "عرض" تلقائيًا (انظر `PROPOSAL.md` §4، و`docs/audit/REPORT.md` م4 بكود جاهز). وإن بقي التعديل مسموحًا، فاجعل الرقم يفتح صفحة الفاتورة، وأبقِ التعديل زرًا صريحًا:
  ```python
  @admin.display(description='الرقم', ordering='id')
  def number(self, obj):
      return format_html('<a href="{}">{}</a>', reverse('sales:detail', args=[obj.pk]), obj.pk)
  list_display_links = ['date']   # عمود ثانٍ يفتح النموذج لمن يريد التعديل
  ```

### 4.2 الكاشير بعد الدخول يذهب للوحة الإدارة

- **الدور:** كاشير. **الإثبات:** `redirect_flows.md`: "دخول كاشير بلا next" → `/admin/`. وكذلك "دخول مع next خارجي" → `/admin/`.
- **الكود المسؤول:**
  - صفحة دخول الأدمن تضع `next=/admin/` في النموذج دائمًا:
    ```python
    # django/contrib/admin/sites.py:426-428, 439
    redirect_url = LoginView().get_redirect_url(request) or reverse("admin:index", ...)
    ...
    REDIRECT_FIELD_NAME: redirect_url,
    ```
  - `inventory/views.py:142-147` يعالج هذا لمشاهد المخزن وحده، فيحوّله إلى `inventory:stock`. الكاشير، وعمله كله في شاشة البيع، يصل للوحة ويحتاج نقرة إضافية كل مرة.
- **الإصلاح:** تعميم نفس الدالة بصفحة رئيسية لكل دور، في `PROPOSAL.md` §1.

### 4.3 الخروج من شاشة البيع ينتهي في الأدمن

- **الدور:** كاشير. **الإثبات:** `redirect_flows.md`. زر "خروج" (`sales/templates/sales/base.html:17`) يعرض صفحة "تم الخروج" بشكل الأدمن، وروابطها كلها إلى `/admin/` ("ادخل مجدداً"). بعد الدخول، الكاشير في لوحة الإدارة (4.2).
- **الإصلاح:** مع §1 في `PROPOSAL.md` يحلّ نفسه: "ادخل مجدداً" → `/admin/` → الدخول → `/`، ثم شاشة البيع. وإن أردت العودة لشاشة البيع مباشرة بعد الخروج:
  ```django
  <form method="post" action="{% url 'admin:logout' %}?next={% url 'sales:new' %}" class="inline">
  ```

### 4.4 بعد الحفظ: الدفعة تعود للقائمة، والفاتورة والسند يبقيان في صفحتهما

- **الدور:** مدير، superuser. **الإثبات:** `redirect_flows.md`:
  - حفظ دفعة جديدة → `/admin/sales/payment/`، وحفظ تعديل دفعة → `/admin/sales/payment/`.
  - حفظ فاتورة جديدة من الأدمن → `/admin/sales/sale/<id>/change/`.
- **الكود المسؤول:** `DocumentAdmin.response_add` (`inventory/admin.py:105-115`) يبقي الموظف في صفحة المستند. `PaymentAdmin` (`sales/admin.py:34`) لا يرث `DocumentAdmin`، فيطبّق Django الافتراضي. أي أن موظف الصندوق لا يرى الدفعة التي أدخلها للتو، ولا يستطيع التحقق من مبلغها.
- **الإصلاح:** نقل `response_add` إلى `CancellableAdminMixin` (`core/admin_mixins.py`) ليشمل الدفعة:
  ```python
  # core/admin_mixins.py — CancellableAdminMixin (منقولة كما هي من inventory/admin.py:105-115)
  def response_add(self, request, obj, post_url_continue=None):
      response = super().response_add(request, obj, post_url_continue)
      if any(key in request.POST for key in ('_addanother', '_continue', '_saveasnew', IS_POPUP_VAR)):
          return response
      return HttpResponseRedirect(self._url('change', obj))
  ```

---

## 5. أزرار بلا صلاحية، وصلاحيات بلا أزرار

- **5.1 زر ظاهر ثم 403:** المشكلتان 1.2 و1.3، وهما الوحيدتان. بقية الأزرار محاطة بنفس صلاحية الرابط: زر الإلغاء، وشاشة البيع، والكميات المتوفرة، والطباعة والتصدير. أثبت ذلك `docs/audit/` وأكّده الزاحف: لا 403 أخرى في أي دور.
- **5.2 صلاحية بلا زر:** المشكلة 2.1 وحدها. الزاحف قارن ما يفتحه كل دور مباشرة (200) بما وصله بالنقر، والفرق هو هذه الصفحات الثلاث فقط، للكاشير والمدير و superuser.
- **5.3 زر يعد بما لا يُتاح:** "فتح في لوحة الإدارة (تعديل / إلغاء)" (`sales/templates/sales/detail.html:13-15`) يظهر للكاشير، فيجد صفحة للعرض فقط. الإصلاح في `docs/audit/REPORT.md` م5.

---

## 6. اتساق البنية

### 6.1 طريقتان لإنشاء فاتورة، متجاورتان في نفس الشريط

- **اللقطة:** `screens/cashier_sales_list.png`. في قائمة الفواتير زر "فاتورة جديدة (شاشة البيع)" → `/sales/new/`، وبجانبه زر Django "أضف فاتورة بيع" → `/admin/sales/sale/add/`. الزاحف أكّد أن الكاشير يفتح الاثنين (200).
- **الأثر:** نموذج الأدمن لا يمر بحماية الإرسال المزدوج (`PosSubmission`)، ولا يقترح الأسعار، ولا يعرض الرصيد المتوفر. والمستخدم لا يعرف الفرق بين الزرين.
- **الكود المسؤول:** `sales/templates/admin/sales/sale/change_list.html:4-6` يضيف زر شاشة البيع **فوق** `{{ block.super }}`، الذي يحتوي زر الإضافة الافتراضي.
- **الإصلاح:** نقطة دخول واحدة. صفحة الإضافة في الأدمن تحوّل لشاشة البيع:
  ```python
  # sales/admin.py — SaleAdmin
  from django.contrib.admin.options import IS_POPUP_VAR
  from django.shortcuts import redirect

  def add_view(self, request, form_url='', extra_context=None):
      if IS_POPUP_VAR in request.GET:
          return super().add_view(request, form_url, extra_context)
      return redirect('sales:new')
  ```
  ثم يُحذف الزر المكرر من `change_list.html` (يبقى زر Django "أضف فاتورة بيع" ويؤدي لشاشة البيع)، أو يبقى زر "فاتورة جديدة (شاشة البيع)" ويُخفى الافتراضي بـ `{% block object-tools-items %}` دون `block.super`.

### 6.2 صفحتان للفاتورة الواحدة

`/sales/<pk>/`، بشكل شاشة البيع ومع الطباعة، و`/admin/sales/sale/<pk>/change/`، بشكل الأدمن ومع الإلغاء والسجل، ولا رابط من الثانية إلى الأولى (2.1). شريط العنوان يعرض للفاتورة نفسها مسارين مختلفين. الاقتراح في `PROPOSAL.md` §2.

### 6.3 ثلاث بادئات بثلاثة أشكال

| البادئة | الشكل | ماذا يرى المستخدم في شريط العنوان |
|---|---|---|
| `admin/` | لوحة Django | `/admin/sales/sale/12/change/` |
| `sales/` | قالب مستقل (`sales/templates/sales/base.html`) | `/sales/new/`، `/sales/12/`، `/sales/12/print/a4/` |
| `inventory/` | **قالب الأدمن** (`inventory/templates/inventory/stock.html:1` يرث `admin/base_site.html`) لكن خارج `admin/` | `/inventory/stock/` |

صفحة الكميات تبدو جزءًا من اللوحة، بنفس الرأس والقائمة الجانبية، لكنها ليست في القائمة الجانبية ولا في قائمة تطبيق "المخزون". لا يُوصَل إليها إلا من زر الصفحة الرئيسية للوحة (`index_with_pos.html:12-19`). الاقتراح في `PROPOSAL.md` §5.

---

## 7. عناوين الصفحات

الجدول الكامل لكل صفحة (`<title>` و`<h1>` ونص الرابط الذي أوصل إليها) في `crawl_results.md`، قسم "كل الصفحات" لكل دور. كل العناوين عربية. الملاحظات:

| # | الصفحة | `<title>` / `<h1>` | الملاحظة | الإصلاح |
|---|---|---|---|---|
| 7.1 | `/sales/new/` | "فاتورة جديدة — عبر المحيط للأخشاب" / **لا يوجد** | الصفحة الأكثر استخدامًا بلا `<h1>`، فقارئ الشاشة لا يجد عنوانها | في `sales/templates/sales/new.html` أول `block content`: `<h1 class="visually-hidden">فاتورة جديدة</h1>` أو عنوان ظاهر |
| 7.2 | قوائم الأدمن | "اختر صنف لتغييره"، "اختر دفعة لتغييره"، "اختر فاتورة بيع للاستعراض" | ترجمة Django الحرفية ("اختر %s لتغييره"): أخطاء نحوية (صنفًا، لتغييرها)، ولا تطابق نص الرابط الذي أوصل إليها ("الأصناف"، "الدفعات") | `def changelist_view(self, request, extra_context=None): return super().changelist_view(request, {'title': self.opts.verbose_name_plural, **(extra_context or {})})` في mixin مشترك |
| 7.3 | `/admin/login/` | "ادخل" / لا `<h1>` | ترجمة Django لـ "Log in" | `admin_login` (`inventory/views.py:134`) يمرّر `extra_context={'title': 'تسجيل الدخول'}` |
| 7.4 | صفحة حركة المخزون | "تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط…" | `__str__` (`inventory/models.py:52-53`) يستخدم `\|` نفسه الذي يفصل به Django أجزاء العنوان، فيتداخلان | `f'{self.get_kind_display()}: {self.product} ({self.qty})'` |
| 7.5 | طباعة الفاتورة | "فاتورة #12 — A4" / `<h1>` اسم الشركة | مقبول لصفحة مطبوعة (اسم الشركة رأس الورقة، و`<h2>` "فاتورة بيع"). عنوان اللسان يُستحسن عربيًا كاملًا: "فاتورة #12 — طباعة A4" | `print_a4.html:6`، `print_receipt.html:6` |
| 7.6 | صفحات المستندات | "فاتورة #4 \| تعديل فاتورة بيع" مقابل "… \| عرض فاتورة بيع" | ✅ يتغيّر بحسب الصلاحية والحالة: الملغى "عرض" حتى للمدير. نص الرابط من القائمة هو الرقم وحده ("4") | — |
