# قاموس البيانات المولَّد: الفهرس والأعداد

> مولَّد بـ `scripts/document_database.py` (تحقق: `--check`). من الكود وحده، لا من قاعدة حية.

| النطاق | الجداول (منها جداول ربط تلقائية) | الأعمدة | المفاتيح الأجنبية | الـ migrations المحمّلة |
|---|---|---|---|---|
| تطبيقات المشروع (core, catalog, inventory, sales) | 21 (1) | 168 | 45 | 29 |
| كل التطبيقات المثبتة (مع Django و django-axes) | 34 (4) | 237 | 55 | 58 |

- نماذج Proxy بلا جدول: 1
- بصمة المصدر (SHA-256 لـ models.py و migrations/*.py في تطبيقات المشروع، 37 ملفًا): `45ed4da1a790faafa09539b223ebc1c5aeef4102cca0d93140e83fb49bdca425`

| التطبيق | الجداول | الملف |
|---|---|---|
| `admin` | 1 | [admin.md](admin.md) |
| `auth` | 6 | [auth.md](auth.md) |
| `contenttypes` | 1 | [contenttypes.md](contenttypes.md) |
| `sessions` | 1 | [sessions.md](sessions.md) |
| `axes` | 4 | [axes.md](axes.md) |
| `core` | 2 | [core.md](core.md) |
| `catalog` | 6 | [catalog.md](catalog.md) |
| `inventory` | 7 | [inventory.md](inventory.md) |
| `sales` | 6 | [sales.md](sales.md) |

- [migrations.md](migrations.md): جرد الـ migrations وكائنات SQL
- [relationships.csv](relationships.csv): كل علاقة FK
- [schema.json](schema.json): البيانات الوصفية كاملة
