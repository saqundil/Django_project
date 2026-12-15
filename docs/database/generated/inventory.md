# قاموس البيانات: `inventory`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `inventory_receipt`

- **النموذج:** `inventory.Receipt` (سند تنزيل)
- **المصدر:** `inventory/models.py`
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `cancel_receipt`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `status` | `status` CharField (غير قابل للتعديل في النماذج) | `varchar(10)` | NOT NULL | INDEX | Python: `'active'` |  | `active`=نشط, `cancelled`=ملغى |
| `cancelled_at` | `cancelled_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NULL |  |  |  |  |
| `cancelled_by_id` | `cancelled_by` ForeignKey (blank) (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `cancel_reason` | `cancel_reason` TextField (blank) (غير قابل للتعديل في النماذج) | `text` | NOT NULL |  |  |  |  |
| `branch_id` | `branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `source_note` | `source_note` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `created_by_id` | `created_by` ForeignKey (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

## `inventory_receiptitem`

- **النموذج:** `inventory.ReceiptItem` (بند)
- **المصدر:** `inventory/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `receipt_id` | `receipt` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `inventory_receipt.id` (CASCADE) |  |
| `product_id` | `product` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_product.id` (PROTECT) |  |
| `qty` | `qty` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |

## `inventory_stockcount`

- **النموذج:** `inventory.StockCount` (سند جرد)
- **المصدر:** `inventory/models.py`
- **الوصف (docstring):** سند جرد: الرصيد الافتتاحي عند بدء العمل على النظام، أو تسوية بعد الجرد الدوري (C2 في تقرير الفحص). الموظف يكتب لكل صنف الكمية الموجودة فعلًا في الفرع في تاريخ السند. عند الحفظ يحسب النظام رصيده في ذلك التاريخ (رصيد النظام) ويسجّل الفرق وحده حركةَ مخزون: موجبة إن وُجد أكثر، وسالبة إن نقص. رصيد النظام والفرق يُحفظان في البند وقت الحفظ ولا يتغيّران بعدها. inventory/services.py: post_stock_count. السند للقراءة فقط بعد الحفظ؛ التصحيح بالإلغاء (تُعكس حركاته) ثم سند جديد.
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `cancel_stockcount`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `status` | `status` CharField (غير قابل للتعديل في النماذج) | `varchar(10)` | NOT NULL | INDEX | Python: `'active'` |  | `active`=نشط, `cancelled`=ملغى |
| `cancelled_at` | `cancelled_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NULL |  |  |  |  |
| `cancelled_by_id` | `cancelled_by` ForeignKey (blank) (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `cancel_reason` | `cancel_reason` TextField (blank) (غير قابل للتعديل في النماذج) | `text` | NOT NULL |  |  |  |  |
| `kind` | `kind` CharField | `varchar(10)` | NOT NULL |  | Python: `'count'` |  | `opening`=رصيد افتتاحي, `count`=تسوية جرد |
| `branch_id` | `branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `note` | `note` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `created_by_id` | `created_by` ForeignKey (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

## `inventory_stockcountitem`

- **النموذج:** `inventory.StockCountItem` (بند)
- **المصدر:** `inventory/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `count_id` | `count` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `inventory_stockcount.id` (CASCADE) |  |
| `product_id` | `product` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_product.id` (PROTECT) |  |
| `counted_qty` | `counted_qty` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `system_qty` | `system_qty` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NULL |  |  |  |  |
| `difference` | `difference` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NULL |  |  |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `stockcount_product_once` | UniqueConstraint | count, product |  |
| `stockcount_qty_not_negative` | CheckConstraint |  | (AND: ('counted_qty__gte', 0)) |

## `inventory_stockmovement`

- **النموذج:** `inventory.StockMovement` (حركة مخزون)
- **المصدر:** `inventory/models.py`
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `export_stock_report`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `branch_id` | `branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `product_id` | `product` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_product.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `qty` | `qty` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `kind` | `kind` CharField | `varchar(20)` | NOT NULL |  |  |  | `opening`=رصيد افتتاحي, `receipt`=تنزيل بضاعة, `transfer_in`=تحويل وارد, `transfer_out`=تحويل صادر, `sale`=بيع, `adjustment`=تسوية جرد, `sale_return`=مرتجع مبيعات, `reversal`=عكس مستند ملغى |
| `content_type_id` | `content_type` ForeignKey (blank) | `integer` | NULL | FK INDEX |  | ForeignKey → `django_content_type.id` (PROTECT) |  |
| `object_id` | `object_id` PositiveBigIntegerField (blank) | `bigint` | NULL |  |  |  |  |
| `reverses_id` | `reverses` OneToOneField (blank) (غير قابل للتعديل في النماذج) | `bigint` | NULL | UNIQUE FK |  | OneToOne → `inventory_stockmovement.id` (PROTECT) |  |
| `note` | `note` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

**روابط عامة (GenericForeignKey، بلا مفتاح أجنبي حقيقي في القاعدة):**

- `source` = (`content_type`, `object_id`)

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `stockmovement_reversal_has_source` | CheckConstraint |  | (OR: (AND: ('kind', 'reversal'), ('reverses__isnull', False)), (AND: (NOT (AND: ('kind', 'reversal'))), ('reverses__isnull', True))) |

**الفهارس (Meta.indexes):**

- `inventory_s_branch__20fbf1_idx`: branch, product, date
- `inventory_s_content_260f0b_idx`: content_type, object_id

## `inventory_transfer`

- **النموذج:** `inventory.Transfer` (تحويل)
- **المصدر:** `inventory/models.py`
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `cancel_transfer`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `status` | `status` CharField (غير قابل للتعديل في النماذج) | `varchar(10)` | NOT NULL | INDEX | Python: `'active'` |  | `active`=نشط, `cancelled`=ملغى |
| `cancelled_at` | `cancelled_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NULL |  |  |  |  |
| `cancelled_by_id` | `cancelled_by` ForeignKey (blank) (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `cancel_reason` | `cancel_reason` TextField (blank) (غير قابل للتعديل في النماذج) | `text` | NOT NULL |  |  |  |  |
| `from_branch_id` | `from_branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `to_branch_id` | `to_branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `note` | `note` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `created_by_id` | `created_by` ForeignKey (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

## `inventory_transferitem`

- **النموذج:** `inventory.TransferItem` (بند)
- **المصدر:** `inventory/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `transfer_id` | `transfer` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `inventory_transfer.id` (CASCADE) |  |
| `product_id` | `product` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_product.id` (PROTECT) |  |
| `qty` | `qty` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
