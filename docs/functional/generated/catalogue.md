# كتالوج الوظائف

> مولَّد بـ `scripts/document_functions.py` من `docs/functional/functions.csv`. الأدلة مفحوصة آليًا (الملف موجود،
> والنص أو دالة الاختبار موجودة). **`tested` = كل اختبار مذكور في الدليل نجح في آخر تشغيل مسجّل**
> (`docs/testing/README.md`)؛ **`has_test` = له اختبار، لكن واحدًا منها على الأقل فشل أو لم يُشغَّل.**

| الحالة | العدد |
|---|---|
| `missing` | 10 |
| `implemented` | 3 |
| `has_test` | 0 |
| `tested` | 87 |
| `blocked` | 0 |
| المجموع | 100 |

## الفروع

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| BR-01 | إضافة فرع وتحديد نوعه (فرع/مستودع) وتعطيله | فرع جديد يظهر في القوائم؛ المعطّل لا يُعرض في نماذج الإدخال | `tested` | `catalog/models.py#class Branch`<br>`catalog/admin.py#class BranchAdmin`<br>`inventory/tests/test_active_choices.py::test_add_pages_hide_inactive_branches` |
| BR-02 | إسناد مستخدمين لفرع | الفروع المسندة تحدد ما يراه مشاهد المخزن وأرقام الرئيسية لمن لا يرى كل الفروع | `tested` | `core/admin.py#class AssignedBranchInline`<br>`core/tests/test_kpis.py::test_seller_sees_only_assigned_branch_and_no_receivables` |
| BR-03 | المستند القديم لفرع أصبح معطّلًا يبقى مفتوحًا للعرض | صفحة السند القديم تفتح بلا خطأ | `tested` | `inventory/tests/test_active_choices.py::test_old_document_with_now_inactive_branch_and_product_still_opens` |

## الأصناف

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| PRD-01 | إضافة صنف بالاسم والفئة ووحدة الرصيد والأبعاد والسعر الافتراضي وحد إعادة الطلب | صنف يظهر في البحث وشاشة البيع | `implemented` | `catalog/models.py#class Product`<br>`catalog/admin.py#class ProductAdmin` |
| PRD-02 | بحث عربي يتجاهل فروق الإملاء (أ/ا، ة/ه، ى/ي، التشكيل) | البحث عن "احمد" يجد "أحمد" | `tested` | `core/text.py#def normalize_arabic`<br>`core/tests/test_text.py::test_alef_forms`<br>`core/tests/test_text.py::test_product_changelist` |
| PRD-03 | تعديل السعر الافتراضي من القائمة مع تسجيله | سطر في سجل التعديلات بالسعر القديم والجديد | `tested` | `catalog/admin.py#list_editable`<br>`core/tests/test_cancel_and_audit.py::test_product_price_change_from_list_is_logged` |
| PRD-04 | إخفاء السعر وسجل التعديلات عن مشاهد المخزن | المشاهد لا يرى عمود السعر ولا صفحة التاريخ | `tested` | `catalog/admin.py#hidden_from_warehouse_viewer`<br>`inventory/tests/test_warehouse_viewer.py::test_price_and_audit_hidden_from_viewer` |
| PRD-05 | الصنف المعطّل لا يُعرض في بحث المستندات | بحث بنود السندات يعرض الفعّالة فقط | `tested` | `catalog/admin.py#ACTIVE_ONLY_AUTOCOMPLETE`<br>`inventory/tests/test_active_choices.py::test_product_search_hides_inactive_in_documents` |

## الزبائن

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| CUS-01 | إضافة زبون بالاسم والهاتف والرصيد الافتتاحي | زبون جديد؛ الرصيد الافتتاحي يُدخل عند الإضافة فقط | `tested` | `catalog/models.py#class Customer`<br>`catalog/tests/test_admin_and_phones.py::test_opening_balance_readonly_on_change` |
| CUS-02 | توحيد صيغة الهاتف ومنع تكراره | +962 79... و 079... رقم واحد؛ التكرار مرفوض برسالة تحت الحقل | `tested` | `catalog/models.py#def normalize_phone`<br>`catalog/tests/test_admin_and_phones.py::test_international_and_local_forms_are_duplicates`<br>`catalog/tests/test_admin_and_phones.py::test_database_constraint_rejects_duplicate_phone` |
| CUS-03 | رصيد الزبون المستحق | افتتاحي + فواتير الحساب النشطة − المدفوع عند البيع − الدفعات النشطة − مرتجعات الحساب النشطة | `tested` | `sales/services.py#def customer_balance`<br>`sales/tests/test_sales_and_accounts.py::test_balance_follows_rule` |
| CUS-04 | كشف حساب الزبون داخل صفحته | صفوف مرتبة بالتاريخ ثم وقت الإدخال مع رصيد تراكمي؛ الملغى يظهر بقيمة صفر | `tested` | `sales/services.py#def customer_statement`<br>`sales/tests/test_sales_and_accounts.py::test_statement_order_opening_row_and_final_balance` |
| CUS-05 | قائمة الزبائن مع الرصيد في استعلام واحد وقابلة للترتيب بالرصيد | عدد الاستعلامات لا يزيد مع عدد الزبائن | `tested` | `core/kpis.py#def customers_with_balance`<br>`catalog/tests/test_customer_list.py::test_query_count_does_not_grow_with_customers` |
| CUS-06 | منع حذف زبون له أثر مالي (رصيد افتتاحي أو فواتير أو دفعات) | الحذف مرفوض مع السبب؛ التعطيل هو البديل | `tested` | `catalog/admin.py#def delete_blockers`<br>`core/tests/test_fixes.py::test_blocked_customers_cannot_be_deleted_one_by_one` |
| CUS-07 | أمر توحيد الهواتف القديمة | قراءة فقط بلا --apply؛ يرفض كل شيء عند التعارض | `tested` | `core/management/commands/normalize_phones.py`<br>`core/tests/test_cancel_and_audit.py::test_apply_refuses_everything_on_conflict` |

## المبيعات

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| SAL-01 | شاشة البيع: إدخال فاتورة كاش أو على الحساب بفرع وبنود | فاتورة محفوظة وحركات مخزون سالبة وسجل إنشاء | `tested` | `sales/views.py#def new_sale`<br>`sales/tests/test_pos.py::test_save_creates_movements_created_by_and_audit` |
| SAL-02 | الخادم يحسب المجاميع ولا يثق بأرقام المتصفح | الإجمالي المرسل من المتصفح يُتجاهل | `tested` | `sales/services.py#def post_sale`<br>`sales/tests/test_pos.py::test_server_ignores_forged_totals` |
| SAL-03 | منع الفاتورة المكررة من نفس النموذج (ضغطتان أو إعادة إرسال) | فاتورة واحدة فقط لكل رمز نموذج | `tested` | `sales/models.py#class PosSubmission`<br>`sales/tests/test_pos.py::test_double_submit_creates_one_sale`<br>`sales/tests/test_pos_browser.py::test_repeated_f9_submits_once_and_creates_one_sale` |
| SAL-04 | قواعد المبالغ: الخصم ≤ مجموع البنود، والمدفوع عند البيع ≤ الإجمالي (للحساب فقط) | رسالة تحت الحقل المعني ولا يُحفظ شيء | `tested` | `sales/services.py#def validate_sale_amounts`<br>`sales/tests/test_amounts.py::test_discount_50_on_10_is_rejected_and_nothing_saved`<br>`sales/tests/test_amounts.py::test_credit_paid_500_on_10_is_rejected_and_balance_unchanged` |
| SAL-05 | قيود القاعدة على مبالغ الفاتورة والبند والدفعة | CheckConstraint يرفض القيم السالبة والكاش بمدفوع | `tested` | `sales/models.py#sale_cash_has_no_paid_at_sale`<br>`sales/tests/test_amounts.py::test_sale_constraints` |
| SAL-06 | منع البيع بأكثر من رصيد الفرع إلا بصلاحية allow_negative_stock | البائع يُرفض؛ المدير يُحفظ مع تحذير | `tested` | `inventory/services.py#def stock_shortages`<br>`sales/tests/test_negative_stock.py::test_seller_cannot_sell_more_than_branch_stock`<br>`sales/tests/test_negative_stock.py::test_permission_allows_with_warning` |
| SAL-07 | قفل سجل الفرع أثناء البيع (بيعان متزامنان) | البيع الثاني ينتظر ثم يُرفض إن نفد الرصيد | `tested` | `inventory/services.py#select_for_update`<br>`sales/tests/test_negative_stock.py::test_second_sale_waits_and_is_rejected` |
| SAL-08 | قاعدة تاريخ الفاتورة: لا مستقبل؛ البائع حتى 3 أيام للخلف؛ backdate_sale بلا حد | تاريخ خارج الحدود مرفوض برسالة | `tested` | `sales/forms.py#def sale_date_limits`<br>`sales/tests/test_sale_date.py::test_seller_4_days_back_rejected`<br>`sales/tests/test_sale_date.py::test_backdate_permission_has_no_limit` |
| SAL-09 | بيع الحساب يحتاج زبونًا؛ الكاش بلا مدفوع عند البيع | رسالة تحت الحقل | `tested` | `sales/models.py#def clean`<br>`sales/tests/test_sales_and_accounts.py::test_credit_sale_without_customer_fails_on_customer` |
| SAL-10 | اقتراح السعر: آخر سعر لنفس الزبون وإلا السعر الافتراضي | السعر المقترح في شاشة البيع | `tested` | `sales/services.py#def suggest_price`<br>`sales/tests/test_sales_and_accounts.py::test_suggest_price` |
| SAL-11 | بحث الأصناف مع المتوفر في الفرع المختار، والزبائن مع الرصيد | نتائج JSON حتى 15 نتيجة، الفعّالة فقط | `tested` | `sales/views.py#def api_products`<br>`sales/tests/test_pos.py::test_product_search_returns_available_for_selected_branch_and_skips_inactive`<br>`sales/tests/test_pos.py::test_customer_search_returns_balance_and_skips_inactive` |
| SAL-12 | إضافة زبون سريع من شاشة البيع | زبون جديد بصلاحية add_customer مع سجل تعديلات | `tested` | `sales/views.py#def api_add_customer`<br>`sales/tests/test_pos.py::test_normalizes_phone_and_logs` |
| SAL-13 | إغلاق إضافة الفاتورة من لوحة الإدارة | الطريق الوحيد للفاتورة هو شاشة البيع | `tested` | `sales/admin.py#def has_add_permission`<br>`core/tests/test_fixes.py::test_admin_add_is_closed_for_everyone` |
| SAL-14 | الفاتورة المحفوظة للقراءة فقط؛ التصحيح بالإلغاء ثم فاتورة جديدة | POST على صفحة التعديل مرفوض | `tested` | `core/admin_mixins.py#read_only_after_save`<br>`core/tests/test_fixes.py::test_post_to_change_is_forbidden` |
| SAL-15 | تذكّر آخر فرع في الجلسة لشاشة البيع | الفرع يبقى مختارًا للفاتورة التالية | `tested` | `sales/views.py#SESSION_BRANCH_KEY`<br>`sales/tests/test_pos.py::test_branch_remembered_in_session` |

## الطباعة

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| PRN-01 | طباعة الفاتورة A4 | صفحة طباعة ببيانات الشركة والبنود والمجاميع | `tested` | `sales/templates/sales/print_a4.html`<br>`sales/tests/test_pos.py::test_print_pages` |
| PRN-02 | إيصال حراري 80mm | صفحة بعرض 80mm (@page receipt)؛ تُطبع داخل iframe من نفس الموقع | `tested` | `sales/static/sales/print.css#@page receipt`<br>`sales/templates/sales/print_receipt.html`<br>`core/tests/test_dashboard.py::test_receipt_can_be_framed_by_same_origin_only` |
| PRN-03 | بيانات الشركة والشعار على المطبوعات | الاسم والهاتف والعنوان والرقم الضريبي ونص التذييل والشعار | `tested` | `core/models.py#class CompanySettings`<br>`core/tests/test_company_settings.py::test_all_fields_on_both_templates` |
| PRN-04 | طباعة المرتجع A4 و 80mm | صفحتا طباعة للمرتجع | `tested` | `sales/views.py#def print_return_a4`<br>`sales/tests/test_returns.py::test_print_a4_and_receipt` |
| PRN-05 | طباعة وتصدير CSV لتقرير الكميات | CSV بترميز utf-8 مع BOM لفتحه في Excel | `tested` | `inventory/views.py#def stock_export`<br>`inventory/tests/test_warehouse_viewer.py::test_csv_starts_with_utf8_bom_for_excel` |
| PRN-06 | وقت الفاتورة على المطبوع | غير موجود؛ المطبوع يعرض التاريخ فقط (docs/REMAINING.md البند 2) | `missing` | `docs/REMAINING.md` |

## المرتجعات

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| RET-01 | مرتجع جزئي أو كامل من فاتورة | البضاعة تعود لفرع الفاتورة بحركة sale_return | `tested` | `sales/services.py#def create_sale_return`<br>`sales/tests/test_returns.py::test_partial_cash_return_moves_stock_back_to_sale_branch` |
| RET-02 | قيمة المرتجع بعد حصة البند من خصم الفاتورة | مجموع المرتجعات لا يتجاوز إجمالي الفاتورة | `tested` | `sales/services.py#def _refund_value`<br>`sales/tests/test_returns.py::test_discount_is_shared_pro_rata`<br>`sales/tests/test_returns.py::test_full_return_never_exceeds_invoice_total` |
| RET-03 | لا إرجاع أكثر من المتبقي بعد المرتجعات السابقة | رسالة تحت البند | `tested` | `sales/services.py#def price_sale_return`<br>`sales/tests/test_returns.py::test_cannot_return_more_than_sold` |
| RET-04 | مرتجع الحساب يُنقص رصيد الزبون؛ مرتجع الكاش نقد يُعاد | الرصيد والكشف والرئيسية متسقة | `tested` | `sales/services.py#def credit_returns`<br>`sales/tests/test_returns.py::test_credit_return_reduces_customer_balance_everywhere`<br>`sales/tests/test_returns.py::test_cash_return_does_not_touch_customer_balance_and_reduces_drawer` |
| RET-05 | تحذير قبل الحفظ إن كان مرتجع الحساب أكبر من دين الزبون | تحذير بالرصيد الناتج؛ الحفظ بعد التأكيد | `tested` | `sales/views.py#confirm_overpay`<br>`sales/tests/test_returns.py::test_return_above_debt_shows_warning_and_saves_nothing` |
| RET-06 | إنشاء المرتجع للمدير فقط (add_salereturn) | المحاسب يرى والبائع لا يرى | `tested` | `core/roles.py#MANAGER_APPS`<br>`sales/tests/test_returns.py::test_only_manager_can_create` |
| RET-07 | الفاتورة التي لها مرتجع نشط لا تُلغى | رسالة تطلب إلغاء المرتجعات أولًا | `tested` | `sales/models.py#def cancel_blocker`<br>`sales/tests/test_returns.py::test_sale_with_active_return_cannot_be_cancelled` |

## الدفعات

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| PAY-01 | تسجيل دفعة زبون (نقد/شيك/تحويل) في فرع مستلم | الرصيد ينقص؛ الدفعة للقراءة فقط بعد الحفظ؛ لا حذف | `tested` | `sales/admin.py#class PaymentAdmin`<br>`sales/tests/test_sales_and_accounts.py::test_admin_add_payment_sets_creator_and_delete_is_forbidden` |
| PAY-02 | الزبون المعطّل يستطيع سداد دين قديم | الدفعة تُقبل | `tested` | `sales/admin.py#ActiveChoicesMixin`<br>`inventory/tests/test_active_choices.py::test_inactive_customer_can_still_pay` |
| PAY-03 | إلغاء الدفعة يعيد الرصيد | الرصيد يعود كما كان | `tested` | `core/services.py#def cancel_document`<br>`core/tests/test_cancel_and_audit.py::test_cancel_payment_restores_customer_balance` |

## المخزون

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| INV-01 | سند تنزيل بضاعة إلى فرع | حركات receipt موجبة؛ السند للقراءة فقط بعد الحفظ | `tested` | `inventory/services.py#def post_receipt`<br>`inventory/tests/test_receipts_transfers.py::test_post_receipt_creates_positive_movements_and_balances` |
| INV-02 | تحويل بين فرعين | حركتان لكل بند: transfer_out سالبة و transfer_in موجبة | `tested` | `inventory/services.py#def post_transfer`<br>`inventory/tests/test_receipts_transfers.py::test_post_transfer_creates_out_and_in_movements` |
| INV-03 | لا تحويل بأكثر من المتوفر في الفرع المرسل ولا إلى الفرع نفسه | رسالة باسم الصنف والفرع والمتوفر | `tested` | `inventory/services.py#def transfer_shortages`<br>`inventory/tests/test_transfer_availability.py::test_shortage_message_names_product_branch_and_available`<br>`inventory/tests/test_receipts_transfers.py::test_transfer_to_same_branch_fails_validation` |
| INV-04 | سند جرد / رصيد افتتاحي يسجّل الفرق وحده | حركة opening أو adjustment بقيمة الفرق؛ رصيد النظام والفرق يُحفظان في البند | `tested` | `inventory/services.py#def post_stock_count`<br>`inventory/tests/test_stock_count.py::test_count_with_shortage_records_negative_adjustment`<br>`inventory/tests/test_stock_count.py::test_saved_difference_does_not_change_later` |
| INV-05 | رصيد صنف في فرع = مجموع حركاته (حتى تاريخ) | الرصيد محسوب لا مخزّن | `tested` | `inventory/services.py#def stock_balance`<br>`inventory/tests/test_receipts_transfers.py::test_stock_balance_until_excludes_future_movements` |
| INV-06 | صفحة الكميات المتوفرة: صنف × فرع مع فلاتر | جدول أرصدة؛ GET فقط؛ صلاحية view_stockmovement | `tested` | `inventory/views.py#def stock_report`<br>`inventory/tests/test_receipts_transfers.py::test_staff_with_view_only` |
| INV-07 | قائمة حركات المخزون للقراءة فقط مع رابط المستند | لا إضافة ولا تعديل ولا حذف | `tested` | `inventory/admin.py#class StockMovementAdmin`<br>`inventory/tests/test_receipts_transfers.py::test_stock_movement_admin_has_no_add` |
| INV-08 | دور مشاهد المخزن مقيّد بفروعه المسندة | لا يرى فروعًا أخرى ولا مبيعات ولا زبائن | `tested` | `core/permissions.py#def filter_by_branch`<br>`inventory/tests/test_warehouse_viewer.py::test_movements_documents_and_transfers_limited_to_assigned_branches`<br>`inventory/tests/test_warehouse_viewer.py::test_viewer_gets_403_on_sales_customers_and_audit` |
| INV-09 | تنبيهات نافد وقارب النفاد في الرئيسية | الأصناف ≤ 0 أو ≤ حد إعادة الطلب | `tested` | `core/kpis.py#def stock_alerts`<br>`core/tests/test_kpis.py::test_stock_levels` |

## المستندات

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| DOC-01 | إلغاء مستند بسبب إلزامي بدل حذفه | الحالة cancelled، وتُسجَّل لكل حركة مخزون حركة عكسية بتاريخ الإلغاء (الحركة الأصلية تبقى)، ويُسجَّل الإلغاء مع عدد الحركات العكسية | `tested` | `core/services.py#def cancel_document`<br>`inventory/services.py#def reverse_movements`<br>`core/tests/test_cancel_and_audit.py::test_cancel_requires_reason`<br>`core/tests/test_cancel_and_audit.py::test_cancel_sale_reverses_stock_balance_and_statement`<br>`core/tests/test_cancel_reversal.py::test_original_movements_stay_unchanged` |
| DOC-02 | تحذير قبل الإلغاء إن صار رصيد سالبًا | صفحة التأكيد تعرض الرصيد المتوقع؛ الإلغاء لا يُمنع | `tested` | `core/services.py#def preview_cancel_stock_effect`<br>`core/tests/test_cancel_and_audit.py::test_confirmation_warns_when_sold_receipt_is_cancelled_and_cancel_still_works` |
| DOC-03 | صلاحية إلغاء منفصلة لكل نوع مستند (cancel_<model>) | بلا الصلاحية لا زر و 403 | `tested` | `core/admin_mixins.py#def has_cancel_permission`<br>`core/tests/test_cancel_and_audit.py::test_staff_without_permission_sees_no_button_and_gets_403` |
| DOC-04 | سجل التعديلات (إنشاء/تعديل/إلغاء/حذف) للقراءة فقط | سطر لكل عملية بالقيم القديمة والجديدة | `tested` | `core/audit.py#def record`<br>`core/tests/test_cancel_and_audit.py::test_audit_log_admin_is_read_only`<br>`core/tests/test_fixes.py::test_single_delete_is_logged_with_full_copy` |
| DOC-05 | الإلغاء لا يغيّر أرصدة الأيام السابقة له (K-01) | رصيد أي يوم قبل الإلغاء وفرق الجرد القديم كما كانا؛ الرصيد الحالي يعود كما قبل المستند | `tested` | `inventory/services.py#def reverse_movements`<br>`core/tests/test_cancel_reversal.py::test_current_balance_after_cancel_equals_balance_before_document`<br>`core/tests/test_cancel_reversal.py::test_balance_of_a_day_before_cancel_is_unchanged`<br>`core/tests/test_cancel_reversal.py::test_old_stock_count_difference_still_matches` |
| DOC-06 | الحركة العكسية لا تُكرَّر ولا تُحذف | الإلغاء المكرر مرفوض؛ قيد في القاعدة يمنع عكسًا ثانيًا؛ clear_movements ترفض حذف الحركات العكسية؛ لا حذف للحركات من اللوحة؛ إلغاء يفشل في منتصفه لا يترك شيئًا | `tested` | `inventory/models.py#stockmovement_reversal_has_source`<br>`inventory/services.py#def clear_movements`<br>`core/tests/test_cancel_reversal.py::test_repeated_cancel_is_rejected_without_duplicate_reversals`<br>`core/tests/test_cancel_reversal.py::test_database_rejects_second_reversal_of_same_movement`<br>`core/tests/test_cancel_reversal.py::test_clear_movements_refuses_reversal_movements`<br>`core/tests/test_cancel_reversal.py::test_admin_cannot_delete_any_movement`<br>`core/tests/test_cancel_reversal.py::test_cancel_failing_midway_leaves_nothing`<br>`core/tests/test_cancel_reversal.py::test_reversal_without_source_is_rejected` |

## الرئيسية

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| DSH-01 | مبيعات اليوم كاش/حساب والمرتجعات والصافي | الملغى خارج المجاميع؛ اليوم بتوقيت Asia/Amman | `tested` | `core/kpis.py#def sales_today`<br>`core/tests/test_kpis.py::test_sales_today_excludes_cancelled_and_other_days`<br>`core/tests/test_dashboard_returns.py::test_cash_and_credit_returns_are_subtracted` |
| DSH-02 | دفعات اليوم حسب الطريقة، ونقد الصندوق المحسوب | رقم محسوب لا عدّ فعلي | `tested` | `core/kpis.py#def payments_today`<br>`core/tests/test_kpis.py::test_cash_in_drawer` |
| DSH-03 | ذمم الزبائن وأعلى 5 مدينين | مجموع الأرصدة الموجبة فقط | `tested` | `core/kpis.py#def receivables`<br>`core/tests/test_kpis.py::test_receivables_match_customer_balance` |
| DSH-04 | مخطط آخر 30 يومًا (مبيعات ومرتجعات وصافي) | 30 يومًا والأيام بلا حركة صفر | `tested` | `core/kpis.py#def sales_last_days`<br>`core/tests/test_kpis.py::test_chart_has_30_days_with_zeros` |
| DSH-05 | نطاق الفروع: من لا يملك view_all_branches يرى فروعه المسندة فقط | بلا فرع مسند: رسالة بدل الأرقام | `tested` | `core/kpis.py#def branch_scope`<br>`core/tests/test_kpis.py::test_user_without_branch_sees_message_not_company_numbers` |

## المستخدمون والصلاحيات

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| SEC-01 | أدوار مدير ومحاسب وبائع بأمر setup_roles | مجموعات بصلاحيات صريحة؛ آمن للتكرار | `tested` | `core/roles.py#ROLES`<br>`core/tests/test_setup_roles.py::test_creates_three_groups`<br>`core/tests/test_setup_roles.py::test_running_twice_changes_nothing` |
| SEC-02 | تحويل كل دور إلى مكان عمله بعد الدخول | الكاشير لشاشة البيع والمشاهد لصفحة الكميات والباقي للوحة | `tested` | `core/views.py#def home_url_for`<br>`core/tests/test_fixes.py::test_each_role_goes_to_its_place` |
| SEC-03 | قفل الدخول بعد 5 محاولات خاطئة لمدة 30 دقيقة (اسم + جهاز) | المحاولة الخامسة تقفل؛ المدير يفك القفل مع سجل | `tested` | `config/settings.py#AXES_FAILURE_LIMIT`<br>`core/tests/test_login_lock.py::test_fifth_failure_locks_even_correct_password`<br>`core/tests/test_login_lock.py::test_manager_unlocks_and_it_is_audited` |
| SEC-04 | حماية CSRF على النماذج ونقاط POST | POST بلا رمز CSRF مرفوض | `tested` | `config/settings.py#CsrfViewMiddleware`<br>`core/tests/test_url_audit.py::test_post_without_csrf_is_rejected` |
| SEC-05 | انتهاء الجلسة بعد 10 ساعات | SESSION_COOKIE_AGE = 10 ساعات | `implemented` | `config/settings.py#SESSION_COOKIE_AGE` |
| SEC-06 | رفض نقاط api/ بصيغة JSON | 401 JSON لغير المسجّل مع رابط الدخول، و403 JSON للموظف بلا صلاحية؛ الصفحات العادية كما هي؛ شاشة البيع تعرض "انتهت الجلسة، سجّل الدخول" عند 401. L1 في docs/REMAINING.md | `tested` | `sales/views.py#def api_permission`<br>`sales/urls.py#def api(`<br>`core/tests/test_url_audit.py::test_finding_api_denials_are_not_json`<br>`sales/tests/test_api_denials.py::test_anonymous_gets_401_json_with_login_link`<br>`sales/tests/test_api_denials.py::test_staff_without_permission_gets_403_json`<br>`sales/tests/test_api_denials.py::test_normal_pages_unchanged` |

## التشغيل

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| OPS-01 | تشغيل الخادم waitress على المنفذ PORT | manage.py serve؛ رسالة عربية إن كان المنفذ مشغولًا | `tested` | `core/management/commands/serve.py`<br>`core/tests/test_serve.py::test_busy_port_gives_arabic_hint` |
| OPS-02 | الإعدادات من .env مع فشل واضح عند غياب SECRET_KEY | التشغيل يتوقف برسالة | `tested` | `config/env.py#def env_required`<br>`core/tests/test_settings.py::test_missing_secret_key_stops_startup` |
| OPS-03 | نسخ احتياطي pg_dump مع فحص وحذف الأقدم من 30 يومًا | ملف .dump مفحوص بـ pg_restore --list | `tested` | `scripts/backup.ps1`<br>`core/tests/test_deploy.py::test_script_rules` |
| OPS-04 | سجل أخطاء يدور يوميًا ويُحتفظ به 60 يومًا | logs/ocean_wood.log | `tested` | `config/settings.py#TimedRotatingFileHandler`<br>`core/tests/test_deploy.py::test_file_handler_rotates_daily_and_keeps_60_days` |
| OPS-05 | صفحات خطأ عربية 403/404/500 | صفحات RTL بلا تفاصيل تقنية | `tested` | `templates/404.html`<br>`core/tests/test_deploy.py::test_404_page_is_arabic_and_rtl` |
| OPS-06 | بيانات تجريبية للتطوير (seed) ممنوعة عند DEBUG=0 إلا بـ --force | سطرين لكل جدول | `implemented` | `core/management/commands/seed.py` |
| OPS-07 | أمر عدّ المستندات الملغاة التي حُذفت حركاتها قبل K-01 | للقراءة فقط (transaction READ ONLY)؛ العدد لكل نوع مستند والأرقام بـ --ids | `tested` | `core/management/commands/cancelled_without_movements.py`<br>`core/tests/test_cancelled_without_movements.py::test_counts_old_style_cancelled_document`<br>`core/tests/test_cancelled_without_movements.py::test_writes_are_refused_inside_the_command` |
| OPS-08 | seed --clear لا يعمل على قاعدة العمل | يرفض إن كانت DEBUG=False أو القاعدة ocean_wood، و--force لا يتجاوز ذلك | `tested` | `core/management/commands/seed.py#PROTECTED_DATABASES`<br>`core/tests/test_cancel_reversal.py::test_clear_refused_when_debug_is_false_even_with_force`<br>`core/tests/test_cancel_reversal.py::test_clear_refused_on_ocean_wood_database` |

## الوحدات والأبعاد

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| UNT-01 | جدول وحدات مضبوط بدل النص الحر | لكل وحدة نوع: عدد أو طول أو مساحة أو حجم؛ والوحدات الأساسية تُنشأ بـ migration بيانات | `tested` | `catalog/models.py#class Unit`<br>`catalog/migrations/0008_base_units.py#BASE_UNITS`<br>`catalog/tests/test_units.py::test_base_units_exist_with_dimensions` |
| UNT-02 | وحدة رصيد لكل صنف | كل كميات الصنف محفوظة بها؛ والعرض يستعمل unit_label فيُظهر النص القديم ما دامت فارغة | `tested` | `catalog/models.py#def unit_label`<br>`catalog/tests/test_units.py::test_label_prefers_the_stock_unit`<br>`catalog/tests/test_units.py::test_label_falls_back_to_the_legacy_text` |
| UNT-03 | أبعاد الصنف بالمليمتر (طول وعرض وسماكة) | اختيارية؛ منها يُحسب الطول والمساحة والحجم لوحدة الرصيد الواحدة | `tested` | `catalog/models.py#length_mm`<br>`catalog/tests/test_units.py::test_measures_of_one_board` |
| UNT-04 | التحويل من الأبعاد حسب نوع وحدة الرصيد | عدد: القطعة بأبعادها. طول: متر من المقطع. مساحة: متر مربع بالسماكة. والنتيجة بدقة كاملة، والتقريب لثلاث خانات عند التخزين وحده | `tested` | `catalog/units.py#def derived_per_stock_unit`<br>`catalog/tests/test_units.py::test_from_stock_qty_keeps_full_precision`<br>`catalog/tests/test_units.py::test_one_linear_metre_has_area_and_volume` |
| UNT-05 | وحدة بيع وشراء بمعامل صريح | لما لا تحسبه الأبعاد مثل ربطة = 12 لوحًا؛ ويُرفض المعامل لوحدة تحسبها الأبعاد منعًا لمصدرين للرقم نفسه | `tested` | `catalog/models.py#class ProductUnit`<br>`catalog/tests/test_units.py::test_explicit_factor_is_used`<br>`catalog/tests/test_units.py::test_factor_for_a_unit_the_dimensions_cover_is_refused` |
| UNT-06 | الكمية بلا قاعدة تحويل تبقى غير قابلة للتحويل | الدوال تعيد None ولا تعيد صفرًا؛ وصفحة الصنف لا تعرض الوحدة التي لا قاعدة لها | `tested` | `catalog/units.py#غير قابلة للتحويل`<br>`catalog/tests/test_units.py::test_no_dimensions_means_no_conversion`<br>`catalog/tests/test_units.py::test_partial_dimensions_convert_only_what_they_cover` |
| UNT-07 | منع وحدة رصيد تفقد دقة الكميات | أكثر من 0.1% ضياعًا بثلاث خانات مرفوض: قطعة 2000×95×18 مم لا تُخزَّن بالمتر المكعب (ضياع 12.28%) | `tested` | `catalog/units.py#def check_stock_unit`<br>`catalog/tests/test_units.py::test_cubic_metre_is_refused_as_stock_unit_for_a_dimensioned_piece`<br>`catalog/tests/test_units.py::test_units_without_precision_loss_are_accepted_as_stock_unit` |
| UNT-08 | منع تغيير وحدة الرصيد بعد أول حركة مخزون | تغييرها يعيد تفسير كل الكميات المحفوظة؛ وتحديدها أول مرة لصنف قديم مسموح | `tested` | `catalog/models.py#STOCK_UNIT_LOCKED_MESSAGE`<br>`catalog/tests/test_units.py::test_change_refused_after_a_movement`<br>`catalog/tests/test_units.py::test_setting_a_unit_for_the_first_time_is_allowed_even_with_movements` |
| UNT-09 | أمر عرض قيم الوحدة النصية الحالية | للقراءة فقط (transaction READ ONLY)؛ لكل قيمة عدد الأصناف والفعّالة والتي لها حركات، وتنبيه للقيم المختلفة بالكتابة وحدها | `tested` | `catalog/management/commands/unit_values.py#def unit_values`<br>`catalog/tests/test_unit_values.py::test_counts_per_value`<br>`catalog/tests/test_unit_values.py::test_writes_are_refused_inside_the_command` |
| UNT-10 | أمر ربط الأصناف بوحدات الرصيد بجدول مطابقة | تجربة (dry-run) تعرض ما سيتغيّر بلا كتابة، و--apply للتنفيذ؛ ولا يلمس صنفًا له وحدة أصلًا، والرفض يُرجع كل شيء | `tested` | `catalog/management/commands/convert_units.py#def apply_mapping`<br>`catalog/tests/test_convert_units.py::test_dry_run_changes_nothing`<br>`catalog/tests/test_convert_units.py::test_apply_keeps_an_existing_link`<br>`catalog/tests/test_convert_units.py::test_precision_guard_refuses_and_rolls_back` |
| UNT-11 | صفحة الصنف تعرض التحويلات المتاحة ومصدر كل رقم | الأبعاد أو معامل صريح؛ وقائمة الأصناف تنبّه على الصنف بلا وحدة رصيد | `tested` | `catalog/admin.py#def product_conversions`<br>`catalog/tests/test_units_admin.py::test_conversions_card_lists_what_one_stock_unit_equals`<br>`catalog/tests/test_units_admin.py::test_product_list_marks_a_product_without_a_stock_unit` |

## مؤجل

| المعرّف | الوظيفة | العرض المتوقع / النتيجة | الحالة الهندسية | الدليل (ملف/اختبار) |
|---|---|---|---|---|
| GAP-01 | الموردون وفواتير الشراء وأرصدة الموردين | المورد اليوم نص حر في سند التنزيل (source_note) | `missing` | `inventory/models.py#source_note`<br>`docs/REMAINING.md` |
| GAP-02 | سعر الشراء والتكلفة وقيمة المخزون والأرباح | لا حقل تكلفة في الصنف ولا في بند سند التنزيل | `missing` | `docs/REMAINING.md` |
| GAP-03 | ضريبة المبيعات والفوترة الإلكترونية (جوفوترة) | معلّق بقرار المالك؛ الرقم الضريبي نص على المطبوع فقط | `missing` | `docs/REMAINING.md`<br>`core/models.py#tax_number` |
| GAP-05 | إغلاق الصندوق اليومي وسندات الصرف والمصاريف | "نقد الصندوق" رقم محسوب فقط | `missing` | `docs/REMAINING.md` |
| GAP-06 | تقرير مبيعات بفترة لكل فرع وموظف | الرئيسية تعرض اليوم وآخر 30 يومًا فقط | `missing` | `docs/REMAINING.md` |
| GAP-07 | كشف حساب مطبوع بفترة وأعمار الديون وحد الائتمان | الكشف داخل صفحة الزبون فقط | `missing` | `docs/REMAINING.md` |
| GAP-08 | عرض السعر القابل للتحويل إلى فاتورة | لا نموذج لعرض السعر | `missing` | `docs/REMAINING.md` |
| GAP-09 | ترقيم الفواتير لكل فرع وسنة | الرقم هو المفتاح الأساسي الموحّد لكل الفروع | `missing` | `docs/REMAINING.md` |
| GAP-10 | قيود قاعدة لكمية بنود سند التنزيل والتحويل وسعر الصنف | التحقق في النموذج (validators) فقط | `missing` | `inventory/models.py#positive_qty`<br>`docs/REMAINING.md` |
