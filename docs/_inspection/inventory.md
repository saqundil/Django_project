# جرد الفحص (المرحلة 1): عبر المحيط للأخشاب (Ocean Wood)

> وثيقة عمل داخلية للقراءة فقط، كُتبت قبل كتابة المجلد. تاريخ الفحص: 2026-12-14.
> لم يُعدَّل أي ملف من كود المشروع، ولم يُفتح اتصال بقاعدة البيانات، ولم تُشغَّل migrations ولا اختبارات.

## 1. المراجعة والإصدارات

| البند | القيمة | المصدر |
|---|---|---|
| الفرع | `master` | `git branch --show-current` |
| الـ commit | `ad4d286745eed22fa1c77e4c6958421a018ae197` (2026-12-12) | `git rev-parse HEAD` |
| ملفات غير متتبَّعة وقت الفحص | `.vscode/`، `PROJECT_AUDIT.md` | `git status` |
| ملفات متتبَّعة | 227 | `git ls-files` |
| Python | 3.15 (README)؛ بيئة venv على هذا الجهاز 3.15.2 | `README.md` |
| Django | 6.1.3 | `requirements.txt` |
| PostgreSQL | "الإصدار 16 أو أحدث" في README؛ لا قيد إصدار في الكود | `README.md` |
| مشغّل PostgreSQL | psycopg 3.3.9 (+ binary) | `requirements.txt` |
| مكتبات أخرى | django-axes 9.1.0، django-unfold 0.111.0، waitress 3.0.2، whitenoise 6.12.0، python-dotenv 1.2.4 | `requirements.txt` |
| أدوات التطوير | playwright 1.65.2، ruff 0.17.6 | `requirements-dev.txt` |

لا يوجد `pyproject.toml` ولا lock file، والإصدارات مثبّتة بـ `==` في `requirements*.txt`.

## 2. الإعدادات (`config/settings.py`)

- ملف إعدادات واحد. القيم من `.env` عبر `python-dotenv` و `config/env.py`. لا ملفات dev/prod منفصلة؛ الفرق بـ `DEBUG`.
- `config/settings_review.py` موجود على القرص لكنه مستثنى في `.gitignore` (أداة مراجعة قديمة، قاعدة `ocean_wood_review`).
- `INSTALLED_APPS`: unfold، unfold.contrib.filters، admin، auth، contenttypes، sessions، messages، staticfiles، axes، core، catalog، inventory، sales.
- `DATABASES`: محرك واحد `django.db.backends.postgresql`؛ الأسماء `DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT`.
- `MIDDLEWARE`: Security، WhiteNoise، Session، Common، Csrf، Auth، Messages، XFrameOptions، Axes.
- `AUTH_USER_MODEL`: غير معرّف، أي `auth.User` الافتراضي.
- اللغة `ar`، المنطقة `Asia/Amman`، `USE_TZ=True`، فاصل آلاف، تنسيقات `config/formats/ar/formats.py`.
- Static: `STATIC_ROOT=staticfiles` تخدمه whitenoise. لا `MEDIA_ROOT` (الشعار في القاعدة BinaryField).
- السجلات: `logs/ocean_wood.log` يدور يوميًا، 60 يومًا.

**قواعد SQLite:** ثلاثة ملفات `*.sqlite3` في الجذر، مستثناة في `.gitignore` ولا يقرؤها أي كود. ليست تناقضًا جوهريًا: محرك القاعدة الوحيد في الإعدادات هو PostgreSQL.

## 3. التطبيقات

| التطبيق | models | views/urls | forms | admin | signals | commands | templates | tests |
|---|---|---|---|---|---|---|---|---|
| `core` | AuditLog، CompanySettings، LoginLock (proxy)، Cancellable (abstract) | `views.py` (home، legacy_redirect) | داخل `admin.py` | نعم | لا | 6 | admin overrides | 14 ملفًا |
| `catalog` | Branch، Product، Customer | لا | لا | نعم | لا | لا | admin overrides | 2 |
| `inventory` | StockMovement، Receipt(+Item)، Transfer(+Item)، StockCount(+Item) | `views.py` + `urls.py` (stock) | formsets في admin | نعم | لا | لا | stock + admin | 6 |
| `sales` | Sale، SaleItem، Payment، SaleReturn(+Item)، PosSubmission | `views.py` + `urls.py` | `forms.py` | نعم | لا | لا | POS + طباعة + admin | 7 |

لا يوجد `serializers` ولا Django REST Framework. لا signals (`post_save` وغيرها) في المشروع: كل منطق ما بعد الحفظ استدعاء صريح.

## 4. منطق الأعمال: أين يُحسب

| العملية | المكان | transaction | قفل |
|---|---|---|---|
| إجمالي الفاتورة وحركاتها | `sales/services.py: post_sale` | `@transaction.atomic` + `atomic` في `new_sale` | `select_for_update` على سطر الفرع (`stock_shortages`) |
| مجموع البند | `SaleItem.save` (تقريب ROUND_HALF_UP لـ 3 خانات) | — | — |
| رصيد المخزون | `inventory/services.py: stock_balance` = مجموع `StockMovement.qty` | — | — |
| سند تنزيل / تحويل / جرد | `post_receipt` / `post_transfer` / `post_stock_count` | atomic | التحويل والجرد يقفلان الفرع |
| رصيد الزبون | `sales/services.py: customer_balance`، و `core/kpis.py: balance_expression` بنفس المعادلة | — | — |
| المرتجع | `create_sale_return` / `price_sale_return` | atomic | `select_for_update` على الفاتورة |
| الإلغاء | `core/services.py: cancel_document` | atomic | `select_for_update` على المستند |
| الخصم | رقم واحد على رأس الفاتورة؛ لا حد أعلى إلا "≤ مجموع البنود" | — | — |
| الضريبة | غير منفّذة | — | — |
| المشتريات / الموردون | غير منفّذة (سند تنزيل بلا سعر، والمورد نص) | — | — |

## 5. الفروع

- الفرع يُختار صراحة في كل فاتورة (`Sale.branch`)، ويُتذكّر في الجلسة (`pos_branch_id`). لا فرع افتراضي من المستخدم.
- البيانات غير مقسّمة بالفرع لأدوار المدير والمحاسب والبائع: يرون ويبيعون من كل الفروع.
- `Branch.users` (الفروع المسندة) يقيّد: دور `warehouse_viewer` في كل شيء (`core/permissions.py`)، وأرقام الرئيسية لمن لا يملك `catalog.view_all_branches` (`core/kpis.py`).
- ملاحظة: تعليق `Branch.users` في `catalog/models.py` يقول إنه يقيّد المشاهد وحده، بينما `core/kpis.py` يستعمله لنطاق الرئيسية أيضًا (أُضيف لاحقًا في migration `catalog.0006`). التعليق أقدم من الكود.

## 6. الطباعة

- A4: `sales/templates/sales/print_a4.html` و `print_return_a4.html`، `@page a4 { size: A4 }`.
- 80mm: `print_receipt.html` و `print_return_receipt.html`، `@page receipt { size: 80mm auto; margin: 0 }`، عرض المحتوى 72mm.
- الاختيار برابط منفصل لكل حجم، لا إعداد. الطباعة بـ `window.print()` في المتصفح (`print.js`)، والإيصال بعد "حفظ وطباعة إيصال" داخل iframe من نفس الموقع (`detail.js`).
- لا مكتبة PDF في الخادم.

## 7. الـ migrations

26 migration في تطبيقات المشروع (core 4، catalog 6، inventory 7، sales 9)، و55 مع Django و axes. لا `RunSQL`. خمس `RunPython`:
`catalog.0002 check_duplicate_phones`، `catalog.0003 fill_search_name`، `catalog.0006 grant`، `inventory.0005 create_group/delete_group`، `sales.0006 check_existing_data`. التفاصيل في `docs/database/generated/migrations.md`.

## 8. الاختبارات

29 ملف اختبار، فيها 516 دالة `test_` بالعدّ النصي (`grep`)؛ يشمل اختبارات متصفح (playwright) واختبارات تزحف على الواجهة وتلتقط صورًا. **لم تُشغَّل** في هذا الفحص: تحتاج خادم PostgreSQL (Django ينشئ قاعدة اختبار على نفس الخادم). `docs/REMAINING.md` يذكر 4 اختبارات فاشلة معروفة (L1: رفض `api/` ليس JSON)، وهي اختبارات "finding" في `core/tests/test_url_audit.py`.

**تحديث 2026-12-14:** شُغّلت لاحقًا على قاعدة PostgreSQL 19 مؤقتة مستقلة: 515 ناجح، وفاشل واحد (`test_finding_api_denials_are_not_json` بأربعة اختبارات فرعية). التفاصيل في `docs/testing/README.md`.

## 9. التشغيل

- لا Docker ولا Compose. خادم واحد على Windows: `manage.py serve` (waitress، 8 خيوط) عبر مهمة مجدولة (README).
- النسخ الاحتياطي: `scripts/backup.ps1` (pg_dump بصيغة custom، فحص بـ pg_restore --list، حذف الأقدم من 30 يومًا)، بمهمة مجدولة يدوية الإعداد.
- لا مهام خلفية (Celery/cron داخل الكود). لا بريد في الإنتاج.

## 10. فجوات وملاحظات (غير منفّذ أو غامض)

- لا موردون ولا فواتير شراء ولا تكلفة ولا قيمة مخزون ولا أرباح.
- لا ضريبة (معلّقة بقرار المالك). `tax_number` نص على المطبوع فقط.
- الوحدة نص حر لكل صنف؛ لا أبعاد ولا م³ ولا تحويل وحدات.
- لا عملة مسمّاة في الكود؛ كل المبالغ `numeric(12,3)` بعملة ضمنية واحدة.
- لا إغلاق صندوق ولا مصاريف؛ "نقد الصندوق" في الرئيسية محسوب.
- لا عرض سعر ولا حجز.
- الإلغاء يحذف صفوف `StockMovement` للمستند (لا قيود عكسية)؛ الأثر التاريخي في `AuditLog` وحقول الإلغاء.
- تعليق قديم: `inventory/admin.py: DocumentAdmin.has_delete_permission` يقول "الإلغاء سيأتي في خطوة لاحقة" والإلغاء منفّذ.
- تعليق في `config/urls.py` يذكر `templates/admin/base_site.html` وهذا الملف غير موجود (الرأس من قوالب unfold في `templates/unfold/helpers/`).
- **تحديث 2026-12-14:** صُحّح تعليقا `Branch.users` و`config/urls.py` (التغيير الوحيد في الكود). تعليق `DocumentAdmin.has_delete_permission` لم يُغيَّر.

## 11. ملخص الأعداد

| البند | العدد |
|---|---|
| تطبيقات المشروع | 4 (من 13 مثبتة) |
| جداول المشروع (منها جدول ربط تلقائي) | 19 (1) |
| أعمدة جداول المشروع | 155 |
| مفاتيح أجنبية في جداول المشروع | 41 |
| روابط URL كلها / مخصّصة للمشروع | 125 / 17 |
| migrations المشروع / الكل | 26 / 55 |
| أوامر manage.py للمشروع | 6 |

**القرار:** لا تناقض جوهري (قاعدة واحدة PostgreSQL، ونقطة دخول واضحة `manage.py serve`)، فالعمل يستمر إلى المرحلة 2.
