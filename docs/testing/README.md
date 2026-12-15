# نتيجة تشغيل الاختبارات

> مسجّلة بـ `scripts/record_test_results.py` من تشغيل واحد. لقطة لا تتجدد إلا بتشغيل جديد.

| البند | القيمة |
|---|---|
| التاريخ | 2026-12-15 |
| المراجعة | `0ba28910316f69aa68a28ecf74d566881b4ccba6` (الفرع feature/units؛ آخر تغيير في الكود 5a84e17، و0ba2891 توثيق فقط) |
| قاعدة الاختبار | PostgreSQL 19 مؤقتة (ocean_wood_tmp)، Python 3.15، Django 6.1.3 |
| الأمر | `manage.py test -v 2 --noinput` مع `DB_HOST/DB_PORT/DB_USER/DB_NAME` موجّهة للقاعدة المؤقتة |
| Django: Ran | 602 اختبارًا في 383.868 ثانية |
| ناجح `passed` | 602 |
| فاشل `failed` | 0 |
| خطأ `error` | 0 |
| متخطّى `skipped` | 0 |
| لم تُعرف نتيجته `not_run` | 0 |

## الاختبارات غير الناجحة

لا يوجد.

النتيجة لكل اختبار في [test-results.csv](test-results.csv).
