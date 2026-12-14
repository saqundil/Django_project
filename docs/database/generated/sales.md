# قاموس البيانات: `sales`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `sales_payment`

- **النموذج:** `sales.Payment` (دفعة)
- **المصدر:** `sales/models.py`
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `cancel_payment`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `status` | `status` CharField (غير قابل للتعديل في النماذج) | `varchar(10)` | NOT NULL | INDEX | Python: `'active'` |  | `active`=نشط, `cancelled`=ملغى |
| `cancelled_at` | `cancelled_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NULL |  |  |  |  |
| `cancelled_by_id` | `cancelled_by` ForeignKey (blank) (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `cancel_reason` | `cancel_reason` TextField (blank) (غير قابل للتعديل في النماذج) | `text` | NOT NULL |  |  |  |  |
| `customer_id` | `customer` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_customer.id` (PROTECT) |  |
| `branch_id` | `branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `amount` | `amount` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `method` | `method` CharField | `varchar(10)` | NOT NULL |  | Python: `'cash'` |  | `cash`=نقدًا, `cheque`=شيك, `transfer`=تحويل بنكي |
| `note` | `note` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `created_by_id` | `created_by` ForeignKey (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `payment_amount_positive` | CheckConstraint |  | (AND: ('amount__gt', 0)) |

**الفهارس (Meta.indexes):**

- `payment_date_idx`: date

## `sales_possubmission`

- **النموذج:** `sales.PosSubmission` (إرسال من شاشة البيع)
- **المصدر:** `sales/models.py`
- **الوصف (docstring):** رمز فريد لكل نموذج فاتورة في شاشة البيع، يمنع إنشاء فاتورتين من نفس النموذج (ضغطتان سريعتان أو إعادة إرسال). جدول مستقل حتى لا يدخل الرمز في سجل التعديلات.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `token` | `token` UUIDField | `uuid` | NOT NULL | UNIQUE |  |  |  |
| `sale_id` | `sale` OneToOneField | `bigint` | NULL | UNIQUE FK |  | OneToOne → `sales_sale.id` (CASCADE) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

## `sales_sale`

- **النموذج:** `sales.Sale` (فاتورة بيع)
- **المصدر:** `sales/models.py`
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `cancel_sale`, `backdate_sale`, `allow_negative_stock`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `status` | `status` CharField (غير قابل للتعديل في النماذج) | `varchar(10)` | NOT NULL | INDEX | Python: `'active'` |  | `active`=نشط, `cancelled`=ملغى |
| `cancelled_at` | `cancelled_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NULL |  |  |  |  |
| `cancelled_by_id` | `cancelled_by` ForeignKey (blank) (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `cancel_reason` | `cancel_reason` TextField (blank) (غير قابل للتعديل في النماذج) | `text` | NOT NULL |  |  |  |  |
| `branch_id` | `branch` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `kind` | `kind` CharField | `varchar(10)` | NOT NULL |  | Python: `'cash'` |  | `cash`=كاش, `credit`=على الحساب |
| `customer_id` | `customer` ForeignKey (blank) | `bigint` | NULL | FK INDEX |  | ForeignKey → `catalog_customer.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `discount` | `discount` DecimalField | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `paid_at_sale` | `paid_at_sale` DecimalField | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `total` | `total` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `note` | `note` CharField (blank) | `varchar(255)` | NOT NULL |  |  |  |  |
| `created_by_id` | `created_by` ForeignKey (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `sale_discount_not_negative` | CheckConstraint |  | (AND: ('discount__gte', 0)) |
| `sale_paid_not_negative` | CheckConstraint |  | (AND: ('paid_at_sale__gte', 0)) |
| `sale_total_not_negative` | CheckConstraint |  | (AND: ('total__gte', 0)) |
| `sale_cash_has_no_paid_at_sale` | CheckConstraint |  | (OR: ('kind', 'credit'), ('paid_at_sale', 0)) |

**الفهارس (Meta.indexes):**

- `sale_date_idx`: date

## `sales_saleitem`

- **النموذج:** `sales.SaleItem` (بند)
- **المصدر:** `sales/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `sale_id` | `sale` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `sales_sale.id` (CASCADE) |  |
| `product_id` | `product` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_product.id` (PROTECT) |  |
| `qty` | `qty` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `unit_price` | `unit_price` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `line_total` | `line_total` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `saleitem_qty_positive` | CheckConstraint |  | (AND: ('qty__gt', 0)) |
| `saleitem_price_not_negative` | CheckConstraint |  | (AND: ('unit_price__gte', 0)) |
| `saleitem_total_not_negative` | CheckConstraint |  | (AND: ('line_total__gte', 0)) |

## `sales_salereturn`

- **النموذج:** `sales.SaleReturn` (مرتجع مبيعات)
- **المصدر:** `sales/models.py`
- **الوصف (docstring):** مرتجع مبيعات جزئي أو كامل من فاتورة واحدة (H5 في تقرير الفحص). يُنشأ من صفحة الفاتورة فقط (sales/views.py: new_return) عبر sales/services.py: create_sale_return، ويُلغى ولا يُحذف. - البضاعة تعود لفرع الفاتورة نفسه (حركة مخزون موجبة). - فاتورة الحساب: قيمة المرتجع تُنقص رصيد الزبون. الفاتورة الكاش: قيمته نقد يُعاد للزبون. - القيمة بسعر البيع بعد حصة البند من خصم الفاتورة، ولا يتجاوز مجموع المرتجعات إجمالي الفاتورة.
- **الترتيب الافتراضي (ordering):** `-date, -id`
- **صلاحيات مخصّصة:** `cancel_salereturn`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `status` | `status` CharField (غير قابل للتعديل في النماذج) | `varchar(10)` | NOT NULL | INDEX | Python: `'active'` |  | `active`=نشط, `cancelled`=ملغى |
| `cancelled_at` | `cancelled_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NULL |  |  |  |  |
| `cancelled_by_id` | `cancelled_by` ForeignKey (blank) (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `cancel_reason` | `cancel_reason` TextField (blank) (غير قابل للتعديل في النماذج) | `text` | NOT NULL |  |  |  |  |
| `sale_id` | `sale` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `sales_sale.id` (PROTECT) |  |
| `branch_id` | `branch` ForeignKey (غير قابل للتعديل في النماذج) | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_branch.id` (PROTECT) |  |
| `date` | `date` DateField | `date` | NOT NULL |  | Python: `django.utils.timezone.localdate()` |  |  |
| `reason` | `reason` CharField | `varchar(255)` | NOT NULL |  |  |  |  |
| `total` | `total` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |
| `created_by_id` | `created_by` ForeignKey (غير قابل للتعديل في النماذج) | `integer` | NULL | FK INDEX |  | ForeignKey → `auth_user.id` (PROTECT) |  |
| `created_at` | `created_at` DateTimeField (blank) (غير قابل للتعديل في النماذج) | `timestamp with time zone` | NOT NULL |  | Python: وقت الإنشاء (auto_now_add) |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `salereturn_total_not_negative` | CheckConstraint |  | (AND: ('total__gte', 0)) |

**الفهارس (Meta.indexes):**

- `salereturn_date_idx`: date

## `sales_salereturnitem`

- **النموذج:** `sales.SaleReturnItem` (بند مرتجع)
- **المصدر:** `sales/models.py`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` BigAutoField (blank) | `bigint` | NOT NULL | PK |  |  |  |
| `sale_return_id` | `sale_return` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `sales_salereturn.id` (CASCADE) |  |
| `sale_item_id` | `sale_item` ForeignKey | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `sales_saleitem.id` (PROTECT) |  |
| `product_id` | `product` ForeignKey (غير قابل للتعديل في النماذج) | `bigint` | NOT NULL | FK INDEX |  | ForeignKey → `catalog_product.id` (PROTECT) |  |
| `qty` | `qty` DecimalField | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `unit_price` | `unit_price` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NOT NULL |  |  |  |  |
| `line_total` | `line_total` DecimalField (غير قابل للتعديل في النماذج) | `numeric(12, 3)` | NOT NULL |  | Python: `0` |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `salereturnitem_qty_positive` | CheckConstraint |  | (AND: ('qty__gt', 0)) |
| `salereturnitem_total_not_negative` | CheckConstraint |  | (AND: ('line_total__gte', 0)) |
| `salereturn_item_once` | UniqueConstraint | sale_return, sale_item |  |
