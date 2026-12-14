# قاموس البيانات المولَّد: الفهرس والأعداد

> مولَّد بـ `scripts/document_database.py` (تحقق: `--check`). من الكود وحده، لا من قاعدة حية.

| النطاق | الجداول (منها جداول ربط تلقائية) | الأعمدة | المفاتيح الأجنبية | الـ migrations المحمّلة |
|---|---|---|---|---|
| تطبيقات المشروع (core, catalog, inventory, sales) | 19 (1) | 155 | 41 | 26 |
| كل التطبيقات المثبتة (مع Django و django-axes) | 32 (4) | 224 | 51 | 55 |

- نماذج Proxy بلا جدول: 1
- بصمة المصدر (SHA-256 لـ models.py و migrations/*.py في تطبيقات المشروع، 34 ملفًا): `d1c5c1b2422ba17773671d4c9eb0f0571fabdb25c5d6d17d312de2cc73f92678`

| التطبيق | الجداول | الملف |
|---|---|---|
| `admin` | 1 | [admin.md](admin.md) |
| `auth` | 6 | [auth.md](auth.md) |
| `contenttypes` | 1 | [contenttypes.md](contenttypes.md) |
| `sessions` | 1 | [sessions.md](sessions.md) |
| `axes` | 4 | [axes.md](axes.md) |
| `core` | 2 | [core.md](core.md) |
| `catalog` | 4 | [catalog.md](catalog.md) |
| `inventory` | 7 | [inventory.md](inventory.md) |
| `sales` | 6 | [sales.md](sales.md) |

- [migrations.md](migrations.md): جرد الـ migrations وكائنات SQL
- [relationships.csv](relationships.csv): كل علاقة FK
- [schema.json](schema.json): البيانات الوصفية كاملة
