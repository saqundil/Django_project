# الوضوح في لوحة الإدارة

المصدر: قراءة الكود (الملف:السطر)، وسكربت فحص يقرأ `admin.site._registry` و`_meta` لكل موديل، واختبارات `core/tests_url_audit.py`.

الرموز: ✅ سليم · ⚠️ يحتاج تحسينًا · ❌ مشكلة (مفصّلة في `REPORT.md`).

---

## أ) الأسماء العربية

### أسماء التطبيقات (`apps.py`)

| التطبيق | `verbose_name` | الموضع |
|---|---|---|
| core | ✅ النظام | `core/apps.py:7` |
| catalog | ✅ البيانات الأساسية | `catalog/apps.py:7` |
| inventory | ✅ المخزون | `inventory/apps.py:6` |
| sales | ✅ المبيعات والحسابات | `sales/apps.py:6` |
| auth (من Django) | ✅ يظهر بالعربية من ترجمة Django نفسها (`LANGUAGE_CODE = 'ar'`، `config/settings.py:123`) | — |

### الموديلات المسجّلة

| الموديل | `verbose_name` / `_plural` | الحقول الظاهرة بلا اسم عربي | `__str__` (مثال) |
|---|---|---|---|
| core.AuditLog | ✅ سجل تعديل / سجل التعديلات | لا شيء | ✅ `إنشاء - فاتورة #5` (`core/models.py:59-60`) |
| catalog.Branch | ✅ فرع / الفروع | لا شيء | ✅ اسم الفرع |
| catalog.Product | ✅ صنف / الأصناف | لا شيء | ✅ اسم الصنف |
| catalog.Customer | ✅ زبون / الزبائن | لا شيء | ✅ اسم الزبون |
| inventory.StockMovement | ✅ حركة مخزون / حركات المخزون | لا شيء ظاهر (`source` اسمه إنجليزي `inventory/models.py:37` لكنه GenericForeignKey لا يُعرض) | ✅ `بيع \| خشب زان \| -1.000` |
| inventory.Receipt | ✅ سند تنزيل / سندات التنزيل | لا شيء | ✅ `سند تنزيل #3 - فرع أول` |
| inventory.Transfer | ✅ تحويل / التحويلات بين الفروع | لا شيء | ✅ `تحويل #1: فرع أول ← فرع ثانٍ` |
| sales.Sale | ✅ فاتورة بيع / فواتير البيع | لا شيء | ✅ `فاتورة #5` |
| sales.Payment | ✅ دفعة / الدفعات | لا شيء | ⚠️ `دفعة #3 - أبو سالم - 5.000`: المبلغ يُطبع كـ Decimal خام بلا فاصل آلاف (`sales/models.py:102-103`) |

البنود غير المسجّلة (`ReceiptItem`، `TransferItem`، `SaleItem`) لها أسماء عربية (بند / البنود). الحقل الوحيد بلا اسم عربي فيها هو مفتاح المستند الأب (`receipt`، `transfer`، `sale`)، وهو مخفي في الـ inline. أما `PosSubmission` فغير مسجّل في الأدمن، وحقلاه `sale` و`created_at` بلا اسم عربي (`sales/models.py:110-111`). لا شيء من هذا يظهر للمستخدم.

### الصلاحيات في صفحة المستخدم

| الصلاحية | الاسم | الحكم |
|---|---|---|
| الصلاحيات الخاصة: `cancel_sale`، `cancel_payment`، `cancel_receipt`، `cancel_transfer`، `export_stock_report` | يمكنه إلغاء فاتورة البيع / … / يمكنه طباعة وتصدير تقرير المخزون | ✅ عربية مفهومة (`sales/models.py:47,100`، `inventory/models.py:46,73,109`) |
| الصلاحيات الافتراضية (add/change/delete/view) لكل موديل | تظهر هكذا: `Can add فاتورة بيع`، `Can view حركة مخزون` | ⚠️ خليط إنجليزي/عربي: Django يخزّن الاسم في قاعدة البيانات بالصيغة الإنجليزية `"Can %s %s"` (`django/contrib/auth/management/__init__.py:35`) ولا يترجمه. الإصلاح في `REPORT.md` (تحسين 1) |

---

## ب) سهولة الاستخدام لكل ModelAdmin

لم يُعرّف أي ModelAdmin الخيارات `ordering` أو `actions` أو `inlines` إلا حيث يُذكر في الجدول. الترتيب يأتي من `Meta.ordering` لكل موديل، وهو مناسب في كل الموديلات (الأحدث أولًا للمستندات، وبالاسم للبيانات الأساسية).

| ModelAdmin (الموضع) | list_display | search_fields | list_filter | date_hierarchy | readonly_fields | inlines | autocomplete_fields | حذف؟ | إضافة/تعديل؟ |
|---|---|---|---|---|---|---|---|---|---|
| AuditLogAdmin (`core/admin.py:14`) | created_at, user, action, document, summary | object_repr | action, user, content_type, created_at | ✅ created_at | كل الحقول | — | — | ✅ ممنوع (`:45`) | ✅ ممنوع (`:39-43`) |
| BranchAdmin (`catalog/admin.py:14`) | name, kind, is_active | ⚠️ لا يوجد (الجدول صغير، مقبول) | kind, is_active | — | — | — | — | ⚠️ مسموح (PROTECT يمنعه عمليًا إن كانت للفرع حركات) | مسموح |
| ProductAdmin (`catalog/admin.py:21`) | name, category, unit, default_price, is_active | ✅ بحث عربي موحَّد | category, is_active | — | (audit_history) | — | — | ⚠️ مسموح للصنف بلا حركات، ولا يُسجَّل الحذف | مسموح؛ `list_editable = default_price` (`:25`) |
| CustomerAdmin (`catalog/admin.py:55`) | name, phone, current_balance, is_active | ✅ الاسم والهاتف | is_active | — | ✅ current_balance, statement، و opening_balance بعد الإنشاء (`:62-67`) | — | — | ❌ مسموح، حتى لزبون عليه رصيد افتتاحي، ولا يُسجَّل الحذف (حرجة 2) | مسموح |
| StockMovementAdmin (`inventory/admin.py:35`) | date, branch, product, kind, qty, document, note | ✅ product__name, note | branch, kind, date | ✅ date | (كل شيء عبر has_change=False) | — | — | ✅ ممنوع (`:83`) | ✅ ممنوع (`:77-81`) |
| ReceiptAdmin (`inventory/admin.py:129`) | number, date, branch, source_note, status, created_by | ⚠️ لا يوجد (لا بحث بالمصدر/رقم البوليصة) | status, branch, date | ⚠️ لا يوجد | — | ReceiptItemInline | product (في الـ inline) | ✅ ممنوع (`:117`) | مسموح؛ الملغى للعرض فقط |
| TransferAdmin (`inventory/admin.py:144`) | number, date, from, to, note, status, created_by | ⚠️ لا يوجد | status, from_branch, to_branch, date | ⚠️ لا يوجد | — | TransferItemInline | product | ✅ ممنوع | مسموح؛ الملغى للعرض فقط |
| SaleAdmin (`sales/admin.py:20`) | number, date, branch, kind, customer, total, paid_at_sale, status, created_by | ✅ customer__name, note | status, kind, branch, date | ⚠️ لا يوجد | total فقط (`:25`) | SaleItemInline | customer، و product في الـ inline | ✅ ممنوع | ⚠️ الخصم والمدفوع والبنود والفرع قابلة للتعديل بعد الحفظ (متوسطة 5) |
| PaymentAdmin (`sales/admin.py:34`) | number, date, customer, branch, amount, method, status, created_by | ✅ customer__name, note | status, method, branch, date | ⚠️ لا يوجد | ⚠️ لا شيء: المبلغ قابل للتعديل بعد الحفظ | — | customer | ✅ ممنوع (`:48`) | ⚠️ مسموح |
| UserAdmin (`core/admin.py:63`) | افتراضي Django | افتراضي | افتراضي | — | — | + الفروع المسندة | — | مسموح (طبيعي) | مسموح |

ملاحظات عامة:
- ✅ لا توجد قائمة تعرض `__str__` وحده.
- ✅ للموديلات الكبيرة (الفواتير والحركات والسندات) فلتر بالتاريخ والفرع في الشريط الجانبي.
- ⚠️ `date_hierarchy` (شريط التنقل بالسنة والشهر) موجود فقط في `AuditLog` و`StockMovement`، وغائب عن `Sale` و`Payment` و`Receipt` و`Transfer`.
- ⚠️ لا `list_select_related` في قوائم المستندات، وكل صف يجلب الفرع والزبون و`created_by` باستعلامات منفصلة. هذا ليس مشكلة وضوح، لكنه سيبطئ القوائم مع كبر البيانات.
- ✅ إجراء `delete_selected` يختفي تلقائيًا حيث `has_delete_permission` يُرجع `False`، فلا حذف جماعي للمستندات. لكنه موجود للفروع والأصناف والزبائن.
- ✅ `AuditLog` و`StockMovement` للعرض فقط: الإضافة والحذف 403 حتى للـ superuser، وصفحة التفاصيل بلا زر حفظ. أثبت ذلك الاختبار `test_readonly_models_cannot_be_added_or_deleted` وصفوف المصفوفة 17 و19 و48 و50.

---

## ج) الوصول من الواجهة (لا صفحات يتيمة)

| الرابط | من أين يصل المستخدم بالنقر | يظهر لمن | الحكم |
|---|---|---|---|
| `sales:new` | الصفحة الرئيسية للوحة (`index_with_pos.html:4-11`)، وزر في قائمة الفواتير (`admin/sales/sale/change_list.html:4-6`)، وشريط شاشة البيع (`sales/base.html:14`)، وزر "فاتورة جديدة بنفس الفرع" (`detail.html:10-12`) | `perms.sales.add_sale`، وهي نفس صلاحية الرابط | ✅ |
| `sales:detail` | فقط بالتحويل التلقائي بعد حفظ فاتورة من شاشة البيع (`sales/views.py:324`) | — | ❌ **يتيمة للفواتير القديمة**: لا رابط إليها من صفحة الفاتورة في الأدمن ولا من القائمة (متوسطة 3) |
| `sales:print_a4`، `sales:print_receipt` | فقط من صفحة `sales:detail` (`detail.html:8-9`) | من يفتح `detail`، أي `view_sale` | ❌ نفس السبب: لا طباعة لفاتورة قديمة إلا بكتابة الرابط يدويًا. أثبت ذلك `test_finding_admin_sale_page_links_to_print` |
| `sales:api_*` | يستدعيها `sales/static/sales/pos.js` فقط | — | ✅ ليست صفحات |
| `admin:*_cancel` | زر "إلغاء المستند" في `core/templates/admin/core/document_change_form.html:3-8` | فقط إن `has_cancel_permission` (`core/admin_mixins.py:179-180`) | ✅ الزر يفتح بـ GET صفحة تأكيد فيها سبب الإلغاء وتحذيرات المخزون ونموذج POST مع `{% csrf_token %}` (`cancel_confirmation.html:54`). أثبتت الاختبارات أن GET لا يغيّر شيئًا وأن الزر لا يظهر لمن لا يملك الصلاحية |
| `inventory:stock` | الصفحة الرئيسية للوحة (`index_with_pos.html:12-19`) | `perms.inventory.view_stockmovement`، وهي نفس صلاحية الرابط | ✅ |
| `inventory:stock_print`، `stock_export` | أزرار في صفحة الكميات (`stock.html:20-25`) | `perms.inventory.export_stock_report` | ✅ |
| لوحة الإدارة من شاشة البيع | `sales/base.html:15` | `user.is_staff` | ✅ |
| صفحة الفاتورة في الأدمن من شاشة البيع | `detail.html:13-15`، بعنوان "فتح في لوحة الإدارة (تعديل / إلغاء)" | من يملك `view_sale` أو `change_sale` (`sales/views.py:373`) | ⚠️ العنوان يعد بـ"تعديل / إلغاء" حتى لمن يملك العرض فقط، مثل الكاشير، فيجد الصفحة للقراءة وبلا زر إلغاء (متوسطة 6) |

الأزرار حسب الصلاحية: كل زر في القوالب محاط بنفس الصلاحية التي يفحصها الرابط، باستثناء عنوان الرابط المذكور في الصف الأخير.

ملاحظة عن الكاشير (من المصفوفة، الصفوف 68-72): صلاحية `sales.add_sale` تفتح له أيضًا `/admin/sales/sale/add/` (200). أي أنه يستطيع إنشاء فاتورة من نموذج الأدمن بدل شاشة البيع، فلا يمر بحماية الإرسال المزدوج (`PosSubmission`). هذا سلوك Django الطبيعي، لكن ربما لا يكون مقصودًا.

---

## د) الروابط الميتة

| الفحص | الطريقة | النتيجة |
|---|---|---|
| كل `{% url 'اسم' … %}` باسم ثابت في `*/templates/**/*.html` | `reverse()` لكل واحد بعدد وسائطه (`test_template_url_tags_resolve`) | ✅ كلها تعمل (16 وسمًا في 8 قوالب) |
| `{% url opts\|admin_urlname:'changelist' %}` (اسم ديناميكي، `cancel_confirmation.html:8`) | فُتحت صفحة الإلغاء فعليًا لكل مستند (`test_get_on_cancel_changes_nothing`) | ✅ |
| `href="/…"` أو `action="/…"` مكتوب يدويًا | `grep` على كل القوالب | ✅ لا يوجد. كل الروابط عبر `{% url %}` أو `{% static %}` |
| ملفات `{% static %}` | `sales/static/sales/`: pos.css، pos.js، print.css، print.js | ✅ موجودة |
| `reverse()`، `reverse_lazy()`، `redirect()` في بايثون | `test_python_reverse_and_redirect_names_resolve`، والأسماء الديناميكية (`admin:{app}_{model}_change`) فحصتها صفحات الأدمن | ✅ |
| كل صفحات الأدمن الرئيسية للـ superuser: الرئيسية، وصفحة كل تطبيق، و changelist و add و change لكل موديل | `test_superuser_admin_pages_render` مع `raise_request_exception=True` | ✅ كلها 200 بلا أخطاء قوالب |
| نمط `admin:login` | المصفوفة، الصف 3 | ⚠️ نمط ميت: `config/urls.py:14` يأخذ المسار `admin/login/` قبله، فلا يصل إليه طلب أبدًا. هذا مقصود (صفحة دخول مخصّصة) ولا ضرر منه، و`reverse('admin:login')` ما زال يُرجع نفس المسار |

---

## هـ) لقطات الشاشة (اختياري)

لم تُنفَّذ: لم يُستخدم متصفح في هذا الفحص. ما يراه كل دور مأخوذ من المصفوفة، ويُختصر هكذا:
- **الكاشير:** الصفحة الرئيسية فيها زر شاشة البيع، وتطبيق "المبيعات والحسابات" وفيه "فواتير البيع" (عرض وإضافة)، و"الزبائن" (إضافة فقط، والقائمة 403). لا يرى زر الإلغاء.
- **أمين المخزن:** زر "الكميات المتوفرة"، وتطبيق "المخزون" كاملًا مع زر الإلغاء والطباعة والتصدير. لكن بحث الصنف داخل سند التنزيل يرفضه (متوسطة 4).
- **superuser:** كل شيء، عدا إضافة سجل التدقيق وحركات المخزون، وحذف المستندات.
