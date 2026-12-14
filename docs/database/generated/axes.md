# قاموس البيانات: `axes`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `axes_accessattempt`

- **النموذج:** `axes.AccessAttempt` (محاولة دخول)
- **المصدر:** `venv/Lib/site-packages/axes/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `user_agent` | `user_agent` CharField | `varchar(255)` | NOT NULL | INDEX |  |  |  |
| `ip_address` | `ip_address` GenericIPAddressField | `inet` | NULL | INDEX |  |  |  |
| `username` | `username` CharField | `varchar(255)` | NULL | INDEX |  |  |  |
| `http_accept` | `http_accept` CharField | `varchar(1025)` | NOT NULL |  |  |  |  |
| `path_info` | `path_info` CharField | `varchar(255)` | NOT NULL |  |  |  |  |
| `attempt_time` | `attempt_time` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |
| `get_data` | `get_data` TextField | `text` | NOT NULL |  |  |  |  |
| `post_data` | `post_data` TextField | `text` | NOT NULL |  |  |  |  |
| `failures_since_start` | `failures_since_start` PositiveIntegerField | `integer` | NOT NULL |  |  |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | username, ip_address, user_agent |  |

## `axes_accessattemptexpiration`

- **النموذج:** `axes.AccessAttemptExpiration` (access attempt expiration)
- **المصدر:** `venv/Lib/site-packages/axes/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `access_attempt_id` | `access_attempt` OneToOneField | `integer` | NOT NULL | PK FK |  | OneToOne → `axes_accessattempt.id` (CASCADE) |  |
| `expires_at` | `expires_at` DateTimeField | `timestamp with time zone` | NOT NULL |  |  |  |  |

## `axes_accessfailurelog`

- **النموذج:** `axes.AccessFailureLog` (سجل دخول فاشلة)
- **المصدر:** `venv/Lib/site-packages/axes/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `user_agent` | `user_agent` CharField | `varchar(255)` | NOT NULL | INDEX |  |  |  |
| `ip_address` | `ip_address` GenericIPAddressField | `inet` | NULL | INDEX |  |  |  |
| `username` | `username` CharField | `varchar(255)` | NULL | INDEX |  |  |  |
| `http_accept` | `http_accept` CharField | `varchar(1025)` | NOT NULL |  |  |  |  |
| `path_info` | `path_info` CharField | `varchar(255)` | NOT NULL |  |  |  |  |
| `attempt_time` | `attempt_time` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |
| `locked_out` | `locked_out` BooleanField (blank) | `boolean` | NOT NULL |  | Python: `False` |  |  |

## `axes_accesslog`

- **النموذج:** `axes.AccessLog` (سجل الدخول)
- **المصدر:** `venv/Lib/site-packages/axes/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `user_agent` | `user_agent` CharField | `varchar(255)` | NOT NULL | INDEX |  |  |  |
| `ip_address` | `ip_address` GenericIPAddressField | `inet` | NULL | INDEX |  |  |  |
| `username` | `username` CharField | `varchar(255)` | NULL | INDEX |  |  |  |
| `http_accept` | `http_accept` CharField | `varchar(1025)` | NOT NULL |  |  |  |  |
| `path_info` | `path_info` CharField | `varchar(255)` | NOT NULL |  |  |  |  |
| `attempt_time` | `attempt_time` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |
| `logout_time` | `logout_time` DateTimeField (blank) | `timestamp with time zone` | NULL |  |  |  |  |
| `session_hash` | `session_hash` CharField (blank) | `varchar(64)` | NOT NULL |  | Python: `''` |  |  |
