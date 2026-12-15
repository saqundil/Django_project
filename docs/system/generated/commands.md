# أوامر manage.py الخاصة بالمشروع

| الأمر | التطبيق | الملف | الخيارات | الوصف (help) |
|---|---|---|---|---|
| `cancelled_without_movements` | `core` | `core/management/commands/cancelled_without_movements.py` | `--ids` | يعدّ المستندات الملغاة التي لا حركات مخزون لها (حُذفت حركاتها قبل K-01). للقراءة فقط. |
| `compile_translations` | `core` | `core/management/commands/compile_translations.py` | — | يحوّل ملفات .po في LOCALE_PATHS إلى .mo (بلا gettext). |
| `convert_units` | `catalog` | `catalog/management/commands/convert_units.py` | `--mapping`, `--apply` | يربط الأصناف بوحدات الرصيد حسب جدول مطابقة. تجربة بلا كتابة ما لم يُذكر --apply. |
| `normalize_phones` | `core` | `core/management/commands/normalize_phones.py` | `--apply` | يوحّد صيغة هواتف الزبائن. للقراءة فقط ما لم يُمرَّر --apply. |
| `seed` | `core` | `core/management/commands/seed.py` | `--clear`, `--force` | يضيف سطرين من البيانات التجريبية في كل جدول (آمن للتكرار)، أو يحذفها بـ --clear. |
| `serve` | `core` | `core/management/commands/serve.py` | `--host`, `--port` | تشغيل النظام بخادم waitress على المنفذ PORT من ملف .env (الافتراضي 8080). |
| `setup_roles` | `core` | `core/management/commands/setup_roles.py` | `--reset` | ينشئ مجموعات المدير والمحاسب والبائع مع صلاحياتها (آمن للتكرار). |
| `unit_values` | `catalog` | `catalog/management/commands/unit_values.py` | `--names` | يعرض قيم الوحدة النصية الحالية وعدد الأصناف لكل قيمة، أساسًا لجدول المطابقة. للقراءة فقط. |
| `users_without_branch` | `core` | `core/management/commands/users_without_branch.py` | — | يعرض الموظفين النشطين بلا فرع مسند ممن لا يرون كل الفروع (لإسناد فروعهم قبل النشر). |

أوامر من مكتبات أخرى متاحة أيضًا (django، axes، unfold، whitenoise...): `axes`, `django.contrib.auth`, `django.contrib.contenttypes`, `django.contrib.sessions`, `django.contrib.staticfiles`, `django.core`
