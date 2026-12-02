# بنية روابط موحّدة: اقتراح (لم يُطبَّق)

**الهدف:** كل دور يبدأ من `/` ويصل لكل ما يحتاجه بالنقر، وكل صفحة لها طريق للعودة، والفاتورة الواحدة لها مكان واحد واضح.

المشاكل التي يعالجها كل بند مرقّمة كما في `problems.md`. بعد التطبيق، أعد تشغيل `python manage.py test core.tests_nav_audit -v 2` وقارن `crawl_results.md`. المتوقَّع: صفر روابط ميتة، وصفر صفحات يتيمة من نوع "صفحة"، وصفر طرق مسدودة.

---

## 1. ماذا يفتح `/` لكل دور

اليوم `/` → 404 (1.1)، والدخول يذهب دائمًا إلى `/admin/` إلا لمشاهد المخزن (4.2). المقترح: `/` نقطة توزيع حسب الدور، وصفحة الدخول تستعملها حين لا يوجد `next` حقيقي.

| الدور | `/` يحوّل إلى | لماذا |
|---|---|---|
| زائر | `/admin/login/?next=/` | ثم بعد الدخول يعود إلى `/` فيُوزَّع |
| مشاهد المخزن (`warehouse_viewer`) | `/inventory/stock/` | كما يفعل `admin_login` اليوم (`inventory/views.py:142-147`) |
| كاشير: `sales.add_sale` بلا `sales.change_sale` | `/sales/new/` | عمله كله في شاشة البيع |
| أمين مخزن، مدير، superuser، وأي staff آخر | `/admin/` | يعملون في المستندات والقوائم |
| مسجّل ليس staff | 403 بصفحة واضحة | لا شيء له في النظام (`docs/audit/REPORT.md` م6) |

```python
# core/views.py (جديد)
from django.core.exceptions import PermissionDenied
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.urls import reverse

from .permissions import is_warehouse_viewer


def home_url(user):
    """الصفحة الرئيسية لكل دور. مصدر واحد تستعمله "/" وصفحة الدخول."""
    if is_warehouse_viewer(user):
        return reverse('inventory:stock')
    if user.has_perm('sales.add_sale') and not user.has_perm('sales.change_sale'):
        return reverse('sales:new')
    if user.is_staff:
        return reverse('admin:index')
    return None


def home(request):
    if not request.user.is_authenticated:
        return redirect_to_login('/', login_url=reverse('admin:login'))
    url = home_url(request.user)
    if url is None:
        raise PermissionDenied
    return redirect(url)
```

```python
# config/urls.py
from core.views import home

urlpatterns = [
    path('', home, name='home'),
    path('admin/login/', admin_login),
    ...
]
```

```python
# inventory/views.py — admin_login: تعميم الفرع الخاص بمشاهد المخزن على كل الأدوار
def admin_login(request, extra_context=None):
    response = admin.site.login(request, {'title': 'تسجيل الدخول', **(extra_context or {})})   # 7.3
    if request.method == 'POST' and response.status_code == 302 and request.user.is_authenticated:
        next_url = request.POST.get('next') or request.GET.get('next')
        is_safe = url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure())
        # صفحة الدخول تضع next=/admin/ دائمًا (django/contrib/admin/sites.py:426-439)، فنعامله كأنه "بلا next"
        if not next_url or not is_safe or next_url in (reverse('admin:index'), '/'):
            return redirect(home_url(request.user) or 'admin:index')
    return response
```

```python
# config/settings.py:83
LOGIN_REDIRECT_URL = '/'
```

يحلّ: 1.1 (مع §3)، و4.2، و4.3، و7.3. ويحلّ محل الحالة الخاصة بمشاهد المخزن دون تغيير سلوكه. اختبارات `inventory/tests_warehouse_viewer.py` يجب أن تبقى ناجحة.

---

## 2. صفحات الفاتورة والطباعة: تحت `sales/` أم داخل الأدمن؟

### الخيار أ: تبقى تحت `sales/`، بروابط في الاتجاهين مع الأدمن

| | |
|---|---|
| **الروابط** | `/sales/<pk>/`، `/sales/<pk>/print/a4/`، `/sales/<pk>/print/receipt/` كما هي |
| **من الأدمن إليها** | أزرار "صفحة الفاتورة / طباعة A4 / طباعة إيصال 80mm" في صفحة الفاتورة، وعمود "طباعة" في القائمة (كود جاهز في `problems.md` 2.1) |
| **منها إلى الأدمن** | موجود: "فتح في لوحة الإدارة" (`detail.html:13-15`)، بعنوان حسب الصلاحية (`docs/audit/REPORT.md` م5). ويضاف "فواتير اليوم" في رأس شاشة البيع (`problems.md` 3.3) |
| **مزايا** | تغيير صغير: قالب، وسطر في `SaleAdmin`، ورابط في `base.html`. شاشة البيع تبقى بشكلها السريع المستقل، والكاشير لا يغادرها بعد الحفظ. الحماية الحالية (`pos_permission`) مختبرة. صفحات الطباعة مستقلة عن قالب الأدمن أصلًا |
| **عيوب** | صفحتان للفاتورة نفسها (6.2)، لكنهما بوظيفتين مختلفتين وبينهما روابط. بادئتان في شريط العنوان |

### الخيار ب: تنتقل إلى `SaleAdmin.get_urls()`

| | |
|---|---|
| **الروابط** | `/admin/sales/sale/<pk>/print/a4/` و`/print/receipt/`، وتُحذف `/sales/<pk>/`، ويصبح عرض الفاتورة صفحة الأدمن نفسها |
| **مزايا** | بادئة واحدة ومسار تنقّل breadcrumbs تلقائي. الحماية بـ `admin_view` مع فحص صلاحية داخلها، كما في `cancel_view`. القيد بالفرع إن اعتُمد (`docs/audit/REPORT.md` ح1) يأتي من `get_queryset` مرة واحدة للعرض والطباعة والقائمة. صفحة واحدة للفاتورة |
| **عيوب** | بعد الحفظ من شاشة البيع ينتقل الكاشير لصفحة أدمن ثقيلة بشكل مختلف، ثم يعود لشاشة البيع. صفحة الأدمن لا تعرض "المتبقي" و"رصيد الزبون بعد الفاتورة" (`sales/views.py:336-365`)، فيجب نقلها إلى `change_form`. تغيير أكبر في الكود والاختبارات (`sales/tests_pos.py`). روابط الطباعة المحفوظة عند المستخدمين تتعطّل، أو تحتاج تحويلات |

### الترشيح: **الخيار أ**

شاشة البيع واجهة عمل مستقلة عن قصد: سريعة، ولها اختصارات لوحة المفاتيح (F9)، وبلا ضجيج الأدمن. ونقل صفحاتها للأدمن يكسر هذا من أجل توحيد شكلي. المشكلة الفعلية هي غياب الروابط بين المكانين (2.1، 3.3)، وتُحلّ في الخيار أ بثلاثة تغييرات صغيرة. التوحيد الحقيقي المطلوب هو **نقطة دخول واحدة لإنشاء الفاتورة** (§6).

---

## 3. رابط "عرض الموقع" (`admin.site.site_url`)

اليوم يشير إلى `/` → 404 في رأس كل صفحة أدمن (1.1). ومع §1 يصبح `/` موجودًا، لكنه يعيد المدير إلى نفس اللوحة، والنص "عرض الموقع" لا معنى له في نظام بلا موقع عام.

**المقترح:** إخفاؤه، ووضع مكانه في الرأس روابط حسب الصلاحية لما هو خارج اللوحة فعلًا:

```python
# config/urls.py
admin.site.site_url = None
```

```python
# config/settings.py — مجلد قوالب على مستوى المشروع. ضروري لأن django.contrib.admin يسبق core
# في INSTALLED_APPS، فقالب admin/base_site.html داخل أي تطبيق لن يُقرأ أبدًا.
TEMPLATES[0]['DIRS'] = [BASE_DIR / 'templates']
```

```django
{# templates/admin/base_site.html (جديد) — نسخة من قالب Django مع روابط الرأس #}
{% extends "admin/base.html" %}
{% load i18n %}

{% block title %}{% if subtitle %}{{ subtitle }} | {% endif %}{{ title }} | {{ site_title|default:_('Django site admin') }}{% endblock %}

{% block branding %}
<div id="site-name"><a href="{% url 'admin:index' %}">{{ site_header|default:_('Django administration') }}</a></div>
{% if user.is_anonymous %}{% include "admin/color_theme_toggle.html" %}{% endif %}
{% endblock %}

{% block userlinks %}
  {% if perms.sales.add_sale %}<a href="{% url 'sales:new' %}">شاشة البيع</a> /{% endif %}
  {% if perms.inventory.view_stockmovement %}<a href="{% url 'inventory:stock' %}">الكميات المتوفرة</a> /{% endif %}
  {{ block.super }}
{% endblock %}

{% block nav-global %}{% endblock %}
```

يحلّ: 1.1، ويجعل `inventory:stock` و`sales:new` في متناول اليد من أي صفحة أدمن لا من الرئيسية وحدها (6.3).

---

## 4. هل يكون نموذج الفاتورة في الأدمن للقراءة فقط بعد الحفظ؟

**نعم.** للأسباب التالية:

- **السياسة موجودة أصلًا:** الإلغاء موجود ليحل محل الحذف والتعديل. الفاتورة الملغاة تُقفل كاملة (`CancellableAdminMixin.has_change_permission`، `core/admin_mixins.py:143-146`)، والرصيد الافتتاحي يُقفل بعد الإنشاء (`catalog/admin.py:62-67`). الفاتورة النشطة هي الاستثناء الوحيد.
- **الفاتورة سُلّمت للزبون:** بعد طباعتها، تعديل خصمها أو بنودها يجعل النسخة الورقية والنظام مختلفين، حتى مع سجل التدقيق.
- **يحلّ مشكلة التنقّل 4.1 تلقائيًا:** رقم الفاتورة في القائمة يفتح "عرض فاتورة بيع" للجميع، والتصحيح يكون صريحًا: زر "إلغاء المستند" ثم فاتورة جديدة.

الكود جاهز في `docs/audit/REPORT.md` م4 (`LockedAfterSaveMixin`). ويُطبَّق بنفس المنطق على الدفعة: المبلغ والزبون.

**إن احتاج العمل تصحيحًا بلا إلغاء**، مثل خطأ في الملاحظة أو التاريخ، فأبقِ `note` وحده قابلًا للتعديل، واجعل الباقي للقراءة.

---

## 5. صفحة الكميات المتوفرة في القائمة الجانبية

`/inventory/stock/` بقالب الأدمن لكن خارج قائمة تطبيقاته (6.3). البادئة `inventory/` مقبولة، فهي تقرير لا موديل، ولا حاجة لنقلها. المطلوب فقط أن تظهر في القائمة الجانبية تحت "المخزون":

```python
# config/admin.py (جديد)
from django.contrib import admin
from django.contrib.admin.apps import AdminConfig
from django.urls import reverse


class OceanWoodAdminSite(admin.AdminSite):
    def get_app_list(self, request, app_label=None):
        apps = super().get_app_list(request, app_label)
        if request.user.has_perm('inventory.view_stockmovement'):
            for app in apps:
                if app['app_label'] == 'inventory':
                    app['models'].insert(0, {
                        'name': 'الكميات المتوفرة', 'object_name': 'StockReport',
                        'admin_url': reverse('inventory:stock'), 'add_url': None, 'view_only': True,
                        'perms': {'view': True},
                    })
        return apps


class OceanWoodAdminConfig(AdminConfig):
    default_site = 'config.admin.OceanWoodAdminSite'
```

```python
# config/settings.py — INSTALLED_APPS: بدل 'django.contrib.admin'
'config.admin.OceanWoodAdminConfig',
```

بعده يمكن حذف زر "المخزون / الكميات المتوفرة" من `index_with_pos.html:12-19`، أو إبقاؤه كاختصار.

---

## 6. نقطة دخول واحدة لإنشاء الفاتورة

`/admin/sales/sale/add/` يحوّل إلى `/sales/new/`، فيبقى زر واحد في القائمة (6.1). الكود في `problems.md` 6.1. نوافذ "+" المنبثقة (`_popup`) تبقى كما هي.

---

## 7. جدول قبل / بعد

| # | الرابط / الموضع | قبل | بعد | يحلّ |
|---|---|---|---|---|
| 1 | `/` | 404 | تحويل حسب الدور (§1): زائر → الدخول، كاشير → `/sales/new/`، مشاهد المخزن → `/inventory/stock/`، الباقي → `/admin/` | 1.1، 4.2 |
| 2 | الدخول بلا `next`، أو `next=/admin/` الافتراضي | `/admin/` لكل الأدوار عدا مشاهد المخزن | `home_url(user)` | 4.2 |
| 3 | `LOGIN_REDIRECT_URL` | `/admin/` (`config/settings.py:83`) | `/` | 4.2 |
| 4 | "عرض الموقع" في رأس الأدمن | `/` → 404 | يُحذف (`site_url = None`)، ومكانه "شاشة البيع" و"الكميات المتوفرة" حسب الصلاحية | 1.1، 6.3 |
| 5 | "ادخل مجدداً" بعد الخروج | `/admin/` → الدخول → `/admin/` | `/admin/` → الدخول → `/` → صفحة الدور | 4.3 |
| 6 | صفحة الفاتورة في الأدمن `/admin/sales/sale/<pk>/change/` | زر الإلغاء فقط | + "صفحة الفاتورة"، "طباعة A4"، "طباعة إيصال 80mm" | 2.1، 6.2 |
| 7 | قائمة الفواتير `/admin/sales/sale/` | بلا طباعة | + عمود "طباعة: A4 · 80mm" | 2.1 |
| 8 | رقم الفاتورة في القائمة | نموذج تعديل للمدير | صفحة عرض للجميع (النموذج للقراءة بعد الحفظ، §4) | 4.1 |
| 9 | `/admin/sales/sale/add/` | نموذج أدمن ثانٍ لإنشاء الفاتورة | 302 → `/sales/new/` (عدا النوافذ المنبثقة) | 6.1 |
| 10 | زرا "فاتورة جديدة (شاشة البيع)" و"أضف فاتورة بيع" | متجاوران، لوجهتين مختلفتين | زر واحد → `/sales/new/` | 6.1 |
| 11 | رأس شاشة البيع (`sales/base.html`) | فاتورة جديدة، لوحة الإدارة، خروج | + "فواتير اليوم" → `/admin/sales/sale/?date__gte=<اليوم>` | 3.3 |
| 12 | `/sales/<pk>/`: "فتح في لوحة الإدارة (تعديل / إلغاء)" | نفس النص للجميع | النص حسب الصلاحية | 5.3 |
| 13 | `/sales/<pk>/print/a4/` و`/print/receipt/` | "طباعة" و"إغلاق" فقط | + "رجوع إلى الفاتورة" | 3.2 |
| 14 | `/inventory/stock/print/` | زر "طباعة" فقط | + "إغلاق" و"رجوع إلى الكميات المتوفرة" | 3.1 |
| 15 | القائمة الجانبية في الأدمن، تطبيق "المخزون" | بلا "الكميات المتوفرة" | + "الكميات المتوفرة" → `/inventory/stock/` | 6.3 |
| 16 | حفظ دفعة (جديدة) | → قائمة الدفعات | → صفحة الدفعة (كبقية المستندات) | 4.4 |
| 17 | خروج من شاشة البيع | صفحة "تم الخروج" في الأدمن | كما هي، لكن "ادخل مجدداً" يعيد الكاشير لشاشة البيع عبر `/` | 4.3 |
| 18 | حقول الربط للقراءة (الفرع، الزبون، الصنف) | رابط → 403 للكاشير وأمين المخزن | صفحة عرض (صلاحيات view للأدوار)، أو نص بلا رابط | 1.2 |
| 19 | عمود "المستند" في حركات المخزون | رابط للفاتورة → 403 لأمين المخزن | نص بلا رابط لمن لا يملك عرضها | 1.3 |
| 20 | `/admin/login/` | العنوان "ادخل" | "تسجيل الدخول" | 7.3 |
| 21 | قوائم الأدمن | "اختر صنف لتغييره" | "الأصناف" (= نص الرابط في القائمة) | 7.2 |

**الروابط التي لا تتغيّر:** كل أنماط `admin/…` المولّدة، و`sales/new/`، و`sales/<pk>/` وطباعتها، و`sales/api/…`، و`inventory/stock*`. لا رابط موجود يتعطّل، والتغيير كله إضافة روابط وتحويلات.
