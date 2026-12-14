# نتيجة تشغيل الاختبارات

> مسجّلة بـ `scripts/record_test_results.py` من تشغيل واحد. لقطة لا تتجدد إلا بتشغيل جديد.

| البند | القيمة |
|---|---|
| التاريخ | 2026-12-14 |
| المراجعة | `ad4d286745eed22fa1c77e4c6958421a018ae197` (الكود قبل commit التوثيق؛ الفرق تعليقان فقط) |
| قاعدة الاختبار | PostgreSQL 19.0 مؤقت ومستقل (initdb في مجلد مؤقت، منفذ 55432، يُحذف بعد التشغيل). Docker غير مثبّت على الجهاز، فلم يُستعمل postgres:16. ليس قاعدة ocean_wood الحقيقية. |
| الأمر | `manage.py test -v 2 --noinput` مع `DB_HOST/DB_PORT/DB_USER/DB_NAME` موجّهة للقاعدة المؤقتة |
| Django: Ran | 516 اختبارًا في 281.643 ثانية |
| ناجح `passed` | 515 |
| فاشل `failed` | 1 |
| خطأ `error` | 0 |
| متخطّى `skipped` | 0 |
| لم تُعرف نتيجته `not_run` | 0 |

## الاختبارات غير الناجحة

| الاختبار | الملف | النتيجة | السبب (آخر سطر من الخطأ) |
|---|---|---|---|
| `AuditFindingTests.test_finding_api_denials_are_not_json` | `core/tests/test_url_audit.py` | `failed` | (url='sales:api_products', who='staff') AssertionError: 'text/html; charset=utf-8' != 'application/json' / (url='sales:api_customers', who='staff') AssertionError: 'text/html; charset=utf-8' != 'application/json' / (url='sales:api_prices', who='staff') AssertionError: 'text/html; charset=utf-8' != 'application/json' / (who='anon') AssertionError: 302 not found in (401, 403) |

النتيجة لكل اختبار في [test-results.csv](test-results.csv).
