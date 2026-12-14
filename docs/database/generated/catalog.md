# قاموس البيانات: `catalog`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `catalog_branch`

- **النموذج:** `catalog.Branch` (فرع)
- **المصدر:** `catalog/models.py`
- **الترتيب الافتراضي (ordering):** `name`
- **صلاحيات مخصّصة:** `view_all_branches`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `name` | `name` CharField | `varchar(100)` | NOT NULL | UNIQUE |  |  |  |
| `kind` | `kind` CharField | `varchar(20)` | NOT NULL |  | Python: `'shop'` |  | `warehouse`=مستودع, `shop`=فرع |
| `is_active` | `is_active` BooleanField | `boolean` | NOT NULL |  | Python: `True` |  |  |

## `catalog_branch_users`

- **النموذج:** `catalog.Branch_users` (branch-user علاقة)
- **المصدر:** `catalog/models.py`
- **جدول ربط ينشئه Django تلقائيًا** لحقل ManyToMany.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `branch_id` | `branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (CASCADE) |  |
| `user_id` | `user` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_user.id` (CASCADE) |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | branch, user |  |

## `catalog_customer`

- **النموذج:** `catalog.Customer` (زبون)
- **المصدر:** `catalog/models.py`
- **الترتيب الافتراضي (ordering):** `name`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `name` | `name` CharField | `varchar(150)` | NOT NULL |  |  |  |  |
| `search_name` | `search_name` CharField (blank) (غير قابل للتعديل في النماذج) | `varchar(150)` | NOT NULL | INDEX |  |  |  |
| `phone` | `phone` CharField (blank) | `varchar(30)` | NOT NULL |  |  |  |  |
| `opening_balance` | `opening_balance` DecimalField | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `is_active` | `is_active` BooleanField | `boolean` | NOT NULL |  | Python: `True` |  |  |
| `notes` | `notes` TextField (blank) | `text` | NOT NULL |  |  |  |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `unique_customer_phone` | UniqueConstraint | phone | (NOT (AND: ('phone', ''))) |

## `catalog_product`

- **النموذج:** `catalog.Product` (صنف)
- **المصدر:** `catalog/models.py`
- **الترتيب الافتراضي (ordering):** `name`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `name` | `name` CharField | `varchar(150)` | NOT NULL | UNIQUE |  |  |  |
| `search_name` | `search_name` CharField (blank) (غير قابل للتعديل في النماذج) | `varchar(150)` | NOT NULL | INDEX |  |  |  |
| `category` | `category` CharField (blank) | `varchar(100)` | NOT NULL |  |  |  |  |
| `unit` | `unit` CharField | `varchar(30)` | NOT NULL |  | Python: `'لوح'` |  |  |
| `default_price` | `default_price` DecimalField | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `reorder_level` | `reorder_level` DecimalField | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `is_active` | `is_active` BooleanField | `boolean` | NOT NULL |  | Python: `True` |  |  |
| `notes` | `notes` TextField (blank) | `text` | NOT NULL |  |  |  |  |
