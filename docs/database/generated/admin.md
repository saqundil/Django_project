# قاموس البيانات: `admin`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `django_admin_log`

- **النموذج:** `admin.LogEntry` (مدخلة سجلات)
- **المصدر:** `venv/Lib/site-packages/django/contrib/admin/models.py`
- **الترتيب الافتراضي (ordering):** `-action_time`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `action_time` | `action_time` DateTimeField (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: `django.utils.timezone.now()` |  |  |
| `user_id` | `user` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_user.id` (CASCADE) |  |
| `content_type_id` | `content_type` ForeignKey (blank) | `integer` | NULL | FK INDEX |  | ForeignKey → `django_content_type.id` (SET_NULL) |  |
| `object_id` | `object_id` TextField (blank) | `text` | NULL |  |  |  |  |
| `object_repr` | `object_repr` CharField | `varchar(200)` | NOT NULL |  |  |  |  |
| `action_flag` | `action_flag` PositiveSmallIntegerField | `smallint` | NOT NULL |  |  |  | `1`=إضافة, `2`=تعديل, `3`=حذف |
| `change_message` | `change_message` TextField (blank) | `text` | NOT NULL |  |  |  |  |
