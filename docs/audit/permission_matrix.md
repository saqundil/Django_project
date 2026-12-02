# مصفوفة الصلاحيات

مولّدة آليًا من `core/tests_url_audit.py` (`UrlMatrixTests.test_matrix`) بطلب GET حقيقي على قاعدة الاختبار لكل رابط × كل حساب. لا تعدّلها يدويًا: أعد تشغيل الاختبار.

عدد الروابط: **96** (يساوي ما يُرجعه `get_resolver()`)، كل منها بـ GET، ومعها 2 صفوف POST للروابط التي تقبل POST فقط. عدد الطلبات: **686**.

الرموز: `302→login` تحويل لصفحة الدخول، `302→/path/` تحويل لمكان آخر، 405 = الطريقة غير مسموحة. 🔴 = 500، أو 200/201 لحساب لا يجب أن يفتح الرابط. 🟡 = رفض (403/404/تحويل للدخول) لحساب يملك الصلاحية حسب الكود؛ تفسيره في REPORT.md.

صف POST يرسل نموذجًا فارغًا بلا CSRF إجباري (Client العادي)، فلا يُنشئ شيئًا: 400 = وصل للـ view وفشل التحقق، أي أن الصلاحية سمحت.

حساب "معطّل" هو superuser و staff ومعه كل الصلاحيات لكن `is_active=False`، ودخل بـ `force_login`.

| # | الطريقة | الرابط | الاسم | زائر | مستخدم عادي | staff بلا صلاحيات | كاشير | أمين مخزن | معطّل (كل الصلاحيات) | superuser |
|---|---|---|---|---|---|---|---|---|---|
| 1 | GET | `/` | `home` | 302→login | 403 | 302→/dashboard/ | 302→/dashboard/sales/new/ | 302→/dashboard/ | 302→login | 302→/dashboard/ |
| 2 | GET | `/dashboard/login/` | `—` | 200 | 200 | 302→/dashboard/ | 302→/dashboard/ | 302→/dashboard/ | 200 | 302→/dashboard/ |
| 3 | GET | `/dashboard/sales/new/` | `sales:new` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 4 | GET | `/dashboard/sales/44/` | `sales:detail` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 5 | GET | `/dashboard/sales/44/print/a4/` | `sales:print_a4` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 6 | GET | `/dashboard/sales/44/print/receipt/` | `sales:print_receipt` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 7 | GET | `/dashboard/sales/api/products/?q=خشب` | `sales:api_products` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 8 | GET | `/dashboard/sales/api/customers/?q=أبو` | `sales:api_customers` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 9 | GET | `/dashboard/sales/api/customers/add/` | `sales:api_add_customer` | 302→login | 302→login | 405 | 405 | 405 | 302→login | 405 |
| 10 | GET | `/dashboard/sales/api/prices/` | `sales:api_prices` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 11 | GET | `/dashboard/inventory/stock/` | `inventory:stock` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 12 | GET | `/dashboard/inventory/stock/print/` | `inventory:stock_print` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 13 | GET | `/dashboard/inventory/stock/export/` | `inventory:stock_export` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 14 | GET | `/dashboard/search/` | `admin:search` | 302→login | 302→login | 200 | 200 | 200 | 302→login | 200 |
| 15 | GET | `/dashboard/` | `admin:index` | 302→login | 302→login | 200 | 200 | 200 | 302→login | 200 |
| 16 | GET | `/dashboard/login/` | `admin:login` | 200 | 200 | 302→/dashboard/ | 302→/dashboard/ | 302→/dashboard/ | 200 | 302→/dashboard/ |
| 17 | GET | `/dashboard/logout/` | `admin:logout` | 302→/dashboard/ | 302→/dashboard/ | 405 | 405 | 405 | 302→/dashboard/ | 405 |
| 18 | GET | `/dashboard/password_change/` | `admin:password_change` | 302→login | 302→login | 200 | 200 | 200 | 302→login | 200 |
| 19 | GET | `/dashboard/password_change/done/` | `admin:password_change_done` | 302→login | 302→login | 200 | 200 | 200 | 302→login | 200 |
| 20 | GET | `/dashboard/autocomplete/?app_label=sales&model_name=sale&field_name=customer&term=` | `admin:autocomplete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 21 | GET | `/dashboard/jsi18n/` | `admin:jsi18n` | 302→login | 302→login | 200 | 200 | 200 | 302→login | 200 |
| 22 | GET | `/dashboard/r/18/44/` | `admin:view_on_site` | 302→login | 302→login | 302→http://testserver/dashboard/sales/44/ | 302→http://testserver/dashboard/sales/44/ | 302→http://testserver/dashboard/sales/44/ | 302→login | 302→http://testserver/dashboard/sales/44/ |
| 23 | GET | `/dashboard/core/auditlog/` | `admin:core_auditlog_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 24 | GET | `/dashboard/core/auditlog/add/` | `admin:core_auditlog_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 25 | GET | `/dashboard/core/auditlog/57/history/` | `admin:core_auditlog_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 26 | GET | `/dashboard/core/auditlog/57/delete/` | `admin:core_auditlog_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 27 | GET | `/dashboard/core/auditlog/57/change/` | `admin:core_auditlog_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 28 | GET | `/dashboard/core/auditlog/57/` | `—` | 302→login | 302→login | 302→/dashboard/core/auditlog/57/change/ | 302→/dashboard/core/auditlog/57/change/ | 302→/dashboard/core/auditlog/57/change/ | 302→login | 302→/dashboard/core/auditlog/57/change/ |
| 29 | GET | `/dashboard/auth/user/125/password/` | `admin:auth_user_password_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 30 | GET | `/dashboard/auth/user/` | `admin:auth_user_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 31 | GET | `/dashboard/auth/user/add/` | `admin:auth_user_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 32 | GET | `/dashboard/auth/user/125/history/` | `admin:auth_user_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 33 | GET | `/dashboard/auth/user/125/delete/` | `admin:auth_user_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 34 | GET | `/dashboard/auth/user/125/change/` | `admin:auth_user_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 35 | GET | `/dashboard/auth/user/125/` | `—` | 302→login | 302→login | 302→/dashboard/auth/user/125/change/ | 302→/dashboard/auth/user/125/change/ | 302→/dashboard/auth/user/125/change/ | 302→login | 302→/dashboard/auth/user/125/change/ |
| 36 | GET | `/dashboard/auth/group/` | `admin:auth_group_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 37 | GET | `/dashboard/auth/group/add/` | `admin:auth_group_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 38 | GET | `/dashboard/auth/group/1/history/` | `admin:auth_group_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 39 | GET | `/dashboard/auth/group/1/delete/` | `admin:auth_group_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 40 | GET | `/dashboard/auth/group/1/change/` | `admin:auth_group_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 41 | GET | `/dashboard/auth/group/1/` | `—` | 302→login | 302→login | 302→/dashboard/auth/group/1/change/ | 302→/dashboard/auth/group/1/change/ | 302→/dashboard/auth/group/1/change/ | 302→login | 302→/dashboard/auth/group/1/change/ |
| 42 | GET | `/dashboard/catalog/branch/` | `admin:catalog_branch_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 43 | GET | `/dashboard/catalog/branch/add/` | `admin:catalog_branch_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 44 | GET | `/dashboard/catalog/branch/39/history/` | `admin:catalog_branch_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 45 | GET | `/dashboard/catalog/branch/39/delete/` | `admin:catalog_branch_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 46 | GET | `/dashboard/catalog/branch/39/change/` | `admin:catalog_branch_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 47 | GET | `/dashboard/catalog/branch/39/` | `—` | 302→login | 302→login | 302→/dashboard/catalog/branch/39/change/ | 302→/dashboard/catalog/branch/39/change/ | 302→/dashboard/catalog/branch/39/change/ | 302→login | 302→/dashboard/catalog/branch/39/change/ |
| 48 | GET | `/dashboard/catalog/product/` | `admin:catalog_product_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 49 | GET | `/dashboard/catalog/product/add/` | `admin:catalog_product_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 50 | GET | `/dashboard/catalog/product/45/history/` | `admin:catalog_product_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 51 | GET | `/dashboard/catalog/product/45/delete/` | `admin:catalog_product_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 52 | GET | `/dashboard/catalog/product/45/change/` | `admin:catalog_product_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 53 | GET | `/dashboard/catalog/product/45/` | `—` | 302→login | 302→login | 302→/dashboard/catalog/product/45/change/ | 302→/dashboard/catalog/product/45/change/ | 302→/dashboard/catalog/product/45/change/ | 302→login | 302→/dashboard/catalog/product/45/change/ |
| 54 | GET | `/dashboard/catalog/customer/` | `admin:catalog_customer_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 55 | GET | `/dashboard/catalog/customer/add/` | `admin:catalog_customer_add` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 56 | GET | `/dashboard/catalog/customer/91/history/` | `admin:catalog_customer_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 57 | GET | `/dashboard/catalog/customer/91/delete/` | `admin:catalog_customer_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 58 | GET | `/dashboard/catalog/customer/91/change/` | `admin:catalog_customer_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 59 | GET | `/dashboard/catalog/customer/91/` | `—` | 302→login | 302→login | 302→/dashboard/catalog/customer/91/change/ | 302→/dashboard/catalog/customer/91/change/ | 302→/dashboard/catalog/customer/91/change/ | 302→login | 302→/dashboard/catalog/customer/91/change/ |
| 60 | GET | `/dashboard/inventory/stockmovement/` | `admin:inventory_stockmovement_changelist` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 61 | GET | `/dashboard/inventory/stockmovement/add/` | `admin:inventory_stockmovement_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 62 | GET | `/dashboard/inventory/stockmovement/124/history/` | `admin:inventory_stockmovement_history` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 63 | GET | `/dashboard/inventory/stockmovement/124/delete/` | `admin:inventory_stockmovement_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 64 | GET | `/dashboard/inventory/stockmovement/124/change/` | `admin:inventory_stockmovement_change` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 65 | GET | `/dashboard/inventory/stockmovement/124/` | `—` | 302→login | 302→login | 302→/dashboard/inventory/stockmovement/124/change/ | 302→/dashboard/inventory/stockmovement/124/change/ | 302→/dashboard/inventory/stockmovement/124/change/ | 302→login | 302→/dashboard/inventory/stockmovement/124/change/ |
| 66 | GET | `/dashboard/inventory/receipt/18/cancel/` | `admin:inventory_receipt_cancel` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 67 | GET | `/dashboard/inventory/receipt/` | `admin:inventory_receipt_changelist` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 68 | GET | `/dashboard/inventory/receipt/add/` | `admin:inventory_receipt_add` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 69 | GET | `/dashboard/inventory/receipt/18/history/` | `admin:inventory_receipt_history` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 70 | GET | `/dashboard/inventory/receipt/18/delete/` | `admin:inventory_receipt_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 71 | GET | `/dashboard/inventory/receipt/18/change/` | `admin:inventory_receipt_change` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 72 | GET | `/dashboard/inventory/receipt/18/` | `—` | 302→login | 302→login | 302→/dashboard/inventory/receipt/18/change/ | 302→/dashboard/inventory/receipt/18/change/ | 302→/dashboard/inventory/receipt/18/change/ | 302→login | 302→/dashboard/inventory/receipt/18/change/ |
| 73 | GET | `/dashboard/inventory/transfer/12/cancel/` | `admin:inventory_transfer_cancel` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 74 | GET | `/dashboard/inventory/transfer/` | `admin:inventory_transfer_changelist` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 75 | GET | `/dashboard/inventory/transfer/add/` | `admin:inventory_transfer_add` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 76 | GET | `/dashboard/inventory/transfer/12/history/` | `admin:inventory_transfer_history` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 77 | GET | `/dashboard/inventory/transfer/12/delete/` | `admin:inventory_transfer_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 78 | GET | `/dashboard/inventory/transfer/12/change/` | `admin:inventory_transfer_change` | 302→login | 302→login | 403 | 403 | 200 | 302→login | 200 |
| 79 | GET | `/dashboard/inventory/transfer/12/` | `—` | 302→login | 302→login | 302→/dashboard/inventory/transfer/12/change/ | 302→/dashboard/inventory/transfer/12/change/ | 302→/dashboard/inventory/transfer/12/change/ | 302→login | 302→/dashboard/inventory/transfer/12/change/ |
| 80 | GET | `/dashboard/sales/sale/44/cancel/` | `admin:sales_sale_cancel` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 81 | GET | `/dashboard/sales/sale/` | `admin:sales_sale_changelist` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 82 | GET | `/dashboard/sales/sale/add/` | `admin:sales_sale_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 83 | GET | `/dashboard/sales/sale/44/history/` | `admin:sales_sale_history` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 84 | GET | `/dashboard/sales/sale/44/delete/` | `admin:sales_sale_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 85 | GET | `/dashboard/sales/sale/44/change/` | `admin:sales_sale_change` | 302→login | 302→login | 403 | 200 | 403 | 302→login | 200 |
| 86 | GET | `/dashboard/sales/sale/44/` | `—` | 302→login | 302→login | 302→/dashboard/sales/sale/44/change/ | 302→/dashboard/sales/sale/44/change/ | 302→/dashboard/sales/sale/44/change/ | 302→login | 302→/dashboard/sales/sale/44/change/ |
| 87 | GET | `/dashboard/sales/payment/32/cancel/` | `admin:sales_payment_cancel` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 88 | GET | `/dashboard/sales/payment/` | `admin:sales_payment_changelist` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 89 | GET | `/dashboard/sales/payment/add/` | `admin:sales_payment_add` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 90 | GET | `/dashboard/sales/payment/32/history/` | `admin:sales_payment_history` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 91 | GET | `/dashboard/sales/payment/32/delete/` | `admin:sales_payment_delete` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 403 |
| 92 | GET | `/dashboard/sales/payment/32/change/` | `admin:sales_payment_change` | 302→login | 302→login | 403 | 403 | 403 | 302→login | 200 |
| 93 | GET | `/dashboard/sales/payment/32/` | `—` | 302→login | 302→login | 302→/dashboard/sales/payment/32/change/ | 302→/dashboard/sales/payment/32/change/ | 302→/dashboard/sales/payment/32/change/ | 302→login | 302→/dashboard/sales/payment/32/change/ |
| 94 | GET | `/dashboard/sales/` | `admin:app_list` | 302→login | 302→login | 404 | 200 | 404 | 302→login | 200 |
| 95 | GET | `/dashboard/no-such-page/` | `—` | 302→login | 302→login | 404 | 404 | 404 | 302→login | 404 |
| 96 | GET | `/sales/new/` | `—` | 301→/dashboard/sales/new/ | 301→/dashboard/sales/new/ | 301→/dashboard/sales/new/ | 301→/dashboard/sales/new/ | 301→/dashboard/sales/new/ | 301→/dashboard/sales/new/ | 301→/dashboard/sales/new/ |
| 97 | POST | `/dashboard/sales/api/customers/add/` | `sales:api_add_customer` | 302→login | 302→login | 403 | 400 | 403 | 302→login | 400 |
| 98 | POST | `/dashboard/logout/` | `admin:logout` | 302→/dashboard/ | 302→/dashboard/ | 200 | 200 | 200 | 302→/dashboard/ | 200 |

## الخلايا المعلَّمة (0)

لا شيء.
