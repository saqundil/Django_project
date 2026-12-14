# قاموس البيانات: `contenttypes`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `django_content_type`

- **النموذج:** `contenttypes.ContentType` (نوع المحتوى)
- **المصدر:** `venv/Lib/site-packages/django/contrib/contenttypes/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `app_label` | `app_label` CharField | `varchar(100)` | NOT NULL |  |  |  |  |
| `model` | `model` CharField | `varchar(100)` | NOT NULL |  |  |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | app_label, model |  |
