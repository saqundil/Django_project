# الإصلاحات المطبّقة

المصادر: `docs/nav-audit/problems.md` و`PROPOSAL.md`، والمعلّق من `docs/audit/REPORT.md`، مع القرارات الثمانية المحسومة.

**طريقة العمل:** بعد كل بند شُغّلت الاختبارات كلها. قورنت قائمة الفاشلة في كل مرة بخط الأساس قبل البدء، وهو 197 اختبارًا يفشل منها 6 من اختبارات الفحص المقصودة. لم يُنتقل لبند قبل أن تكون قائمة "فشل جديد" فارغة.

**النتيجة النهائية:** 251 اختبارًا. يفشل اختبار واحد فقط بأربع حالات فرعية: `test_finding_api_denials_are_not_json`. هو تحسين ت2 من فحص الصلاحيات (JSON عند رفض روابط `api/`)، وليس من البنود الخمسة عشر، فبقي كما هو (التفاصيل في آخر الملف). والزاحف بعد الإصلاحات:
- **صفر** روابط ميتة.
- **صفر** روابط ظاهرة تُرجع 403.
- **صفر** صفحات يتيمة خارج الاستثناءات المعلّلة.
- **صفر** طرق مسدودة.
- **صفر** صفحات يفتحها دور ولا يصلها بالنقر.

ويغطّي ذلك الأدوار الخمسة كلها.

---

## التحقق الإلزامي: هل إنشاء الفاتورة من الأدمن ينفّذ منطق شاشة البيع نفسه؟

**نعم في البنود الأربعة المسؤول عنها،** بقراءة الكود:

| المنطق | الأدمن (قبل إغلاقه) | شاشة البيع |
|---|---|---|
| خصم المخزون وحساب الإجمالي | `AuditAdminMixin.save_related` (`core/admin_mixins.py`) ← `DocumentAdmin.after_related_saved` (`inventory/admin.py`) ← `post_sale` (`sales/services.py:14`) | `post_sale_and_audit` ← `post_sale` (`sales/views.py`) |
| مجموع البند | `SaleItem.save` (`sales/models.py`) | نفسه |
| رصيد الزبون | **لا رصيد مخزَّن أصلًا**: `customer_balance` (`sales/services.py`) يُحسب من الفواتير والدفعات عند كل عرض، فيتأثر بالطريقين بالتساوي | نفسه |
| سجل التدقيق | `AuditAdminMixin`: سجل "إنشاء" بلقطة `audit.snapshot(sale, 'items')` | `audit.diff(sale, None, audit.snapshot(sale, 'items'))`، بالشكل نفسه (يثبته `sales/tests_pos.py: test_audit_log_has_same_shape_as_admin`) |
| من أدخلها | `DocumentAdmin.save_model` | `sale.created_by = request.user` |

**التسعير:** لا يحسبه الخادم في الطريقين. الكاشير يُدخل السعر، وشاشة البيع **تقترحه** فقط (`api_prices` ← `suggest_price`)، بينما الأدمن بلا اقتراح.

**الفروق الفعلية**، وهي سبب صحة قرار إغلاق الأدمن، وليست أخطاء في الحسابات:
1. **لا حماية من الإرسال المزدوج** في الأدمن، أي لا `PosSubmission`. ضغطتان سريعتان على "حفظ" قد تنشئان فاتورتين.
2. **الأدمن يقبل فرعًا أو صنفًا أو زبونًا غير فعّال.** شاشة البيع تقصر الاختيار على الفعّالين (`sales/forms.py:31-32` و`:47`).
3. لا اقتراح سعر في الأدمن.

**الاستعلام في القاعدة الحقيقية:** لم يُنفَّذ. الشرط كان "إذا لا"، والجواب نعم في البنود الأربعة. وإن أردت معرفة إن كانت في البيانات فواتير أُنشئت من الأدمن، لتراجع الفرقين 1 و2 فيها، فهذا استعلام قراءة فقط يعتمد على سجل Django للأدمن، وهو يسجّل كل إضافة من نماذجه ولا يسجّل ما يُنشأ من شاشة البيع:

```sql
-- فواتير أُضيفت من نموذج الأدمن (action_flag = 1 = إضافة)
SELECT l.object_id AS sale_id, l.action_time, u.username,
       s.branch_id, s.customer_id, s.total, s.status
FROM django_admin_log l
JOIN django_content_type ct ON ct.id = l.content_type_id
JOIN auth_user u ON u.id = l.user_id
LEFT JOIN sales_sale s ON s.id = CAST(l.object_id AS bigint)
WHERE ct.app_label = 'sales' AND ct.model = 'sale' AND l.action_flag = 1
ORDER BY l.action_time;

-- ومنها ما فيه صنف أو فرع غير فعّال (الفرق 2)
SELECT DISTINCT s.id
FROM sales_sale s
JOIN django_admin_log l ON CAST(l.object_id AS bigint) = s.id
JOIN django_content_type ct ON ct.id = l.content_type_id AND ct.app_label = 'sales' AND ct.model = 'sale'
LEFT JOIN sales_saleitem i ON i.sale_id = s.id
LEFT JOIN catalog_product p ON p.id = i.product_id
JOIN catalog_branch b ON b.id = s.branch_id
WHERE l.action_flag = 1 AND (p.is_active = false OR b.is_active = false);
```

---

## المرحلة 1

### البند 1: `/` حسب الدور

- **التغيير:**
  - `core/views.py` (جديد): `home_url_for(user)` في الأسطر 14-25، وهي المصدر الوحيد للقرار ويستعملها البند 9. و`home(request)` في الأسطر 28-34.
  - `config/urls.py:17`: `path('', home, name='home')`.

  | المستخدم | الوجهة |
  |---|---|
  | زائر | `/admin/login/?next=/` |
  | مشاهد المخزن | `/inventory/stock/` |
  | كاشير: staff مع `sales.add_sale` بلا `sales.change_sale` | `/sales/new/` |
  | بقية الموظفين | `/admin/` |
  | مسجّل ليس موظفًا | 403 |

- **الاختبار:** `core/tests_fixes.py: Fix01HomeTests` (3 اختبارات).
- **النتيجة:** ✅ نجح، بلا فشل جديد.

### البند 2: رأس الأدمن

- **التغيير:**
  - `config/urls.py:8`: `admin.site.site_url = None`.
  - `templates/admin/base_site.html` (جديد): نسخة من قالب Django مع `{% block userlinks %}`. يظهر "شاشة البيع" لمن يملك `sales.add_sale`، و"الكميات المتوفرة" لمن يملك `inventory.view_stockmovement`.
  - `config/settings.py:67-68`: `'DIRS': [BASE_DIR / 'templates']`. هذا لازم لأن `django.contrib.admin` يسبق تطبيقاتنا في `INSTALLED_APPS`، فنسخة القالب داخل أي تطبيق لن تُقرأ أبدًا.
- **الاختبار:** `Fix02HeaderTests` (3).
- **النتيجة:** ✅

### البند 3: روابط الفاتورة في الاتجاهين

- **التغيير:**
  - `sales/models.py:53-55`: `Sale.get_absolute_url()` ← `sales:detail`.
  - `sales/admin.py:47-61`: عمود "الفاتورة" (عرض · A4 · 80mm) في القائمة، يُضاف في `get_list_display` لمن يملك `sales.view_sale` فقط، لأن صفحات `sales/` تتطلبها تحديدًا.
  - `sales/admin.py:38`: `change_form_template`. والقالب الجديد `sales/templates/admin/sales/sale/change_form.html` فيه أزرار "عرض الفاتورة" و"طباعة A4" و"طباعة إيصال 80mm" في `object-tools`.
  - `sales/admin.py:40`: `view_on_site = False`، لأن `get_absolute_url` كان سيضيف زر Django "عرض على الموقع" مكررًا.
  - `sales/views.py:351-355`: `_admin_url(user, pk)` مشتركة بين صفحة الفاتورة وصفحتي الطباعة (`:372`).
  - `sales/templates/sales/detail.html:14`: العنوان صار "رجوع إلى الفاتورة في لوحة الإدارة"، بدل "(تعديل / إلغاء)" الذي لم يعد صحيحًا بعد البند 6.
  - `print_a4.html:13-14` و`print_receipt.html:13-14`: "رجوع إلى الفاتورة"، و"رجوع إلى الفاتورة في لوحة الإدارة" لمن يملك عرضها.
- **الاختبار:** `Fix03SaleLinksTests` (6). وصار `core/tests_url_audit.py: test_finding_admin_sale_page_links_to_print` ينجح.
- **النتيجة:** ✅

### البند 4: الصفحات المسدودة

- **التغيير:**
  - `inventory/templates/inventory/stock_print.html:21-26`: "إغلاق" (`window.close()`) و"رجوع إلى الكميات المتوفرة" مع نفس الفلاتر، داخل `.no-print` المخفي بـ `@media print` في نفس الملف.
  - صفحتا طباعة الفاتورة أخذتا "رجوع" في البند 3 بجانب "إغلاق" الموجود، داخل `.print-toolbar.no-print`.
  - `sales/static/sales/print.css:9-10`: لون الروابط في الشريط.
- **الاختبار:** `Fix04PrintPagesTests` (2).
- **النتيجة:** ✅. والزاحف: صفر طرق مسدودة. صار "المسدود" يعني "لا **مسار** بالنقر إلى صفحة رئيسية"، بعد أن كان "لا رابط مباشر إليها"، انظر البند 15.

## المرحلة 2

### البند 5: مسار واحد لإنشاء الفاتورة

- **التحقق الإلزامي:** في أول الملف.
- **التغيير:**
  - `sales/admin.py:42-45`: `SaleAdmin.has_add_permission` ← `False`، فاختفى زر "أضف فاتورة بيع".
  - يبقى زر "فاتورة جديدة (شاشة البيع)"، وهو مشروط أصلًا بـ `perms.sales.add_sale` (`sales/templates/admin/sales/sale/change_list.html:4-6`).
  - **الدفعات بلا شاشة مخصّصة،** فبقيت إضافتها من الأدمن.
- **الاختبار:** `Fix05SingleSaleEntryTests` (4).
- **اختبارات قائمة عُدِّلت** لأنها كانت تختبر الطريق المُغلق. كل منها نُقل إلى الطريق الجديد بنفس التوقعات، ولم يُحذف أي منها:

  | الاختبار | ماذا يحمي | التعديل |
  |---|---|---|
  | `sales/tests.py: SaleAdminTests`: `test_admin_add_cash_sale…`، `test_admin_overselling…`، `test_admin_credit_sale_without_customer…` | الإنشاء: المخزون، والإجمالي، والمُنشئ، وتحذير البيع فوق الرصيد، ورفض بيع الحساب بلا زبون | نفس البيانات والتوقعات عبر `sales:new`، ويضاف `test_admin_add_form_is_closed` |
  | `sales/tests.py: AdminHardeningTests.test_sale_form_icons` | أيقونات نموذج إضافة الفاتورة | النموذج لم يعد موجودًا، فصار `test_sale_add_form_is_closed_and_list_offers_pos_only` |
  | `AdminHardeningTests.test_add_sale_redirects_to_its_change_page` و`test_save_and_add_another…` | `response_add` للمستندات | على سند التنزيل، وهو يرث نفس السلوك |
  | `core/tests.py: test_admin_create_and_edit_sale_logs_once…` | تسجيل الإنشاء والتعديل مع البنود | على سند التنزيل، وهو يبقى قابلًا للتعديل |
  | `sales/tests_pos.py: test_audit_log_has_same_shape_as_admin` | سجل الشاشة بشكل سجل الأدمن | يقارَن بما يبنيه `AuditAdminMixin` بإعدادات `SaleAdmin.audit_items_attr`، ويُتحقق أن صفحة الفاتورة في الأدمن تعرضه |

- **النتيجة:** ✅ بعد التعديلات أعلاه، بلا فشل جديد.

### البند 6: الفاتورة والدفعة للقراءة فقط بعد الحفظ

- **التغيير:**
  - `core/admin_mixins.py:217-226`: `read_only_after_save` في `CancellableAdminMixin`. إذا كان `True`، فـ `has_change_permission(request, obj)` يُرجع `False` لأي مستند محفوظ. أما `has_view_permission` فلم يُلمس، فالرقم في القائمة يفتح "عرض فاتورة بيع" أو "عرض دفعة" بلا زر حفظ، و POST يُرجع 403.
  - `core/admin_mixins.py:338-343`: `LockedAfterSaveInlineMixin`، وبنود الفاتورة المحفوظة للقراءة فقط.
  - `sales/admin.py:36` و`:68`: `read_only_after_save = True` للفاتورة والدفعة. و`SaleItemInline` يستعمل الـ mixin الجديد.
  - **الإلغاء:** زره يُحسب في `change_view` من `has_cancel_permission` (`core/admin_mixins.py`، الصلاحية `<app>.cancel_<model>`) لا من صلاحية التعديل، و`cancel_view` يفحصها بنفسه. فبقي يظهر ويعمل لمن يملكها فقط.
  - السندات والتحويلات لم تتغيّر، فهي قابلة للتعديل كما كانت.
- **الاختبار:** `Fix06ReadOnlyAfterSaveTests` (6)، ومنها "الإلغاء ما زال يظهر ويعمل" و"يُرفض لمن لا يملك `cancel_sale`".
- **اختبار قائم عُدِّل:** `core/tests.py: test_payment_amount_change_logged_with_both_values` صار `test_saved_payment_cannot_be_edited_and_nothing_is_logged`، فالتعديل يُرفض بـ 403 ولا يُسجَّل شيء. تسجيل تعديل الحقول بالقيمتين يبقى مغطّى باختباري الزبون والصنف في نفس الصنف.
- **النتيجة:** ✅

### البند 7: روابط حقول القراءة التي تؤدي إلى 403

- **ما طُبّق:** الحل العامل من `problems.md` (1.2، "البديل في الكود")، معمّمًا. لم يُطبَّق أي من الحلّين اللذين ثبت أنهما لا يعملان: تعديل `AdminReadonlyField` في `render_change_form`، وتخزين `request` على الـ ModelAdmin.
- **التغيير:**
  - `core/admin_mixins.py:144-197`: `PlainReadonlyRelationsMixin`. ينشئ في `__init__` دالة عرض نصية `<fk>_as_text` لكل مفتاح أجنبي، مرة واحدة لكل ModelAdmin. وفي `get_fields`/`get_readonly_fields` يستبدل اسم الحقل بها فقط حين يكون النموذج كله للقراءة **و** المشاهد لا يملك عرض الكائن المرتبط. النموذج القابل للتعديل لا يُمسّ. لا يُخزَّن الطلب على أي كائن.
  - طُبّق على: `DocumentAdmin` (`inventory/admin.py:85`، فيشمل السند والتحويل والفاتورة)، و`StockMovementAdmin` (`:32`)، والبنود (`:107`، `:123`، و`sales/admin.py:13`)، و`PaymentAdmin` (`sales/admin.py:65`)، و`AuditLogAdmin` (`core/admin.py:15`).
  - **عمود "المستند"** (`inventory/admin.py:61-73`): يُبنى لكل طلب كدالة داخل `get_list_display`. يكون رابطًا فقط إذا `has_view_or_change_permission` على المستند، وإلا نصًا. حُذف `document_for_viewer` والاستثناء الخاص بمشاهد المخزن، لأن القاعدة العامة تشملهما، واختبارات مشاهد المخزن نجحت بلا تعديل.
- **الاختبار:**
  - `Fix07ReadonlyLinksTests` (5): الكاشير في الفاتورة، وأمين المخزن في سند ملغى وفي حركة مخزون. المدير ما زال يرى الروابط، والنموذج القابل للتعديل يبقى حقولًا، وعمود المستند.
  - حارس الزاحف `test_guard_no_forbidden_links`.
- **النتيجة:** ✅. وتحقّقت أن الحارس **يفشل** حين يُعطَّل الـ mixin: أظهر الروابط الخمسة نفسها التي وجدها الفحص الأول، ثم أُعيد الملف.

### البند 8: اتساق التحويل بعد الحفظ

- **الاختيار:** **الدفعة تتبع الفاتورة والسند.** بعد "حفظ" يبقى الموظف في صفحة المستند.
- **لماذا:** الدفعة صارت للقراءة بعد الحفظ (البند 6)، فصفحتها بعد الحفظ تأكيد لما أُدخل. يرى الموظف المبلغ والزبون فورًا، ويُلغي إن أخطأ. العودة للقائمة تخفي ذلك. واتجاه "الكل يعود للقائمة" كان سيكسر سلوكًا قائمًا ومختبرًا للسندات، وفيه تحذيرات المخزون تظهر في صفحة المستند.
- **التغيير:**
  - `core/admin_mixins.py:237-247`: `response_add` نُقلت من `DocumentAdmin` إلى `CancellableAdminMixin` المشترك. وحُذفت من `inventory/admin.py` مع استيراديها اللذين لم يعودا مستعملين.
  - إضافة واحدة: من لا يملك عرض المستند بعد حفظه يأخذ سلوك Django الافتراضي بدل 403.
  - "حفظ وإضافة آخر" و"حفظ ومتابعة التعديل" والنوافذ المنبثقة بلا تغيير.
- **الاختبار:** `Fix08RedirectAfterSaveTests` (4).
- **النتيجة:** ✅

### البند 9: التحويل بعد الدخول

- **التغيير:** `inventory/views.py:135-155`، في `admin_login` الموجود، ولا صفحة دخول جديدة. إذا كان `next` فارغًا، أو `/admin/` (Django يضعه في النموذج دائمًا)، أو `/`، أو رابطًا غير آمن، يُحوَّل المستخدم إلى `home_url_for(user)` من البند 1. أما `next` الداخلي الحقيقي فيُترك لـ `LoginView` كما هو. حلّ هذا محل الحالة الخاصة بمشاهد المخزن، وسلوك مشاهد المخزن نفسه لم يتغيّر، واختباراته في `inventory/tests_warehouse_viewer.py` نجحت بلا تعديل.
- **الاختبار:** `Fix09LoginRedirectTests` (4)، ومنها `test_real_browser_flow_uses_hidden_next` الذي يرسل `next=/admin/` كما في المتصفح.
- **النتيجة:** ✅. الكاشير بعد الدخول في `/sales/new/` (`docs/nav-audit/redirect_flows.md`).

## المرحلة 3

### البند 10: الكود التشخيصي

- **التغيير:** حُذف كتلة `?json=1` (14 سطرًا) من `sale_detail` في `sales/views.py`، ومعها متغيّر `user` الذي بقي بلا حاجة.
- **البحث في المشروع:** بحثت عن `TEMP|FIXME|XXX|HACK|breakpoint(|pdb|print(|console.log|debugger|json=1|DEBUG_` في `*.py` و`*.html` و`*.js`، خارج `venv` والـ migrations. النتيجة الوحيدة الأخرى هي `print()` في `review_seed.py` (الأسطر 44 و92 و95 و168). هذا سكربت تعبئة بيانات للمراجعة، والطباعة هي ناتجه في سطر الأوامر، فليس كودًا تشخيصيًا وبقي.
- **ملاحظة خارج البنود:** `DEBUG = True` و`SECRET_KEY` مكتوبان في `config/settings.py`، وهما إعدادات تطوير لم تُلمس.
- **الاختبار:** `Fix10NoDebugCodeTests`. وصار `test_finding_debug_json_dump_in_sale_detail` ينجح.
- **النتيجة:** ✅

### البند 11: حذف الزبون

- **التغيير (`catalog/admin.py:62-99`):**
  - `delete_blockers(customer)` تُرجع أسباب المنع: رصيد افتتاحي غير صفري (موجب أو سالب)، أو فواتير، أو دفعات.
  - `has_delete_permission(request, obj)` تمنع حذف زبون فيه أي سبب منها.
  - **الحذف الجماعي:** إجراء `delete_selected` في Django لا يمر بالفحص لكل زبون، فـ `get_deleted_objects` تضيف الممنوعين إلى "المحميّة" مع السبب، فيرفض Django التنفيذ كله، ولا حذف جزئي. وأزالت من `perms_needed` اسم "زبون" الذي كان Django يضيفه، وإلا قالت الصفحة "ليس لحسابك صلاحية" بدل السبب الحقيقي.
  - `delete_queryset`: حزام أمان أخير، `PermissionDenied`.
  - **`on_delete=PROTECT`:** موجود أصلًا في `Sale.customer` (`sales/models.py:30`) و`Payment.customer` (`:93`)، ويثبته اختبار.
- **الاختبار:** `Fix11CustomerDeleteTests` (6). وصار `test_finding_customer_with_balance_can_be_deleted` ينجح.
- **النتيجة:** ✅

### البند 12: تسجيل الحذف

- **التغيير:**
  - `core/models.py:43`: `AuditLog.Action.DELETE = 'delete', 'حذف'`. والـ migration الجديدة `core/migrations/0002_alter_auditlog_action.py` أُنشئت بـ `makemigrations` فقط، ولم تُعدَّل أي migration قديمة.
  - `core/audit.py:65-71`: `deletion(obj, items_attr)`، نسخة بكل الحقول (حتى `created_at`) بعناوينها، والبنود.
  - `core/audit.py:122-128`: عرض ملخص الحذف في القوائم: "حُذف — الاسم: …؛ الهاتف: …".
  - `core/admin_mixins.py:49-63`: `AuditAdminMixin.delete_model` و`delete_queryset`. السجل يُكتب **قبل** الحذف، داخل `transaction.atomic()` واحدة مع الحذف. ويحفظ الموديل (`content_type`)، والمعرّف (`object_id`)، و`__str__` (`object_repr`)، والمستخدم، والنسخة (`changes['deleted']`).
  - يشمل الأصناف والزبائن. المستندات لا تُحذف أصلًا.
- **الاختبار:** `Fix12DeleteAuditTests` (5)، ومنها `test_log_rolled_back_if_delete_fails`: إذا فشل الحذف لا يبقى سجل.
- **النتيجة:** ✅

### البند 13: صلاحية أمين المخزن

- **الوضع في الكود:** لا مجموعة لأمين المخزن في أي migration أو أمر إداري. الـ migration (`inventory/migrations/0005`) تنشئ `warehouse_viewer` وحدها. وأمر `seed` (للتطوير فقط، `core/seeders/auth.py`) ينشئ `warehouse_viewer` و"بائع". فبحسب التعليمات هذه **خطوة يدوية**، ولم يُكتب كود.
- **الخطوة اليدوية:** من لوحة الإدارة ← المجموعات ← مجموعة أمين المخزن، أو أنشئ "أمين مخزن" إن لم توجد، ثم أضف إلى "الصلاحيات المختارة": **"البيانات الأساسية | صنف | Can view صنف"** (`catalog.view_product`)، واحفظ. أو من الطرفية:
  ```python
  # python manage.py shell
  from django.contrib.auth.models import Group, Permission
  group = Group.objects.get(name='أمين مخزن')   # اسم مجموعتك الفعلي
  group.permissions.add(Permission.objects.get(content_type__app_label='catalog', codename='view_product'))
  ```
- **الاختبار:** `core/tests_url_audit.py: test_finding_keeper_cannot_pick_products_in_receipt` عُدِّل ليبني الدور كما في القرار (مجموعة فيها `catalog.view_product`)، مع تعليق يشرح ذلك، وصار ينجح: بحث الصنف في السند يُرجع 200.
- **النتيجة:** ✅ في الاختبار، ويبقى تطبيق الخطوة على القاعدة الحقيقية.

### البند 14: اختبار فواتير الفروع الأخرى

- **التغيير:** `core/tests_url_audit.py: test_finding_cross_branch_invoice_access` يتوقع الآن **200**، مع تعليق يشرح القرار 6: الكاشير غير مقيّد بفرع، و`pos_branch_id` في الجلسة "آخر فرع اختاره" لا قيد. ويشير التعليق إلى الإصلاح المقترح في `docs/audit/REPORT.md` (ح1) إن تغيّر القرار. لم يتغيّر شيء في الكود.
- **النتيجة:** ✅

## المرحلة 4

### البند 15: الزاحف حارسًا

- **التغيير (`core/tests_nav_audit.py`):**
  - **الزحف مرة واحدة:** في `NavCrawlTests.setUpTestData`، ويكتب التقارير الوصفية كما كانت. وتُحفظ نتيجته في `_CRAWL` على مستوى الوحدة، لأن Django ينسخ كل ما يُسند في `setUpTestData` لكل اختبار، والتقرير كبير.
  - `ORPHAN_EXCEPTIONS` (السطر 389): قائمة صريحة، كل عنصر نمط مع سببه. فيها: التحويلات التوافقية، وما ليس صفحة (JSON و JS و catch-all و`view_on_site`)، و`password_change_done`، و8 صفحات إضافة أو حذف ممنوعة على الجميع.
  - **الحراس:**

    | الحارس | يفشل عند |
    |---|---|
    | `test_guard_no_dead_links` | رابط ظاهر → 404 أو 5xx، أو تحويل مستخدم مسجّل لصفحة الدخول |
    | `test_guard_no_forbidden_links` | رابط ظاهر → 403 لنفس الدور |
    | `test_guard_no_unexplained_orphans` | نمط في `get_resolver()` لم يُفتح بالنقر، ولم يظهر رابطه، وليس في الاستثناءات |
    | `test_guard_forbidden_exceptions_are_really_forbidden` | استثناء "ممنوعة على الجميع" صار يُفتح، حتى للـ superuser. إذا صار يُفتح فهو يتيم فعلًا، لا مستثنى |

  - `test_crawl` يبقى للجزء الوصفي: لا تغيير في البيانات، وتغطية كل الأنماط.
  - **تحسينان في التحليل:**
    - "الطريق المسدود" صار بحثًا عكسيًا في رسم الروابط: هل من مسار بالنقر إلى `admin:index` أو `sales:new` أو `inventory:stock`؟ كان قبلها يشترط رابطًا مباشرًا إليها.
    - إصلاح خطأ وجده الحارس نفسه: نمط الجذر `''` كان يُعامل كقيمة فارغة، فلا يُحسب الوصول إليه.
- **التحقق أن الحراس تعمل:** أُعيدت كل مشكلة مؤقتًا، ثم استُرجعت الملفات وتُحقق ألا أثر للتجربة:

  | المشكلة المُعادة | الحارس الذي فشل | ما أظهره |
  |---|---|---|
  | تعطيل `PlainReadonlyRelationsMixin` | `test_guard_no_forbidden_links` | 5 روابط 403 للكاشير وأمين المخزن |
  | `site_url = '/nowhere/'` | `test_guard_no_dead_links` | `/nowhere/ → 404` من "عرض الموقع" |
  | حذف روابط الفاتورة من نموذجها وقائمتها في الأدمن | `test_guard_no_unexplained_orphans` | `sales:detail` و`print_a4` و`print_receipt` |

- **النتيجة:** ✅ الحراس الأربعة تنجح على الكود الحالي.

### تعديلات مصاحبة في `core/tests_url_audit.py`

- **`sales_sale_add` في `NEVER`:** الإنشاء من الأدمن ممنوع على الجميع عمدًا (البند 5).
- **قاعدة البند 11 في `should_allow`:** زبون المصفوفة له دفعة، فـ 403 على حذفه متوقَّع.
- **تصنيف الجذر `''`:** صار "يدوي" في الجرد.

بعدها: صفر خلايا معلَّمة في `permission_matrix.md`.

---

## قاعدة عامة: ما الذي تغيّر في الواجهة لكل دور

| الدور | قبل | بعد |
|---|---|---|
| كاشير | الدخول ← لوحة الإدارة. "عرض الموقع" ← 404. اسم الفرع أو الزبون في الفاتورة ← 403. لا طريق لإعادة طباعة فاتورة قديمة. زرّان لإنشاء فاتورة | الدخول و`/` ← شاشة البيع. "شاشة البيع" في رأس الأدمن. الفرع والزبون نص. "الفاتورة: عرض · A4 · 80mm" في القائمة وفي صفحة الفاتورة. زر إنشاء واحد |
| أمين مخزن | "عرض الموقع" ← 404. الفرع والصنف في السند الملغى وفي الحركة ← 403. رقم الفاتورة في الحركات ← 403. طباعة التقرير بلا رجوع | "الكميات المتوفرة" في الرأس. نصوص بلا روابط ممنوعة. "رجوع" و"إغلاق" في الطباعة. **ويحتاج الخطوة اليدوية في البند 13** لبحث الصنف |
| مدير / superuser | رقم الفاتورة ← نموذج تعديل. الدفعة بعد الحفظ ← القائمة. زبون عليه دين يُحذف بلا أثر | رقم الفاتورة أو الدفعة ← صفحة عرض، والتصحيح بالإلغاء. الدفعة بعد الحفظ ← صفحتها. الزبون ذو الأثر المالي لا يُحذف. كل حذف يُسجَّل |

## المعلّق عمدًا (خارج البنود)

- **ت2 من `docs/audit/REPORT.md`:** روابط `api/` تُرجع HTML عند 403 وتحويلًا عند انتهاء الجلسة. واجهة شاشة البيع تتدارك ذلك (`pos.js: readJSON`). اختباره `test_finding_api_denials_are_not_json` هو الفشل الوحيد الباقي، وسينجح حين يُطبَّق الإصلاح المقترح هناك.
- **زر "حفظ ومتابعة التعديل" في نموذج إضافة الدفعة:** يبقى ظاهرًا كما كان، ويؤدي إلى صفحة الدفعة **للعرض** (البند 6). سلوك Django الافتراضي، ولم يُلمس.
- **تحسينات `docs/audit/REPORT.md` الأخرى** (ت1 وت3–ت8) و**م6** (`pos_permission` لا يشترط staff): لم تُطلب.

## ملاحظات

- **تعديلات سابقة غير مُودَعة:** كانت موجودة في `inventory/tests.py` و`inventory/urls.py` و`review_seed.py`، وجزء من `inventory/views.py` و`sales/views.py`، وبقيت كما هي، فتظهر في `git diff --stat`. ويُستثنى منها كتلة `?json=1` في `sales/views.py`، فقد كانت من تلك التعديلات وحُذفت في البند 10.
- **`docs/nav-audit/crawl.json`:** أُضيف إلى `.gitignore`.
- **لا commit.**

---

## الملحق أ: `python manage.py test core.tests_nav_audit core.tests_url_audit -v 2` (الملخص)

```
NavCrawlTests:       test_crawl، و4 حراس — كلها ok
NavFlowTests:        test_redirect_flows — ok
NavScreenshotTests:  test_screens — ok (Edge عبر Playwright، على قاعدة الاختبار)
UrlMatrixTests:      test_matrix — ok (صفر خلايا معلَّمة)
AuditGuardTests:     10 — كلها ok
AuditFindingTests:   6؛ ينجح 5، ويفشل test_finding_api_denials_are_not_json (ت2، خارج البنود، 4 حالات فرعية)
Ran 24 tests — FAILED (failures=4)
```

## الملحق ب: `python manage.py test` (الناتج كاملًا)

