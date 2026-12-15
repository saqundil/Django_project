# التطبيقات

| label | الاسم المعروض | المسار | جداول | migrations | قوالب | ملفات static | ملفات/دوال اختبار |
|---|---|---|---|---|---|---|---|
| `unfold` | Unfold | `unfold` (مكتبة) | 0 | — | — | — | — |
| `unfold_filters` | Unfold_Filters | `unfold.contrib.filters` (مكتبة) | 0 | — | — | — | — |
| `admin` | الإدارة | `django.contrib.admin` (مكتبة) | 1 | — | — | — | — |
| `auth` | المصادقة والتفويض | `django.contrib.auth` (مكتبة) | 3 | — | — | — | — |
| `contenttypes` | أنواع المحتوى | `django.contrib.contenttypes` (مكتبة) | 1 | — | — | — | — |
| `sessions` | جلسات | `django.contrib.sessions` (مكتبة) | 1 | — | — | — | — |
| `messages` | الرسائل | `django.contrib.messages` (مكتبة) | 0 | — | — | — | — |
| `staticfiles` | الملفات الثابتة | `django.contrib.staticfiles` (مكتبة) | 0 | — | — | — | — |
| `axes` | Axes | `axes` (مكتبة) | 4 | — | — | — | — |
| `core` | النظام | `core/` | 2 | 4 | 3 | 14 | 16 / 283 |
| `catalog` | البيانات الأساسية | `catalog/` | 5 | 8 | 2 | 0 | 6 / 68 |
| `inventory` | المخزون | `inventory/` | 7 | 8 | 4 | 0 | 6 / 100 |
| `sales` | المبيعات والحسابات | `sales/` | 6 | 9 | 11 | 5 | 8 / 151 |

## ملفات Python في كل تطبيق من المشروع

- `core`: `__init__.py`, `admin.py`, `admin_mixins.py`, `apps.py`, `audit.py`, `dashboard.py`, `kpis.py`, `models.py`, `permissions.py`, `roles.py`, `services.py`, `text.py`, `views.py`
- `catalog`: `__init__.py`, `admin.py`, `apps.py`, `models.py`, `units.py`
- `inventory`: `__init__.py`, `admin.py`, `apps.py`, `models.py`, `services.py`, `urls.py`, `views.py`
- `sales`: `__init__.py`, `admin.py`, `apps.py`, `forms.py`, `models.py`, `services.py`, `urls.py`, `views.py`
