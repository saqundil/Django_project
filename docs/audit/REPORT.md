# تقرير فحص الروابط والصلاحيات — عبر المحيط للأخشاب

## الملخص

- **93 رابطًا** استُخرجت آليًا من `get_resolver()`: 77 مولّدة من الأدمن، و4 إضافية (`cancel`)، و12 يدوية (8 في `sales/`، و3 في `inventory/`، وصفحة دخول مخصّصة). كل رابط طُلب فعليًا بـ GET لسبعة حسابات (651 طلبًا)، ومعها صفّا POST للرابطين اللذين يقبلان POST فقط (14 طلبًا)، ولم يظهر **أي 500 ولا أي 200 لحساب بلا صلاحية**.
- الحماية الأساسية سليمة. روابط الإلغاء الأربعة تفحص صلاحية `cancel_<model>` داخل الـ view، لا `admin_view` وحده. GET عليها لا يغيّر شيئًا. كل POST يتطلب CSRF ولا يوجد `csrf_exempt` واحد. كل عمليات المخزون والفواتير والإلغاء داخل `transaction.atomic`. الحساب المعطّل يُعامَل كزائر.
- **حرجة (2):** (1) أي كاشير يفتح ويطبع فاتورة أي فرع بتغيير الرقم في الرابط، لأن النظام لا يربط الكاشير بفرع أصلًا. (2) حذف زبون عليه رصيد افتتاحي ممكن من الأدمن، فيختفي الدين بلا سجل تدقيق.
- **متوسطة (6):** كود تشخيصي مؤقت `?json=1` في `sales_detail` (غير مُودَع بعد)، وصفحة الفاتورة وطباعتها يتيمتان في لوحة الإدارة، ودور أمين المخزن لا يستطيع اختيار الأصناف في السند، وحقول مالية قابلة للتعديل بعد الحفظ، وعنوان رابط يعد بـ"تعديل / إلغاء" لمن لا يملكهما، ومستخدم غير staff لا يستطيع الدخول لشاشة البيع رغم صلاحياته.
- **الوضوح:** كل التطبيقات والموديلات والحقول الظاهرة بأسماء عربية. لا روابط ميتة ولا `href` مكتوب يدويًا. أبرز التحسينات: أسماء الصلاحيات الافتراضية تظهر بصيغة "Can add …"، وغياب `date_hierarchy` والبحث في بعض قوائم المستندات.
- الاختبارات: `core/tests_url_audit.py` فيه 17 اختبارًا. **11 تنجح**: المصفوفة، و10 حمايات قائمة. **6 تفشل عمدًا**، وكل منها يصف السلوك الآمن المطلوب، فتنجح بعد الإصلاح. بقية اختبارات المشروع (177) تنجح كما هي.

## نطاق الفحص وظروفه

- فُحصت **نسخة العمل الحالية** كما هي، وفيها تعديلات غير مُودَعة كانت موجودة قبل الفحص على `inventory/urls.py` و`inventory/views.py` و`inventory/tests.py` و`sales/views.py` و`review_seed.py`. بعض النتائج تخصّ هذه التعديلات (متوسطة 1).
- الاختبارات عملت على قاعدة اختبار أنشأها `manage.py test` (`test_ocean_wood`) دون مشكلة، فمستخدم PostgreSQL يملك `CREATEDB`. لم تُلمس القاعدة الحقيقية.
- **مكان ملف الاختبارات:** المطلوب كان `core/tests/test_url_audit.py`، لكن `core/tests.py` موجود. مجلد `core/tests/` يحجبه، لأن الحزمة تتقدّم على الملف عند الاستيراد، فتتوقف اختبارات core الحالية. لذلك الملف في **`core/tests_url_audit.py`** بنفس تسمية `core/tests_text.py` و`sales/tests_pos.py`. أمر التشغيل:
  ```
  python manage.py test core.tests_url_audit -v 2
  ```
- كل تشغيل للاختبار يعيد كتابة `permission_matrix.md` و`permission_matrix.json` و`url_inventory.json`.
- حسابات المصفوفة:
  - **الكاشير:** staff بصلاحيات `sales.add_sale` و`sales.view_sale` و`catalog.add_customer`، أي اتحاد وسائط `pos_permission` (`sales/views.py:99,117,132,147,255,368,392,397`).
  - **أمين المخزن:** staff بكل صلاحيات تطبيق `inventory` فقط.
  - **المعطّل:** superuser و staff ومعه كل الصلاحيات، و`is_active=False`.

## جدول المشاكل

| # | الخطورة | المشكلة | الإثبات |
|---|---|---|---|
| ح1 | حرجة | الوصول لفواتير فرع آخر بتغيير الرقم (IDOR) | اختبار يفشل |
| ح2 | حرجة | حذف زبون عليه رصيد، بلا سجل تدقيق | اختبار يفشل |
| م1 | متوسطة | `?json=1` تشخيصي مؤقت في `sale_detail` | اختبار يفشل |
| م2 | متوسطة | صفحة الفاتورة وطباعتها غير موصولة من لوحة الإدارة | اختبار يفشل |
| م3 | متوسطة | أمين المخزن لا يستطيع اختيار صنف في السند | اختبار يفشل |
| م4 | متوسطة | الخصم والمدفوع والمبلغ والبنود قابلة للتعديل بعد الحفظ | قراءة |
| م5 | متوسطة | رابط "(تعديل / إلغاء)" يظهر لمن يملك العرض فقط | قراءة |
| م6 | متوسطة | `pos_permission` لا يشترط staff، وصفحة الدخول الوحيدة ترفض غير الـ staff | قراءة |
| ت1 | تحسين | أسماء الصلاحيات الافتراضية `Can add …` | قراءة |
| ت2 | تحسين | روابط `api/` تُرجع HTML عند 403 وتحويلًا عند انتهاء الجلسة | اختبار يفشل |
| ت3 | تحسين | قوائم المستندات بلا `date_hierarchy`، وسندات التنزيل والتحويلات بلا بحث | قراءة |
| ت4 | تحسين | `sales:new` يقبل أي طريقة، وصفحات العرض تقبل POST | قراءة |
| ت5 | تحسين | قوائم المستندات بلا `list_select_related` | قراءة |
| ت6 | تحسين | `cancel_view` يكشف وجود الرقم قبل فحص الصلاحية | قراءة |
| ت7 | تحسين | مبلغ الدفعة في `__str__` بلا تنسيق | قراءة |
| ت8 | تحسين | النمط `admin:login` لا يُوصَل إليه | المصفوفة |

لا توجد مشكلة "غياب `transaction.atomic`" ولا "`href` مكتوب يدويًا" ولا "رابط ميت". تفاصيل التحقق تحت "ما فُحص ووُجد سليمًا".

---

## حرجة

### ح1. كاشير الفرع الأول يفتح ويطبع فواتير الفرع الثاني (IDOR)

- **الموضع:** `sales/views.py:351-353`. الدالة `_sale_context` تجلب الفاتورة بالرقم فقط:
  ```python
  sale = get_object_or_404(Sale.objects.select_related(...), pk=pk)
  ```
  وتستخدمها `sale_detail` (`:368`) و`print_a4` (`:392`) و`print_receipt` (`:397`). الحماية الوحيدة هي `pos_permission('sales.view_sale')`، وهي لا تعرف الفرع.
- **كيف اكتُشفت:** قراءة، ثم اختبار `AuditFindingTests.test_finding_cross_branch_invoice_access`. الكاشير مسند للفرع الأول في `Branch.users`، و`pos_branch_id` في جلسته هو الفرع الأول. طلب `detail` و`print_a4` و`print_receipt` لفاتورة الفرع الثاني → **200** للثلاثة.
- **ملاحظة مهمة قبل الإصلاح:** المشكلة أعمق من هذه الروابط. النظام لا يربط الكاشير بفرع في أي مكان:
  - `SESSION_BRANCH_KEY` (`sales/views.py:33`) مجرد "آخر فرع اختاره" لتسهيل الإدخال (`:224-232`)، وليس قيدًا.
  - `Branch.users` موثَّق أنه لدور مشاهد المخزن وحده (`catalog/models.py:31-33`).
  - الكاشير نفسه يرى في الأدمن قائمة فواتير كل الفروع (المصفوفة، الصف 68: 200)، ويختار أي فرع في شاشة البيع (`sales/forms.py:31`).

  **إن كان المقصود أن يعمل كل كاشير على فرعه فقط**، فهذه ثغرة في الشاشة والأدمن معًا. **وإن كان الكاشير يخدم كل الفروع**، فهذا سلوك مقصود ويُخفَّض إلى "تحسين". هذا قرار عمل يحتاج تأكيدك.
- **الإصلاح المقترح (إن كان التقييد مقصودًا):**

  ```python
  # core/permissions.py
  ALL_BRANCHES_SALES_PERM = 'sales.view_all_branches'

  def sales_branch_ids(user):
      """None = كل الفروع (المدير، أو من يملك view_all_branches). وإلا: فروعه المسندة في Branch.users."""
      if user.is_superuser or user.has_perm(ALL_BRANCHES_SALES_PERM):
          return None
      return list(user.assigned_branches.values_list('pk', flat=True))
  ```

  ```python
  # sales/models.py — Sale.Meta (ثم makemigrations)
  permissions = [
      ('cancel_sale', 'يمكنه إلغاء فاتورة البيع'),
      ('view_all_branches', 'يمكنه رؤية فواتير كل الفروع'),
  ]
  ```

  ```python
  # sales/views.py
  from core.permissions import sales_branch_ids

  def _sale_context(request, pk):
      sales = Sale.objects.select_related('branch', 'customer', 'created_by', 'cancelled_by')
      ids = sales_branch_ids(request.user)
      if ids is not None:
          sales = sales.filter(branch_id__in=ids)   # فاتورة فرع آخر → 404، لا تكشف وجودها
      sale = get_object_or_404(sales, pk=pk)
      ...
  ```

  ولإكمال القيد نفسه في بقية الأماكن:
  - `PosSaleForm.__init__` (`sales/forms.py:31`): قصر `branch.queryset` على `sales_branch_ids`.
  - `_initial_branch` (`sales/views.py:224`): رفض فرع خارج القائمة.
  - `api_products` (`:102`): لا يُرجع `available` لفرع خارج القائمة.
  - `SaleAdmin.get_queryset`: تصفية بنفس الدالة.

  **قبل النشر:** أسند الفروع للكاشيرين الحاليين، وإلا لن يروا أي فاتورة.

### ح2. حذف زبون عليه رصيد افتتاحي، بلا أثر في سجل التدقيق

- **الموضع:**
  - `catalog/admin.py:55`: `CustomerAdmin` لا يعرّف `has_delete_permission`، فالحذف وإجراء `delete_selected` متاحان لكل من يملك `catalog.delete_customer`.
  - `core/admin_mixins.py:26-47`: `AuditAdminMixin` يسجّل الإنشاء والتعديل فقط، و`AuditLog.Action` نفسه بلا قيمة "حذف" (`core/models.py:39-42`).
  - `on_delete=PROTECT` في `Sale.customer` و`Payment.customer` يحمي الزبون الذي له حركات فقط. أما الزبون الذي ليس له إلا `opening_balance` (`catalog/models.py:76`)، وهو دين قائم من قبل النظام، فيُحذف.
- **كيف اكتُشفت:** قراءة، ثم اختبار `test_finding_customer_with_balance_can_be_deleted`: زبون رصيده الافتتاحي 500، والـ superuser يرسل POST إلى `admin:catalog_customer_delete` → **302**، والزبون حُذف، ولم يُضف أي سطر في `AuditLog`.
- **الإصلاح المقترح:** الزبون يُعطَّل ولا يُحذف، بنفس منطق المستندات التي تُلغى ولا تُحذف (`inventory/admin.py:117`، `sales/admin.py:48`):

  ```python
  # catalog/admin.py
  @admin.register(Customer)
  class CustomerAdmin(ArabicSearchMixin, AuditAdminMixin, admin.ModelAdmin):
      ...
      def has_delete_permission(self, request, obj=None):
          return False   # الرصيد الافتتاحي سجل مالي: عطّل الزبون (فعّال = لا) بدل حذفه
  ```

  ويُستحسن الشيء نفسه لـ `ProductAdmin` و`BranchAdmin`، فالحذف فيهما غير مسجّل أيضًا. وإن أردت إبقاء الحذف مع تسجيله، فيلزم إضافة `DELETE = 'delete', 'حذف'` إلى `AuditLog.Action` مع migration، وتسجيله في `delete_model` و`delete_queryset` قبل الحذف، ودعم الحالة الجديدة في `audit.summarize`.

---

## متوسطة

### م1. كود تشخيصي مؤقت `?json=1` في صفحة الفاتورة

- **الموضع:** `sales/views.py:375-388`، وعليه تعليق `# TEMP للفحص: /sales/3/?json=1`. التعديل **غير مُودَع** (يظهر في `git diff sales/views.py`).
- **ماذا يفعل:** يتجاوز القالب ويُرجع JSON فيه سياق الفاتورة كاملًا وبيانات الشركة، ومعها بيانات المستخدم: `is_superuser` و`groups` و**كل** `get_all_permissions()`. لا يكشف فاتورة لا يراها المستخدم أصلًا، ولهذا ليس "حرجة". لكنه سطح غير موثّق ولا يجب أن يصل للإنتاج.
- **كيف اكتُشفت:** قراءة و`git diff`، ثم اختبار `test_finding_debug_json_dump_in_sale_detail`: الكاشير يطلب `/sales/<id>/?json=1` → `application/json` وفيه `"permissions"`.
- **الإصلاح:** احذف الأسطر 375-388 قبل الـ commit:

  ```python
  @pos_permission('sales.view_sale')
  def sale_detail(request, pk):
      context = _sale_context(request, pk)
      user = request.user
      context['can_add_sale'] = user.has_perm('sales.add_sale')
      if user.is_staff and (user.has_perm('sales.change_sale') or user.has_perm('sales.view_sale')):
          context['admin_url'] = reverse('admin:sales_sale_change', args=[pk])
      return render(request, 'sales/detail.html', context)
  ```

### م2. صفحة الفاتورة وطباعتها (A4 / 80mm) يتيمتان في لوحة الإدارة

- **الموضع:** صفحة الفاتورة في الأدمن تستخدم `core/templates/admin/core/document_change_form.html`، وهو مفروض في `core/admin_mixins.py:135`. القالب يضيف زر الإلغاء فقط (`:3-8`). لا رابط في الأدمن إلى `sales:detail` أو `print_a4` أو `print_receipt`، فهذه الصفحات لا يُوصَل إليها إلا بالتحويل التلقائي بعد الحفظ من شاشة البيع (`sales/views.py:324`). إعادة طباعة فاتورة قديمة تتطلب كتابة الرابط يدويًا.
- **كيف اكتُشفت:** `grep` على كل القوالب، ثم اختبار `test_finding_admin_sale_page_links_to_print`: صفحة الفاتورة في الأدمن لا تحتوي `/sales/<id>/print/a4/`.
- **الإصلاح:** قالب خاص بالفاتورة، مع ربطه صراحةً، لأن `change_form_template` المحدَّد في الـ mixin يمنع Django من البحث عن قالب التطبيق:

  ```django
  {# sales/templates/admin/sales/sale/change_form.html #}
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
  # sales/admin.py
  class SaleAdmin(DocumentAdmin):
      change_form_template = 'admin/sales/sale/change_form.html'
      ...
  ```

  الشرط `perms.sales.view_sale` لازم: صفحات الطباعة تتطلب `view_sale` تحديدًا، فمن يملك `change_sale` وحدها سيحصل على 403.

### م3. أمين المخزن لا يستطيع اختيار صنف في سند التنزيل أو التحويل

- **الموضع:** `inventory/admin.py:125` و`:140`: `autocomplete_fields = ['product']`. بحث الـ autocomplete في Django يتطلب صلاحية عرض على موديل الصنف (`catalog.view_product`)، ولا شيء في المشروع يعطيها لمن يُدخل السندات.
- **كيف اكتُشفت:** المصفوفة أظهرت أن أمين المخزن يفتح `admin:inventory_receipt_add` (200). ثم اختبار `test_finding_keeper_cannot_pick_products_in_receipt`: طلب `admin:autocomplete` للحقل `receiptitem.product` → **403**. الصفحة تظهر له كأنها تعمل، والقائمة المنسدلة فارغة بلا رسالة.
- **الإصلاح:** المشكلة في توزيع الصلاحيات لا في الكود. أضف `catalog.view_product` لكل من يملك `inventory.add_receipt` أو `inventory.add_transfer`. والأفضل تعريف الدور كمجموعة، على نمط `warehouse_viewer` في `inventory/migrations/0005_warehouse_viewer_group.py`:

  ```python
  # core/permissions.py
  STOREKEEPER_GROUP = 'storekeeper'
  STOREKEEPER_PERMISSIONS = (
      ('catalog', 'view_product'),          # لازمة لبحث الصنف في بنود السند والتحويل
      ('inventory', 'view_stockmovement'), ('inventory', 'export_stock_report'),
      ('inventory', 'add_receipt'), ('inventory', 'change_receipt'), ('inventory', 'view_receipt'),
      ('inventory', 'cancel_receipt'),
      ('inventory', 'add_receiptitem'), ('inventory', 'change_receiptitem'),
      ('inventory', 'delete_receiptitem'), ('inventory', 'view_receiptitem'),
      ('inventory', 'add_transfer'), ('inventory', 'change_transfer'), ('inventory', 'view_transfer'),
      ('inventory', 'cancel_transfer'),
      ('inventory', 'add_transferitem'), ('inventory', 'change_transferitem'),
      ('inventory', 'delete_transferitem'), ('inventory', 'view_transferitem'),
  )
  # ثم migration بيانات تنشئ المجموعة، بنفس طريقة 0005
  ```

  ونفس الملاحظة للكاشير إن كان سيستخدم نموذج الفاتورة في الأدمن، فهو يحتاج `catalog.view_customer` و`catalog.view_product`. المصفوفة، الصف 7: autocomplete الزبون → 403 للكاشير.

### م4. حقول مالية قابلة للتعديل بعد حفظ المستند

- **الموضع:**
  - `sales/admin.py:24-25`: `SaleAdmin.fields` يتضمن `branch` و`kind` و`customer` و`date` و`discount` و`paid_at_sale`، و`readonly_fields = ['total']` فقط. وبنود `SaleItemInline` (`sales/admin.py:10-16`) قابلة للتعديل والحذف.
  - `sales/admin.py:37`: `PaymentAdmin` يسمح بتعديل `amount` و`customer` بعد الحفظ.
- **السياق:** كل تعديل يُسجَّل في `AuditLog` (`core/admin_mixins.py:36-44`)، و`post_sale` يعيد حساب الإجمالي والحركات. فلا فساد في البيانات. لكن فاتورة طُبعت وسُلّمت للزبون يمكن تغيير مبلغها لاحقًا، والنظام فيه مسار "إلغاء ثم فاتورة جديدة" لهذا الغرض بالضبط. ونفس المنطق مطبّق أصلًا على `opening_balance` (`catalog/admin.py:62-67`).
- **كيف اكتُشفت:** قراءة.
- **الإصلاح المقترح** (قرار عمل: هل تصحيح الفاتورة مسموح أم الإلغاء فقط؟):

  ```python
  # core/admin_mixins.py
  class LockedAfterSaveMixin:
      """حقول المستند المالية للقراءة بعد الحفظ؛ التصحيح بالإلغاء وإصدار مستند جديد."""
      locked_after_save = ()

      def get_readonly_fields(self, request, obj=None):
          fields = list(super().get_readonly_fields(request, obj))
          if obj is not None and obj.pk:
              fields += [f for f in self.locked_after_save if f not in fields]
          return fields
  ```

  ```python
  # sales/admin.py
  class SaleAdmin(LockedAfterSaveMixin, DocumentAdmin):
      locked_after_save = ('branch', 'kind', 'customer', 'date', 'discount', 'paid_at_sale')

  class PaymentAdmin(LockedAfterSaveMixin, CancellableAdminMixin, AuditAdminMixin, RelatedIconsMixin, admin.ModelAdmin):
      locked_after_save = ('customer', 'branch', 'date', 'amount', 'method')
  ```

  وللبنود: وسّع `LockedWhenCancelledInlineMixin._locked` (`core/admin_mixins.py:234-236`) ليصبح `return obj is not None and obj.pk is not None` في `SaleItemInline`.

### م5. رابط "فتح في لوحة الإدارة (تعديل / إلغاء)" يظهر لمن يملك العرض فقط

- **الموضع:** `sales/views.py:373-374` يضع `admin_url` لمن يملك `view_sale` أو `change_sale`، و`sales/templates/sales/detail.html:13-15` يعرضه بالعنوان الثابت "(تعديل / إلغاء)". الكاشير (`view_sale` فقط) يجد الصفحة للقراءة وبلا زر إلغاء.
- **كيف اكتُشفت:** قراءة. المصفوفة تؤكد أن الكاشير يفتح صفحة الأدمن (الصف 72: 200)، والاختبار `test_view_sale_only_cannot_cancel` يؤكد أن زر الإلغاء لا يظهر له.
- **الإصلاح:**

  ```python
  # sales/views.py — sale_detail
  if user.is_staff and (user.has_perm('sales.change_sale') or user.has_perm('sales.view_sale')):
      context['admin_url'] = reverse('admin:sales_sale_change', args=[pk])
      actions = [label for perm, label in (('sales.change_sale', 'تعديل'), ('sales.cancel_sale', 'إلغاء'))
                 if user.has_perm(perm)]
      context['admin_label'] = 'فتح في لوحة الإدارة' + (f' ({" / ".join(actions)})' if actions else '')
  ```

  ```django
  {# sales/templates/sales/detail.html:14 #}
  <a class="btn-link" href="{{ admin_url }}">{{ admin_label }}</a>
  ```

### م6. `pos_permission` لا يشترط staff، وصفحة الدخول الوحيدة ترفض غير الـ staff

- **الموضع:** `sales/views.py:37-46`: `pos_permission` = `login_required` + `permission_required`، بلا `is_staff`. لكن صفحة الدخول المستعملة هي `admin:login` (`sales/views.py:34`)، و`AdminAuthenticationForm.confirm_login_allowed` يرفض كل من ليس staff (`django/contrib/admin/forms.py:20-22`).
- **الأثر:** مستخدم ليس staff وأُعطي صلاحيات البيع يُحوَّل لصفحة دخول لن تقبله أبدًا، فيعلق دون أن يعرف السبب. في المقابل، `inventory/views.py:99` يشترط `staff_member_required`، فالقاعدتان غير متّسقتين.
- **كيف اكتُشفت:** قراءة. المصفوفة: "مستخدم عادي" (دخل بـ `force_login` متجاوزًا الصفحة) → 403 على كل `sales/`.
- **الإصلاح (الأبسط):** اجعل الشرط صريحًا ومتسقًا مع `inventory`:

  ```python
  # sales/views.py
  from django.contrib.admin.views.decorators import staff_member_required

  def pos_permission(*perms):
      """غير المسجّل أو غير الموظف أو المعطّل يُحوَّل لصفحة الدخول (302)، والموظف بلا صلاحية يأخذ 403."""
      def decorator(view):
          @wraps(view)
          @staff_member_required(login_url=LOGIN_URL)
          @permission_required(perms, raise_exception=True)
          def wrapped(request, *args, **kwargs):
              return view(request, *args, **kwargs)
          return wrapped
      return decorator
  ```

  البديل، إن كان الكاشير يجب ألا يكون staff: صفحة دخول مستقلة لشاشة البيع بـ `LoginView` عادي.

---

## تحسين

### ت1. أسماء الصلاحيات الافتراضية تظهر بالإنجليزية في صفحة المستخدم

- **الموضع:** Django يخزّن اسم الصلاحية عند `migrate` بالصيغة `"Can %s %s"` (`django/contrib/auth/management/__init__.py:35`)، فتظهر في صفحة المستخدم هكذا: "المبيعات والحسابات | فاتورة بيع | Can add فاتورة بيع". الصلاحيات الخاصة (`cancel_*` و`export_stock_report`) عربية سليمة.
- **كيف اكتُشفت:** قراءة.
- **الإصلاح:**

  ```python
  # core/apps.py
  from django.apps import AppConfig
  from django.db.models.signals import post_migrate

  ACTIONS = {'add': 'إضافة', 'change': 'تعديل', 'delete': 'حذف', 'view': 'عرض'}


  def arabic_permission_names(sender, using='default', **kwargs):
      """يعرّب "Can add X" إلى "يمكنه إضافة X". يعمل بعد كل migrate ولا يمسّ الأسماء المعرّبة."""
      from django.contrib.auth.models import Permission
      for perm in Permission.objects.using(using).select_related('content_type').filter(name__startswith='Can '):
          action = perm.codename.split('_', 1)[0]
          model = perm.content_type.model_class()
          if action in ACTIONS and model is not None:
              Permission.objects.using(using).filter(pk=perm.pk).update(
                  name=f'يمكنه {ACTIONS[action]} {model._meta.verbose_name}'[:255])


  class CoreConfig(AppConfig):
      default_auto_field = 'django.db.models.BigAutoField'
      name = 'core'
      verbose_name = 'النظام'

      def ready(self):
          post_migrate.connect(arabic_permission_names, dispatch_uid='core.arabic_permission_names')
  ```

### ت2. روابط `api/` تُرجع HTML عند 403 وتحويلًا عند انتهاء الجلسة، لا JSON

- **الموضع:** `sales/views.py:37-46`، حيث `permission_required(raise_exception=True)` يُرجع صفحة 403، و`login_required` يُرجع 302. أما 404 فيُرجع JSON سليمًا (`api_prices`، `:141`).
- **السياق:** الواجهة تتدارك ذلك، فالدالة `readJSON` (`sales/static/sales/pos.js:87-95`) تحوّل الرد غير JSON إلى رسالة عربية واضحة. لذلك هذا تحسين لا مشكلة.
- **كيف اكتُشفت:** اختبار `test_finding_api_denials_are_not_json`: staff بلا صلاحية → 403 `text/html`، والزائر → 302.
- **الإصلاح:**

  ```python
  # sales/views.py
  def pos_api_permission(*perms):
      """لروابط api/: نفس شروط pos_permission، لكن الرفض JSON (401 للزائر، 403 لمن لا يملك الصلاحية)."""
      def decorator(view):
          @wraps(view)
          def wrapped(request, *args, **kwargs):
              user = request.user
              if not user.is_authenticated:
                  return JsonResponse({'error': 'انتهت الجلسة. سجّل الدخول من جديد.'}, status=401)
              if not user.has_perms(perms):
                  return JsonResponse({'error': 'لا تملك صلاحية هذه العملية.'}, status=403)
              return view(request, *args, **kwargs)
          return wrapped
      return decorator

  # ثم استبدل @pos_permission بـ @pos_api_permission فوق api_products و api_customers و api_prices و api_add_customer
  ```

### ت3. قوائم المستندات بلا `date_hierarchy`، وسندات التنزيل والتحويلات بلا بحث

- **الموضع:**
  - `inventory/admin.py:129` (Receipt) و`:144` (Transfer): لا `search_fields` ولا `date_hierarchy`.
  - `sales/admin.py:20` (Sale) و`:34` (Payment): لا `date_hierarchy`.
- **الإصلاح:**

  ```python
  # inventory/admin.py
  class ReceiptAdmin(DocumentAdmin):
      date_hierarchy = 'date'
      search_fields = ['source_note', 'items__product__name']

  class TransferAdmin(DocumentAdmin):
      date_hierarchy = 'date'
      search_fields = ['note', 'items__product__name']

  # sales/admin.py
  class SaleAdmin(DocumentAdmin):
      date_hierarchy = 'date'

  class PaymentAdmin(...):
      date_hierarchy = 'date'
  ```

### ت4. `sales:new` يقبل أي طريقة، وصفحات العرض تقبل POST

- **الموضع:** `sales/views.py:257` (`if request.method != 'POST'`)، فـ PUT و DELETE و HEAD تُعامَل كـ GET. و`sale_detail` و`print_a4` و`print_receipt` (`:368`، `:392`، `:397`) بلا قيد طريقة. لا أثر أمني، فلا شيء منها يغيّر بيانات بغير POST.
- **الإصلاح:**

  ```python
  from django.views.decorators.http import require_http_methods

  @require_http_methods(['GET', 'POST'])
  @pos_permission('sales.add_sale')
  def new_sale(request): ...

  @require_GET
  @pos_permission('sales.view_sale')
  def sale_detail(request, pk): ...   # وكذلك print_a4 و print_receipt
  ```

### ت5. قوائم المستندات بلا `list_select_related`

- **الموضع:** `ReceiptAdmin` و`TransferAdmin` و`SaleAdmin` و`PaymentAdmin`. كل صف يجلب الفرع والزبون و`created_by` باستعلامات منفصلة (100 صف = مئات الاستعلامات).
- **الإصلاح:** مثلًا `list_select_related = ['branch', 'customer', 'created_by']` في `SaleAdmin`، و`['from_branch', 'to_branch', 'created_by']` في `TransferAdmin`.

### ت6. `cancel_view` يكشف وجود المستند قبل فحص الصلاحية

- **الموضع:** `core/admin_mixins.py:184-188`: `get_object` ثم التحويل "غير موجود" يأتيان قبل `has_cancel_permission`. موظف بلا صلاحية يميّز الرقم الموجود (403) من غير الموجود (302 مع رسالة). الأثر ضئيل لأن الأرقام متسلسلة.
- **الإصلاح:** افحص الصلاحية العامة أولًا:

  ```python
  def cancel_view(self, request, object_id):
      if not self.has_cancel_permission(request):
          raise PermissionDenied
      obj = self.get_object(request, unquote(object_id))
      ...
  ```

### ت7. مبلغ الدفعة في `__str__` بلا تنسيق

- **الموضع:** `sales/models.py:102-103`، والنتيجة `دفعة #3 - أبو سالم - 5.000` بلا فاصل آلاف، على خلاف بقية اللوحة. يظهر في عنوان الصفحة ومسار التنقل وسجل التدقيق.
- **الإصلاح:**

  ```python
  from django.utils.formats import number_format
  def __str__(self):
      return f'دفعة #{self.pk} - {self.customer} - {number_format(self.amount, 3, force_grouping=True)}'
  ```

### ت8. النمط `admin:login` لا يُوصَل إليه

- **الموضع:** `config/urls.py:14` يسجّل `admin/login/` قبل `admin.site.urls` (`:15`)، فيأخذ كل الطلبات (المصفوفة، الصفان 1 و3، نتيجتهما متطابقة). هذا مقصود (`inventory/views.py:134`)، و`reverse('admin:login')` يُرجع نفس المسار. لا إصلاح لازم، ويكفي إبقاء التعليق الموجود في `config/urls.py:13`.

---

## ما فُحص ووُجد سليمًا (مع الإثبات)

| البند | الإثبات |
|---|---|
| روابط الإلغاء الأربعة ملفوفة بـ `admin_view` **وتفحص** `<app>.cancel_<model>` داخل الـ view | قراءة `core/admin_mixins.py:155`، `:187-188`. اختبار `test_view_sale_only_cannot_cancel`: صاحب `view_sale` وحدها → 403 لـ GET و POST. المصفوفة: الكاشير 403 والـ staff 403 (الصفوف 53، 60، 67، 74) |
| GET على `cancel` يعرض صفحة تأكيد ولا يغيّر شيئًا | `test_get_on_cancel_changes_nothing`: المستندات الأربعة غير ملغاة وعدد حركات المخزون كما هو |
| GET على `api_add_customer` → 405 ولا زبون جديد | `@require_POST` (`sales/views.py:146`) + `test_get_on_api_add_customer_changes_nothing` |
| POST بلا CSRF يُرفض (`api_add_customer`، `sales:new`، الإلغاء الأربعة) | `test_post_without_csrf_is_rejected` بـ `Client(enforce_csrf_checks=True)`: كلها 403 ولا تغيير. لا يوجد `csrf_exempt` في المشروع (`grep`)، و`pos.js:733` يرسل `X-CSRFToken` |
| `transaction.atomic` حول كل تغيير | `cancel_document` (`core/services.py:40`)، `post_sale` (`sales/services.py:14`)، `post_receipt`/`post_transfer`/`add_opening_stock` (`inventory/services.py:35,43,61`)، حفظ شاشة البيع (`sales/views.py:300`)، إضافة الزبون (`:154`)، وحفظ الأدمن (Django يلفّ `changeform_view` بـ `atomic`) |
| زر الإلغاء يظهر لمن يملك الصلاحية فقط | `core/admin_mixins.py:179-180` + `test_cancel_button_shown_only_with_permission` و`test_view_sale_only_cannot_cancel` |
| السجلات المالية والتدقيقية لا تُحذف ولا تُضاف يدويًا (`AuditLog`، `StockMovement`، والمستندات الأربعة) | `core/admin.py:39-46`، `inventory/admin.py:77-84`، `:117`، `sales/admin.py:48` + `test_readonly_models_cannot_be_added_or_deleted` |
| الحساب المعطّل يُعامَل كزائر في كل الروابط | المصفوفة: عمود "معطّل" كله `302→login` أو 405، عدا صفحة الدخول (200) |
| روابط `inventory/stock*`: GET فقط، staff، والصلاحية، وقيد الفرع لمشاهد المخزن | `inventory/views.py:97-117` + المصفوفة (الصفوف 91-93) |
| قيد الفرع لمشاهد المخزن في الأدمن والإلغاء | `BranchScopedAdminMixin.get_queryset` (`core/admin_mixins.py:115-116`)، و`cancel_view` يجلب السجل عبر `get_object`، أي نفس الـ queryset |
| 404 من الـ API بصيغة JSON | `test_api_not_found_is_json` |
| لا روابط ميتة في القوالب أو بايثون، ولا `href` مكتوب يدويًا، وكل صفحات الأدمن 200 للـ superuser | انظر `admin_clarity.md` قسم (د) |

## خارج النطاق، لكن يستحق الذكر

`config/settings.py:29` و`:32` و`:34`: `SECRET_KEY` مكتوب في الكود، و`DEBUG = True`، و`ALLOWED_HOSTS = []`. هذه إعدادات تطوير، ويجب نقلها إلى `.env` قبل أي نشر.

## الملفات

| الملف | المحتوى |
|---|---|
| `docs/audit/REPORT.md` | هذا التقرير |
| `docs/audit/url_inventory.md` (+ `.json`) | جرد الروابط الـ 93: النمط، والاسم، والـ View مع الملف والسطر، والنوع، والطرق، والحماية |
| `docs/audit/permission_matrix.md` (+ `.json`) | 95 صفًا × 7 حسابات، كل خلية من طلب فعلي. يُعاد توليدها مع كل تشغيل للاختبار |
| `docs/audit/admin_clarity.md` | نتائج الجزء 3 لكل تطبيق وموديل |
| `core/tests_url_audit.py` | الاختبارات. بعد الإصلاحات يجب أن تنجح كلها (17/17)؛ وإن قُرِّر أن ح1 أو ت2 سلوك مقصود، احذف اختباره أو عدّله |
