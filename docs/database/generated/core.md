# قاموس البيانات: `core`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `core_auditlog`

- **النموذج:** `core.AuditLog` (سجل تعديل)
- **المصدر:** `core/models.py`
- **الترتيب الافتراضي (ordering):** `-created_at, -id`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `user_id` | `user` ForeignKey (blank) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `action` | `action` CharField | `varchar(10)` | NOT NULL |  |  |  | `create`=إنشاء, `update`=تعديل, `cancel`=إلغاء, `delete`=حذف |
| `content_type_id` | `content_type` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `django_content_type.id` (PROTECT) |  |
| `object_id` | `object_id` PositiveBigIntegerField | `bigint` | NOT NULL |  |  |  |  |
| `object_repr` | `object_repr` CharField | `varchar(255)` | NOT NULL |  |  |  |  |
| `changes` | `changes` JSONField (blank) | `jsonb` | NOT NULL |  | Python: `builtins.dict()` |  |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL | INDEX | Python: وقت الإنشاء (auto_now_add) |  |  |

**الفهارس (Meta.indexes):**

- `core_auditl_content_fec0c4_idx`: content_type, object_id

## `core_companysettings`

- **النموذج:** `core.CompanySettings` (بيانات الشركة)
- **المصدر:** `core/models.py`
- **الوصف (docstring):** بيانات الشركة في رأس الفواتير المطبوعة (A4 والإيصال 80mm): سجل واحد فقط، يُعدَّل من اللوحة. H4 في تقرير الفحص: كانت قيمًا مؤقتة مكتوبة في config/settings.py. الشعار يُحفظ في قاعدة البيانات نفسها (لا ملفًا على القرص): يدخل في النسخة الاحتياطية تلقائيًا، ولا يحتاج إعداد خدمة ملفات مع waitress، ويُطبع داخل iframe الإيصال بلا طلب إضافي (data URI).

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `name` | `name` CharField | `varchar(150)` | NOT NULL |  |  |  |  |
| `phone` | `phone` CharField (blank) | `varchar(100)` | NOT NULL |  |  |  |  |
| `address` | `address` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `tax_number` | `tax_number` CharField (blank) | `varchar(50)` | NOT NULL |  |  |  |  |
| `invoice_footer` | `invoice_footer` TextField (blank) | `text` | NOT NULL |  | Python: `'شكرًا لتعاملكم معنا'` |  |  |
| `logo` | `logo` BinaryField (blank) (غير قابل للتعديل في النماذج) | `bytea` | NULL |  |  |  |  |
| `logo_type` | `logo_type` CharField (blank) (غير قابل للتعديل في النماذج) | `varchar(20)` | NOT NULL |  |  |  |  |
| `logo_name` | `logo_name` CharField (blank) (غير قابل للتعديل في النماذج) | `varchar(255)` | NOT NULL |  |  |  |  |
| `updated_at` | `updated_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت كل حفظ (auto_now) |  |  |

## نماذج Proxy (بلا جدول خاص)

| النموذج | الجدول الفعلي | المصدر |
|---|---|---|
| `core.LoginLock` | `axes_accessattempt` | `core/models.py` |
