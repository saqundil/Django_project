# نتائج الزاحف

مولّدة آليًا من `core/tests_nav_audit.py` (`NavCrawlTests.test_crawl`)، بطلبات GET حقيقية على قاعدة الاختبار. لا تعدّلها يدويًا: أعد تشغيل الاختبار.

نقاط البداية: `/`, `/dashboard/`. الحد: أول 2 روابط لكل (اسم رابط + مفاتيح query)، و6 كحد أعلى لكل اسم. الروابط التي تغيّر البيانات (حذف، إلغاء، خروج، نماذج POST) سُجّلت ولم تُفتح.

## سلامة البيانات

عدد الجداول المفحوصة: 18. **لم يتغيّر عدد السجلات في أي جدول.**

## ملخص لكل دور

| الدور | صفحات مفتوحة | روابط مسجّلة | لم تُفتح (تغيّر البيانات/نماذج) | روابط ميتة | صفحات مسدودة/بلا عودة | يفتحها مباشرة ولم يصلها بالنقر |
|---|---|---|---|---|---|---|
| superuser | 187 | 5695 | 377 | 0 | 0 | 1 |
| مدير | 187 | 5695 | 377 | 0 | 0 | 1 |
| كاشير | 28 | 510 | 43 | 0 | 0 | 1 |
| أمين مخزن | 55 | 1272 | 100 | 0 | 0 | 1 |
| زائر | 4 | 4 | 2 | 0 | 2 | 0 |

## تغطية الروابط (`get_resolver()`)

96 نمطًا. ✅ = وصله الدور بالنقر، · = لم يصله. العمود "مباشر" = كود الحالة عند فتح الرابط مكتوبًا يدويًا لكل دور (بنفس الترتيب)؛ "—" = رابط يغيّر البيانات لم يُطلب.

| النمط | الاسم | superuser | مدير | كاشير | أمين مخزن | زائر | مباشر (superuser/مدير/كاشير/أمين مخزن/زائر) |
|---|---|---|---|---|---|---|---|
| `` | `home` | ✅ | ✅ | ✅ | ✅ | ✅ | 302/302/302/302/302 |
| `dashboard/login/` | `—` | · | · | · | · | ✅ | 302/302/302/302/200 |
| `dashboard/sales/new/` | `sales:new` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/<int:pk>/` | `sales:detail` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/<int:pk>/print/a4/` | `sales:print_a4` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/<int:pk>/print/receipt/` | `sales:print_receipt` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/api/products/` | `sales:api_products` | · | · | · | · | · | 200/200/200/403/302 |
| `dashboard/sales/api/customers/` | `sales:api_customers` | · | · | · | · | · | 200/200/200/403/302 |
| `dashboard/sales/api/customers/add/` | `sales:api_add_customer` | · | · | · | · | · | 405/405/405/405/302 |
| `dashboard/sales/api/prices/` | `sales:api_prices` | · | · | · | · | · | 200/200/200/403/302 |
| `dashboard/inventory/stock/` | `inventory:stock` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/stock/print/` | `inventory:stock_print` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/stock/export/` | `inventory:stock_export` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/search/` | `admin:search` | · | · | · | · | · | 200/200/200/200/302 |
| `dashboard/` | `admin:index` | ✅ | ✅ | ✅ | ✅ | ✅ | 200/200/200/200/302 |
| `dashboard/login/` | `admin:login` | · | · | · | · | ✅ | 302/302/302/302/200 |
| `dashboard/logout/` | `admin:logout` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/password_change/` | `admin:password_change` | ✅ | ✅ | ✅ | ✅ | · | 200/200/200/200/302 |
| `dashboard/password_change/done/` | `admin:password_change_done` | · | · | · | · | · | 200/200/200/200/302 |
| `dashboard/autocomplete/` | `admin:autocomplete` | · | · | · | · | · | 403/403/403/403/302 |
| `dashboard/jsi18n/` | `admin:jsi18n` | · | · | · | · | · | 200/200/200/200/302 |
| `dashboard/r/<path:content_type_id>/<path:object_id>/` | `admin:view_on_site` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/core/auditlog/` | `admin:core_auditlog_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/core/auditlog/add/` | `admin:core_auditlog_add` | · | · | · | · | · | 403/403/403/403/302 |
| `dashboard/core/auditlog/<path:object_id>/history/` | `admin:core_auditlog_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/core/auditlog/<path:object_id>/delete/` | `admin:core_auditlog_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/core/auditlog/<path:object_id>/change/` | `admin:core_auditlog_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/core/auditlog/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/auth/user/<id>/password/` | `admin:auth_user_password_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/user/` | `admin:auth_user_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/user/add/` | `admin:auth_user_add` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/user/<path:object_id>/history/` | `admin:auth_user_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/user/<path:object_id>/delete/` | `admin:auth_user_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/auth/user/<path:object_id>/change/` | `admin:auth_user_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/user/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/auth/group/` | `admin:auth_group_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/add/` | `admin:auth_group_add` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/<path:object_id>/history/` | `admin:auth_group_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/<path:object_id>/delete/` | `admin:auth_group_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/auth/group/<path:object_id>/change/` | `admin:auth_group_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/catalog/branch/` | `admin:catalog_branch_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/branch/add/` | `admin:catalog_branch_add` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/branch/<path:object_id>/history/` | `admin:catalog_branch_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/branch/<path:object_id>/delete/` | `admin:catalog_branch_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/catalog/branch/<path:object_id>/change/` | `admin:catalog_branch_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/branch/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/catalog/product/` | `admin:catalog_product_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/product/add/` | `admin:catalog_product_add` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/product/<path:object_id>/history/` | `admin:catalog_product_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/product/<path:object_id>/delete/` | `admin:catalog_product_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/catalog/product/<path:object_id>/change/` | `admin:catalog_product_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/product/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/catalog/customer/` | `admin:catalog_customer_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/customer/add/` | `admin:catalog_customer_add` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/catalog/customer/<path:object_id>/history/` | `admin:catalog_customer_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/customer/<path:object_id>/delete/` | `admin:catalog_customer_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/catalog/customer/<path:object_id>/change/` | `admin:catalog_customer_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/catalog/customer/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/inventory/stockmovement/` | `admin:inventory_stockmovement_changelist` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/stockmovement/add/` | `admin:inventory_stockmovement_add` | · | · | · | · | · | 403/403/403/403/302 |
| `dashboard/inventory/stockmovement/<path:object_id>/history/` | `admin:inventory_stockmovement_history` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/stockmovement/<path:object_id>/delete/` | `admin:inventory_stockmovement_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/inventory/stockmovement/<path:object_id>/change/` | `admin:inventory_stockmovement_change` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/stockmovement/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/inventory/receipt/<path:object_id>/cancel/` | `admin:inventory_receipt_cancel` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/inventory/receipt/` | `admin:inventory_receipt_changelist` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/receipt/add/` | `admin:inventory_receipt_add` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/receipt/<path:object_id>/history/` | `admin:inventory_receipt_history` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/receipt/<path:object_id>/delete/` | `admin:inventory_receipt_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/inventory/receipt/<path:object_id>/change/` | `admin:inventory_receipt_change` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/receipt/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/inventory/transfer/<path:object_id>/cancel/` | `admin:inventory_transfer_cancel` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/inventory/transfer/` | `admin:inventory_transfer_changelist` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/transfer/add/` | `admin:inventory_transfer_add` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/transfer/<path:object_id>/history/` | `admin:inventory_transfer_history` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/transfer/<path:object_id>/delete/` | `admin:inventory_transfer_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/inventory/transfer/<path:object_id>/change/` | `admin:inventory_transfer_change` | ✅ | ✅ | · | ✅ | · | 200/200/403/200/302 |
| `dashboard/inventory/transfer/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/sales/sale/<path:object_id>/cancel/` | `admin:sales_sale_cancel` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/sales/sale/` | `admin:sales_sale_changelist` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/sale/add/` | `admin:sales_sale_add` | · | · | · | · | · | 403/403/403/403/302 |
| `dashboard/sales/sale/<path:object_id>/history/` | `admin:sales_sale_history` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/sale/<path:object_id>/delete/` | `admin:sales_sale_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/sales/sale/<path:object_id>/change/` | `admin:sales_sale_change` | ✅ | ✅ | ✅ | · | · | 200/200/200/403/302 |
| `dashboard/sales/sale/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/sales/payment/<path:object_id>/cancel/` | `admin:sales_payment_cancel` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/sales/payment/` | `admin:sales_payment_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/sales/payment/add/` | `admin:sales_payment_add` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/sales/payment/<path:object_id>/history/` | `admin:sales_payment_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/sales/payment/<path:object_id>/delete/` | `admin:sales_payment_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/sales/payment/<path:object_id>/change/` | `admin:sales_payment_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/sales/payment/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/(?P<app_label>core\|auth\|catalog\|inventory\|sales)/$` | `admin:app_list` | ✅ | ✅ | ✅ | ✅ | · | 200/200/200/404/302 |
| `dashboard/(?P<url>.*)$` | `—` | · | · | · | · | · | 404/404/404/404/302 |
| `(?P<old_prefix>admin\|sales\|inventory)/(?P<rest>.*)$` | `—` | · | · | · | · | · | 301/301/301/301/301 |

### لم يُفتح بالنقر لأي دور (41 = 10 مرتبط ولم يُفتح عمدًا + 31 بلا أي رابط)

#### روابطها موجودة في الواجهة لكنها تغيّر البيانات فلم تُفتح (10)

- `dashboard/logout/` (`admin:logout`) — الرابط ظاهر لـ: كاشير, أمين مخزن, مدير, superuser
- `dashboard/auth/user/<path:object_id>/delete/` (`admin:auth_user_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/auth/group/<path:object_id>/delete/` (`admin:auth_group_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/catalog/branch/<path:object_id>/delete/` (`admin:catalog_branch_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/catalog/product/<path:object_id>/delete/` (`admin:catalog_product_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/catalog/customer/<path:object_id>/delete/` (`admin:catalog_customer_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/inventory/receipt/<path:object_id>/cancel/` (`admin:inventory_receipt_cancel`) — الرابط ظاهر لـ: أمين مخزن, مدير, superuser
- `dashboard/inventory/transfer/<path:object_id>/cancel/` (`admin:inventory_transfer_cancel`) — الرابط ظاهر لـ: أمين مخزن, مدير, superuser
- `dashboard/sales/sale/<path:object_id>/cancel/` (`admin:sales_sale_cancel`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/sales/payment/<path:object_id>/cancel/` (`admin:sales_payment_cancel`) — الرابط ظاهر لـ: مدير, superuser

#### لا رابط إليها في أي صفحة (31)

| النمط | الاسم | التصنيف | يفتحها مباشرة (200) |
|---|---|---|---|
| `(?P<old_prefix>admin\|sales\|inventory)/(?P<rest>.*)$` | `—` | ❌ صفحة | — |
| `dashboard/search/` | `admin:search` | ❌ صفحة | superuser, مدير, كاشير, أمين مخزن |
| `dashboard/auth/group/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/auth/user/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/catalog/branch/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/catalog/customer/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/catalog/product/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/core/auditlog/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/inventory/receipt/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/inventory/stockmovement/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/inventory/transfer/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/sales/payment/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/sales/sale/<path:object_id>/` | `—` | تحويل توافقي من Django (admin/<model>/<id>/ → change) | — |
| `dashboard/password_change/done/` | `admin:password_change_done` | تصلها بعد إرسال نموذج تغيير كلمة المرور (POST)، لا برابط | superuser, مدير, كاشير, أمين مخزن |
| `dashboard/autocomplete/` | `admin:autocomplete` | ليس صفحة (JSON/JS يستدعيه المتصفح) | — |
| `dashboard/jsi18n/` | `admin:jsi18n` | ليس صفحة (JSON/JS يستدعيه المتصفح) | superuser, مدير, كاشير, أمين مخزن |
| `dashboard/r/<path:content_type_id>/<path:object_id>/` | `admin:view_on_site` | ليس صفحة (JSON/JS يستدعيه المتصفح) | — |
| `dashboard/sales/api/customers/` | `sales:api_customers` | ليس صفحة (JSON/JS يستدعيه المتصفح) | superuser, مدير, كاشير |
| `dashboard/sales/api/customers/add/` | `sales:api_add_customer` | ليس صفحة (JSON/JS يستدعيه المتصفح) | — |
| `dashboard/sales/api/prices/` | `sales:api_prices` | ليس صفحة (JSON/JS يستدعيه المتصفح) | superuser, مدير, كاشير |
| `dashboard/sales/api/products/` | `sales:api_products` | ليس صفحة (JSON/JS يستدعيه المتصفح) | superuser, مدير, كاشير |
| `dashboard/(?P<url>.*)$` | `—` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/core/auditlog/<path:object_id>/delete/` | `admin:core_auditlog_delete` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/core/auditlog/add/` | `admin:core_auditlog_add` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/inventory/receipt/<path:object_id>/delete/` | `admin:inventory_receipt_delete` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/inventory/stockmovement/<path:object_id>/delete/` | `admin:inventory_stockmovement_delete` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/inventory/stockmovement/add/` | `admin:inventory_stockmovement_add` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/inventory/transfer/<path:object_id>/delete/` | `admin:inventory_transfer_delete` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/sales/payment/<path:object_id>/delete/` | `admin:sales_payment_delete` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/sales/sale/<path:object_id>/delete/` | `admin:sales_sale_delete` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |
| `dashboard/sales/sale/add/` | `admin:sales_sale_add` | ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود | — |

## superuser

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (1)

- `/dashboard/search/` (`admin:search`)

### كل الصفحات (187)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/sales/new/` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/` | point_of_sale شاشة البيع |
| 4 | `/dashboard/sales/sale/` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/` | receipt_long فواتير البيع |
| 5 | `/dashboard/sales/payment/` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/` | payments الدفعات |
| 6 | `/dashboard/catalog/customer/` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/` | group الزبائن |
| 7 | `/dashboard/inventory/stock/` | 200 |  | الكميات المتوفرة \| عبر المحيط للأخشاب | الكميات المتوفرة | `/dashboard/` | warehouse الكميات المتوفرة |
| 8 | `/dashboard/catalog/product/` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/` | inventory_2 الأصناف |
| 9 | `/dashboard/inventory/receipt/` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/` | move_to_inbox سندات التنزيل |
| 10 | `/dashboard/inventory/transfer/` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/` | swap_horiz التحويلات بين الفروع |
| 11 | `/dashboard/inventory/stockmovement/` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/` | sync_alt حركات المخزون |
| 12 | `/dashboard/catalog/branch/` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/` | store الفروع |
| 13 | `/dashboard/auth/user/` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/` | person المستخدمون |
| 14 | `/dashboard/auth/group/` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعات | `/dashboard/` | shield_person المجموعات والأدوار |
| 15 | `/dashboard/core/auditlog/` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/` | history سجل التعديلات |
| 16 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 17 | `/dashboard/catalog/` | 200 |  | إدارة البيانات الأساسية \| عبر المحيط للأخشاب | إدارة البيانات الأساسية | `/dashboard/` | البيانات الأساسية |
| 18 | `/dashboard/catalog/product/add/` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/` | add |
| 19 | `/dashboard/catalog/customer/add/` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/` | add |
| 20 | `/dashboard/catalog/branch/add/` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/` | add |
| 21 | `/dashboard/sales/` | 200 |  | إدارة المبيعات والحسابات \| عبر المحيط للأخشاب | إدارة المبيعات والحسابات | `/dashboard/` | المبيعات والحسابات |
| 22 | `/dashboard/sales/payment/add/` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/` | add |
| 23 | `/dashboard/inventory/transfer/add/` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/` | add |
| 24 | `/dashboard/inventory/receipt/add/` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/` | add |
| 25 | `/dashboard/auth/group/add/` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعات | `/dashboard/` | add |
| 26 | `/dashboard/auth/user/add/` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/` | add |
| 27 | `/dashboard/sales/sale/?o=0.-1` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | الرقم |
| 28 | `/dashboard/sales/sale/?o=-1.0` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | arrow_circle_up |
| 29 | `/dashboard/sales/sale/34/change/` | 200 |  | فاتورة #34 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #34 | `/dashboard/sales/sale/` | 34 |
| 30 | `/dashboard/sales/34/` | 200 |  | فاتورة رقم 34 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | عرض |
| 31 | `/dashboard/sales/34/print/a4/` | 200 |  | فاتورة #34 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 32 | `/dashboard/sales/34/print/receipt/` | 200 |  | فاتورة #34 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 33 | `/dashboard/sales/sale/33/change/` | 200 |  | فاتورة #33 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #33 | `/dashboard/sales/sale/` | 33 |
| 34 | `/dashboard/sales/33/` | 200 |  | فاتورة رقم 33 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | عرض |
| 35 | `/dashboard/sales/33/print/a4/` | 200 |  | فاتورة #33 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 36 | `/dashboard/sales/33/print/receipt/` | 200 |  | فاتورة #33 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 37 | `/dashboard/sales/sale/?status__exact=active` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع 3 نتائج (المجموع 4) | `/dashboard/sales/sale/` | نشط |
| 38 | `/dashboard/sales/sale/?status__exact=cancelled` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع نتيجة واحدة (المجموع 4) | `/dashboard/sales/sale/` | ملغى |
| 39 | `/dashboard/sales/sale/?kind__exact=cash` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع نتيجتان (المجموع 4) | `/dashboard/sales/sale/` | كاش |
| 40 | `/dashboard/sales/payment/?o=0.-1` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/` | الرقم |
| 41 | `/dashboard/sales/payment/?o=-1.0` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/` | arrow_circle_up |
| 42 | `/dashboard/sales/payment/26/change/` | 200 |  | دفعة #26 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/` | 26 |
| 43 | `/dashboard/sales/payment/25/change/` | 200 |  | دفعة #25 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/` | 25 |
| 44 | `/dashboard/sales/payment/?status__exact=active` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات نتيجة واحدة (المجموع 2) | `/dashboard/sales/payment/` | نشط |
| 45 | `/dashboard/sales/payment/?status__exact=cancelled` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات نتيجة واحدة (المجموع 2) | `/dashboard/sales/payment/` | ملغى |
| 46 | `/dashboard/sales/payment/?method__exact=cash` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/` | نقدًا |
| 47 | `/dashboard/catalog/customer/?o=-1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | اسم الزبون |
| 48 | `/dashboard/catalog/customer/?o=` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | cancel |
| 49 | `/dashboard/catalog/customer/69/change/` | 200 |  | أبو أحمد النجار \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightأبو أحمد النجار | `/dashboard/catalog/customer/` | أبو أحمد النجار |
| 50 | `/dashboard/catalog/customer/70/change/` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/` | محمد الحداد |
| 51 | `/dashboard/catalog/customer/?is_active__exact=1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | نعم |
| 52 | `/dashboard/catalog/customer/?is_active__exact=0` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن لا نتائج (المجموع 3) | `/dashboard/catalog/customer/` | لا |
| 53 | `/dashboard/catalog/customer/?_facets=True` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | إظهار الأعداد |
| 54 | `/dashboard/inventory/stock/print/` | 200 |  | تقرير المخزون — عبر المحيط للأخشاب | عبر المحيط للأخشاب — تقرير المخزون | `/dashboard/inventory/stock/` | طباعة |
| 55 | `/dashboard/inventory/stock/export/` | 200 |  |  |  | `/dashboard/inventory/stock/` | تصدير Excel (CSV) |
| 56 | `/dashboard/catalog/product/31/change/` | 200 |  | خشب زان \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب زان | `/dashboard/inventory/stock/` | خشب زان |
| 57 | `/dashboard/catalog/product/33/change/` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/inventory/stock/` | خشب صنوبر |
| 58 | `/dashboard/catalog/product/?o=-1` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/` | اسم الصنف |
| 59 | `/dashboard/catalog/product/?o=` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/` | cancel |
| 60 | `/dashboard/catalog/product/?category=%D8%A3%D9%84%D9%88%D8%A7%D8%AD` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف نتيجة واحدة (المجموع 3) | `/dashboard/catalog/product/` | ألواح |
| 61 | `/dashboard/catalog/product/?category=%D8%AE%D8%B4%D8%A8` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف نتيجتان (المجموع 3) | `/dashboard/catalog/product/` | خشب |
| 62 | `/dashboard/catalog/product/?is_active__exact=1` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/` | نعم |
| 63 | `/dashboard/inventory/receipt/?o=0.-1` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/` | الرقم |
| 64 | `/dashboard/inventory/receipt/?o=-1.0` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/` | arrow_circle_up |
| 65 | `/dashboard/inventory/receipt/13/change/` | 200 |  | سند تنزيل #13 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/` | 13 |
| 66 | `/dashboard/inventory/receipt/12/change/` | 200 |  | سند تنزيل #12 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/` | 12 |
| 67 | `/dashboard/inventory/receipt/?status__exact=active` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | نشط |
| 68 | `/dashboard/inventory/receipt/?status__exact=cancelled` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | ملغى |
| 69 | `/dashboard/inventory/receipt/?branch__id__exact=32` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | المستودع |
| 70 | `/dashboard/inventory/transfer/?o=0.-1` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/` | الرقم |
| 71 | `/dashboard/inventory/transfer/?o=-1.0` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/` | arrow_circle_up |
| 72 | `/dashboard/inventory/transfer/7/change/` | 200 |  | تحويل #7: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/` | 7 |
| 73 | `/dashboard/inventory/transfer/6/change/` | 200 |  | تحويل #6: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/` | 6 |
| 74 | `/dashboard/inventory/transfer/?status__exact=active` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | نشط |
| 75 | `/dashboard/inventory/transfer/?status__exact=cancelled` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | ملغى |
| 76 | `/dashboard/inventory/transfer/?from_branch__id__exact=32` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | المستودع |
| 77 | `/dashboard/inventory/stockmovement/?date__year=2026` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | arrow_back 2026 |
| 78 | `/dashboard/inventory/stockmovement/?date__day=2&date__month=12&date__year=2026` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | 2 ديسمبر |
| 79 | `/dashboard/inventory/stockmovement/?o=0` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | التاريخ |
| 80 | `/dashboard/inventory/stockmovement/?o=` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | cancel |
| 81 | `/dashboard/inventory/stockmovement/80/change/` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 82 | `/dashboard/inventory/stockmovement/79/change/` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 83 | `/dashboard/inventory/stockmovement/?branch__id__exact=32` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون 6 نتائج (المجموع 15) | `/dashboard/inventory/stockmovement/` | المستودع |
| 84 | `/dashboard/catalog/branch/?o=-1` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/` | الاسم |
| 85 | `/dashboard/catalog/branch/?o=` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/` | cancel |
| 86 | `/dashboard/catalog/branch/32/change/` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/` | المستودع |
| 87 | `/dashboard/catalog/branch/31/change/` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/` | فرع القويسمة |
| 88 | `/dashboard/catalog/branch/?kind__exact=warehouse` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع نتيجة واحدة (المجموع 2) | `/dashboard/catalog/branch/` | مستودع |
| 89 | `/dashboard/catalog/branch/?kind__exact=shop` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع نتيجة واحدة (المجموع 2) | `/dashboard/catalog/branch/` | فرع |
| 90 | `/dashboard/catalog/branch/?is_active__exact=1` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/` | نعم |
| 91 | `/dashboard/auth/user/?o=-1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/` | اسم المستخدم |
| 92 | `/dashboard/auth/user/?o=` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/` | cancel |
| 93 | `/dashboard/auth/user/97/change/` | 200 |  | n_cashier \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_cashier | `/dashboard/auth/user/` | n_cashier |
| 94 | `/dashboard/auth/user/98/change/` | 200 |  | n_keeper \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_keeper | `/dashboard/auth/user/` | n_keeper |
| 95 | `/dashboard/auth/user/?is_staff__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/` | نعم |
| 96 | `/dashboard/auth/user/?is_staff__exact=0` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون لا نتائج (المجموع 4) | `/dashboard/auth/user/` | لا |
| 97 | `/dashboard/auth/user/?is_superuser__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون نتيجة واحدة (المجموع 4) | `/dashboard/auth/user/` | نعم |
| 98 | `/dashboard/auth/group/1/change/` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعاتchevron_rightWarehouse_viewer | `/dashboard/auth/group/` | warehouse_viewer |
| 99 | `/dashboard/core/auditlog/?created_at__year=2026` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | arrow_back 2026 |
| 100 | `/dashboard/core/auditlog/?created_at__day=2&created_at__month=12&created_at__year=2026` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | 2 ديسمبر |
| 101 | `/dashboard/core/auditlog/?o=0` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | الوقت |
| 102 | `/dashboard/core/auditlog/?o=` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | cancel |
| 103 | `/dashboard/core/auditlog/46/change/` | 200 |  | إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/` | 2026-12-02 17:25 |
| 104 | `/dashboard/core/auditlog/45/change/` | 200 |  | إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/` | 2026-12-02 17:25 |
| 105 | `/dashboard/core/auditlog/?action__exact=create` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات لا نتائج (المجموع 4) | `/dashboard/core/auditlog/` | إنشاء |
| 106 | `/dashboard/auth/user/add/?_to_field=id&_popup=1&_source_model=catalog.branch` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/catalog/branch/add/` | addأضف المستخدم آخر |
| 107 | `/dashboard/catalog/customer/add/?_to_field=id&_popup=1&_source_model=sales.payment` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/sales/payment/add/` | addأضف زبون آخر |
| 108 | `/dashboard/catalog/branch/add/?_to_field=id&_popup=1&_source_model=catalog.branch_users` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/auth/user/add/` | addأضف فرع آخر |
| 109 | `/dashboard/sales/sale/31/change/?_changelist_filters=o%3D0.-1` | 200 |  | فاتورة #31 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #31 | `/dashboard/sales/sale/?o=0.-1` | 31 |
| 110 | `/dashboard/sales/sale/32/change/?_changelist_filters=o%3D0.-1` | 200 |  | فاتورة #32 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #32 | `/dashboard/sales/sale/?o=0.-1` | 32 |
| 111 | `/dashboard/sales/sale/34/history/` | 200 |  | تاريخ التغيير: فاتورة #34 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #34 | `/dashboard/sales/sale/34/change/` | history تاريخ |
| 112 | `/dashboard/sales/new/?branch=32` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/sales/34/` | فاتورة جديدة (المستودع) |
| 113 | `/dashboard/sales/sale/33/history/` | 200 |  | تاريخ التغيير: فاتورة #33 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #33 | `/dashboard/sales/sale/33/change/` | history تاريخ |
| 114 | `/dashboard/sales/payment/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/?o=0.-1` | add |
| 115 | `/dashboard/sales/payment/25/change/?_changelist_filters=o%3D0.-1` | 200 |  | دفعة #25 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/?o=0.-1` | 25 |
| 116 | `/dashboard/sales/payment/26/change/?_changelist_filters=o%3D0.-1` | 200 |  | دفعة #26 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/?o=0.-1` | 26 |
| 117 | `/dashboard/sales/payment/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/?o=-1.0` | add |
| 118 | `/dashboard/sales/payment/26/history/` | 200 |  | تاريخ التغيير: دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/26/change/` | history تاريخ |
| 119 | `/dashboard/sales/payment/25/history/` | 200 |  | تاريخ التغيير: دفعة #25 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/25/change/` | history تاريخ |
| 120 | `/dashboard/catalog/customer/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/?o=-1` | add |
| 121 | `/dashboard/catalog/customer/71/change/?_changelist_filters=o%3D-1` | 200 |  | ورشة السلام \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightورشة السلام | `/dashboard/catalog/customer/?o=-1` | ورشة السلام |
| 122 | `/dashboard/catalog/customer/70/change/?_changelist_filters=o%3D-1` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/?o=-1` | محمد الحداد |
| 123 | `/dashboard/catalog/customer/add/?_changelist_filters=o%3D` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/?o=` | add |
| 124 | `/dashboard/catalog/customer/69/history/` | 200 |  | تاريخ التغيير: أبو أحمد النجار \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightأبو أحمد النجار | `/dashboard/catalog/customer/69/change/` | history تاريخ |
| 125 | `/dashboard/catalog/customer/70/history/` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/70/change/` | history تاريخ |
| 126 | `/dashboard/catalog/product/31/history/` | 200 |  | تاريخ التغيير: خشب زان \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب زان | `/dashboard/catalog/product/31/change/` | history تاريخ |
| 127 | `/dashboard/catalog/product/33/history/` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/catalog/product/33/change/` | history تاريخ |
| 128 | `/dashboard/catalog/product/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/?o=-1` | add |
| 129 | `/dashboard/catalog/product/32/change/?_changelist_filters=o%3D-1` | 200 |  | لوح MDF \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightلوح MDF | `/dashboard/catalog/product/?o=-1` | لوح MDF |
| 130 | `/dashboard/catalog/product/33/change/?_changelist_filters=o%3D-1` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/catalog/product/?o=-1` | خشب صنوبر |
| 131 | `/dashboard/catalog/product/add/?_changelist_filters=o%3D` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/?o=` | add |
| 132 | `/dashboard/inventory/receipt/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/?o=0.-1` | add |
| 133 | `/dashboard/inventory/receipt/12/change/?_changelist_filters=o%3D0.-1` | 200 |  | سند تنزيل #12 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/?o=0.-1` | 12 |
| 134 | `/dashboard/inventory/receipt/13/change/?_changelist_filters=o%3D0.-1` | 200 |  | سند تنزيل #13 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/?o=0.-1` | 13 |
| 135 | `/dashboard/inventory/receipt/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/?o=-1.0` | add |
| 136 | `/dashboard/inventory/receipt/13/history/` | 200 |  | تاريخ التغيير: سند تنزيل #13 - المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/13/change/` | history تاريخ |
| 137 | `/dashboard/inventory/receipt/12/history/` | 200 |  | تاريخ التغيير: سند تنزيل #12 - فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/12/change/` | history تاريخ |
| 138 | `/dashboard/inventory/transfer/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/?o=0.-1` | add |
| 139 | `/dashboard/inventory/transfer/6/change/?_changelist_filters=o%3D0.-1` | 200 |  | تحويل #6: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/?o=0.-1` | 6 |
| 140 | `/dashboard/inventory/transfer/7/change/?_changelist_filters=o%3D0.-1` | 200 |  | تحويل #7: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/?o=0.-1` | 7 |
| 141 | `/dashboard/inventory/transfer/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/?o=-1.0` | add |
| 142 | `/dashboard/inventory/transfer/7/history/` | 200 |  | تاريخ التغيير: تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/7/change/` | history تاريخ |
| 143 | `/dashboard/inventory/transfer/6/history/` | 200 |  | تاريخ التغيير: تحويل #6: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/6/change/` | history تاريخ |
| 144 | `/dashboard/inventory/stockmovement/80/change/?_changelist_filters=date__year%3D2026` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/?date__year=2026` | 2026-12-02 |
| 145 | `/dashboard/inventory/stockmovement/79/change/?_changelist_filters=date__year%3D2026` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/?date__year=2026` | 2026-12-02 |
| 146 | `/dashboard/inventory/stockmovement/80/history/` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/80/change/` | history تاريخ |
| 147 | `/dashboard/inventory/stockmovement/79/history/` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/79/change/` | history تاريخ |
| 148 | `/dashboard/catalog/branch/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/?o=-1` | add |
| 149 | `/dashboard/catalog/branch/31/change/?_changelist_filters=o%3D-1` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/?o=-1` | فرع القويسمة |
| 150 | `/dashboard/catalog/branch/32/change/?_changelist_filters=o%3D-1` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/?o=-1` | المستودع |
| 151 | `/dashboard/catalog/branch/add/?_changelist_filters=o%3D` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/?o=` | add |
| 152 | `/dashboard/catalog/branch/32/history/` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/32/change/` | history تاريخ |
| 153 | `/dashboard/catalog/branch/31/history/` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/31/change/` | history تاريخ |
| 154 | `/dashboard/auth/user/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/?o=-1` | add |
| 155 | `/dashboard/auth/user/95/change/?_changelist_filters=o%3D-1` | 200 |  | n_super \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_super | `/dashboard/auth/user/?o=-1` | n_super |
| 156 | `/dashboard/auth/user/96/change/?_changelist_filters=o%3D-1` | 200 |  | n_manager \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_manager | `/dashboard/auth/user/?o=-1` | n_manager |
| 157 | `/dashboard/auth/user/add/?_changelist_filters=o%3D` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/?o=` | add |
| 158 | `/dashboard/auth/user/97/history/` | 200 |  | تاريخ التغيير: n_cashier \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_cashier | `/dashboard/auth/user/97/change/` | history تاريخ |
| 159 | `/dashboard/auth/user/97/password/` | 200 |  | غيّر كلمة المرور: n_cashier \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_cashier | `/dashboard/auth/user/97/change/` | إعادة ضبط كلمة المرور |
| 160 | `/dashboard/auth/group/add/?_to_field=id&_popup=1&_source_model=auth.user` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/auth/user/97/change/` | addأضف مجموعة آخر |
| 161 | `/dashboard/auth/user/98/history/` | 200 |  | تاريخ التغيير: n_keeper \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_keeper | `/dashboard/auth/user/98/change/` | history تاريخ |
| 162 | `/dashboard/auth/user/98/password/` | 200 |  | غيّر كلمة المرور: n_keeper \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_keeper | `/dashboard/auth/user/98/change/` | إعادة ضبط كلمة المرور |
| 163 | `/dashboard/auth/group/1/history/` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعاتchevron_rightWarehouse_viewer | `/dashboard/auth/group/1/change/` | history تاريخ |
| 164 | `/dashboard/core/auditlog/46/change/?_changelist_filters=created_at__year%3D2026` | 200 |  | إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/?created_at__year=2026` | 2026-12-02 17:25 |
| 165 | `/dashboard/core/auditlog/45/change/?_changelist_filters=created_at__year%3D2026` | 200 |  | إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/?created_at__year=2026` | 2026-12-02 17:25 |
| 166 | `/dashboard/core/auditlog/46/history/` | 200 |  | تاريخ التغيير: إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/46/change/` | history تاريخ |
| 167 | `/dashboard/core/auditlog/45/history/` | 200 |  | تاريخ التغيير: إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/45/change/` | history تاريخ |
| 168 | `/dashboard/sales/sale/31/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: فاتورة #31 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #31 | `/dashboard/sales/sale/31/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 169 | `/dashboard/sales/sale/32/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: فاتورة #32 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #32 | `/dashboard/sales/sale/32/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 170 | `/dashboard/sales/payment/25/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: دفعة #25 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/25/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 171 | `/dashboard/sales/payment/26/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/26/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 172 | `/dashboard/catalog/customer/71/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: ورشة السلام \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightورشة السلام | `/dashboard/catalog/customer/71/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 173 | `/dashboard/catalog/customer/70/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/70/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 174 | `/dashboard/catalog/product/32/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: لوح MDF \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightلوح MDF | `/dashboard/catalog/product/32/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 175 | `/dashboard/catalog/product/33/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/catalog/product/33/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 176 | `/dashboard/inventory/receipt/12/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: سند تنزيل #12 - فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/12/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 177 | `/dashboard/inventory/receipt/13/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: سند تنزيل #13 - المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/13/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 178 | `/dashboard/inventory/transfer/6/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: تحويل #6: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/6/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 179 | `/dashboard/inventory/transfer/7/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/7/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 180 | `/dashboard/inventory/stockmovement/80/history/?_changelist_filters=date__year%3D2026` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/80/change/?_changelist_filters=date__year%3D2026` | history تاريخ |
| 181 | `/dashboard/inventory/stockmovement/79/history/?_changelist_filters=date__year%3D2026` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/79/change/?_changelist_filters=date__year%3D2026` | history تاريخ |
| 182 | `/dashboard/catalog/branch/31/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/31/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 183 | `/dashboard/catalog/branch/32/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/32/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 184 | `/dashboard/auth/user/95/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: n_super \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_super | `/dashboard/auth/user/95/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 185 | `/dashboard/auth/user/96/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: n_manager \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_manager | `/dashboard/auth/user/96/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 186 | `/dashboard/core/auditlog/46/history/?_changelist_filters=created_at__year%3D2026` | 200 |  | تاريخ التغيير: إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/46/change/?_changelist_filters=created_at__year%3D2026` | history تاريخ |
| 187 | `/dashboard/core/auditlog/45/history/?_changelist_filters=created_at__year%3D2026` | 200 |  | تاريخ التغيير: إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/45/change/?_changelist_filters=created_at__year%3D2026` | history تاريخ |

#### روابط سُجّلت ولم تُفتح (377)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/new/` | `/dashboard/sales/new/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stock/` | `/dashboard/inventory/stock/` | عرض | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/` | `/dashboard/inventory/receipt/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/` | `/dashboard/inventory/transfer/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/` | `/dashboard/catalog/branch/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/add/` | `/dashboard/catalog/product/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/add/` | `/dashboard/catalog/customer/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/add/` | `/dashboard/catalog/branch/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/add/` | `/dashboard/sales/payment/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/add/` | `/dashboard/inventory/transfer/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/add/` | `/dashboard/inventory/receipt/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/add/` | `/dashboard/auth/group/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/add/` | `/dashboard/auth/user/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/34/change/` | `/dashboard/sales/sale/34/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/sales/sale/34/change/` | `/dashboard/sales/sale/34/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/26/change/` | `/dashboard/sales/payment/26/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/25/change/` | `/dashboard/sales/payment/25/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/customer/69/change/` | `/dashboard/catalog/customer/69/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/70/change/` | `/dashboard/catalog/customer/70/delete/` | احذف زبون | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/product/31/change/` | `/dashboard/catalog/product/31/delete/` | احذف صنف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/product/31/change/` | `/dashboard/catalog/product/31/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/13/change/` | `/dashboard/inventory/receipt/13/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/12/change/` | `/dashboard/inventory/receipt/12/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/transfer/7/change/` | `/dashboard/inventory/transfer/7/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/6/change/` | `/dashboard/inventory/transfer/6/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/stockmovement/80/change/` | `/dashboard/inventory/stockmovement/80/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/32/change/` | `/dashboard/catalog/branch/32/delete/` | احذف فرع | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/branch/32/change/` | `/dashboard/catalog/branch/32/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/97/change/` | `/dashboard/auth/user/97/delete/` | احذف المستخدم | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/user/97/change/` | `/dashboard/auth/user/97/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/delete/` | احذف مجموعة | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/46/change/` | `/dashboard/core/auditlog/46/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/97/password/` | `/dashboard/auth/user/97/password/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |

## مدير

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (1)

- `/dashboard/search/` (`admin:search`)

### كل الصفحات (187)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/sales/new/` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/` | point_of_sale شاشة البيع |
| 4 | `/dashboard/sales/sale/` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/` | receipt_long فواتير البيع |
| 5 | `/dashboard/sales/payment/` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/` | payments الدفعات |
| 6 | `/dashboard/catalog/customer/` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/` | group الزبائن |
| 7 | `/dashboard/inventory/stock/` | 200 |  | الكميات المتوفرة \| عبر المحيط للأخشاب | الكميات المتوفرة | `/dashboard/` | warehouse الكميات المتوفرة |
| 8 | `/dashboard/catalog/product/` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/` | inventory_2 الأصناف |
| 9 | `/dashboard/inventory/receipt/` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/` | move_to_inbox سندات التنزيل |
| 10 | `/dashboard/inventory/transfer/` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/` | swap_horiz التحويلات بين الفروع |
| 11 | `/dashboard/inventory/stockmovement/` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/` | sync_alt حركات المخزون |
| 12 | `/dashboard/catalog/branch/` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/` | store الفروع |
| 13 | `/dashboard/auth/user/` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/` | person المستخدمون |
| 14 | `/dashboard/auth/group/` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعات | `/dashboard/` | shield_person المجموعات والأدوار |
| 15 | `/dashboard/core/auditlog/` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/` | history سجل التعديلات |
| 16 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 17 | `/dashboard/catalog/` | 200 |  | إدارة البيانات الأساسية \| عبر المحيط للأخشاب | إدارة البيانات الأساسية | `/dashboard/` | البيانات الأساسية |
| 18 | `/dashboard/catalog/product/add/` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/` | add |
| 19 | `/dashboard/catalog/customer/add/` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/` | add |
| 20 | `/dashboard/catalog/branch/add/` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/` | add |
| 21 | `/dashboard/sales/` | 200 |  | إدارة المبيعات والحسابات \| عبر المحيط للأخشاب | إدارة المبيعات والحسابات | `/dashboard/` | المبيعات والحسابات |
| 22 | `/dashboard/sales/payment/add/` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/` | add |
| 23 | `/dashboard/inventory/transfer/add/` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/` | add |
| 24 | `/dashboard/inventory/receipt/add/` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/` | add |
| 25 | `/dashboard/auth/group/add/` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعات | `/dashboard/` | add |
| 26 | `/dashboard/auth/user/add/` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/` | add |
| 27 | `/dashboard/sales/sale/?o=0.-1` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | الرقم |
| 28 | `/dashboard/sales/sale/?o=-1.0` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | arrow_circle_up |
| 29 | `/dashboard/sales/sale/34/change/` | 200 |  | فاتورة #34 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #34 | `/dashboard/sales/sale/` | 34 |
| 30 | `/dashboard/sales/34/` | 200 |  | فاتورة رقم 34 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | عرض |
| 31 | `/dashboard/sales/34/print/a4/` | 200 |  | فاتورة #34 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 32 | `/dashboard/sales/34/print/receipt/` | 200 |  | فاتورة #34 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 33 | `/dashboard/sales/sale/33/change/` | 200 |  | فاتورة #33 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #33 | `/dashboard/sales/sale/` | 33 |
| 34 | `/dashboard/sales/33/` | 200 |  | فاتورة رقم 33 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | عرض |
| 35 | `/dashboard/sales/33/print/a4/` | 200 |  | فاتورة #33 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 36 | `/dashboard/sales/33/print/receipt/` | 200 |  | فاتورة #33 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 37 | `/dashboard/sales/sale/?status__exact=active` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع 3 نتائج (المجموع 4) | `/dashboard/sales/sale/` | نشط |
| 38 | `/dashboard/sales/sale/?status__exact=cancelled` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع نتيجة واحدة (المجموع 4) | `/dashboard/sales/sale/` | ملغى |
| 39 | `/dashboard/sales/sale/?kind__exact=cash` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع نتيجتان (المجموع 4) | `/dashboard/sales/sale/` | كاش |
| 40 | `/dashboard/sales/payment/?o=0.-1` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/` | الرقم |
| 41 | `/dashboard/sales/payment/?o=-1.0` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/` | arrow_circle_up |
| 42 | `/dashboard/sales/payment/26/change/` | 200 |  | دفعة #26 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/` | 26 |
| 43 | `/dashboard/sales/payment/25/change/` | 200 |  | دفعة #25 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/` | 25 |
| 44 | `/dashboard/sales/payment/?status__exact=active` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات نتيجة واحدة (المجموع 2) | `/dashboard/sales/payment/` | نشط |
| 45 | `/dashboard/sales/payment/?status__exact=cancelled` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات نتيجة واحدة (المجموع 2) | `/dashboard/sales/payment/` | ملغى |
| 46 | `/dashboard/sales/payment/?method__exact=cash` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/` | نقدًا |
| 47 | `/dashboard/catalog/customer/?o=-1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | اسم الزبون |
| 48 | `/dashboard/catalog/customer/?o=` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | cancel |
| 49 | `/dashboard/catalog/customer/69/change/` | 200 |  | أبو أحمد النجار \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightأبو أحمد النجار | `/dashboard/catalog/customer/` | أبو أحمد النجار |
| 50 | `/dashboard/catalog/customer/70/change/` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/` | محمد الحداد |
| 51 | `/dashboard/catalog/customer/?is_active__exact=1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | نعم |
| 52 | `/dashboard/catalog/customer/?is_active__exact=0` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن لا نتائج (المجموع 3) | `/dashboard/catalog/customer/` | لا |
| 53 | `/dashboard/catalog/customer/?_facets=True` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/` | إظهار الأعداد |
| 54 | `/dashboard/inventory/stock/print/` | 200 |  | تقرير المخزون — عبر المحيط للأخشاب | عبر المحيط للأخشاب — تقرير المخزون | `/dashboard/inventory/stock/` | طباعة |
| 55 | `/dashboard/inventory/stock/export/` | 200 |  |  |  | `/dashboard/inventory/stock/` | تصدير Excel (CSV) |
| 56 | `/dashboard/catalog/product/31/change/` | 200 |  | خشب زان \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب زان | `/dashboard/inventory/stock/` | خشب زان |
| 57 | `/dashboard/catalog/product/33/change/` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/inventory/stock/` | خشب صنوبر |
| 58 | `/dashboard/catalog/product/?o=-1` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/` | اسم الصنف |
| 59 | `/dashboard/catalog/product/?o=` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/` | cancel |
| 60 | `/dashboard/catalog/product/?category=%D8%A3%D9%84%D9%88%D8%A7%D8%AD` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف نتيجة واحدة (المجموع 3) | `/dashboard/catalog/product/` | ألواح |
| 61 | `/dashboard/catalog/product/?category=%D8%AE%D8%B4%D8%A8` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف نتيجتان (المجموع 3) | `/dashboard/catalog/product/` | خشب |
| 62 | `/dashboard/catalog/product/?is_active__exact=1` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/` | نعم |
| 63 | `/dashboard/inventory/receipt/?o=0.-1` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/` | الرقم |
| 64 | `/dashboard/inventory/receipt/?o=-1.0` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/` | arrow_circle_up |
| 65 | `/dashboard/inventory/receipt/13/change/` | 200 |  | سند تنزيل #13 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/` | 13 |
| 66 | `/dashboard/inventory/receipt/12/change/` | 200 |  | سند تنزيل #12 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/` | 12 |
| 67 | `/dashboard/inventory/receipt/?status__exact=active` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | نشط |
| 68 | `/dashboard/inventory/receipt/?status__exact=cancelled` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | ملغى |
| 69 | `/dashboard/inventory/receipt/?branch__id__exact=32` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | المستودع |
| 70 | `/dashboard/inventory/transfer/?o=0.-1` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/` | الرقم |
| 71 | `/dashboard/inventory/transfer/?o=-1.0` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/` | arrow_circle_up |
| 72 | `/dashboard/inventory/transfer/7/change/` | 200 |  | تحويل #7: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/` | 7 |
| 73 | `/dashboard/inventory/transfer/6/change/` | 200 |  | تحويل #6: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/` | 6 |
| 74 | `/dashboard/inventory/transfer/?status__exact=active` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | نشط |
| 75 | `/dashboard/inventory/transfer/?status__exact=cancelled` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | ملغى |
| 76 | `/dashboard/inventory/transfer/?from_branch__id__exact=32` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | المستودع |
| 77 | `/dashboard/inventory/stockmovement/?date__year=2026` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | arrow_back 2026 |
| 78 | `/dashboard/inventory/stockmovement/?date__day=2&date__month=12&date__year=2026` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | 2 ديسمبر |
| 79 | `/dashboard/inventory/stockmovement/?o=0` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | التاريخ |
| 80 | `/dashboard/inventory/stockmovement/?o=` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | cancel |
| 81 | `/dashboard/inventory/stockmovement/80/change/` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 82 | `/dashboard/inventory/stockmovement/79/change/` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 83 | `/dashboard/inventory/stockmovement/?branch__id__exact=32` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون 6 نتائج (المجموع 15) | `/dashboard/inventory/stockmovement/` | المستودع |
| 84 | `/dashboard/catalog/branch/?o=-1` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/` | الاسم |
| 85 | `/dashboard/catalog/branch/?o=` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/` | cancel |
| 86 | `/dashboard/catalog/branch/32/change/` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/` | المستودع |
| 87 | `/dashboard/catalog/branch/31/change/` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/` | فرع القويسمة |
| 88 | `/dashboard/catalog/branch/?kind__exact=warehouse` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع نتيجة واحدة (المجموع 2) | `/dashboard/catalog/branch/` | مستودع |
| 89 | `/dashboard/catalog/branch/?kind__exact=shop` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع نتيجة واحدة (المجموع 2) | `/dashboard/catalog/branch/` | فرع |
| 90 | `/dashboard/catalog/branch/?is_active__exact=1` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/` | نعم |
| 91 | `/dashboard/auth/user/?o=-1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/` | اسم المستخدم |
| 92 | `/dashboard/auth/user/?o=` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/` | cancel |
| 93 | `/dashboard/auth/user/97/change/` | 200 |  | n_cashier \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_cashier | `/dashboard/auth/user/` | n_cashier |
| 94 | `/dashboard/auth/user/98/change/` | 200 |  | n_keeper \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_keeper | `/dashboard/auth/user/` | n_keeper |
| 95 | `/dashboard/auth/user/?is_staff__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/` | نعم |
| 96 | `/dashboard/auth/user/?is_staff__exact=0` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون لا نتائج (المجموع 4) | `/dashboard/auth/user/` | لا |
| 97 | `/dashboard/auth/user/?is_superuser__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون نتيجة واحدة (المجموع 4) | `/dashboard/auth/user/` | نعم |
| 98 | `/dashboard/auth/group/1/change/` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعاتchevron_rightWarehouse_viewer | `/dashboard/auth/group/` | warehouse_viewer |
| 99 | `/dashboard/core/auditlog/?created_at__year=2026` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | arrow_back 2026 |
| 100 | `/dashboard/core/auditlog/?created_at__day=2&created_at__month=12&created_at__year=2026` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | 2 ديسمبر |
| 101 | `/dashboard/core/auditlog/?o=0` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | الوقت |
| 102 | `/dashboard/core/auditlog/?o=` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات | `/dashboard/core/auditlog/` | cancel |
| 103 | `/dashboard/core/auditlog/46/change/` | 200 |  | إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/` | 2026-12-02 17:25 |
| 104 | `/dashboard/core/auditlog/45/change/` | 200 |  | إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/` | 2026-12-02 17:25 |
| 105 | `/dashboard/core/auditlog/?action__exact=create` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلات لا نتائج (المجموع 4) | `/dashboard/core/auditlog/` | إنشاء |
| 106 | `/dashboard/auth/user/add/?_to_field=id&_popup=1&_source_model=catalog.branch` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/catalog/branch/add/` | addأضف المستخدم آخر |
| 107 | `/dashboard/catalog/customer/add/?_to_field=id&_popup=1&_source_model=sales.payment` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/sales/payment/add/` | addأضف زبون آخر |
| 108 | `/dashboard/catalog/branch/add/?_to_field=id&_popup=1&_source_model=catalog.branch_users` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/auth/user/add/` | addأضف فرع آخر |
| 109 | `/dashboard/sales/sale/31/change/?_changelist_filters=o%3D0.-1` | 200 |  | فاتورة #31 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #31 | `/dashboard/sales/sale/?o=0.-1` | 31 |
| 110 | `/dashboard/sales/sale/32/change/?_changelist_filters=o%3D0.-1` | 200 |  | فاتورة #32 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #32 | `/dashboard/sales/sale/?o=0.-1` | 32 |
| 111 | `/dashboard/sales/sale/34/history/` | 200 |  | تاريخ التغيير: فاتورة #34 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #34 | `/dashboard/sales/sale/34/change/` | history تاريخ |
| 112 | `/dashboard/sales/new/?branch=32` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/sales/34/` | فاتورة جديدة (المستودع) |
| 113 | `/dashboard/sales/sale/33/history/` | 200 |  | تاريخ التغيير: فاتورة #33 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #33 | `/dashboard/sales/sale/33/change/` | history تاريخ |
| 114 | `/dashboard/sales/payment/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/?o=0.-1` | add |
| 115 | `/dashboard/sales/payment/25/change/?_changelist_filters=o%3D0.-1` | 200 |  | دفعة #25 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/?o=0.-1` | 25 |
| 116 | `/dashboard/sales/payment/26/change/?_changelist_filters=o%3D0.-1` | 200 |  | دفعة #26 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/?o=0.-1` | 26 |
| 117 | `/dashboard/sales/payment/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعات | `/dashboard/sales/payment/?o=-1.0` | add |
| 118 | `/dashboard/sales/payment/26/history/` | 200 |  | تاريخ التغيير: دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/26/change/` | history تاريخ |
| 119 | `/dashboard/sales/payment/25/history/` | 200 |  | تاريخ التغيير: دفعة #25 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/25/change/` | history تاريخ |
| 120 | `/dashboard/catalog/customer/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/?o=-1` | add |
| 121 | `/dashboard/catalog/customer/71/change/?_changelist_filters=o%3D-1` | 200 |  | ورشة السلام \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightورشة السلام | `/dashboard/catalog/customer/?o=-1` | ورشة السلام |
| 122 | `/dashboard/catalog/customer/70/change/?_changelist_filters=o%3D-1` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/?o=-1` | محمد الحداد |
| 123 | `/dashboard/catalog/customer/add/?_changelist_filters=o%3D` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/catalog/customer/?o=` | add |
| 124 | `/dashboard/catalog/customer/69/history/` | 200 |  | تاريخ التغيير: أبو أحمد النجار \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightأبو أحمد النجار | `/dashboard/catalog/customer/69/change/` | history تاريخ |
| 125 | `/dashboard/catalog/customer/70/history/` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/70/change/` | history تاريخ |
| 126 | `/dashboard/catalog/product/31/history/` | 200 |  | تاريخ التغيير: خشب زان \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب زان | `/dashboard/catalog/product/31/change/` | history تاريخ |
| 127 | `/dashboard/catalog/product/33/history/` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/catalog/product/33/change/` | history تاريخ |
| 128 | `/dashboard/catalog/product/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/?o=-1` | add |
| 129 | `/dashboard/catalog/product/32/change/?_changelist_filters=o%3D-1` | 200 |  | لوح MDF \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightلوح MDF | `/dashboard/catalog/product/?o=-1` | لوح MDF |
| 130 | `/dashboard/catalog/product/33/change/?_changelist_filters=o%3D-1` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/catalog/product/?o=-1` | خشب صنوبر |
| 131 | `/dashboard/catalog/product/add/?_changelist_filters=o%3D` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصناف | `/dashboard/catalog/product/?o=` | add |
| 132 | `/dashboard/inventory/receipt/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/?o=0.-1` | add |
| 133 | `/dashboard/inventory/receipt/12/change/?_changelist_filters=o%3D0.-1` | 200 |  | سند تنزيل #12 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/?o=0.-1` | 12 |
| 134 | `/dashboard/inventory/receipt/13/change/?_changelist_filters=o%3D0.-1` | 200 |  | سند تنزيل #13 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/?o=0.-1` | 13 |
| 135 | `/dashboard/inventory/receipt/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/?o=-1.0` | add |
| 136 | `/dashboard/inventory/receipt/13/history/` | 200 |  | تاريخ التغيير: سند تنزيل #13 - المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/13/change/` | history تاريخ |
| 137 | `/dashboard/inventory/receipt/12/history/` | 200 |  | تاريخ التغيير: سند تنزيل #12 - فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/12/change/` | history تاريخ |
| 138 | `/dashboard/inventory/transfer/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/?o=0.-1` | add |
| 139 | `/dashboard/inventory/transfer/6/change/?_changelist_filters=o%3D0.-1` | 200 |  | تحويل #6: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/?o=0.-1` | 6 |
| 140 | `/dashboard/inventory/transfer/7/change/?_changelist_filters=o%3D0.-1` | 200 |  | تحويل #7: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/?o=0.-1` | 7 |
| 141 | `/dashboard/inventory/transfer/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/?o=-1.0` | add |
| 142 | `/dashboard/inventory/transfer/7/history/` | 200 |  | تاريخ التغيير: تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/7/change/` | history تاريخ |
| 143 | `/dashboard/inventory/transfer/6/history/` | 200 |  | تاريخ التغيير: تحويل #6: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/6/change/` | history تاريخ |
| 144 | `/dashboard/inventory/stockmovement/80/change/?_changelist_filters=date__year%3D2026` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/?date__year=2026` | 2026-12-02 |
| 145 | `/dashboard/inventory/stockmovement/79/change/?_changelist_filters=date__year%3D2026` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/?date__year=2026` | 2026-12-02 |
| 146 | `/dashboard/inventory/stockmovement/80/history/` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/80/change/` | history تاريخ |
| 147 | `/dashboard/inventory/stockmovement/79/history/` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/79/change/` | history تاريخ |
| 148 | `/dashboard/catalog/branch/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/?o=-1` | add |
| 149 | `/dashboard/catalog/branch/31/change/?_changelist_filters=o%3D-1` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/?o=-1` | فرع القويسمة |
| 150 | `/dashboard/catalog/branch/32/change/?_changelist_filters=o%3D-1` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/?o=-1` | المستودع |
| 151 | `/dashboard/catalog/branch/add/?_changelist_filters=o%3D` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروع | `/dashboard/catalog/branch/?o=` | add |
| 152 | `/dashboard/catalog/branch/32/history/` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/32/change/` | history تاريخ |
| 153 | `/dashboard/catalog/branch/31/history/` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/31/change/` | history تاريخ |
| 154 | `/dashboard/auth/user/add/?_changelist_filters=o%3D-1` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/?o=-1` | add |
| 155 | `/dashboard/auth/user/95/change/?_changelist_filters=o%3D-1` | 200 |  | n_super \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_super | `/dashboard/auth/user/?o=-1` | n_super |
| 156 | `/dashboard/auth/user/96/change/?_changelist_filters=o%3D-1` | 200 |  | n_manager \| تعديل المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_manager | `/dashboard/auth/user/?o=-1` | n_manager |
| 157 | `/dashboard/auth/user/add/?_changelist_filters=o%3D` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمون | `/dashboard/auth/user/?o=` | add |
| 158 | `/dashboard/auth/user/97/history/` | 200 |  | تاريخ التغيير: n_cashier \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_cashier | `/dashboard/auth/user/97/change/` | history تاريخ |
| 159 | `/dashboard/auth/user/97/password/` | 200 |  | غيّر كلمة المرور: n_cashier \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_cashier | `/dashboard/auth/user/97/change/` | إعادة ضبط كلمة المرور |
| 160 | `/dashboard/auth/group/add/?_to_field=id&_popup=1&_source_model=auth.user` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | Available shortcuts | `/dashboard/auth/user/97/change/` | addأضف مجموعة آخر |
| 161 | `/dashboard/auth/user/98/history/` | 200 |  | تاريخ التغيير: n_keeper \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_keeper | `/dashboard/auth/user/98/change/` | history تاريخ |
| 162 | `/dashboard/auth/user/98/password/` | 200 |  | غيّر كلمة المرور: n_keeper \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_keeper | `/dashboard/auth/user/98/change/` | إعادة ضبط كلمة المرور |
| 163 | `/dashboard/auth/group/1/history/` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمجموعاتchevron_rightWarehouse_viewer | `/dashboard/auth/group/1/change/` | history تاريخ |
| 164 | `/dashboard/core/auditlog/46/change/?_changelist_filters=created_at__year%3D2026` | 200 |  | إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/?created_at__year=2026` | 2026-12-02 17:25 |
| 165 | `/dashboard/core/auditlog/45/change/?_changelist_filters=created_at__year%3D2026` | 200 |  | إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/?created_at__year=2026` | 2026-12-02 17:25 |
| 166 | `/dashboard/core/auditlog/46/history/` | 200 |  | تاريخ التغيير: إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/46/change/` | history تاريخ |
| 167 | `/dashboard/core/auditlog/45/history/` | 200 |  | تاريخ التغيير: إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/45/change/` | history تاريخ |
| 168 | `/dashboard/sales/sale/31/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: فاتورة #31 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #31 | `/dashboard/sales/sale/31/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 169 | `/dashboard/sales/sale/32/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: فاتورة #32 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #32 | `/dashboard/sales/sale/32/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 170 | `/dashboard/sales/payment/25/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: دفعة #25 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #25 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/25/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 171 | `/dashboard/sales/payment/26/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightالدفعاتchevron_rightدفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/26/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 172 | `/dashboard/catalog/customer/71/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: ورشة السلام \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightورشة السلام | `/dashboard/catalog/customer/71/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 173 | `/dashboard/catalog/customer/70/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائنchevron_rightمحمد الحداد | `/dashboard/catalog/customer/70/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 174 | `/dashboard/catalog/product/32/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: لوح MDF \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightلوح MDF | `/dashboard/catalog/product/32/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 175 | `/dashboard/catalog/product/33/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالأصنافchevron_rightخشب صنوبر | `/dashboard/catalog/product/33/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 176 | `/dashboard/inventory/receipt/12/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: سند تنزيل #12 - فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/12/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 177 | `/dashboard/inventory/receipt/13/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: سند تنزيل #13 - المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/13/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 178 | `/dashboard/inventory/transfer/6/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: تحويل #6: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/6/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 179 | `/dashboard/inventory/transfer/7/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/7/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 180 | `/dashboard/inventory/stockmovement/80/history/?_changelist_filters=date__year%3D2026` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/80/change/?_changelist_filters=date__year%3D2026` | history تاريخ |
| 181 | `/dashboard/inventory/stockmovement/79/history/?_changelist_filters=date__year%3D2026` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/79/change/?_changelist_filters=date__year%3D2026` | history تاريخ |
| 182 | `/dashboard/catalog/branch/31/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightفرع القويسمة | `/dashboard/catalog/branch/31/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 183 | `/dashboard/catalog/branch/32/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالفروعchevron_rightالمستودع | `/dashboard/catalog/branch/32/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 184 | `/dashboard/auth/user/95/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: n_super \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_super | `/dashboard/auth/user/95/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 185 | `/dashboard/auth/user/96/history/?_changelist_filters=o%3D-1` | 200 |  | تاريخ التغيير: n_manager \| عبر المحيط للأخشاب | المصادقة والتفويضchevron_rightالمستخدمونchevron_rightN_manager | `/dashboard/auth/user/96/change/?_changelist_filters=o%3D-1` | history تاريخ |
| 186 | `/dashboard/core/auditlog/46/history/?_changelist_filters=created_at__year%3D2026` | 200 |  | تاريخ التغيير: إلغاء - دفعة #26 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - دفعة #26 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/46/change/?_changelist_filters=created_at__year%3D2026` | history تاريخ |
| 187 | `/dashboard/core/auditlog/45/history/?_changelist_filters=created_at__year%3D2026` | 200 |  | تاريخ التغيير: إلغاء - تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | النظامchevron_rightسجل التعديلاتchevron_rightإلغاء - تحويل #7: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/45/change/?_changelist_filters=created_at__year%3D2026` | history تاريخ |

#### روابط سُجّلت ولم تُفتح (377)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/new/` | `/dashboard/sales/new/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stock/` | `/dashboard/inventory/stock/` | عرض | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/` | `/dashboard/inventory/receipt/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/` | `/dashboard/inventory/transfer/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/` | `/dashboard/catalog/branch/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/add/` | `/dashboard/catalog/product/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/add/` | `/dashboard/catalog/customer/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/add/` | `/dashboard/catalog/branch/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/add/` | `/dashboard/sales/payment/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/add/` | `/dashboard/inventory/transfer/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/add/` | `/dashboard/inventory/receipt/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/add/` | `/dashboard/auth/group/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/add/` | `/dashboard/auth/user/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/34/change/` | `/dashboard/sales/sale/34/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/sales/sale/34/change/` | `/dashboard/sales/sale/34/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/26/change/` | `/dashboard/sales/payment/26/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/25/change/` | `/dashboard/sales/payment/25/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/customer/69/change/` | `/dashboard/catalog/customer/69/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/70/change/` | `/dashboard/catalog/customer/70/delete/` | احذف زبون | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/product/31/change/` | `/dashboard/catalog/product/31/delete/` | احذف صنف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/product/31/change/` | `/dashboard/catalog/product/31/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/13/change/` | `/dashboard/inventory/receipt/13/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/12/change/` | `/dashboard/inventory/receipt/12/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/transfer/7/change/` | `/dashboard/inventory/transfer/7/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/6/change/` | `/dashboard/inventory/transfer/6/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/stockmovement/80/change/` | `/dashboard/inventory/stockmovement/80/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/32/change/` | `/dashboard/catalog/branch/32/delete/` | احذف فرع | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/branch/32/change/` | `/dashboard/catalog/branch/32/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/97/change/` | `/dashboard/auth/user/97/delete/` | احذف المستخدم | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/user/97/change/` | `/dashboard/auth/user/97/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/delete/` | احذف مجموعة | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/46/change/` | `/dashboard/core/auditlog/46/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/97/password/` | `/dashboard/auth/user/97/password/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |

## كاشير

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (1)

- `/dashboard/search/` (`admin:search`)

### كل الصفحات (28)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/sales/new/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/sales/new/` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/` | تحويل من / |
| 4 | `/dashboard/sales/sale/` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/` | receipt_long فواتير البيع |
| 5 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 6 | `/dashboard/catalog/` | 200 |  | إدارة البيانات الأساسية \| عبر المحيط للأخشاب | إدارة البيانات الأساسية | `/dashboard/` | البيانات الأساسية |
| 7 | `/dashboard/catalog/customer/add/` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | البيانات الأساسيةchevron_rightالزبائن | `/dashboard/` | add |
| 8 | `/dashboard/sales/` | 200 |  | إدارة المبيعات والحسابات \| عبر المحيط للأخشاب | إدارة المبيعات والحسابات | `/dashboard/` | المبيعات والحسابات |
| 9 | `/dashboard/sales/sale/?o=0.-1` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | الرقم |
| 10 | `/dashboard/sales/sale/?o=-1.0` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | arrow_circle_up |
| 11 | `/dashboard/sales/sale/34/change/` | 200 |  | فاتورة #34 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #34 | `/dashboard/sales/sale/` | 34 |
| 12 | `/dashboard/sales/34/` | 200 |  | فاتورة رقم 34 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | عرض |
| 13 | `/dashboard/sales/34/print/a4/` | 200 |  | فاتورة #34 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 14 | `/dashboard/sales/34/print/receipt/` | 200 |  | فاتورة #34 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 15 | `/dashboard/sales/sale/33/change/` | 200 |  | فاتورة #33 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #33 | `/dashboard/sales/sale/` | 33 |
| 16 | `/dashboard/sales/33/` | 200 |  | فاتورة رقم 33 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع | `/dashboard/sales/sale/` | عرض |
| 17 | `/dashboard/sales/33/print/a4/` | 200 |  | فاتورة #33 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 18 | `/dashboard/sales/33/print/receipt/` | 200 |  | فاتورة #33 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 19 | `/dashboard/sales/sale/?status__exact=active` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع 3 نتائج (المجموع 4) | `/dashboard/sales/sale/` | نشط |
| 20 | `/dashboard/sales/sale/?status__exact=cancelled` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع نتيجة واحدة (المجموع 4) | `/dashboard/sales/sale/` | ملغى |
| 21 | `/dashboard/sales/sale/?kind__exact=cash` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيع نتيجتان (المجموع 4) | `/dashboard/sales/sale/` | كاش |
| 22 | `/dashboard/sales/sale/31/change/?_changelist_filters=o%3D0.-1` | 200 |  | فاتورة #31 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #31 | `/dashboard/sales/sale/?o=0.-1` | 31 |
| 23 | `/dashboard/sales/sale/32/change/?_changelist_filters=o%3D0.-1` | 200 |  | فاتورة #32 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #32 | `/dashboard/sales/sale/?o=0.-1` | 32 |
| 24 | `/dashboard/sales/sale/34/history/` | 200 |  | تاريخ التغيير: فاتورة #34 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #34 | `/dashboard/sales/sale/34/change/` | history تاريخ |
| 25 | `/dashboard/sales/new/?branch=32` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/sales/34/` | فاتورة جديدة (المستودع) |
| 26 | `/dashboard/sales/sale/33/history/` | 200 |  | تاريخ التغيير: فاتورة #33 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #33 | `/dashboard/sales/sale/33/change/` | history تاريخ |
| 27 | `/dashboard/sales/sale/31/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: فاتورة #31 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #31 | `/dashboard/sales/sale/31/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 28 | `/dashboard/sales/sale/32/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: فاتورة #32 \| عبر المحيط للأخشاب | المبيعات والحساباتchevron_rightفواتير البيعchevron_rightفاتورة #32 | `/dashboard/sales/sale/32/change/?_changelist_filters=o%3D0.-1` | history تاريخ |

#### روابط سُجّلت ولم تُفتح (43)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/new/` | `/dashboard/sales/new/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/add/` | `/dashboard/catalog/customer/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/34/change/` | `/dashboard/sales/sale/34/change/` |  | نموذج POST (يغيّر البيانات) |

## أمين مخزن

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (1)

- `/dashboard/search/` (`admin:search`)

### كل الصفحات (55)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/inventory/stock/` | 200 |  | الكميات المتوفرة \| عبر المحيط للأخشاب | الكميات المتوفرة | `/dashboard/` | warehouse الكميات المتوفرة |
| 4 | `/dashboard/inventory/receipt/` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/` | move_to_inbox سندات التنزيل |
| 5 | `/dashboard/inventory/transfer/` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/` | swap_horiz التحويلات بين الفروع |
| 6 | `/dashboard/inventory/stockmovement/` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/` | sync_alt حركات المخزون |
| 7 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 8 | `/dashboard/inventory/` | 200 |  | إدارة المخزون \| عبر المحيط للأخشاب | إدارة المخزون | `/dashboard/` | المخزون |
| 9 | `/dashboard/inventory/transfer/add/` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/` | add |
| 10 | `/dashboard/inventory/receipt/add/` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/` | add |
| 11 | `/dashboard/inventory/stock/print/` | 200 |  | تقرير المخزون — عبر المحيط للأخشاب | عبر المحيط للأخشاب — تقرير المخزون | `/dashboard/inventory/stock/` | طباعة |
| 12 | `/dashboard/inventory/stock/export/` | 200 |  |  |  | `/dashboard/inventory/stock/` | تصدير Excel (CSV) |
| 13 | `/dashboard/inventory/receipt/?o=0.-1` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/` | الرقم |
| 14 | `/dashboard/inventory/receipt/?o=-1.0` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/` | arrow_circle_up |
| 15 | `/dashboard/inventory/receipt/13/change/` | 200 |  | سند تنزيل #13 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/` | 13 |
| 16 | `/dashboard/inventory/receipt/12/change/` | 200 |  | سند تنزيل #12 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/` | 12 |
| 17 | `/dashboard/inventory/receipt/?status__exact=active` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | نشط |
| 18 | `/dashboard/inventory/receipt/?status__exact=cancelled` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | ملغى |
| 19 | `/dashboard/inventory/receipt/?branch__id__exact=32` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل نتيجة واحدة (المجموع 2) | `/dashboard/inventory/receipt/` | المستودع |
| 20 | `/dashboard/inventory/transfer/?o=0.-1` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/` | الرقم |
| 21 | `/dashboard/inventory/transfer/?o=-1.0` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/` | arrow_circle_up |
| 22 | `/dashboard/inventory/transfer/7/change/` | 200 |  | تحويل #7: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/` | 7 |
| 23 | `/dashboard/inventory/transfer/6/change/` | 200 |  | تحويل #6: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/` | 6 |
| 24 | `/dashboard/inventory/transfer/?status__exact=active` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | نشط |
| 25 | `/dashboard/inventory/transfer/?status__exact=cancelled` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | ملغى |
| 26 | `/dashboard/inventory/transfer/?from_branch__id__exact=32` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع نتيجة واحدة (المجموع 2) | `/dashboard/inventory/transfer/` | المستودع |
| 27 | `/dashboard/inventory/stockmovement/?date__year=2026` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | arrow_back 2026 |
| 28 | `/dashboard/inventory/stockmovement/?date__day=2&date__month=12&date__year=2026` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | 2 ديسمبر |
| 29 | `/dashboard/inventory/stockmovement/?o=0` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | التاريخ |
| 30 | `/dashboard/inventory/stockmovement/?o=` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون | `/dashboard/inventory/stockmovement/` | cancel |
| 31 | `/dashboard/inventory/stockmovement/80/change/` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 32 | `/dashboard/inventory/stockmovement/79/change/` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 33 | `/dashboard/inventory/stockmovement/?branch__id__exact=32` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزون 6 نتائج (المجموع 15) | `/dashboard/inventory/stockmovement/` | المستودع |
| 34 | `/dashboard/inventory/receipt/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/?o=0.-1` | add |
| 35 | `/dashboard/inventory/receipt/12/change/?_changelist_filters=o%3D0.-1` | 200 |  | سند تنزيل #12 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/?o=0.-1` | 12 |
| 36 | `/dashboard/inventory/receipt/13/change/?_changelist_filters=o%3D0.-1` | 200 |  | سند تنزيل #13 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/?o=0.-1` | 13 |
| 37 | `/dashboard/inventory/receipt/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيل | `/dashboard/inventory/receipt/?o=-1.0` | add |
| 38 | `/dashboard/inventory/receipt/13/history/` | 200 |  | تاريخ التغيير: سند تنزيل #13 - المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/13/change/` | history تاريخ |
| 39 | `/dashboard/inventory/receipt/12/history/` | 200 |  | تاريخ التغيير: سند تنزيل #12 - فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/12/change/` | history تاريخ |
| 40 | `/dashboard/inventory/transfer/add/?_changelist_filters=o%3D0.-1` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/?o=0.-1` | add |
| 41 | `/dashboard/inventory/transfer/6/change/?_changelist_filters=o%3D0.-1` | 200 |  | تحويل #6: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/?o=0.-1` | 6 |
| 42 | `/dashboard/inventory/transfer/7/change/?_changelist_filters=o%3D0.-1` | 200 |  | تحويل #7: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/?o=0.-1` | 7 |
| 43 | `/dashboard/inventory/transfer/add/?_changelist_filters=o%3D-1.0` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروع | `/dashboard/inventory/transfer/?o=-1.0` | add |
| 44 | `/dashboard/inventory/transfer/7/history/` | 200 |  | تاريخ التغيير: تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/7/change/` | history تاريخ |
| 45 | `/dashboard/inventory/transfer/6/history/` | 200 |  | تاريخ التغيير: تحويل #6: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/6/change/` | history تاريخ |
| 46 | `/dashboard/inventory/stockmovement/80/change/?_changelist_filters=date__year%3D2026` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/?date__year=2026` | 2026-12-02 |
| 47 | `/dashboard/inventory/stockmovement/79/change/?_changelist_filters=date__year%3D2026` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/?date__year=2026` | 2026-12-02 |
| 48 | `/dashboard/inventory/stockmovement/80/history/` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/80/change/` | history تاريخ |
| 49 | `/dashboard/inventory/stockmovement/79/history/` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/79/change/` | history تاريخ |
| 50 | `/dashboard/inventory/receipt/12/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: سند تنزيل #12 - فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #12 - فرع القويسمة | `/dashboard/inventory/receipt/12/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 51 | `/dashboard/inventory/receipt/13/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: سند تنزيل #13 - المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightسندات التنزيلchevron_rightسند تنزيل #13 - المستودع | `/dashboard/inventory/receipt/13/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 52 | `/dashboard/inventory/transfer/6/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: تحويل #6: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #6: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/6/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 53 | `/dashboard/inventory/transfer/7/history/?_changelist_filters=o%3D0.-1` | 200 |  | تاريخ التغيير: تحويل #7: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | المخزونchevron_rightالتحويلات بين الفروعchevron_rightتحويل #7: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/7/change/?_changelist_filters=o%3D0.-1` | history تاريخ |
| 54 | `/dashboard/inventory/stockmovement/80/history/?_changelist_filters=date__year%3D2026` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/80/change/?_changelist_filters=date__year%3D2026` | history تاريخ |
| 55 | `/dashboard/inventory/stockmovement/79/history/?_changelist_filters=date__year%3D2026` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | المخزونchevron_rightحركات المخزونchevron_rightتحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/79/change/?_changelist_filters=date__year%3D2026` | history تاريخ |

#### روابط سُجّلت ولم تُفتح (100)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stock/` | `/dashboard/inventory/stock/` | عرض | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/receipt/` | `/dashboard/inventory/receipt/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/` | `/dashboard/inventory/transfer/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` | search | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/add/` | `/dashboard/inventory/transfer/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/add/` | `/dashboard/inventory/receipt/add/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/13/change/` | `/dashboard/inventory/receipt/13/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/12/change/` | `/dashboard/inventory/receipt/12/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/transfer/7/change/` | `/dashboard/inventory/transfer/7/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/6/change/` | `/dashboard/inventory/transfer/6/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/stockmovement/80/change/` | `/dashboard/inventory/stockmovement/80/change/` |  | نموذج POST (يغيّر البيانات) |

## زائر

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (2)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

| الصفحة | العنوان | روابط | عودة |
|---|---|---|---|
| `/dashboard/login/?next=/` | ادخل \| عبر المحيط للأخشاب | 0 | ❌ |
| `/dashboard/login/?next=/dashboard/` | ادخل \| عبر المحيط للأخشاب | 0 | ❌ |

### يفتحها مباشرة (200) ولا يصلها بالنقر (0)

لا شيء.

### كل الصفحات (4)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/login/?next=/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 302 | /dashboard/login/?next=/dashboard/ |  |  | `—` | نقطة البداية |
| 3 | `/dashboard/login/?next=/` | 200 |  | ادخل \| عبر المحيط للأخشاب | Welcome back to عبر المحيط للأخشاب | `/` | تحويل من / |
| 4 | `/dashboard/login/?next=/dashboard/` | 200 |  | ادخل \| عبر المحيط للأخشاب | Welcome back to عبر المحيط للأخشاب | `/dashboard/` | تحويل من /dashboard/ |

#### روابط سُجّلت ولم تُفتح (2)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/login/?next=/` | `/dashboard/login/?next=/` | ادخل | نموذج POST (يغيّر البيانات) |
