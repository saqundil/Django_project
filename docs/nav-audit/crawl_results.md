# نتائج الزاحف

مولّدة آليًا من `core/tests_nav_audit.py` (`NavCrawlTests.test_crawl`)، بطلبات GET حقيقية على قاعدة الاختبار. لا تعدّلها يدويًا: أعد تشغيل الاختبار.

نقاط البداية: `/`, `/dashboard/`. الحد: أول 2 روابط لكل (اسم رابط + مفاتيح query)، و6 كحد أعلى لكل اسم. الروابط التي تغيّر البيانات (حذف، إلغاء، خروج، نماذج POST) سُجّلت ولم تُفتح.

## سلامة البيانات

عدد الجداول المفحوصة: 18. **لم يتغيّر عدد السجلات في أي جدول.**

## ملخص لكل دور

| الدور | صفحات مفتوحة | روابط مسجّلة | لم تُفتح (تغيّر البيانات/نماذج) | روابط ميتة | صفحات مسدودة/بلا عودة | يفتحها مباشرة ولم يصلها بالنقر |
|---|---|---|---|---|---|---|
| superuser | 195 | 7735 | 394 | 0 | 0 | 0 |
| مدير | 195 | 7735 | 394 | 0 | 0 | 0 |
| كاشير | 28 | 521 | 43 | 0 | 0 | 0 |
| أمين مخزن | 55 | 1288 | 100 | 0 | 0 | 0 |
| زائر | 4 | 6 | 2 | 0 | 0 | 0 |

## تغطية الروابط (`get_resolver()`)

95 نمطًا. ✅ = وصله الدور بالنقر، · = لم يصله. العمود "مباشر" = كود الحالة عند فتح الرابط مكتوبًا يدويًا لكل دور (بنفس الترتيب)؛ "—" = رابط يغيّر البيانات لم يُطلب.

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
| `dashboard/` | `admin:index` | ✅ | ✅ | ✅ | ✅ | ✅ | 200/200/200/200/302 |
| `dashboard/login/` | `admin:login` | · | · | · | · | ✅ | 302/302/302/302/200 |
| `dashboard/logout/` | `admin:logout` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/password_change/` | `admin:password_change` | ✅ | ✅ | ✅ | ✅ | · | 200/200/200/200/302 |
| `dashboard/password_change/done/` | `admin:password_change_done` | · | · | · | · | · | 200/200/200/200/302 |
| `dashboard/autocomplete/` | `admin:autocomplete` | · | · | · | · | · | 403/403/403/403/302 |
| `dashboard/jsi18n/` | `admin:jsi18n` | · | · | · | · | · | 200/200/200/200/302 |
| `dashboard/r/<path:content_type_id>/<path:object_id>/` | `admin:view_on_site` | · | · | · | · | · | 302/302/302/302/302 |
| `dashboard/auth/group/` | `admin:auth_group_changelist` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/add/` | `admin:auth_group_add` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/<path:object_id>/history/` | `admin:auth_group_history` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/<path:object_id>/delete/` | `admin:auth_group_delete` | · | · | · | · | · | —/—/—/—/— |
| `dashboard/auth/group/<path:object_id>/change/` | `admin:auth_group_change` | ✅ | ✅ | · | · | · | 200/200/403/403/302 |
| `dashboard/auth/group/<path:object_id>/` | `—` | · | · | · | · | · | 302/302/302/302/302 |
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
| `dashboard/(?P<app_label>auth\|core\|catalog\|inventory\|sales)/$` | `admin:app_list` | ✅ | ✅ | ✅ | ✅ | · | 200/200/200/404/302 |
| `dashboard/(?P<url>.*)$` | `—` | · | · | · | · | · | 404/404/404/404/302 |
| `(?P<old_prefix>admin\|sales\|inventory)/(?P<rest>.*)$` | `—` | · | · | · | · | · | 301/301/301/301/301 |

### لم يُفتح بالنقر لأي دور (40 = 10 مرتبط ولم يُفتح عمدًا + 30 بلا أي رابط)

#### روابطها موجودة في الواجهة لكنها تغيّر البيانات فلم تُفتح (10)

- `dashboard/logout/` (`admin:logout`) — الرابط ظاهر لـ: كاشير, أمين مخزن, مدير, superuser
- `dashboard/auth/group/<path:object_id>/delete/` (`admin:auth_group_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/auth/user/<path:object_id>/delete/` (`admin:auth_user_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/catalog/branch/<path:object_id>/delete/` (`admin:catalog_branch_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/catalog/product/<path:object_id>/delete/` (`admin:catalog_product_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/catalog/customer/<path:object_id>/delete/` (`admin:catalog_customer_delete`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/inventory/receipt/<path:object_id>/cancel/` (`admin:inventory_receipt_cancel`) — الرابط ظاهر لـ: أمين مخزن, مدير, superuser
- `dashboard/inventory/transfer/<path:object_id>/cancel/` (`admin:inventory_transfer_cancel`) — الرابط ظاهر لـ: أمين مخزن, مدير, superuser
- `dashboard/sales/sale/<path:object_id>/cancel/` (`admin:sales_sale_cancel`) — الرابط ظاهر لـ: مدير, superuser
- `dashboard/sales/payment/<path:object_id>/cancel/` (`admin:sales_payment_cancel`) — الرابط ظاهر لـ: مدير, superuser

#### لا رابط إليها في أي صفحة (30)

| النمط | الاسم | التصنيف | يفتحها مباشرة (200) |
|---|---|---|---|
| `(?P<old_prefix>admin\|sales\|inventory)/(?P<rest>.*)$` | `—` | ❌ صفحة | — |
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

### يفتحها مباشرة (200) ولا يصلها بالنقر (0)

لا شيء.

### كل الصفحات (195)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/sales/new/` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/` | شاشة البيع |
| 4 | `/dashboard/inventory/stock/` | 200 |  | الكميات المتوفرة \| عبر المحيط للأخشاب | الكميات المتوفرة | `/dashboard/` | الكميات المتوفرة |
| 5 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 6 | `/dashboard/catalog/` | 200 |  | إدارة البيانات الأساسية \| عبر المحيط للأخشاب | إدارة البيانات الأساسية | `/dashboard/` | البيانات الأساسية |
| 7 | `/dashboard/catalog/product/` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/` | الأصناف |
| 8 | `/dashboard/catalog/product/add/` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | إضافة صنف | `/dashboard/` | أضف |
| 9 | `/dashboard/catalog/customer/` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/` | الزبائن |
| 10 | `/dashboard/catalog/customer/add/` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/` | أضف |
| 11 | `/dashboard/catalog/branch/` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/` | الفروع |
| 12 | `/dashboard/catalog/branch/add/` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/` | أضف |
| 13 | `/dashboard/sales/` | 200 |  | إدارة المبيعات والحسابات \| عبر المحيط للأخشاب | إدارة المبيعات والحسابات | `/dashboard/` | المبيعات والحسابات |
| 14 | `/dashboard/sales/payment/` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/` | الدفعات |
| 15 | `/dashboard/sales/payment/add/` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | إضافة دفعة | `/dashboard/` | أضف |
| 16 | `/dashboard/sales/sale/` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/` | فواتير البيع |
| 17 | `/dashboard/inventory/transfer/` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/` | التحويلات بين الفروع |
| 18 | `/dashboard/inventory/transfer/add/` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/` | أضف |
| 19 | `/dashboard/inventory/stockmovement/` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/` | حركات المخزون |
| 20 | `/dashboard/inventory/receipt/` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/` | سندات التنزيل |
| 21 | `/dashboard/inventory/receipt/add/` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/` | أضف |
| 22 | `/dashboard/auth/group/` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | اختر مجموعة لتغييره | `/dashboard/` | المجموعات |
| 23 | `/dashboard/auth/group/add/` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/` | أضف |
| 24 | `/dashboard/auth/user/` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/` | المستخدمون |
| 25 | `/dashboard/auth/user/add/` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/` | أضف |
| 26 | `/dashboard/core/auditlog/` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/` | سجل التعديلات |
| 27 | `/dashboard/inventory/stock/print/` | 200 |  | تقرير المخزون — عبر المحيط للأخشاب | عبر المحيط للأخشاب — تقرير المخزون | `/dashboard/inventory/stock/` | طباعة |
| 28 | `/dashboard/inventory/stock/export/` | 200 |  |  |  | `/dashboard/inventory/stock/` | تصدير Excel (CSV) |
| 29 | `/dashboard/catalog/product/1/change/` | 200 |  | خشب زان \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/inventory/stock/` | خشب زان |
| 30 | `/dashboard/catalog/product/3/change/` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/inventory/stock/` | خشب صنوبر |
| 31 | `/dashboard/catalog/product/?_facets=True` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | إظهار الأعداد |
| 32 | `/dashboard/catalog/product/?category=%D8%A3%D9%84%D9%88%D8%A7%D8%AD` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | ألواح |
| 33 | `/dashboard/catalog/product/?category=%D8%AE%D8%B4%D8%A8` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | خشب |
| 34 | `/dashboard/catalog/product/?is_active__exact=1` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | نعم |
| 35 | `/dashboard/catalog/product/?is_active__exact=0` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | لا |
| 36 | `/dashboard/catalog/customer/?_facets=True` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` | إظهار الأعداد |
| 37 | `/dashboard/catalog/customer/?is_active__exact=1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` | نعم |
| 38 | `/dashboard/catalog/customer/?is_active__exact=0` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` | لا |
| 39 | `/dashboard/catalog/customer/?o=` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` |  |
| 40 | `/dashboard/catalog/customer/?o=-1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` |  |
| 41 | `/dashboard/catalog/customer/1/change/` | 200 |  | أبو أحمد النجار \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/` | أبو أحمد النجار |
| 42 | `/dashboard/catalog/customer/2/change/` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/` | محمد الحداد |
| 43 | `/dashboard/catalog/branch/?_facets=True` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | إظهار الأعداد |
| 44 | `/dashboard/catalog/branch/?kind__exact=warehouse` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | مستودع |
| 45 | `/dashboard/catalog/branch/?kind__exact=shop` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | فرع |
| 46 | `/dashboard/catalog/branch/?is_active__exact=1` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | نعم |
| 47 | `/dashboard/catalog/branch/?is_active__exact=0` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | لا |
| 48 | `/dashboard/catalog/branch/2/change/` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/` | المستودع |
| 49 | `/dashboard/catalog/branch/1/change/` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/` | فرع القويسمة |
| 50 | `/dashboard/auth/user/add/?_to_field=id&_popup=1&_source_model=catalog.branch` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/catalog/branch/add/` |  |
| 51 | `/dashboard/sales/payment/?_facets=True` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | إظهار الأعداد |
| 52 | `/dashboard/sales/payment/?status__exact=active` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | نشط |
| 53 | `/dashboard/sales/payment/?status__exact=cancelled` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | ملغى |
| 54 | `/dashboard/sales/payment/?method__exact=cash` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | نقدًا |
| 55 | `/dashboard/sales/payment/?method__exact=cheque` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | شيك |
| 56 | `/dashboard/sales/payment/2/change/` | 200 |  | دفعة #2 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/` | 2 |
| 57 | `/dashboard/sales/payment/1/change/` | 200 |  | دفعة #1 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/` | 1 |
| 58 | `/dashboard/catalog/customer/add/?_to_field=id&_popup=1&_source_model=sales.payment` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/sales/payment/add/` |  |
| 59 | `/dashboard/sales/sale/?_facets=True` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | إظهار الأعداد |
| 60 | `/dashboard/sales/sale/?status__exact=active` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | نشط |
| 61 | `/dashboard/sales/sale/?status__exact=cancelled` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | ملغى |
| 62 | `/dashboard/sales/sale/?kind__exact=cash` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | كاش |
| 63 | `/dashboard/sales/sale/?kind__exact=credit` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | على الحساب |
| 64 | `/dashboard/sales/sale/4/change/` | 200 |  | فاتورة #4 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/` | 4 |
| 65 | `/dashboard/sales/4/` | 200 |  | فاتورة رقم 4 \| عبر المحيط للأخشاب | فاتورة بيع رقم 4 | `/dashboard/sales/sale/` | عرض |
| 66 | `/dashboard/sales/4/print/a4/` | 200 |  | فاتورة #4 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 67 | `/dashboard/sales/4/print/receipt/` | 200 |  | فاتورة #4 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 68 | `/dashboard/sales/sale/3/change/` | 200 |  | فاتورة #3 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/` | 3 |
| 69 | `/dashboard/sales/3/` | 200 |  | فاتورة رقم 3 \| عبر المحيط للأخشاب | فاتورة بيع رقم 3 | `/dashboard/sales/sale/` | عرض |
| 70 | `/dashboard/sales/3/print/a4/` | 200 |  | فاتورة #3 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 71 | `/dashboard/sales/3/print/receipt/` | 200 |  | فاتورة #3 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 72 | `/dashboard/inventory/transfer/?_facets=True` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | إظهار الأعداد |
| 73 | `/dashboard/inventory/transfer/?status__exact=active` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | نشط |
| 74 | `/dashboard/inventory/transfer/?status__exact=cancelled` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | ملغى |
| 75 | `/dashboard/inventory/transfer/?from_branch__id__exact=2` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | المستودع |
| 76 | `/dashboard/inventory/transfer/?from_branch__id__exact=1` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | فرع القويسمة |
| 77 | `/dashboard/inventory/transfer/2/change/` | 200 |  | تحويل #2: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | عرض تحويل | `/dashboard/inventory/transfer/` | 2 |
| 78 | `/dashboard/inventory/transfer/1/change/` | 200 |  | تحويل #1: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | تعديل تحويل | `/dashboard/inventory/transfer/` | 1 |
| 79 | `/dashboard/inventory/stockmovement/?_facets=True` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | إظهار الأعداد |
| 80 | `/dashboard/inventory/stockmovement/?branch__id__exact=2` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | المستودع |
| 81 | `/dashboard/inventory/stockmovement/?branch__id__exact=1` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | فرع القويسمة |
| 82 | `/dashboard/inventory/stockmovement/?kind__exact=opening` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | رصيد افتتاحي |
| 83 | `/dashboard/inventory/stockmovement/?kind__exact=receipt` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | تنزيل بضاعة |
| 84 | `/dashboard/inventory/stockmovement/18/change/` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 85 | `/dashboard/inventory/stockmovement/17/change/` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 86 | `/dashboard/inventory/receipt/1/change/` | 200 |  | سند تنزيل #1 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | تعديل سند تنزيل | `/dashboard/inventory/stockmovement/` | سند تنزيل #1 - فرع القويسمة |
| 87 | `/dashboard/inventory/receipt/?_facets=True` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | إظهار الأعداد |
| 88 | `/dashboard/inventory/receipt/?status__exact=active` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | نشط |
| 89 | `/dashboard/inventory/receipt/?status__exact=cancelled` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | ملغى |
| 90 | `/dashboard/inventory/receipt/?branch__id__exact=2` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | المستودع |
| 91 | `/dashboard/inventory/receipt/?branch__id__exact=1` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | فرع القويسمة |
| 92 | `/dashboard/inventory/receipt/2/change/` | 200 |  | سند تنزيل #2 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | عرض سند تنزيل | `/dashboard/inventory/receipt/` | 2 |
| 93 | `/dashboard/auth/group/?o=1` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | اختر مجموعة لتغييره | `/dashboard/auth/group/` | مجموعة |
| 94 | `/dashboard/auth/group/1/change/` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | تعديل مجموعة | `/dashboard/auth/group/` | warehouse_viewer |
| 95 | `/dashboard/auth/user/?_facets=True` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | إظهار الأعداد |
| 96 | `/dashboard/auth/user/?is_staff__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | نعم |
| 97 | `/dashboard/auth/user/?is_staff__exact=0` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | لا |
| 98 | `/dashboard/auth/user/?is_superuser__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | نعم |
| 99 | `/dashboard/auth/user/?is_superuser__exact=0` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | لا |
| 100 | `/dashboard/auth/user/3/change/` | 200 |  | n_cashier \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/` | n_cashier |
| 101 | `/dashboard/auth/user/4/change/` | 200 |  | n_keeper \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/` | n_keeper |
| 102 | `/dashboard/catalog/branch/add/?_to_field=id&_popup=1&_source_model=catalog.branch_users` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/auth/user/add/` |  |
| 103 | `/dashboard/core/auditlog/?_facets=True` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | إظهار الأعداد |
| 104 | `/dashboard/core/auditlog/?action__exact=create` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | إنشاء |
| 105 | `/dashboard/core/auditlog/?action__exact=update` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | تعديل |
| 106 | `/dashboard/core/auditlog/?user__id__exact=1` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | n_super |
| 107 | `/dashboard/core/auditlog/?user__isnull=True` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | - |
| 108 | `/dashboard/core/auditlog/4/change/` | 200 |  | إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/` | 2026-12-02 16:58 |
| 109 | `/dashboard/core/auditlog/3/change/` | 200 |  | إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/` | 2026-12-02 16:58 |
| 110 | `/dashboard/catalog/product/1/history/` | 200 |  | تاريخ التغيير: خشب زان \| عبر المحيط للأخشاب | تاريخ التغيير: خشب زان | `/dashboard/catalog/product/1/change/` | تاريخ |
| 111 | `/dashboard/catalog/product/3/history/` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | تاريخ التغيير: خشب صنوبر | `/dashboard/catalog/product/3/change/` | تاريخ |
| 112 | `/dashboard/catalog/product/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | إضافة صنف | `/dashboard/catalog/product/?_facets=True` | أضف صنف |
| 113 | `/dashboard/catalog/product/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | خشب زان \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/catalog/product/?_facets=True` | خشب زان |
| 114 | `/dashboard/catalog/product/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/catalog/product/?_facets=True` | خشب صنوبر |
| 115 | `/dashboard/catalog/product/add/?_changelist_filters=category%3D%25D8%25A3%25D9%2584%25D9%2588%25D8%25A7%25D8%25AD` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | إضافة صنف | `/dashboard/catalog/product/?category=%D8%A3%D9%84%D9%88%D8%A7%D8%AD` | أضف صنف |
| 116 | `/dashboard/catalog/customer/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/catalog/customer/?_facets=True` | أضف زبون |
| 117 | `/dashboard/catalog/customer/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | أبو أحمد النجار \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/?_facets=True` | أبو أحمد النجار |
| 118 | `/dashboard/catalog/customer/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/?_facets=True` | محمد الحداد |
| 119 | `/dashboard/catalog/customer/add/?_changelist_filters=is_active__exact%3D1` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/catalog/customer/?is_active__exact=1` | أضف زبون |
| 120 | `/dashboard/catalog/customer/1/history/` | 200 |  | تاريخ التغيير: أبو أحمد النجار \| عبر المحيط للأخشاب | تاريخ التغيير: أبو أحمد النجار | `/dashboard/catalog/customer/1/change/` | تاريخ |
| 121 | `/dashboard/catalog/customer/2/history/` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | تاريخ التغيير: محمد الحداد | `/dashboard/catalog/customer/2/change/` | تاريخ |
| 122 | `/dashboard/catalog/branch/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/catalog/branch/?_facets=True` | أضف فرع |
| 123 | `/dashboard/catalog/branch/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/?_facets=True` | المستودع |
| 124 | `/dashboard/catalog/branch/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/?_facets=True` | فرع القويسمة |
| 125 | `/dashboard/catalog/branch/add/?_changelist_filters=kind__exact%3Dwarehouse` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/catalog/branch/?kind__exact=warehouse` | أضف فرع |
| 126 | `/dashboard/catalog/branch/2/history/` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: المستودع | `/dashboard/catalog/branch/2/change/` | تاريخ |
| 127 | `/dashboard/catalog/branch/1/history/` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: فرع القويسمة | `/dashboard/catalog/branch/1/change/` | تاريخ |
| 128 | `/dashboard/sales/payment/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | إضافة دفعة | `/dashboard/sales/payment/?_facets=True` | أضف دفعة |
| 129 | `/dashboard/sales/payment/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | دفعة #2 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/?_facets=True` | 2 |
| 130 | `/dashboard/sales/payment/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | دفعة #1 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/?_facets=True` | 1 |
| 131 | `/dashboard/sales/payment/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | إضافة دفعة | `/dashboard/sales/payment/?status__exact=active` | أضف دفعة |
| 132 | `/dashboard/sales/payment/2/history/` | 200 |  | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/2/change/` | تاريخ |
| 133 | `/dashboard/sales/payment/1/history/` | 200 |  | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/1/change/` | تاريخ |
| 134 | `/dashboard/sales/sale/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فاتورة #4 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/?_facets=True` | 4 |
| 135 | `/dashboard/sales/sale/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فاتورة #3 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/?_facets=True` | 3 |
| 136 | `/dashboard/sales/sale/4/history/` | 200 |  | تاريخ التغيير: فاتورة #4 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #4 | `/dashboard/sales/sale/4/change/` | تاريخ |
| 137 | `/dashboard/sales/new/?branch=2` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/sales/4/` | فاتورة جديدة (المستودع) |
| 138 | `/dashboard/sales/sale/3/history/` | 200 |  | تاريخ التغيير: فاتورة #3 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #3 | `/dashboard/sales/sale/3/change/` | تاريخ |
| 139 | `/dashboard/inventory/transfer/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/inventory/transfer/?_facets=True` | أضف تحويل |
| 140 | `/dashboard/inventory/transfer/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل #2: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | عرض تحويل | `/dashboard/inventory/transfer/?_facets=True` | 2 |
| 141 | `/dashboard/inventory/transfer/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل #1: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | تعديل تحويل | `/dashboard/inventory/transfer/?_facets=True` | 1 |
| 142 | `/dashboard/inventory/transfer/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/inventory/transfer/?status__exact=active` | أضف تحويل |
| 143 | `/dashboard/inventory/transfer/2/history/` | 200 |  | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/2/change/` | تاريخ |
| 144 | `/dashboard/inventory/transfer/1/history/` | 200 |  | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/1/change/` | تاريخ |
| 145 | `/dashboard/inventory/stockmovement/18/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/?_facets=True` | 2026-12-02 |
| 146 | `/dashboard/inventory/stockmovement/17/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/?_facets=True` | 2026-12-02 |
| 147 | `/dashboard/inventory/stockmovement/18/history/` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/18/change/` | تاريخ |
| 148 | `/dashboard/inventory/stockmovement/17/history/` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/17/change/` | تاريخ |
| 149 | `/dashboard/inventory/receipt/1/history/` | 200 |  | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة | `/dashboard/inventory/receipt/1/change/` | تاريخ |
| 150 | `/dashboard/inventory/receipt/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | أضف سند تنزيل |
| 151 | `/dashboard/inventory/receipt/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | سند تنزيل #2 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | عرض سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | 2 |
| 152 | `/dashboard/inventory/receipt/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | سند تنزيل #1 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | تعديل سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | 1 |
| 153 | `/dashboard/inventory/receipt/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/inventory/receipt/?status__exact=active` | أضف سند تنزيل |
| 154 | `/dashboard/inventory/receipt/2/history/` | 200 |  | تاريخ التغيير: سند تنزيل #2 - المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #2 - المستودع | `/dashboard/inventory/receipt/2/change/` | تاريخ |
| 155 | `/dashboard/auth/group/add/?_changelist_filters=o%3D1` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/auth/group/?o=1` | أضف مجموعة |
| 156 | `/dashboard/auth/group/?o=` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | اختر مجموعة لتغييره | `/dashboard/auth/group/?o=1` |  |
| 157 | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D1` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | تعديل مجموعة | `/dashboard/auth/group/?o=1` | warehouse_viewer |
| 158 | `/dashboard/auth/group/1/history/` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | تاريخ التغيير: warehouse_viewer | `/dashboard/auth/group/1/change/` | تاريخ |
| 159 | `/dashboard/auth/user/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/auth/user/?_facets=True` | أضف المستخدم |
| 160 | `/dashboard/auth/user/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | n_cashier \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/?_facets=True` | n_cashier |
| 161 | `/dashboard/auth/user/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | n_keeper \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/?_facets=True` | n_keeper |
| 162 | `/dashboard/auth/user/add/?_changelist_filters=is_staff__exact%3D1` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/auth/user/?is_staff__exact=1` | أضف المستخدم |
| 163 | `/dashboard/auth/user/3/history/` | 200 |  | تاريخ التغيير: n_cashier \| عبر المحيط للأخشاب | تاريخ التغيير: n_cashier | `/dashboard/auth/user/3/change/` | تاريخ |
| 164 | `/dashboard/auth/user/3/password/` | 200 |  | غيّر كلمة المرور: n_cashier \| عبر المحيط للأخشاب | غيّر كلمة المرور: n_cashier | `/dashboard/auth/user/3/change/` | إعادة ضبط كلمة المرور |
| 165 | `/dashboard/auth/group/add/?_to_field=id&_popup=1&_source_model=auth.user` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/auth/user/3/change/` |  |
| 166 | `/dashboard/auth/user/4/history/` | 200 |  | تاريخ التغيير: n_keeper \| عبر المحيط للأخشاب | تاريخ التغيير: n_keeper | `/dashboard/auth/user/4/change/` | تاريخ |
| 167 | `/dashboard/auth/user/4/password/` | 200 |  | غيّر كلمة المرور: n_keeper \| عبر المحيط للأخشاب | غيّر كلمة المرور: n_keeper | `/dashboard/auth/user/4/change/` | إعادة ضبط كلمة المرور |
| 168 | `/dashboard/core/auditlog/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/?_facets=True` | 2026-12-02 16:58 |
| 169 | `/dashboard/core/auditlog/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/?_facets=True` | 2026-12-02 16:58 |
| 170 | `/dashboard/core/auditlog/4/history/` | 200 |  | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/4/change/` | تاريخ |
| 171 | `/dashboard/core/auditlog/3/history/` | 200 |  | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/3/change/` | تاريخ |
| 172 | `/dashboard/catalog/product/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: خشب زان \| عبر المحيط للأخشاب | تاريخ التغيير: خشب زان | `/dashboard/catalog/product/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 173 | `/dashboard/catalog/product/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | تاريخ التغيير: خشب صنوبر | `/dashboard/catalog/product/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 174 | `/dashboard/catalog/customer/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: أبو أحمد النجار \| عبر المحيط للأخشاب | تاريخ التغيير: أبو أحمد النجار | `/dashboard/catalog/customer/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 175 | `/dashboard/catalog/customer/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | تاريخ التغيير: محمد الحداد | `/dashboard/catalog/customer/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 176 | `/dashboard/catalog/branch/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: المستودع | `/dashboard/catalog/branch/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 177 | `/dashboard/catalog/branch/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: فرع القويسمة | `/dashboard/catalog/branch/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 178 | `/dashboard/sales/payment/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 179 | `/dashboard/sales/payment/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 180 | `/dashboard/sales/sale/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فاتورة #4 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #4 | `/dashboard/sales/sale/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 181 | `/dashboard/sales/sale/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فاتورة #3 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #3 | `/dashboard/sales/sale/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 182 | `/dashboard/inventory/transfer/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 183 | `/dashboard/inventory/transfer/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 184 | `/dashboard/inventory/stockmovement/18/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/18/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 185 | `/dashboard/inventory/stockmovement/17/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/17/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 186 | `/dashboard/inventory/receipt/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: سند تنزيل #2 - المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #2 - المستودع | `/dashboard/inventory/receipt/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 187 | `/dashboard/inventory/receipt/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة | `/dashboard/inventory/receipt/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 188 | `/dashboard/auth/group/add/?_changelist_filters=o%3D` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/auth/group/?o=` | أضف مجموعة |
| 189 | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | تعديل مجموعة | `/dashboard/auth/group/?o=` | warehouse_viewer |
| 190 | `/dashboard/auth/group/1/history/?_changelist_filters=o%3D1` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | تاريخ التغيير: warehouse_viewer | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D1` | تاريخ |
| 191 | `/dashboard/auth/user/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: n_cashier \| عبر المحيط للأخشاب | تاريخ التغيير: n_cashier | `/dashboard/auth/user/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 192 | `/dashboard/auth/user/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: n_keeper \| عبر المحيط للأخشاب | تاريخ التغيير: n_keeper | `/dashboard/auth/user/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 193 | `/dashboard/core/auditlog/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 194 | `/dashboard/core/auditlog/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 195 | `/dashboard/auth/group/1/history/?_changelist_filters=o%3D` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | تاريخ التغيير: warehouse_viewer | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D` | تاريخ |

#### روابط سُجّلت ولم تُفتح (394)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/new/` | `/dashboard/sales/new/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stock/` | `/dashboard/inventory/stock/` | عرض | نموذج GET (بحث/فلترة) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة مروري | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/add/` | `/dashboard/catalog/product/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/add/` | `/dashboard/catalog/customer/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/` | `/dashboard/catalog/branch/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/add/` | `/dashboard/catalog/branch/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/add/` | `/dashboard/sales/payment/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/` | `/dashboard/inventory/transfer/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/add/` | `/dashboard/inventory/transfer/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/` | `/dashboard/inventory/receipt/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/add/` | `/dashboard/inventory/receipt/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/add/` | `/dashboard/auth/group/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/add/` | `/dashboard/auth/user/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/1/change/` | `/dashboard/catalog/product/1/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/product/1/change/` | `/dashboard/catalog/product/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/1/change/` | `/dashboard/catalog/customer/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/2/change/` | `/dashboard/catalog/customer/2/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/branch/2/change/` | `/dashboard/catalog/branch/2/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/branch/2/change/` | `/dashboard/catalog/branch/2/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/2/change/` | `/dashboard/sales/payment/2/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/1/change/` | `/dashboard/sales/payment/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/sales/sale/4/change/` | `/dashboard/sales/sale/4/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/sales/sale/4/change/` | `/dashboard/sales/sale/4/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/2/change/` | `/dashboard/inventory/transfer/2/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/1/change/` | `/dashboard/inventory/transfer/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/stockmovement/18/change/` | `/dashboard/inventory/stockmovement/18/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/1/change/` | `/dashboard/inventory/receipt/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/receipt/1/change/` | `/dashboard/inventory/receipt/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/3/change/` | `/dashboard/auth/user/3/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/user/3/change/` | `/dashboard/auth/user/3/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/4/change/` | `/dashboard/core/auditlog/4/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/3/password/` | `/dashboard/auth/user/3/password/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |

## مدير

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (0)

لا شيء.

### كل الصفحات (195)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/sales/new/` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/` | شاشة البيع |
| 4 | `/dashboard/inventory/stock/` | 200 |  | الكميات المتوفرة \| عبر المحيط للأخشاب | الكميات المتوفرة | `/dashboard/` | الكميات المتوفرة |
| 5 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 6 | `/dashboard/catalog/` | 200 |  | إدارة البيانات الأساسية \| عبر المحيط للأخشاب | إدارة البيانات الأساسية | `/dashboard/` | البيانات الأساسية |
| 7 | `/dashboard/catalog/product/` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/` | الأصناف |
| 8 | `/dashboard/catalog/product/add/` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | إضافة صنف | `/dashboard/` | أضف |
| 9 | `/dashboard/catalog/customer/` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/` | الزبائن |
| 10 | `/dashboard/catalog/customer/add/` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/` | أضف |
| 11 | `/dashboard/catalog/branch/` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/` | الفروع |
| 12 | `/dashboard/catalog/branch/add/` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/` | أضف |
| 13 | `/dashboard/sales/` | 200 |  | إدارة المبيعات والحسابات \| عبر المحيط للأخشاب | إدارة المبيعات والحسابات | `/dashboard/` | المبيعات والحسابات |
| 14 | `/dashboard/sales/payment/` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/` | الدفعات |
| 15 | `/dashboard/sales/payment/add/` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | إضافة دفعة | `/dashboard/` | أضف |
| 16 | `/dashboard/sales/sale/` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/` | فواتير البيع |
| 17 | `/dashboard/inventory/transfer/` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/` | التحويلات بين الفروع |
| 18 | `/dashboard/inventory/transfer/add/` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/` | أضف |
| 19 | `/dashboard/inventory/stockmovement/` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/` | حركات المخزون |
| 20 | `/dashboard/inventory/receipt/` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/` | سندات التنزيل |
| 21 | `/dashboard/inventory/receipt/add/` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/` | أضف |
| 22 | `/dashboard/auth/group/` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | اختر مجموعة لتغييره | `/dashboard/` | المجموعات |
| 23 | `/dashboard/auth/group/add/` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/` | أضف |
| 24 | `/dashboard/auth/user/` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/` | المستخدمون |
| 25 | `/dashboard/auth/user/add/` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/` | أضف |
| 26 | `/dashboard/core/auditlog/` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/` | سجل التعديلات |
| 27 | `/dashboard/inventory/stock/print/` | 200 |  | تقرير المخزون — عبر المحيط للأخشاب | عبر المحيط للأخشاب — تقرير المخزون | `/dashboard/inventory/stock/` | طباعة |
| 28 | `/dashboard/inventory/stock/export/` | 200 |  |  |  | `/dashboard/inventory/stock/` | تصدير Excel (CSV) |
| 29 | `/dashboard/catalog/product/1/change/` | 200 |  | خشب زان \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/inventory/stock/` | خشب زان |
| 30 | `/dashboard/catalog/product/3/change/` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/inventory/stock/` | خشب صنوبر |
| 31 | `/dashboard/catalog/product/?_facets=True` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | إظهار الأعداد |
| 32 | `/dashboard/catalog/product/?category=%D8%A3%D9%84%D9%88%D8%A7%D8%AD` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | ألواح |
| 33 | `/dashboard/catalog/product/?category=%D8%AE%D8%B4%D8%A8` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | خشب |
| 34 | `/dashboard/catalog/product/?is_active__exact=1` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | نعم |
| 35 | `/dashboard/catalog/product/?is_active__exact=0` | 200 |  | اختر صنف لتغييره \| عبر المحيط للأخشاب | اختر صنف لتغييره | `/dashboard/catalog/product/` | لا |
| 36 | `/dashboard/catalog/customer/?_facets=True` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` | إظهار الأعداد |
| 37 | `/dashboard/catalog/customer/?is_active__exact=1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` | نعم |
| 38 | `/dashboard/catalog/customer/?is_active__exact=0` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` | لا |
| 39 | `/dashboard/catalog/customer/?o=` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` |  |
| 40 | `/dashboard/catalog/customer/?o=-1` | 200 |  | اختر زبون لتغييره \| عبر المحيط للأخشاب | اختر زبون لتغييره | `/dashboard/catalog/customer/` |  |
| 41 | `/dashboard/catalog/customer/1/change/` | 200 |  | أبو أحمد النجار \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/` | أبو أحمد النجار |
| 42 | `/dashboard/catalog/customer/2/change/` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/` | محمد الحداد |
| 43 | `/dashboard/catalog/branch/?_facets=True` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | إظهار الأعداد |
| 44 | `/dashboard/catalog/branch/?kind__exact=warehouse` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | مستودع |
| 45 | `/dashboard/catalog/branch/?kind__exact=shop` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | فرع |
| 46 | `/dashboard/catalog/branch/?is_active__exact=1` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | نعم |
| 47 | `/dashboard/catalog/branch/?is_active__exact=0` | 200 |  | اختر فرع لتغييره \| عبر المحيط للأخشاب | اختر فرع لتغييره | `/dashboard/catalog/branch/` | لا |
| 48 | `/dashboard/catalog/branch/2/change/` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/` | المستودع |
| 49 | `/dashboard/catalog/branch/1/change/` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/` | فرع القويسمة |
| 50 | `/dashboard/auth/user/add/?_to_field=id&_popup=1&_source_model=catalog.branch` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/catalog/branch/add/` |  |
| 51 | `/dashboard/sales/payment/?_facets=True` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | إظهار الأعداد |
| 52 | `/dashboard/sales/payment/?status__exact=active` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | نشط |
| 53 | `/dashboard/sales/payment/?status__exact=cancelled` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | ملغى |
| 54 | `/dashboard/sales/payment/?method__exact=cash` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | نقدًا |
| 55 | `/dashboard/sales/payment/?method__exact=cheque` | 200 |  | اختر دفعة لتغييره \| عبر المحيط للأخشاب | اختر دفعة لتغييره | `/dashboard/sales/payment/` | شيك |
| 56 | `/dashboard/sales/payment/2/change/` | 200 |  | دفعة #2 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/` | 2 |
| 57 | `/dashboard/sales/payment/1/change/` | 200 |  | دفعة #1 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/` | 1 |
| 58 | `/dashboard/catalog/customer/add/?_to_field=id&_popup=1&_source_model=sales.payment` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/sales/payment/add/` |  |
| 59 | `/dashboard/sales/sale/?_facets=True` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | إظهار الأعداد |
| 60 | `/dashboard/sales/sale/?status__exact=active` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | نشط |
| 61 | `/dashboard/sales/sale/?status__exact=cancelled` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | ملغى |
| 62 | `/dashboard/sales/sale/?kind__exact=cash` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | كاش |
| 63 | `/dashboard/sales/sale/?kind__exact=credit` | 200 |  | اختر فاتورة بيع لتغييره \| عبر المحيط للأخشاب | اختر فاتورة بيع لتغييره | `/dashboard/sales/sale/` | على الحساب |
| 64 | `/dashboard/sales/sale/4/change/` | 200 |  | فاتورة #4 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/` | 4 |
| 65 | `/dashboard/sales/4/` | 200 |  | فاتورة رقم 4 \| عبر المحيط للأخشاب | فاتورة بيع رقم 4 | `/dashboard/sales/sale/` | عرض |
| 66 | `/dashboard/sales/4/print/a4/` | 200 |  | فاتورة #4 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 67 | `/dashboard/sales/4/print/receipt/` | 200 |  | فاتورة #4 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 68 | `/dashboard/sales/sale/3/change/` | 200 |  | فاتورة #3 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/` | 3 |
| 69 | `/dashboard/sales/3/` | 200 |  | فاتورة رقم 3 \| عبر المحيط للأخشاب | فاتورة بيع رقم 3 | `/dashboard/sales/sale/` | عرض |
| 70 | `/dashboard/sales/3/print/a4/` | 200 |  | فاتورة #3 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 71 | `/dashboard/sales/3/print/receipt/` | 200 |  | فاتورة #3 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 72 | `/dashboard/inventory/transfer/?_facets=True` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | إظهار الأعداد |
| 73 | `/dashboard/inventory/transfer/?status__exact=active` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | نشط |
| 74 | `/dashboard/inventory/transfer/?status__exact=cancelled` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | ملغى |
| 75 | `/dashboard/inventory/transfer/?from_branch__id__exact=2` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | المستودع |
| 76 | `/dashboard/inventory/transfer/?from_branch__id__exact=1` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | فرع القويسمة |
| 77 | `/dashboard/inventory/transfer/2/change/` | 200 |  | تحويل #2: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | عرض تحويل | `/dashboard/inventory/transfer/` | 2 |
| 78 | `/dashboard/inventory/transfer/1/change/` | 200 |  | تحويل #1: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | تعديل تحويل | `/dashboard/inventory/transfer/` | 1 |
| 79 | `/dashboard/inventory/stockmovement/?_facets=True` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | إظهار الأعداد |
| 80 | `/dashboard/inventory/stockmovement/?branch__id__exact=2` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | المستودع |
| 81 | `/dashboard/inventory/stockmovement/?branch__id__exact=1` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | فرع القويسمة |
| 82 | `/dashboard/inventory/stockmovement/?kind__exact=opening` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | رصيد افتتاحي |
| 83 | `/dashboard/inventory/stockmovement/?kind__exact=receipt` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | تنزيل بضاعة |
| 84 | `/dashboard/inventory/stockmovement/18/change/` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 85 | `/dashboard/inventory/stockmovement/17/change/` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 86 | `/dashboard/inventory/receipt/1/change/` | 200 |  | سند تنزيل #1 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | تعديل سند تنزيل | `/dashboard/inventory/stockmovement/` | سند تنزيل #1 - فرع القويسمة |
| 87 | `/dashboard/inventory/receipt/?_facets=True` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | إظهار الأعداد |
| 88 | `/dashboard/inventory/receipt/?status__exact=active` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | نشط |
| 89 | `/dashboard/inventory/receipt/?status__exact=cancelled` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | ملغى |
| 90 | `/dashboard/inventory/receipt/?branch__id__exact=2` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | المستودع |
| 91 | `/dashboard/inventory/receipt/?branch__id__exact=1` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | فرع القويسمة |
| 92 | `/dashboard/inventory/receipt/2/change/` | 200 |  | سند تنزيل #2 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | عرض سند تنزيل | `/dashboard/inventory/receipt/` | 2 |
| 93 | `/dashboard/auth/group/?o=1` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | اختر مجموعة لتغييره | `/dashboard/auth/group/` | مجموعة |
| 94 | `/dashboard/auth/group/1/change/` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | تعديل مجموعة | `/dashboard/auth/group/` | warehouse_viewer |
| 95 | `/dashboard/auth/user/?_facets=True` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | إظهار الأعداد |
| 96 | `/dashboard/auth/user/?is_staff__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | نعم |
| 97 | `/dashboard/auth/user/?is_staff__exact=0` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | لا |
| 98 | `/dashboard/auth/user/?is_superuser__exact=1` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | نعم |
| 99 | `/dashboard/auth/user/?is_superuser__exact=0` | 200 |  | اختر المستخدم لتغييره \| عبر المحيط للأخشاب | اختر المستخدم لتغييره | `/dashboard/auth/user/` | لا |
| 100 | `/dashboard/auth/user/3/change/` | 200 |  | n_cashier \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/` | n_cashier |
| 101 | `/dashboard/auth/user/4/change/` | 200 |  | n_keeper \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/` | n_keeper |
| 102 | `/dashboard/catalog/branch/add/?_to_field=id&_popup=1&_source_model=catalog.branch_users` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/auth/user/add/` |  |
| 103 | `/dashboard/core/auditlog/?_facets=True` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | إظهار الأعداد |
| 104 | `/dashboard/core/auditlog/?action__exact=create` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | إنشاء |
| 105 | `/dashboard/core/auditlog/?action__exact=update` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | تعديل |
| 106 | `/dashboard/core/auditlog/?user__id__exact=1` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | n_super |
| 107 | `/dashboard/core/auditlog/?user__isnull=True` | 200 |  | اختر سجل تعديل للاستعراض \| عبر المحيط للأخشاب | اختر سجل تعديل للاستعراض | `/dashboard/core/auditlog/` | - |
| 108 | `/dashboard/core/auditlog/4/change/` | 200 |  | إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/` | 2026-12-02 16:58 |
| 109 | `/dashboard/core/auditlog/3/change/` | 200 |  | إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/` | 2026-12-02 16:58 |
| 110 | `/dashboard/catalog/product/1/history/` | 200 |  | تاريخ التغيير: خشب زان \| عبر المحيط للأخشاب | تاريخ التغيير: خشب زان | `/dashboard/catalog/product/1/change/` | تاريخ |
| 111 | `/dashboard/catalog/product/3/history/` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | تاريخ التغيير: خشب صنوبر | `/dashboard/catalog/product/3/change/` | تاريخ |
| 112 | `/dashboard/catalog/product/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | إضافة صنف | `/dashboard/catalog/product/?_facets=True` | أضف صنف |
| 113 | `/dashboard/catalog/product/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | خشب زان \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/catalog/product/?_facets=True` | خشب زان |
| 114 | `/dashboard/catalog/product/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | خشب صنوبر \| تعديل صنف \| عبر المحيط للأخشاب | تعديل صنف | `/dashboard/catalog/product/?_facets=True` | خشب صنوبر |
| 115 | `/dashboard/catalog/product/add/?_changelist_filters=category%3D%25D8%25A3%25D9%2584%25D9%2588%25D8%25A7%25D8%25AD` | 200 |  | إضافة صنف \| عبر المحيط للأخشاب | إضافة صنف | `/dashboard/catalog/product/?category=%D8%A3%D9%84%D9%88%D8%A7%D8%AD` | أضف صنف |
| 116 | `/dashboard/catalog/customer/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/catalog/customer/?_facets=True` | أضف زبون |
| 117 | `/dashboard/catalog/customer/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | أبو أحمد النجار \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/?_facets=True` | أبو أحمد النجار |
| 118 | `/dashboard/catalog/customer/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | محمد الحداد \| تعديل زبون \| عبر المحيط للأخشاب | تعديل زبون | `/dashboard/catalog/customer/?_facets=True` | محمد الحداد |
| 119 | `/dashboard/catalog/customer/add/?_changelist_filters=is_active__exact%3D1` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/catalog/customer/?is_active__exact=1` | أضف زبون |
| 120 | `/dashboard/catalog/customer/1/history/` | 200 |  | تاريخ التغيير: أبو أحمد النجار \| عبر المحيط للأخشاب | تاريخ التغيير: أبو أحمد النجار | `/dashboard/catalog/customer/1/change/` | تاريخ |
| 121 | `/dashboard/catalog/customer/2/history/` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | تاريخ التغيير: محمد الحداد | `/dashboard/catalog/customer/2/change/` | تاريخ |
| 122 | `/dashboard/catalog/branch/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/catalog/branch/?_facets=True` | أضف فرع |
| 123 | `/dashboard/catalog/branch/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | المستودع \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/?_facets=True` | المستودع |
| 124 | `/dashboard/catalog/branch/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فرع القويسمة \| تعديل فرع \| عبر المحيط للأخشاب | تعديل فرع | `/dashboard/catalog/branch/?_facets=True` | فرع القويسمة |
| 125 | `/dashboard/catalog/branch/add/?_changelist_filters=kind__exact%3Dwarehouse` | 200 |  | إضافة فرع \| عبر المحيط للأخشاب | إضافة فرع | `/dashboard/catalog/branch/?kind__exact=warehouse` | أضف فرع |
| 126 | `/dashboard/catalog/branch/2/history/` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: المستودع | `/dashboard/catalog/branch/2/change/` | تاريخ |
| 127 | `/dashboard/catalog/branch/1/history/` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: فرع القويسمة | `/dashboard/catalog/branch/1/change/` | تاريخ |
| 128 | `/dashboard/sales/payment/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | إضافة دفعة | `/dashboard/sales/payment/?_facets=True` | أضف دفعة |
| 129 | `/dashboard/sales/payment/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | دفعة #2 - أبو أحمد النجار - 30.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/?_facets=True` | 2 |
| 130 | `/dashboard/sales/payment/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | دفعة #1 - أبو أحمد النجار - 20.000 \| عرض دفعة \| عبر المحيط للأخشاب | عرض دفعة | `/dashboard/sales/payment/?_facets=True` | 1 |
| 131 | `/dashboard/sales/payment/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة دفعة \| عبر المحيط للأخشاب | إضافة دفعة | `/dashboard/sales/payment/?status__exact=active` | أضف دفعة |
| 132 | `/dashboard/sales/payment/2/history/` | 200 |  | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/2/change/` | تاريخ |
| 133 | `/dashboard/sales/payment/1/history/` | 200 |  | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/1/change/` | تاريخ |
| 134 | `/dashboard/sales/sale/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فاتورة #4 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/?_facets=True` | 4 |
| 135 | `/dashboard/sales/sale/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فاتورة #3 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/?_facets=True` | 3 |
| 136 | `/dashboard/sales/sale/4/history/` | 200 |  | تاريخ التغيير: فاتورة #4 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #4 | `/dashboard/sales/sale/4/change/` | تاريخ |
| 137 | `/dashboard/sales/new/?branch=2` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/sales/4/` | فاتورة جديدة (المستودع) |
| 138 | `/dashboard/sales/sale/3/history/` | 200 |  | تاريخ التغيير: فاتورة #3 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #3 | `/dashboard/sales/sale/3/change/` | تاريخ |
| 139 | `/dashboard/inventory/transfer/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/inventory/transfer/?_facets=True` | أضف تحويل |
| 140 | `/dashboard/inventory/transfer/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل #2: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | عرض تحويل | `/dashboard/inventory/transfer/?_facets=True` | 2 |
| 141 | `/dashboard/inventory/transfer/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل #1: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | تعديل تحويل | `/dashboard/inventory/transfer/?_facets=True` | 1 |
| 142 | `/dashboard/inventory/transfer/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/inventory/transfer/?status__exact=active` | أضف تحويل |
| 143 | `/dashboard/inventory/transfer/2/history/` | 200 |  | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/2/change/` | تاريخ |
| 144 | `/dashboard/inventory/transfer/1/history/` | 200 |  | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/1/change/` | تاريخ |
| 145 | `/dashboard/inventory/stockmovement/18/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/?_facets=True` | 2026-12-02 |
| 146 | `/dashboard/inventory/stockmovement/17/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/?_facets=True` | 2026-12-02 |
| 147 | `/dashboard/inventory/stockmovement/18/history/` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/18/change/` | تاريخ |
| 148 | `/dashboard/inventory/stockmovement/17/history/` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/17/change/` | تاريخ |
| 149 | `/dashboard/inventory/receipt/1/history/` | 200 |  | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة | `/dashboard/inventory/receipt/1/change/` | تاريخ |
| 150 | `/dashboard/inventory/receipt/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | أضف سند تنزيل |
| 151 | `/dashboard/inventory/receipt/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | سند تنزيل #2 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | عرض سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | 2 |
| 152 | `/dashboard/inventory/receipt/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | سند تنزيل #1 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | تعديل سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | 1 |
| 153 | `/dashboard/inventory/receipt/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/inventory/receipt/?status__exact=active` | أضف سند تنزيل |
| 154 | `/dashboard/inventory/receipt/2/history/` | 200 |  | تاريخ التغيير: سند تنزيل #2 - المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #2 - المستودع | `/dashboard/inventory/receipt/2/change/` | تاريخ |
| 155 | `/dashboard/auth/group/add/?_changelist_filters=o%3D1` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/auth/group/?o=1` | أضف مجموعة |
| 156 | `/dashboard/auth/group/?o=` | 200 |  | اختر مجموعة لتغييره \| عبر المحيط للأخشاب | اختر مجموعة لتغييره | `/dashboard/auth/group/?o=1` |  |
| 157 | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D1` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | تعديل مجموعة | `/dashboard/auth/group/?o=1` | warehouse_viewer |
| 158 | `/dashboard/auth/group/1/history/` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | تاريخ التغيير: warehouse_viewer | `/dashboard/auth/group/1/change/` | تاريخ |
| 159 | `/dashboard/auth/user/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/auth/user/?_facets=True` | أضف المستخدم |
| 160 | `/dashboard/auth/user/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | n_cashier \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/?_facets=True` | n_cashier |
| 161 | `/dashboard/auth/user/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | n_keeper \| تعديل المستخدم \| عبر المحيط للأخشاب | تعديل المستخدم | `/dashboard/auth/user/?_facets=True` | n_keeper |
| 162 | `/dashboard/auth/user/add/?_changelist_filters=is_staff__exact%3D1` | 200 |  | إضافة المستخدم \| عبر المحيط للأخشاب | إضافة المستخدم | `/dashboard/auth/user/?is_staff__exact=1` | أضف المستخدم |
| 163 | `/dashboard/auth/user/3/history/` | 200 |  | تاريخ التغيير: n_cashier \| عبر المحيط للأخشاب | تاريخ التغيير: n_cashier | `/dashboard/auth/user/3/change/` | تاريخ |
| 164 | `/dashboard/auth/user/3/password/` | 200 |  | غيّر كلمة المرور: n_cashier \| عبر المحيط للأخشاب | غيّر كلمة المرور: n_cashier | `/dashboard/auth/user/3/change/` | إعادة ضبط كلمة المرور |
| 165 | `/dashboard/auth/group/add/?_to_field=id&_popup=1&_source_model=auth.user` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/auth/user/3/change/` |  |
| 166 | `/dashboard/auth/user/4/history/` | 200 |  | تاريخ التغيير: n_keeper \| عبر المحيط للأخشاب | تاريخ التغيير: n_keeper | `/dashboard/auth/user/4/change/` | تاريخ |
| 167 | `/dashboard/auth/user/4/password/` | 200 |  | غيّر كلمة المرور: n_keeper \| عبر المحيط للأخشاب | غيّر كلمة المرور: n_keeper | `/dashboard/auth/user/4/change/` | إعادة ضبط كلمة المرور |
| 168 | `/dashboard/core/auditlog/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/?_facets=True` | 2026-12-02 16:58 |
| 169 | `/dashboard/core/auditlog/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عرض سجل تعديل \| عبر المحيط للأخشاب | عرض سجل تعديل | `/dashboard/core/auditlog/?_facets=True` | 2026-12-02 16:58 |
| 170 | `/dashboard/core/auditlog/4/history/` | 200 |  | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/4/change/` | تاريخ |
| 171 | `/dashboard/core/auditlog/3/history/` | 200 |  | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/3/change/` | تاريخ |
| 172 | `/dashboard/catalog/product/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: خشب زان \| عبر المحيط للأخشاب | تاريخ التغيير: خشب زان | `/dashboard/catalog/product/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 173 | `/dashboard/catalog/product/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: خشب صنوبر \| عبر المحيط للأخشاب | تاريخ التغيير: خشب صنوبر | `/dashboard/catalog/product/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 174 | `/dashboard/catalog/customer/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: أبو أحمد النجار \| عبر المحيط للأخشاب | تاريخ التغيير: أبو أحمد النجار | `/dashboard/catalog/customer/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 175 | `/dashboard/catalog/customer/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: محمد الحداد \| عبر المحيط للأخشاب | تاريخ التغيير: محمد الحداد | `/dashboard/catalog/customer/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 176 | `/dashboard/catalog/branch/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: المستودع | `/dashboard/catalog/branch/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 177 | `/dashboard/catalog/branch/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: فرع القويسمة | `/dashboard/catalog/branch/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 178 | `/dashboard/sales/payment/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/sales/payment/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 179 | `/dashboard/sales/payment/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 \| عبر المحيط للأخشاب | تاريخ التغيير: دفعة #1 - أبو أحمد النجار - 20.000 | `/dashboard/sales/payment/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 180 | `/dashboard/sales/sale/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فاتورة #4 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #4 | `/dashboard/sales/sale/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 181 | `/dashboard/sales/sale/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فاتورة #3 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #3 | `/dashboard/sales/sale/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 182 | `/dashboard/inventory/transfer/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 183 | `/dashboard/inventory/transfer/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 184 | `/dashboard/inventory/stockmovement/18/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/18/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 185 | `/dashboard/inventory/stockmovement/17/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/17/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 186 | `/dashboard/inventory/receipt/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: سند تنزيل #2 - المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #2 - المستودع | `/dashboard/inventory/receipt/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 187 | `/dashboard/inventory/receipt/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة | `/dashboard/inventory/receipt/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 188 | `/dashboard/auth/group/add/?_changelist_filters=o%3D` | 200 |  | إضافة مجموعة \| عبر المحيط للأخشاب | إضافة مجموعة | `/dashboard/auth/group/?o=` | أضف مجموعة |
| 189 | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D` | 200 |  | warehouse_viewer \| تعديل مجموعة \| عبر المحيط للأخشاب | تعديل مجموعة | `/dashboard/auth/group/?o=` | warehouse_viewer |
| 190 | `/dashboard/auth/group/1/history/?_changelist_filters=o%3D1` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | تاريخ التغيير: warehouse_viewer | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D1` | تاريخ |
| 191 | `/dashboard/auth/user/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: n_cashier \| عبر المحيط للأخشاب | تاريخ التغيير: n_cashier | `/dashboard/auth/user/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 192 | `/dashboard/auth/user/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: n_keeper \| عبر المحيط للأخشاب | تاريخ التغيير: n_keeper | `/dashboard/auth/user/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 193 | `/dashboard/core/auditlog/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - دفعة #2 - أبو أحمد النجار - 30.000 | `/dashboard/core/auditlog/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 194 | `/dashboard/core/auditlog/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: إلغاء - تحويل #2: فرع القويسمة ← المستودع | `/dashboard/core/auditlog/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 195 | `/dashboard/auth/group/1/history/?_changelist_filters=o%3D` | 200 |  | تاريخ التغيير: warehouse_viewer \| عبر المحيط للأخشاب | تاريخ التغيير: warehouse_viewer | `/dashboard/auth/group/1/change/?_changelist_filters=o%3D` | تاريخ |

#### روابط سُجّلت ولم تُفتح (394)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/new/` | `/dashboard/sales/new/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stock/` | `/dashboard/inventory/stock/` | عرض | نموذج GET (بحث/فلترة) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة مروري | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/product/` | `/dashboard/catalog/product/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/add/` | `/dashboard/catalog/product/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/catalog/customer/` | `/dashboard/catalog/customer/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/add/` | `/dashboard/catalog/customer/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/` | `/dashboard/catalog/branch/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/branch/add/` | `/dashboard/catalog/branch/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/payment/` | `/dashboard/sales/payment/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/add/` | `/dashboard/sales/payment/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/` | `/dashboard/inventory/transfer/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/add/` | `/dashboard/inventory/transfer/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/` | `/dashboard/inventory/receipt/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/add/` | `/dashboard/inventory/receipt/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/group/` | `/dashboard/auth/group/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/add/` | `/dashboard/auth/group/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/auth/user/` | `/dashboard/auth/user/` | 0 | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/add/` | `/dashboard/auth/user/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/core/auditlog/` | `/dashboard/core/auditlog/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/product/1/change/` | `/dashboard/catalog/product/1/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/product/1/change/` | `/dashboard/catalog/product/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/1/change/` | `/dashboard/catalog/customer/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/2/change/` | `/dashboard/catalog/customer/2/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/branch/2/change/` | `/dashboard/catalog/branch/2/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/catalog/branch/2/change/` | `/dashboard/catalog/branch/2/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/2/change/` | `/dashboard/sales/payment/2/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/payment/1/change/` | `/dashboard/sales/payment/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/sales/sale/4/change/` | `/dashboard/sales/sale/4/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/sales/sale/4/change/` | `/dashboard/sales/sale/4/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/2/change/` | `/dashboard/inventory/transfer/2/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/1/change/` | `/dashboard/inventory/transfer/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/stockmovement/18/change/` | `/dashboard/inventory/stockmovement/18/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/1/change/` | `/dashboard/inventory/receipt/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/receipt/1/change/` | `/dashboard/inventory/receipt/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/group/1/change/` | `/dashboard/auth/group/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/3/change/` | `/dashboard/auth/user/3/delete/` | احذف | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/auth/user/3/change/` | `/dashboard/auth/user/3/change/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/core/auditlog/4/change/` | `/dashboard/core/auditlog/4/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/auth/user/3/password/` | `/dashboard/auth/user/3/password/` | غيّر كلمة المرور | نموذج POST (يغيّر البيانات) |

## كاشير

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (0)

لا شيء.

### كل الصفحات (28)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/sales/new/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/sales/new/` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/` | تحويل من / |
| 4 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 5 | `/dashboard/catalog/` | 200 |  | إدارة البيانات الأساسية \| عبر المحيط للأخشاب | إدارة البيانات الأساسية | `/dashboard/` | البيانات الأساسية |
| 6 | `/dashboard/catalog/customer/add/` | 200 |  | إضافة زبون \| عبر المحيط للأخشاب | إضافة زبون | `/dashboard/` | أضف |
| 7 | `/dashboard/sales/` | 200 |  | إدارة المبيعات والحسابات \| عبر المحيط للأخشاب | إدارة المبيعات والحسابات | `/dashboard/` | المبيعات والحسابات |
| 8 | `/dashboard/sales/sale/` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | اختر فاتورة بيع للاستعراض | `/dashboard/` | فواتير البيع |
| 9 | `/dashboard/sales/sale/?_facets=True` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | اختر فاتورة بيع للاستعراض | `/dashboard/sales/sale/` | إظهار الأعداد |
| 10 | `/dashboard/sales/sale/?status__exact=active` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | اختر فاتورة بيع للاستعراض | `/dashboard/sales/sale/` | نشط |
| 11 | `/dashboard/sales/sale/?status__exact=cancelled` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | اختر فاتورة بيع للاستعراض | `/dashboard/sales/sale/` | ملغى |
| 12 | `/dashboard/sales/sale/?kind__exact=cash` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | اختر فاتورة بيع للاستعراض | `/dashboard/sales/sale/` | كاش |
| 13 | `/dashboard/sales/sale/?kind__exact=credit` | 200 |  | اختر فاتورة بيع للاستعراض \| عبر المحيط للأخشاب | اختر فاتورة بيع للاستعراض | `/dashboard/sales/sale/` | على الحساب |
| 14 | `/dashboard/sales/sale/4/change/` | 200 |  | فاتورة #4 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/` | 4 |
| 15 | `/dashboard/sales/4/` | 200 |  | فاتورة رقم 4 \| عبر المحيط للأخشاب | فاتورة بيع رقم 4 | `/dashboard/sales/sale/` | عرض |
| 16 | `/dashboard/sales/4/print/a4/` | 200 |  | فاتورة #4 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 17 | `/dashboard/sales/4/print/receipt/` | 200 |  | فاتورة #4 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 18 | `/dashboard/sales/sale/3/change/` | 200 |  | فاتورة #3 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/` | 3 |
| 19 | `/dashboard/sales/3/` | 200 |  | فاتورة رقم 3 \| عبر المحيط للأخشاب | فاتورة بيع رقم 3 | `/dashboard/sales/sale/` | عرض |
| 20 | `/dashboard/sales/3/print/a4/` | 200 |  | فاتورة #3 — A4 | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | A4 |
| 21 | `/dashboard/sales/3/print/receipt/` | 200 |  | فاتورة #3 — إيصال | عبر المحيط للأخشاب | `/dashboard/sales/sale/` | 80mm |
| 22 | `/dashboard/sales/sale/4/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فاتورة #4 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/?_facets=True` | 4 |
| 23 | `/dashboard/sales/sale/3/change/?_changelist_filters=_facets%3DTrue` | 200 |  | فاتورة #3 \| عرض فاتورة بيع \| عبر المحيط للأخشاب | عرض فاتورة بيع | `/dashboard/sales/sale/?_facets=True` | 3 |
| 24 | `/dashboard/sales/sale/4/history/` | 200 |  | تاريخ التغيير: فاتورة #4 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #4 | `/dashboard/sales/sale/4/change/` | تاريخ |
| 25 | `/dashboard/sales/new/?branch=2` | 200 |  | فاتورة جديدة — عبر المحيط للأخشاب |  | `/dashboard/sales/4/` | فاتورة جديدة (المستودع) |
| 26 | `/dashboard/sales/sale/3/history/` | 200 |  | تاريخ التغيير: فاتورة #3 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #3 | `/dashboard/sales/sale/3/change/` | تاريخ |
| 27 | `/dashboard/sales/sale/4/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فاتورة #4 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #4 | `/dashboard/sales/sale/4/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 28 | `/dashboard/sales/sale/3/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: فاتورة #3 \| عبر المحيط للأخشاب | تاريخ التغيير: فاتورة #3 | `/dashboard/sales/sale/3/change/?_changelist_filters=_facets%3DTrue` | تاريخ |

#### روابط سُجّلت ولم تُفتح (43)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/new/` | `/dashboard/sales/new/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة مروري | نموذج POST (يغيّر البيانات) |
| `/dashboard/catalog/customer/add/` | `/dashboard/catalog/customer/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/sales/sale/` | `/dashboard/sales/sale/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/sales/sale/4/change/` | `/dashboard/sales/sale/4/change/` |  | نموذج POST (يغيّر البيانات) |

## أمين مخزن

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (0)

لا شيء.

### كل الصفحات (55)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 200 |  | لوحة الإدارة \| عبر المحيط للأخشاب | لوحة الإدارة | `—` | نقطة البداية |
| 3 | `/dashboard/inventory/stock/` | 200 |  | الكميات المتوفرة \| عبر المحيط للأخشاب | الكميات المتوفرة | `/dashboard/` | الكميات المتوفرة |
| 4 | `/dashboard/password_change/` | 200 |  | غيّر كلمة مرورك \| عبر المحيط للأخشاب | غيّر كلمة مرورك | `/dashboard/` | غيّر كلمة المرور |
| 5 | `/dashboard/inventory/` | 200 |  | إدارة المخزون \| عبر المحيط للأخشاب | إدارة المخزون | `/dashboard/` | المخزون |
| 6 | `/dashboard/inventory/transfer/` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/` | التحويلات بين الفروع |
| 7 | `/dashboard/inventory/transfer/add/` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/` | أضف |
| 8 | `/dashboard/inventory/stockmovement/` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/` | حركات المخزون |
| 9 | `/dashboard/inventory/receipt/` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/` | سندات التنزيل |
| 10 | `/dashboard/inventory/receipt/add/` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/` | أضف |
| 11 | `/dashboard/inventory/stock/print/` | 200 |  | تقرير المخزون — عبر المحيط للأخشاب | عبر المحيط للأخشاب — تقرير المخزون | `/dashboard/inventory/stock/` | طباعة |
| 12 | `/dashboard/inventory/stock/export/` | 200 |  |  |  | `/dashboard/inventory/stock/` | تصدير Excel (CSV) |
| 13 | `/dashboard/inventory/transfer/?_facets=True` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | إظهار الأعداد |
| 14 | `/dashboard/inventory/transfer/?status__exact=active` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | نشط |
| 15 | `/dashboard/inventory/transfer/?status__exact=cancelled` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | ملغى |
| 16 | `/dashboard/inventory/transfer/?from_branch__id__exact=2` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | المستودع |
| 17 | `/dashboard/inventory/transfer/?from_branch__id__exact=1` | 200 |  | اختر تحويل لتغييره \| عبر المحيط للأخشاب | اختر تحويل لتغييره | `/dashboard/inventory/transfer/` | فرع القويسمة |
| 18 | `/dashboard/inventory/transfer/2/change/` | 200 |  | تحويل #2: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | عرض تحويل | `/dashboard/inventory/transfer/` | 2 |
| 19 | `/dashboard/inventory/transfer/1/change/` | 200 |  | تحويل #1: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | تعديل تحويل | `/dashboard/inventory/transfer/` | 1 |
| 20 | `/dashboard/inventory/stockmovement/?_facets=True` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | إظهار الأعداد |
| 21 | `/dashboard/inventory/stockmovement/?branch__id__exact=2` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | المستودع |
| 22 | `/dashboard/inventory/stockmovement/?branch__id__exact=1` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | فرع القويسمة |
| 23 | `/dashboard/inventory/stockmovement/?kind__exact=opening` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | رصيد افتتاحي |
| 24 | `/dashboard/inventory/stockmovement/?kind__exact=receipt` | 200 |  | اختر حركة مخزون للاستعراض \| عبر المحيط للأخشاب | اختر حركة مخزون للاستعراض | `/dashboard/inventory/stockmovement/` | تنزيل بضاعة |
| 25 | `/dashboard/inventory/stockmovement/18/change/` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 26 | `/dashboard/inventory/stockmovement/17/change/` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/` | 2026-12-02 |
| 27 | `/dashboard/inventory/receipt/1/change/` | 200 |  | سند تنزيل #1 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | تعديل سند تنزيل | `/dashboard/inventory/stockmovement/` | سند تنزيل #1 - فرع القويسمة |
| 28 | `/dashboard/inventory/receipt/?_facets=True` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | إظهار الأعداد |
| 29 | `/dashboard/inventory/receipt/?status__exact=active` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | نشط |
| 30 | `/dashboard/inventory/receipt/?status__exact=cancelled` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | ملغى |
| 31 | `/dashboard/inventory/receipt/?branch__id__exact=2` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | المستودع |
| 32 | `/dashboard/inventory/receipt/?branch__id__exact=1` | 200 |  | اختر سند تنزيل لتغييره \| عبر المحيط للأخشاب | اختر سند تنزيل لتغييره | `/dashboard/inventory/receipt/` | فرع القويسمة |
| 33 | `/dashboard/inventory/receipt/2/change/` | 200 |  | سند تنزيل #2 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | عرض سند تنزيل | `/dashboard/inventory/receipt/` | 2 |
| 34 | `/dashboard/inventory/transfer/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/inventory/transfer/?_facets=True` | أضف تحويل |
| 35 | `/dashboard/inventory/transfer/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل #2: فرع القويسمة ← المستودع \| عرض تحويل \| عبر المحيط للأخشاب | عرض تحويل | `/dashboard/inventory/transfer/?_facets=True` | 2 |
| 36 | `/dashboard/inventory/transfer/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل #1: المستودع ← فرع القويسمة \| تعديل تحويل \| عبر المحيط للأخشاب | تعديل تحويل | `/dashboard/inventory/transfer/?_facets=True` | 1 |
| 37 | `/dashboard/inventory/transfer/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة تحويل \| عبر المحيط للأخشاب | إضافة تحويل | `/dashboard/inventory/transfer/?status__exact=active` | أضف تحويل |
| 38 | `/dashboard/inventory/transfer/2/history/` | 200 |  | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/2/change/` | تاريخ |
| 39 | `/dashboard/inventory/transfer/1/history/` | 200 |  | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/1/change/` | تاريخ |
| 40 | `/dashboard/inventory/stockmovement/18/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل وارد \| خشب زان \| 5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/?_facets=True` | 2026-12-02 |
| 41 | `/dashboard/inventory/stockmovement/17/change/?_changelist_filters=_facets%3DTrue` | 200 |  | تحويل صادر \| خشب زان \| -5.000 \| عرض حركة مخزون \| عبر المحيط للأخشاب | عرض حركة مخزون | `/dashboard/inventory/stockmovement/?_facets=True` | 2026-12-02 |
| 42 | `/dashboard/inventory/stockmovement/18/history/` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/18/change/` | تاريخ |
| 43 | `/dashboard/inventory/stockmovement/17/history/` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/17/change/` | تاريخ |
| 44 | `/dashboard/inventory/receipt/1/history/` | 200 |  | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة | `/dashboard/inventory/receipt/1/change/` | تاريخ |
| 45 | `/dashboard/inventory/receipt/add/?_changelist_filters=_facets%3DTrue` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | أضف سند تنزيل |
| 46 | `/dashboard/inventory/receipt/2/change/?_changelist_filters=_facets%3DTrue` | 200 |  | سند تنزيل #2 - المستودع \| عرض سند تنزيل \| عبر المحيط للأخشاب | عرض سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | 2 |
| 47 | `/dashboard/inventory/receipt/1/change/?_changelist_filters=_facets%3DTrue` | 200 |  | سند تنزيل #1 - فرع القويسمة \| تعديل سند تنزيل \| عبر المحيط للأخشاب | تعديل سند تنزيل | `/dashboard/inventory/receipt/?_facets=True` | 1 |
| 48 | `/dashboard/inventory/receipt/add/?_changelist_filters=status__exact%3Dactive` | 200 |  | إضافة سند تنزيل \| عبر المحيط للأخشاب | إضافة سند تنزيل | `/dashboard/inventory/receipt/?status__exact=active` | أضف سند تنزيل |
| 49 | `/dashboard/inventory/receipt/2/history/` | 200 |  | تاريخ التغيير: سند تنزيل #2 - المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #2 - المستودع | `/dashboard/inventory/receipt/2/change/` | تاريخ |
| 50 | `/dashboard/inventory/transfer/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #2: فرع القويسمة ← المستودع | `/dashboard/inventory/transfer/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 51 | `/dashboard/inventory/transfer/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل #1: المستودع ← فرع القويسمة | `/dashboard/inventory/transfer/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 52 | `/dashboard/inventory/stockmovement/18/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل وارد \| خشب زان \| 5.000 | `/dashboard/inventory/stockmovement/18/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 53 | `/dashboard/inventory/stockmovement/17/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 \| عبر المحيط للأخشاب | تاريخ التغيير: تحويل صادر \| خشب زان \| -5.000 | `/dashboard/inventory/stockmovement/17/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 54 | `/dashboard/inventory/receipt/2/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: سند تنزيل #2 - المستودع \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #2 - المستودع | `/dashboard/inventory/receipt/2/change/?_changelist_filters=_facets%3DTrue` | تاريخ |
| 55 | `/dashboard/inventory/receipt/1/history/?_changelist_filters=_facets%3DTrue` | 200 |  | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة \| عبر المحيط للأخشاب | تاريخ التغيير: سند تنزيل #1 - فرع القويسمة | `/dashboard/inventory/receipt/1/change/?_changelist_filters=_facets%3DTrue` | تاريخ |

#### روابط سُجّلت ولم تُفتح (100)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/` | `/dashboard/logout/` | تسجيل الخروج | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stock/` | `/dashboard/inventory/stock/` | عرض | نموذج GET (بحث/فلترة) |
| `/dashboard/password_change/` | `/dashboard/password_change/` | غيّر كلمة مروري | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/` | `/dashboard/inventory/transfer/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/add/` | `/dashboard/inventory/transfer/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` | ابحث | نموذج GET (بحث/فلترة) |
| `/dashboard/inventory/stockmovement/` | `/dashboard/inventory/stockmovement/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/` | `/dashboard/inventory/receipt/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/add/` | `/dashboard/inventory/receipt/add/` | احفظ | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/2/change/` | `/dashboard/inventory/transfer/2/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/transfer/1/change/` | `/dashboard/inventory/transfer/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/stockmovement/18/change/` | `/dashboard/inventory/stockmovement/18/change/` |  | نموذج POST (يغيّر البيانات) |
| `/dashboard/inventory/receipt/1/change/` | `/dashboard/inventory/receipt/1/cancel/` | إلغاء المستند | رابط يغيّر البيانات (حذف/إلغاء/خروج) |
| `/dashboard/inventory/receipt/1/change/` | `/dashboard/inventory/receipt/1/change/` | احفظ | نموذج POST (يغيّر البيانات) |

## زائر

### الروابط الميتة (0 رابطًا، 0 نوعًا)

لا شيء.

### صفحات مسدودة أو بلا طريق للعودة (0)

"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.

لا شيء.

### يفتحها مباشرة (200) ولا يصلها بالنقر (0)

لا شيء.

### كل الصفحات (4)

| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |
|---|---|---|---|---|---|---|---|
| 1 | `/` | 302 | /dashboard/login/?next=/ |  |  | `—` | نقطة البداية |
| 2 | `/dashboard/` | 302 | /dashboard/login/?next=/dashboard/ |  |  | `—` | نقطة البداية |
| 3 | `/dashboard/login/?next=/` | 200 |  | ادخل \| عبر المحيط للأخشاب |  | `/` | تحويل من / |
| 4 | `/dashboard/login/?next=/dashboard/` | 200 |  | ادخل \| عبر المحيط للأخشاب |  | `/dashboard/` | تحويل من /dashboard/ |

#### روابط سُجّلت ولم تُفتح (2)

| من | إلى | النص | السبب |
|---|---|---|---|
| `/dashboard/login/?next=/` | `/dashboard/login/?next=/` | ادخل | نموذج POST (يغيّر البيانات) |
