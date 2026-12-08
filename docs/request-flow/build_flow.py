"""يولّد docs/request-flow/startup_and_request_flow.pdf: مخطط "تشغيل المشروع ودورة الطلب".

التشغيل (من جذر المشروع):
    venv\\Scripts\\python docs/request-flow/build_flow.py
    venv\\Scripts\\python docs/request-flow/build_flow.py --png preview_dir   # صورة لكل صفحة من الـ PDF

ما يفعله السكربت:
1. كل مرجع في المخطط (ملف:سطر) يُحسب من الكود نفسه: الدالة ref() تبحث عن نص حقيقي في الملف
   وترجع رقم سطره. إن اختفى النص بعد تعديل المشروع يتوقف السكربت ويطبع المرجع الناقص.
   المسارات التي تبدأ بـ django/ تُقرأ من حزمة Django المثبتة في venv.
2. يبني HTML + SVG بخطوط مضمّنة base64 من مجلد fonts/ (Noto Sans Arabic و DejaVu Sans Mono).
3. يفتح الصفحة في Chromium عبر Playwright ويقيس كل نص داخل مربعه؛ أي نص يخرج يوقف التوليد.
4. يطبع PDF بصفحة لكل قسم، ولكل صفحة مقاسها الخاص (@page مسمّاة) حتى لا تنقسم.

لا يعدّل أي ملف خارج docs/request-flow/.
"""
import argparse
import base64
import datetime
import html
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FONTS = HERE / 'fonts'
OUT_PDF = HERE / 'startup_and_request_flow.pdf'

# ------------------------------------------------------------------ code references


def django_dir():
    spec = importlib.util.find_spec('django')
    if spec and spec.origin:
        return Path(spec.origin).parent
    candidate = ROOT / 'venv' / 'Lib' / 'site-packages' / 'django'
    if candidate.exists():
        return candidate
    sys.exit('لم أجد حزمة Django. شغّل السكربت بـ venv\\Scripts\\python')


DJANGO = django_dir()
_cache = {}
FAILURES = []
CHECKED = [0]


def _text(rel):
    path = DJANGO.parent / rel if rel.startswith('django/') else ROOT / rel
    if path not in _cache:
        if not path.exists():
            _cache[path] = None
        else:
            data = path.read_bytes()
            if data[:2] in (b'\xff\xfe', b'\xfe\xff'):   # requirements.txt محفوظ UTF-16
                text = data.decode('utf-16')
            else:
                text = data.decode('utf-8-sig')
            _cache[path] = text.replace('\r\n', '\n')
    return _cache[path]


def line_of(rel, needle, at=None):
    """رقم السطر الذي يبدأ فيه needle (أو أول ظهور لـ at بعده) في الملف rel."""
    CHECKED[0] += 1
    text = _text(rel)
    if text is None:
        FAILURES.append(f'الملف غير موجود: {rel}')
        return 0
    idx = text.find(needle)
    if idx < 0:
        FAILURES.append(f'لم أجد في {rel}: {needle!r}')
        return 0
    if at is not None:
        sub = text.find(at, idx)
        if sub < 0:
            FAILURES.append(f'لم أجد في {rel}: {at!r} بعد {needle!r}')
            return 0
        idx = sub
    return text.count('\n', 0, idx) + 1


def ref(rel, needle, text='', at=None):
    """سطر كود في المخطط: "ملف:سطر  نص". النص الافتراضي هو needle نفسه."""
    n = line_of(rel, needle, at)
    shown = text if text else needle.split('\n')[0].strip()
    return f'{rel}:{n}  {shown}'


def has(rel, *needles):
    """تحقق فقط (بلا رقم سطر) أن الأسماء موجودة في الملف."""
    for needle in needles:
        line_of(rel, needle)


def absent(rel_glob_list, pattern):
    """تحقق أن pattern غير موجود في أي من الملفات (لمراحل "غير موجود حالياً")."""
    CHECKED[0] += 1
    for rel in rel_glob_list:
        text = _text(rel)
        if text is not None and re.search(pattern, text):
            FAILURES.append(f'المرحلة مرسومة "غير موجود" لكن {pattern!r} موجود في {rel}')


def not_exists(*rels):
    CHECKED[0] += 1
    for rel in rels:
        if (ROOT / rel).exists():
            FAILURES.append(f'المرحلة مرسومة "غير موجود" لكن الملف موجود: {rel}')

# ------------------------------------------------------------------ data
# kind: infra (رمادي) | conf (بنفسجي: إعدادات و Middleware وروابط) | app (أخضر: كود التطبيق)


def dj(kind, title, lines, missing=False, badge=None):
    return {'kind': kind, 'title': title, 'lines': lines, 'missing': missing, 'badge': badge}


def lv(title, lines):
    return {'title': title, 'lines': lines}


APPS = ('core', 'catalog', 'inventory', 'sales')
MW = ['SecurityMiddleware', 'SessionMiddleware', 'CommonMiddleware', 'CsrfViewMiddleware',
      'AuthenticationMiddleware', 'MessageMiddleware', 'XFrameOptionsMiddleware']


def startup_stages():
    S = 'config/settings.py'
    for name in MW:
        has(S, name)
    has(S, *[f"'{a}'," for a in APPS])
    absent([f'{a}/apps.py' for a in APPS] + [f'{a}/models.py' for a in APPS] + [f'{a}/admin.py' for a in APPS],
           r'def ready|django\.dispatch|@receiver|post_save|pre_save')
    not_exists(*[f'{a}/signals.py' for a in APPS])
    has('django/contrib/admin/sites.py', 'return request.user.is_active and request.user.is_staff')

    return [
        (dj('infra', 'تشغيل الأمر وضبط متغيّر الإعدادات', [
            '$ python manage.py runserver',
            ref('manage.py', "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')"),
            ref('manage.py', 'execute_from_command_line(sys.argv)'),
            ref('django/core/management/__init__.py', 'def execute_from_command_line(argv=None)'),
        ], badge='1'),
         lv('تشغيل الأمر', ['$ php artisan serve',
                            'php -S 127.0.0.1:8000 server.php',
                            'لا شيء يُحمَّل الآن: كل طلب يبدأ من الصفر'])),

        (dj('conf', 'تحميل الإعدادات: كسول عند أول استخدام', [
            ref('django/conf/__init__.py', 'class LazySettings(LazyObject)'),
            ref('django/core/management/__init__.py', 'try:\n            settings.INSTALLED_APPS',
                'settings.INSTALLED_APPS   # first access -> _setup()', at='settings.INSTALLED_APPS'),
            ref('django/conf/__init__.py', 'mod = importlib.import_module(self.SETTINGS_MODULE)'),
            ref(S, "load_dotenv(BASE_DIR / '.env')"),
            ref(S, 'DATABASES = {', "DATABASES: ENGINE = 'django.db.backends.postgresql'"),
            ref(S, "'NAME': os.environ['DB_NAME']", "NAME/USER/PASSWORD = os.environ[...]  # from .env"),
            ref(S, 'SECRET_KEY = ', "SECRET_KEY = 'django-insecure-...'   # hardcoded, not from .env"),
        ], badge='2'),
         lv('تحميل الإعدادات', ['bootstrap/app.php',
                                'LoadEnvironmentVariables → .env',
                                'LoadConfiguration → config/*.php',
                                "config/database.php → env('DB_HOST')",
                                'يتكرر مع كل طلب ما لم يُستخدم config:cache'])),

        (dj('infra', 'إعداد جانجو وتسجيل التطبيقات بالترتيب', [
            ref('django/core/management/__init__.py', 'autoreload.check_errors(django.setup)()'),
            ref('django/__init__.py', 'apps.populate(settings.INSTALLED_APPS)'),
            ref(S, 'INSTALLED_APPS = [', 'INSTALLED_APPS:'),
            '  admin → auth → contenttypes → sessions → messages → staticfiles',
            '  → core → catalog → inventory → sales',
        ], badge='3'),
         lv('تسجيل مزوّدي الخدمة', ['bootstrap/providers.php',
                                    'تنفيذ register في كل ServiceProvider',
                                    'يتكرر مع كل طلب'])),

        (dj('app', 'المرحلة الأولى: إنشاء AppConfig من apps.py', [
            ref('django/apps/registry.py', 'app_config = AppConfig.create(entry)'),
            ref('core/apps.py', 'class CoreConfig(AppConfig)', 'CoreConfig'),
            ref('catalog/apps.py', 'class CatalogConfig(AppConfig)', 'CatalogConfig'),
            ref('inventory/apps.py', 'class InventoryConfig(AppConfig)', 'InventoryConfig'),
            ref('sales/apps.py', 'class SalesConfig(AppConfig)', 'SalesConfig'),
        ], badge='4a'),
         lv('مزوّدو الخدمة', ['app/Providers/AppServiceProvider.php',
                              'config/app.php → providers'])),

        (dj('app', 'المرحلة الثانية: استيراد models.py', [
            ref('django/apps/registry.py', 'app_config.import_models()'),
            ref('core/models.py', 'class Cancellable(models.Model)', 'Cancellable [abstract] · AuditLog'),
            ref('catalog/models.py', 'class Branch(models.Model)', 'Branch · Product · Customer'),
            ref('inventory/models.py', 'class StockMovement(models.Model)',
                'StockMovement · Receipt · ReceiptItem · Transfer · TransferItem'),
            ref('sales/models.py', 'class Sale(Cancellable)', 'Sale · SaleItem · Payment · PosSubmission'),
        ], badge='4b'),
         lv('الموديلات', ['app/Models/*.php',
                          'لا تُحمَّل عند الإقلاع: Composer autoload',
                          'يُحمَّل الكلاس عند أول استخدام فقط'])),

        (dj('app', 'المرحلة الثالثة: ready ثم اكتشاف admin.py', [
            ref('django/apps/registry.py', 'app_config.ready()'),
            ref('django/contrib/admin/apps.py', 'self.module.autodiscover()', 'AdminConfig.ready() → autodiscover()'),
            ref('django/contrib/admin/__init__.py', 'autodiscover_modules("admin", register_to=site)'),
            ref('core/admin.py', '@admin.register(AuditLog)', 'AuditLogAdmin'),
            ref('catalog/admin.py', '@admin.register(Branch)', 'BranchAdmin · ProductAdmin · CustomerAdmin'),
            ref('inventory/admin.py', '@admin.register(StockMovement)',
                'StockMovementAdmin · ReceiptAdmin · TransferAdmin  [base: DocumentAdmin]'),
            ref('sales/admin.py', '@admin.register(Sale)', 'SaleAdmin · PaymentAdmin  [inline: SaleItemInline]'),
        ], badge='4c'),
         lv('تسجيل لوحة الإدارة', ['Filament: app/Providers/Filament/AdminPanelProvider.php',
                                   '->discoverResources(in: app_path(\'Filament/Resources\'))',
                                   'يتكرر مع كل طلب'])),

        (dj('app', 'دالة ready والإشارات في تطبيقاتنا', [
            'غير موجود حالياً',
            'core/apps.py · catalog/apps.py · inventory/apps.py · sales/apps.py: no ready()',
            'no signals.py, no @receiver, no post_save anywhere in the 4 apps',
        ], missing=True, badge='4d'),
         lv('الأحداث والمراقبون', ['ServiceProvider::boot()',
                                   'Event::listen() · Sale::observe(SaleObserver::class)'])),

        (dj('infra', 'إعادة التحميل التلقائي autoreloader', [
            ref('django/contrib/staticfiles/management/commands/runserver.py', 'class Command(RunserverCommand)',
                'staticfiles overrides runserver'),
            ref('django/core/management/commands/runserver.py',
                'autoreload.run_with_reloader(self.inner_run, **options)'),
            ref('django/utils/autoreload.py', 'DJANGO_AUTORELOAD_ENV = "RUN_MAIN"'),
            'parent process watches *.py files; child (RUN_MAIN=true) repeats steps 1-4 and serves',
        ], badge='5a'),
         lv('لا يوجد مكافئ', ['PHP يقرأ الملفات من جديد مع كل طلب',
                              'فلا حاجة لإعادة تشغيل الخادم'])),

        (dj('infra', 'فحوصات النظام والـ migrations', [
            ref('django/core/management/commands/runserver.py', 'def inner_run(self, *args, **options)'),
            ref('django/core/management/commands/runserver.py', 'self.check(**check_kwargs)',
                'self.check()   # system checks + ModelAdmin.check()'),
            ref('django/core/management/commands/runserver.py', 'self.check_migrations()',
                'self.check_migrations()   # 1st DB connection, warns only'),
            'catalog/migrations 0001-0003 · inventory 0001-0003 · sales 0001-0004 · core 0001',
        ], badge='5b'),
         lv('لا فحص تلقائي', ['php artisan migrate:status   يدوياً',
                              'الأخطاء تظهر عند أول طلب'])),

        (dj('infra', 'نقطة دخول WSGI', [
            ref('django/core/management/commands/runserver.py', 'return get_internal_wsgi_application()'),
            ref('django/core/servers/basehttp.py', 'app_path = getattr(settings, "WSGI_APPLICATION")'),
            ref(S, "WSGI_APPLICATION = 'config.wsgi.application'"),
            ref('config/wsgi.py', 'application = get_wsgi_application()'),
            ref('django/core/wsgi.py', 'django.setup(set_prefix=False)',
                'django.setup(set_prefix=False)   # no-op: apps already ready'),
            ref('django/core/wsgi.py', 'return WSGIHandler()'),
        ], badge='6'),
         lv('نقطة الدخول', ['public/index.php',
                            "$app = require_once __DIR__.'/../bootstrap/app.php'",
                            'يتكرر مع كل طلب'])),

        (dj('conf', 'بناء سلسلة الـ Middleware من settings.MIDDLEWARE', [
            ref('django/core/handlers/wsgi.py', 'self.load_middleware()', 'WSGIHandler.__init__ → self.load_middleware()'),
            ref('django/core/handlers/base.py', 'for middleware_path in reversed(settings.MIDDLEWARE)'),
            ref(S, 'MIDDLEWARE = [', 'MIDDLEWARE, outermost first:'),
            '  1 django.middleware.security.SecurityMiddleware',
            '  2 django.contrib.sessions.middleware.SessionMiddleware',
            '  3 django.middleware.common.CommonMiddleware',
            '  4 django.middleware.csrf.CsrfViewMiddleware',
            '  5 django.contrib.auth.middleware.AuthenticationMiddleware',
            '  6 django.contrib.messages.middleware.MessageMiddleware',
            '  7 django.middleware.clickjacking.XFrameOptionsMiddleware',
        ], badge='7'),
         lv('الـ Middleware', ['bootstrap/app.php → withMiddleware()',
                               'Illuminate\\Pipeline\\Pipeline',
                               'تُبنى السلسلة من جديد مع كل طلب'])),

        (dj('infra', 'السيرفر يستمع', [
            ref('django/core/servers/basehttp.py', 'httpd.serve_forever()'),
            'Starting development server at http://127.0.0.1:8000/',
            'from now on, each request reuses the same settings, apps, URLconf cache and middleware chain',
        ], badge='8'),
         lv('السيرفر يستمع', ['Server running on http://127.0.0.1:8000',
                              'كل طلب ينفّذ public/index.php من البداية'])),
    ]


def request_common(browser_dj, browser_lv, mw_note_lines):
    return [
        (browser_dj, browser_lv),
        (dj('infra', 'معالج WSGI يستقبل الطلب', [
            ref('django/core/handlers/wsgi.py', 'def __call__(self, environ, start_response)',
                'WSGIHandler.__call__(environ, start_response)'),
            ref('django/core/handlers/wsgi.py', 'response = self.get_response(request)',
                'request = WSGIRequest(environ) → self.get_response(request)'),
            'runserver + DEBUG: StaticFilesHandler passes everything outside /static/ through',
        ]),
         lv('نقطة الدخول', ['public/index.php → Kernel::handle(Request::capture())',
                            'يُعاد تحميل الإعدادات والمزوّدين أولاً'])),
        (dj('conf', 'الـ Middleware ذهاباً', [
            'Security → Session → Common → Csrf → Authentication → Message → XFrameOptions',
        ] + mw_note_lines),
         lv('الـ Middleware ذهاباً', ["middleware group 'web'",
                                      'EncryptCookies → StartSession → VerifyCsrfToken'])),
    ]


def mw_back(lines):
    return (dj('conf', 'الـ Middleware إياباً بالترتيب العكسي', [
        'XFrameOptions → Message → Authentication → Csrf → Common → Session → Security',
    ] + lines),
        lv('الـ Middleware إياباً', ['الرد يرجع عبر نفس السلسلة',
                                     'AddQueuedCookiesToResponse · StartSession']))


def route_customer():
    A = 'catalog/admin.py'
    O = 'django/contrib/admin/options.py'
    not_exists('catalog/urls.py', 'catalog/templates/admin/catalog/customer/change_form.html')
    # صنف CustomerAdmin وحده (حتى class التالي) بلا inlines ولا قالب خاص؛ ProductAdmin في نفس الملف له قالب
    absent([A], r'class CustomerAdmin\((?:(?!\nclass )[\s\S])*?(?:inlines\s*=|change_form_template)')
    return {
        'slug': 'admin-customer',
        'title': 'فتح صفحة زبون في لوحة الإدارة',
        'method': 'GET',
        'url': '/dashboard/catalog/customer/5/change/',
        'sub': 'صفحة تعديل يولّدها الأدمن تلقائياً. كشف الحساب والرصيد حقلان محسوبان للقراءة فقط.',
        'laravel_head': 'لارافيل مع Filament: المكافئ للمقارنة',
        'stages': request_common(
            dj('infra', 'المتصفح يطلب الصفحة', [
                'GET /dashboard/catalog/customer/5/change/',
                'Cookie: sessionid=...; csrftoken=...   (link from the customers changelist)',
            ]),
            lv('المتصفح يطلب الصفحة', ['GET /admin/customers/5/edit']),
            ['SessionMiddleware loads the session · AuthenticationMiddleware sets request.user (lazy)',
             ref('django/middleware/csrf.py', 'def process_view(self, request, callback, callback_args, callback_kwargs)',
                 'CsrfViewMiddleware.process_view: GET is safe, no token check')],
        ) + [
            (dj('conf', 'الروابط الرئيسية', [
                ref('config/settings.py', "ROOT_URLCONF = 'config.urls'"),
                ref('config/urls.py', "path('dashboard/', admin.site.urls)"),
                ref('django/core/handlers/base.py', 'resolver_match = resolver.resolve(request.path_info)'),
            ]),
             lv('الروابط الرئيسية', ['AdminPanelProvider.php',
                                     "->path('admin')"])),
            (dj('conf', 'روابط التطبيق: يولّدها الأدمن', [
                'catalog/urls.py: not present - URLs come from the ModelAdmin',
                ref(A, '@admin.register(Customer)'),
                ref(O, '"<path:object_id>/change/",', "ModelAdmin.get_urls(): '<path:object_id>/change/' → change_view"),
            ]),
             lv('روابط مولّدة', ['CustomerResource::getPages()',
                                 "'edit' => EditCustomer::route('/{record}/edit')"])),
            (dj('conf', 'التحقق من الدخول والصلاحية', [
                ref('django/contrib/admin/sites.py', 'def admin_view(self, view, cacheable=False)',
                    'AdminSite.admin_view(): is_active and is_staff, else → admin:login'),
                ref(O, 'if not self.has_view_or_change_permission(request, obj):\n                raise PermissionDenied',
                    'has_view_or_change_permission(request, obj) → else 403'),
            ]),
             lv('التحقق من الدخول والصلاحية', ['User::canAccessPanel(Panel $panel)',
                                              'CustomerPolicy::view()'])),
            (dj('app', 'الـ View: كلاس الـ ModelAdmin', [
                ref(A, 'class CustomerAdmin(ArabicSearchMixin, AuditAdminMixin, ModelAdmin)'),
                ref(A, 'return customers_with_balance(super().get_queryset(request))',
                    'get_queryset() → customers_with_balance()   # balance annotated in one query'),
                ref(O, 'def change_view(self, request, object_id', 'ModelAdmin.change_view() → changeform_view()'),
                ref(O, 'def changeform_view(self, request', 'changeform_view(): GET → no transaction.atomic'),
                ref(O, 'obj = self.get_object(request, unquote(object_id), to_field)'),
            ]),
             lv('صفحة Livewire', ['EditCustomer extends EditRecord',
                                  'mount(int | string $record)'])),
            (dj('app', 'النموذج المولّد وخيارات الصفحة', [
                ref(O, 'def get_form(self, request, obj=None, change=False', 'ModelAdmin.get_form() → ModelForm'),
                ref(A, "readonly_fields = ['current_balance', 'statement']"),
                ref(A, "fields.insert(0, 'opening_balance')", "get_readonly_fields(): + 'opening_balance' when editing"),
                ref('core/admin_mixins.py', "fields.append('audit_history')",
                    "AuditAdminMixin.get_fields()/get_readonly_fields(): + 'audit_history'"),
                ref(A, "list_display = ['name', 'phone', 'current_balance', 'is_active']",
                    "list_display = [...]   # changelist only, no effect on this page"),
            ]),
             lv('مخطط النموذج', ['CustomerResource::form(Form $form)',
                                 "TextInput::make('opening_balance')->disabledOn('edit')"])),
            (dj('app', 'inlines في CustomerAdmin', [
                'غير موجود حالياً',
                'no inlines: sales and payments appear only inside the read-only statement field',
            ], missing=True),
             lv('علاقات مضمّنة', ['RelationManagers: SalesRelationManager'])),
            (dj('app', 'الحقول المحسوبة والخدمات', [
                ref(A, 'def current_balance(self, obj)', 'CustomerAdmin.current_balance(obj)'),
                ref('sales/services.py', 'def customer_balance(customer)', 'customer_balance()   # Sum(total) - Sum(amount)'),
                ref(A, 'def statement(self, obj)', 'CustomerAdmin.statement(obj) → format_html_join(<table>)'),
                ref('sales/services.py', 'def customer_statement(customer)'),
                ref('core/admin_mixins.py', 'def audit_history(self, obj)', 'AuditAdminMixin.audit_history(obj)'),
            ]),
             lv('الحقول المحسوبة', ["Placeholder::make('statement')->content(fn () => ...)",
                                    'app/Services/CustomerStatementService.php'])),
            (dj('app', 'الموديلات', [
                ref('catalog/models.py', 'class Customer(models.Model)', 'Customer'),
                ref('sales/models.py', 'class Sale(Cancellable)', 'Sale · SaleItem · Payment'),
                ref('core/models.py', 'class AuditLog(models.Model)', 'AuditLog'),
            ]),
             lv('الموديلات Eloquent', ['app/Models/Customer.php',
                                       'hasMany(Sale::class) · hasMany(Payment::class)'])),
            (dj('infra', 'قاعدة البيانات PostgreSQL', [
                ref('config/settings.py', "'ENGINE': 'django.db.backends.postgresql'"),
                'SELECT catalog_customer · SUM over sales_sale, sales_payment · sales_saleitem',
                'SELECT core_auditlog   (read only, no transaction)',
            ]),
             lv('قاعدة البيانات', ["config/database.php → 'driver' => 'pgsql'"])),
            (dj('app', 'القالب', [
                ref(O, 'def render_change_form(', 'render_change_form() → TemplateResponse'),
                ref(O, '"admin/%s/%s/change_form.html" % (app_label, self.opts.model_name)',
                    'admin/catalog/customer/change_form.html   # not in project'),
                ref(O, '"admin/change_form.html",', 'admin/change_form.html   # Django built-in'),
                ref('django/contrib/admin/templates/admin/change_form.html', '{% extends "admin/base_site.html" %}'),
                ref('config/urls.py', "admin.site.site_header = 'عبر المحيط للأخشاب'", 'admin.site.site_header'),
                ref('django/core/handlers/base.py', 'response = response.render()', 'TemplateResponse rendered here'),
            ]),
             lv('القالب Blade', ['filament-panels::resources.pages.edit-record',
                                 'vendor/filament/...'])),
            mw_back(['XFrameOptions: X-Frame-Options: DENY · Session: saves session if modified',
                     'admin_view → never_cache: Cache-Control: no-cache, no-store']),
            (dj('infra', 'الرد', ['200 OK  text/html; charset=utf-8']),
             lv('الرد', ['200 OK  Livewire page'])),
        ],
    }


def route_sale():
    V = 'sales/views.py'
    absent(['sales/models.py', 'sales/apps.py', 'inventory/models.py', 'inventory/apps.py', 'core/apps.py'],
           r'django\.dispatch|@receiver|post_save|pre_save')
    has('sales/admin.py', 'post_function = post_sale')
    return {
        'slug': 'create-sale',
        'title': 'إنشاء فاتورة بيع من شاشة البيع',
        'method': 'POST',
        'url': '/dashboard/sales/new/',
        'sub': 'المسار نفسه من الأدمن: SaleAdmin يستدعي post_sale عبر DocumentAdmin.after_related_saved',
        'laravel_head': 'لارافيل: المكافئ للمقارنة',
        'stages': request_common(
            dj('infra', 'المتصفح يرسل النموذج', [
                ref('sales/static/sales/pos.js', 'function submitSale()', 'submitSale()'),
                ref('sales/templates/sales/new.html', '<form id="sale-form" method="post"',
                    "form#sale-form + {% csrf_token %} + form_token + item_*[]"),
            ]),
            lv('المتصفح يرسل النموذج', ['POST /sales   <form> + @csrf']),
            ['SessionMiddleware → AuthenticationMiddleware: request.user from the session',
             ref('django/middleware/csrf.py', 'self._check_token(request)',
                 'CsrfViewMiddleware.process_view → _check_token()   # bad token → 403')],
        ) + [
            (dj('conf', 'الروابط الرئيسية', [
                ref('config/urls.py', "path('dashboard/sales/', include('sales.urls'))"),
            ]),
             lv('الروابط الرئيسية', ["routes/web.php → Route::prefix('sales')"])),
            (dj('conf', 'روابط التطبيق', [
                ref('sales/urls.py', "app_name = 'sales'"),
                ref('sales/urls.py', "path('new/', dashboard(views.new_sale), name='new')"),
            ]),
             lv('روابط التطبيق', ["Route::post('/', [SaleController::class, 'store'])"])),
            (dj('conf', 'التحقق من الدخول والصلاحية', [
                ref(V, "@pos_permission('sales.add_sale')\ndef new_sale", "@pos_permission('sales.add_sale')"),
                ref(V, '@login_required(login_url=LOGIN_URL)', 'login_required → 302 admin:login · permission_required → 403'),
            ]),
             lv('التحقق من الصلاحية', ["->middleware(['auth', 'can:create,App\\Models\\Sale'])"])),
            (dj('app', 'الـ View', [
                ref(V, 'def new_sale(request)', 'new_sale(request)   # function view, ~70 lines'),
                ref(V, 'existing = _existing_submission(token)', '_existing_submission(token)   # double-submit guard'),
                ref(V, 'rows = _parse_items(request.POST)', '_parse_items(request.POST)'),
            ]),
             lv('الـ Controller', ['SaleController::store(StoreSaleRequest $request)'])),
            (dj('app', 'التحقق من المدخلات: Form', [
                ref('sales/forms.py', 'class PosSaleForm(forms.ModelForm)', 'PosSaleForm'),
                ref('sales/forms.py', 'class PosItemForm(forms.ModelForm)', 'PosItemForm  × each row'),
                ref('sales/models.py', 'def clean(self)', 'Sale.clean()   # via is_valid()'),
                ref(V, 'return _render_new(request, state, token or uuid.uuid4(), status=400)',
                    'invalid → _render_new(..., status=400)'),
            ]),
             lv('Form Request', ['StoreSaleRequest::rules()', '$request->validated()'])),
            (dj('app', 'الحفظ داخل transaction.atomic في الـ View', [
                ref(V, 'with transaction.atomic():\n            # الرمز أولًا', 'with transaction.atomic():'),
                ref(V, 'PosSubmission.objects.create(token=token)'),
                ref(V, 'sale = sale_form.save(commit=False)', 'sale_form.save(commit=False) → sale.save()'),
                ref(V, 'item.save()', 'item.save() → SaleItem.save() computes line_total'),
            ]),
             lv('معاملة قاعدة البيانات', ['DB::transaction(function () { ... })'])),
            (dj('app', 'منطق العمل: services.py', [
                ref(V, 'warnings = post_sale_and_audit(request.user, sale)'),
                ref('sales/services.py', '@transaction.atomic\ndef post_sale(sale)',
                    '@transaction.atomic post_sale(sale)   # nested → savepoint'),
                ref('sales/services.py', 'sale.total = validate_sale_amounts(sale, subtotal)',
                    'sale.total = validate_sale_amounts(sale, subtotal)   # discount ≤ subtotal, paid ≤ total'),
                ref('sales/services.py', "shortages = stock_shortages(sale.branch",
                    "stock_shortages(branch, ...)   # SELECT ... FOR UPDATE on the branch row"),
            ]),
             lv('Service', ['app/Services/SaleService.php → post(Sale $sale)'])),
            (dj('app', 'تحديث المخزون في inventory', [
                ref('inventory/services.py', 'def clear_movements(source)', 'clear_movements(sale)'),
                ref('inventory/services.py', 'def post_movements(source, lines)',
                    'post_movements(sale, [...])   # StockMovement bulk_create, qty = -item.qty'),
                ref('inventory/services.py', 'def stock_balance(branch, product, until=None)',
                    'stock_balance() → warnings when balance < 0'),
            ]),
             lv('تحديث المخزون', ['StockService::post()', 'StockMovement::insert([...])'])),
            (dj('app', 'سجل التدقيق', [
                ref('core/audit.py', 'def record(user, action, obj, changes)', 'audit.record(user, CREATE, sale, diff)'),
                ref('core/audit.py', 'def snapshot(obj, items_attr=None)', "audit.snapshot(sale, 'items')"),
            ]),
             lv('سجل التدقيق', ['spatie/laravel-activitylog'])),
            (dj('app', 'Signals عند الحفظ', [
                'غير موجود حالياً',
                'stock and audit are explicit calls from the view, not post_save receivers',
            ], missing=True),
             lv('Observers', ['SaleObserver::created()'])),
            (dj('app', 'الموديلات', [
                ref('sales/models.py', 'class PosSubmission(models.Model)', 'PosSubmission'),
                ref('sales/models.py', 'class Sale(Cancellable)', 'Sale · SaleItem'),
                ref('inventory/models.py', 'class StockMovement(models.Model)', 'StockMovement'),
                ref('core/models.py', 'class AuditLog(models.Model)', 'AuditLog'),
            ]),
             lv('الموديلات Eloquent', ['Sale · SaleItem · StockMovement'])),
            (dj('infra', 'قاعدة البيانات PostgreSQL', [
                'BEGIN · INSERT sales_possubmission, sales_sale, sales_saleitem',
                'SAVEPOINT · UPDATE sales_sale.total · DELETE/INSERT inventory_stockmovement',
                'INSERT core_auditlog · COMMIT   (any exception → ROLLBACK of everything)',
            ]),
             lv('قاعدة البيانات', ['BEGIN ... COMMIT'])),
            (dj('app', 'القالب', [
                'success: no template in this request → redirect',
                ref(V, "return redirect('sales:detail', pk=sale.pk)"),
                ref(V, 'return render(request, \'sales/new.html\', context, status=status)',
                    "error only: render('sales/new.html', status=400) extends admin/base_site.html"),
                ref('sales/templates/sales/detail.html', '{% extends "admin/base_site.html" %}',
                    'next GET /dashboard/sales/<pk>/ renders sales/detail.html'),
            ]),
             lv('القالب', ["redirect()->route('sales.show', $sale)"])),
            mw_back(['MessageMiddleware stores messages.success/warning for the next page',
                     'SessionMiddleware saves pos_branch_id and sets the session cookie']),
            (dj('infra', 'الرد', ['302 Found   Location: /dashboard/sales/<pk>/']),
             lv('الرد', ['302 RedirectResponse'])),
        ],
    }


def route_print():
    V = 'sales/views.py'
    absent(['sales/templates/sales/print_a4.html', 'sales/templates/sales/print_receipt.html'], r'\{% extends')
    has('sales/templates/sales/print_receipt.html', '{% load static pos_extras %}', 'company.name')
    return {
        'slug': 'print-a4',
        'title': 'طباعة فاتورة A4',
        'method': 'GET',
        'url': '/dashboard/sales/42/print/a4/',
        'sub': 'إيصال 80mm يمر بنفس المراحل: print_receipt ثم القالب sales/print_receipt.html',
        'laravel_head': 'لارافيل: المكافئ للمقارنة',
        'stages': request_common(
            dj('infra', 'المتصفح يفتح صفحة الطباعة', [
                'GET /dashboard/sales/42/print/a4/   target="_blank"',
                ref('sales/templates/sales/detail.html', "{% url 'sales:print_a4' sale.pk as a4_url %}"),
            ]),
            lv('المتصفح يفتح صفحة الطباعة', ["GET /sales/42/print/a4   route('sales.print', $sale)"]),
            ['SessionMiddleware → AuthenticationMiddleware · GET: no CSRF token check'],
        ) + [
            (dj('conf', 'الروابط الرئيسية', [
                ref('config/urls.py', "path('dashboard/sales/', include('sales.urls'))"),
            ]),
             lv('الروابط الرئيسية', ["routes/web.php → Route::prefix('sales')"])),
            (dj('conf', 'روابط التطبيق', [
                ref('sales/urls.py', "path('<int:pk>/print/a4/', dashboard(views.print_a4), name='print_a4')"),
                ref('sales/urls.py', "path('<int:pk>/print/receipt/', dashboard(views.print_receipt), name='print_receipt')"),
            ]),
             lv('روابط التطبيق', ["Route::get('{sale}/print/a4', ...)"])),
            (dj('conf', 'التحقق من الدخول والصلاحية', [
                ref(V, "@pos_permission('sales.view_sale')\ndef print_a4", "@pos_permission('sales.view_sale')"),
                ref(V, "LOGIN_URL = reverse_lazy('admin:login')"),
            ]),
             lv('التحقق من الصلاحية', ["->can('view', 'sale')"])),
            (dj('app', 'الـ View', [
                ref(V, 'def print_a4(request, pk)', 'print_a4(request, pk)'),
                ref(V, 'def print_receipt(request, pk)', 'print_receipt(request, pk)   # same context'),
            ]),
             lv('الـ Controller', ['SaleController::printA4(Sale $sale)'])),
            (dj('app', 'Form', [
                'غير موجود حالياً',
                'read-only request without input, so no form is needed',
            ], missing=True),
             lv('لا يلزم Form Request', ['طلب قراءة فقط'])),
            (dj('app', 'بيانات الشركة من قاعدة البيانات', [
                ref('core/models.py', 'class CompanySettings(models.Model)',
                    'CompanySettings   # one row: name, logo, phone, address, tax number, footer'),
                ref('core/models.py', 'def load(cls)', 'CompanySettings.load() → get_or_create(pk=1)'),
                ref(V, "'company': CompanySettings.load()"),
            ]),
             lv('إعدادات الشركة', ['CompanySetting::firstOrCreate([...])'])),
            (dj('app', 'تجهيز بيانات الفاتورة', [
                ref(V, 'def _sale_context(request, pk)', '_sale_context(request, pk) → get_object_or_404(...)'),
                ref(V, 'def balance_after_sale(sale)', 'balance_after_sale(sale)   # credit sales only'),
                ref('sales/services.py', 'def customer_statement(customer)'),
            ]),
             lv('تجهيز البيانات', ["$sale->load(['branch', 'customer', 'items.product'])"])),
            (dj('app', 'الموديلات', [
                ref('sales/models.py', 'class Sale(Cancellable)', "Sale  select_related('branch', 'customer', 'created_by')"),
                ref('sales/models.py', 'class SaleItem(models.Model)', "SaleItem  select_related('product')"),
                ref('sales/models.py', 'class Payment(Cancellable)', 'Payment   # in the statement'),
            ]),
             lv('الموديلات Eloquent', ['Sale · SaleItem · Customer'])),
            (dj('infra', 'قاعدة البيانات PostgreSQL', [
                'SELECT sales_sale JOIN catalog_branch, catalog_customer, auth_user',
                'SELECT sales_saleitem JOIN catalog_product   (read only, no transaction)',
            ]),
             lv('قاعدة البيانات', ['SELECT only'])),
            (dj('app', 'القالب', [
                ref(V, "render(request, 'sales/print_a4.html', _sale_context(request, pk))"),
                ref('sales/templates/sales/print_a4.html', '{% load static pos_extras %}'),
                ref('sales/templates/sales/print_a4.html', '<h1>{{ company.name }}</h1>'),
                ref('sales/templatetags/pos_extras.py', 'def money(value)', 'pos_extras: |money  |qty'),
                ref('sales/static/sales/print.css', '@page a4 { size: A4; margin: 14mm 12mm; }'),
            ]),
             lv('القالب Blade', ['resources/views/sales/print-a4.blade.php'])),
            (dj('app', 'القالب الأساسي', [
                'غير موجود حالياً',
                'print_a4.html and print_receipt.html are standalone, no {% extends %}',
            ], missing=True),
             lv('القالب الأساسي', ['layouts/print.blade.php'])),
            mw_back(['XFrameOptions: X-Frame-Options: DENY · Session: unchanged']),
            (dj('infra', 'الرد', [
                '200 OK  text/html',
                ref('sales/static/sales/print.js', "window.addEventListener('load', () => setTimeout(() => window.print(), 150));",
                    "print.js: window.print() on load"),
            ]),
             lv('الرد', ['200 OK  view → window.print()'])),
        ],
    }

# ------------------------------------------------------------------ rendering


W = 1500
LV_X, LV_W = 40, 450
DJ_X, DJ_W = 580, 860
TITLE_H, LINE_H, PAD = 24, 18, 12
GAP = 24
SVG_TOP = 58
HEADER_H = 214
LEGEND_H = 120
NOTE_H = 156

COLORS = {
    'infra': ('#eceff1', '#78909c', '#37474f'),
    'conf': ('#ede7f6', '#7e57c2', '#4527a0'),
    'app': ('#e8f5e9', '#43a047', '#1b5e20'),
}
ARABIC = re.compile(r'[؀-ۿ]')


def box_h(n):
    return PAD * 2 + TITLE_H + LINE_H * n


def esc(s):
    return html.escape(s, quote=True)


def font_face(family, file, weight, fmt):
    data = base64.b64encode((FONTS / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;"
            f"src:url(data:font/{fmt};base64,{data}) format('{fmt}');}}")


def box_svg(x, y, w, h, kind, title, lines, missing=False, badge=None):
    fill, stroke, ink = COLORS[kind]
    if missing:
        fill = '#ffffff'
    dash = ' stroke-dasharray="8 5"' if missing else ''
    out = [f'<g class="box" data-label="{esc(title)}">',
           f'<rect class="frame" x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
           f'stroke="{"#9e9e9e" if missing else stroke}" stroke-width="{2 if missing else 1.5}"{dash}/>']
    block = TITLE_H + LINE_H * len(lines)
    top = y + (h - block) / 2
    right = x + w - 16
    out.append(f'<text class="t-title" x="{right}" y="{top + 17:.1f}" fill="{"#757575" if missing else ink}">'
               f'{esc(title)}</text>')
    for i, line in enumerate(lines):
        ly = top + TITLE_H + LINE_H * i + 13.5
        if ARABIC.search(line):
            cls = 't-ar t-missing' if missing and line.startswith('غير موجود') else 't-ar'
            out.append(f'<text class="{cls}" x="{right}" y="{ly:.1f}">{esc(line)}</text>')
        else:
            out.append(f'<text class="t-code" x="{x + 16}" y="{ly:.1f}">{esc(line)}</text>')
    out.append('</g>')
    if badge is not None:
        bx = x + w + 28
        out.append(f'<circle cx="{bx}" cy="{y + h / 2}" r="16" fill="{"#9e9e9e" if missing else stroke}"/>'
                   f'<text class="t-badge" x="{bx}" y="{y + h / 2 + 4.5}">{esc(badge)}</text>')
    return ''.join(out)


def arrow(x, y1, y2, color):
    return (f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 2}" stroke="{color}" stroke-width="1.6" '
            f'marker-end="url(#ah-{color[1:]})"/>')


def diagram(stages, lv_head):
    heights = [box_h(max(len(d['lines']), len(l['lines']))) for d, l in stages]
    svg_h = SVG_TOP + sum(heights) + GAP * (len(stages) - 1) + 8
    svg = [f'<svg width="{W}" height="{svg_h}" viewBox="0 0 {W} {svg_h}" xmlns="http://www.w3.org/2000/svg"><defs>']
    for color in ('#607d8b', '#9e9e9e'):
        svg.append(f'<marker id="ah-{color[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                   f'markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')
    svg.append('</defs>')
    svg.append(f'<text class="t-colhead" x="{DJ_X + DJ_W / 2}" y="34" fill="#212121">جانجو: المشروع الحقيقي</text>')
    svg.append(f'<text class="t-colhead" x="{LV_X + LV_W / 2}" y="34" fill="#9e9e9e">{esc(lv_head)}</text>')
    lv_parts = []
    y = SVG_TOP
    for n, ((d, l), h) in enumerate(zip(stages, heights)):
        mid = y + h / 2
        svg.append(f'<line x1="{LV_X + LV_W}" y1="{mid}" x2="{DJ_X}" y2="{mid}" stroke="#bdbdbd" '
                   f'stroke-width="1.5" stroke-dasharray="5 5"/>')
        badge = d['badge'] if d['badge'] is not None else str(n + 1)
        svg.append(box_svg(DJ_X, y, DJ_W, h, d['kind'], d['title'], d['lines'], d['missing'], badge))
        lv_parts.append(box_svg(LV_X, y, LV_W, h, d['kind'], l['title'], l['lines']))
        if n + 1 < len(stages):
            svg.append(arrow(DJ_X + DJ_W / 2, y + h, y + h + GAP, '#607d8b'))
            lv_parts.append(arrow(LV_X + LV_W / 2, y + h, y + h + GAP, '#9e9e9e'))
        y += h + GAP
    svg.append('<g opacity="0.45">' + ''.join(lv_parts) + '</g></svg>')
    return ''.join(svg), svg_h


def legend(footer):
    sw = lambda k: f'background:{COLORS[k][0]};border-color:{COLORS[k][1]}'
    return ('<div class="legend"><div class="items">'
            f'<span class="item"><span class="sw" style="{sw("infra")}"></span>بنية تحتية</span>'
            f'<span class="item"><span class="sw" style="{sw("conf")}"></span>الإعدادات والـ Middleware والروابط</span>'
            f'<span class="item"><span class="sw" style="{sw("app")}"></span>كود التطبيق</span>'
            '<span class="item"><span class="sw dash"></span>غير موجود حالياً في المشروع</span>'
            f'<span class="item"><span class="sw faded" style="{sw("app")}"></span>العمود الباهت: لارافيل للمقارنة فقط</span>'
            '<span class="item"><span class="mono">file.py:42</span>&nbsp;الملف ورقم السطر الفعلي</span>'
            f'</div><div class="foot">{esc(footer)}</div></div>')


def page(idx, cls, kicker, title, sub_html, stages, lv_head, footer, note_html=''):
    svg, svg_h = diagram(stages, lv_head)
    h = HEADER_H + svg_h + (NOTE_H + 16 if note_html else 0) + LEGEND_H + 20
    body = (f'<section class="page {cls}" id="p{idx}" style="height:{h}px">'
            f'<header><div class="kicker">{kicker}</div><h1>{esc(title)}</h1>{sub_html}</header>'
            f'{svg}{note_html}{legend(footer)}</section>')
    return body, h


def build_html():
    routes = [route_customer(), route_sale(), route_print()]
    startup = startup_stages()
    if FAILURES:
        print('فشل التحقق من الكود:\n  ' + '\n  '.join(FAILURES))
        sys.exit(1)
    print(f'تحقق الكود: {CHECKED[0]} مرجعاً موجودة في الملفات المذكورة.')

    try:
        rev = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True,
                             text=True).stdout.strip()
        dirty = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT, capture_output=True,
                               text=True).stdout.strip()
        rev = f'git {rev}' + (' + uncommitted changes' if dirty else '') if rev else 'git: n/a'
    except OSError:
        rev = 'git: n/a'
    footer = (f'Generated by docs/request-flow/build_flow.py from the code · Django {django_version()} · '
              f'{rev} · {datetime.date.today().isoformat()}')
    total = 1 + len(routes)
    pages, sizes = [], []

    note = ('<div class="note"><div class="note-title">ملاحظة: التشغيل في الإنتاج</div>'
            '<div class="note-ar">مع الأمر التالي يبدأ التشغيل من <bdi class="mono">config/wsgi.py</bdi> '
            'ثم <bdi class="mono">config/settings.py</bdi>، بلا autoreloader ولا فحوصات runserver ولا فحص migrations</div>'
            '<div class="note-code" dir="ltr">$ gunicorn config.wsgi:application   →   '
            f'{esc(ref("config/wsgi.py", "os.environ.setdefault(", "setdefault(DJANGO_SETTINGS_MODULE)"))}'
            '   →   get_wsgi_application() → django.setup() → config/settings.py → steps 4 and 7</div>'
            '<div class="note-ar small">الحزمة gunicorn غير موجودة حالياً في requirements.txt</div></div>')
    has('requirements.txt', 'Django==')
    absent(['requirements.txt'], r'(?i)gunicorn')
    if FAILURES:
        print('\n'.join(FAILURES))
        sys.exit(1)

    body, h = page(1, 'pg1', f'عبر المحيط للأخشاب · القسم الأول · صفحة 1 من {total}',
                   'مرحلة التشغيل — مرة واحدة',
                   '<div class="sub strong">في لارافيل تتكرر هذه المرحلة مع كل طلب، وفي جانجو تحدث مرة واحدة</div>'
                   '<div class="urlrow"><div class="url"><span class="method CMD">CMD</span>python manage.py runserver</div>'
                   '<div class="sub">يحدث مرتين مع autoreloader: عملية مراقِبة وعملية تخدم الطلبات.</div></div>',
                   startup, 'لارافيل: المكافئ للمقارنة', footer, note)
    pages.append(body)
    sizes.append(h)
    for i, r in enumerate(routes, 2):
        sub = (f'<div class="urlrow"><div class="url"><span class="method {r["method"]}">{r["method"]}</span>'
               f'{esc(r["url"])}</div><div class="sub">{esc(r["sub"])}</div></div>')
        body, h = page(i, f'pg{i}', f'عبر المحيط للأخشاب · القسم الثاني · صفحة {i} من {total}',
                       f'دورة الطلب — {r["title"]}', sub, r['stages'], r['laravel_head'], footer)
        pages.append(body)
        sizes.append(h)

    named = ''.join(f'@page pg{i} {{ size: {W}px {h}px; margin: 0; }} .pg{i} {{ page: pg{i}; }}\n'
                    for i, h in enumerate(sizes, 1))
    doc = (f'<!doctype html><html lang="ar"><head><meta charset="utf-8"><title>تشغيل المشروع ودورة الطلب</title>'
           f'<style>{css(named, max(sizes))}</style></head><body>{"".join(pages)}</body></html>')
    return doc, sizes


def django_version():
    m = re.search(r'Django==([\d.]+)', _text('requirements.txt') or '')
    return m.group(1) if m else '?'


def css(named, max_h):
    faces = '\n'.join([
        font_face('Noto Sans Arabic', 'noto-sans-arabic-arabic-400-normal.woff2', 400, 'woff2'),
        font_face('Noto Sans Arabic', 'noto-sans-arabic-arabic-700-normal.woff2', 700, 'woff2'),
        font_face('DejaVu Sans', 'DejaVuSans.ttf', 400, 'truetype'),
        font_face('DejaVu Sans', 'DejaVuSans-Bold.ttf', 700, 'truetype'),
        font_face('DejaVu Sans Mono', 'DejaVuSansMono.ttf', 400, 'truetype'),
        font_face('DejaVu Sans Mono', 'DejaVuSansMono-Bold.ttf', 700, 'truetype'),
    ])
    return faces + f"""
@page {{ size: {W}px {max_h}px; margin: 0; }}
{named}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ background: #fff; }}
body {{ font-family: 'Noto Sans Arabic', 'DejaVu Sans', sans-serif; color: #263238;
        -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: {W}px; position: relative; overflow: hidden; break-after: page; }}
.page:last-child {{ break-after: auto; }}
header {{ height: {HEADER_H}px; padding: 28px 60px 0; direction: rtl; border-bottom: 1px solid #e0e0e0; }}
.kicker {{ font-size: 15px; color: #78909c; }}
h1 {{ font-size: 32px; font-weight: 700; color: #212121; margin-top: 2px; }}
.urlrow {{ display: flex; gap: 18px; align-items: center; margin-top: 8px; }}
.url {{ direction: ltr; unicode-bidi: isolate; font-family: 'DejaVu Sans Mono', monospace; font-size: 18px;
        background: #f5f5f5; border: 1px solid #e0e0e0; border-radius: 8px; padding: 5px 14px; white-space: nowrap; }}
.method {{ font-weight: 700; color: #fff; border-radius: 5px; padding: 1px 8px; margin-right: 10px; }}
.method.POST {{ background: #ef6c00; }} .method.GET {{ background: #1e88e5; }} .method.CMD {{ background: #546e7a; }}
.sub {{ font-size: 15px; color: #546e7a; }}
.sub.strong {{ font-size: 17px; color: #4527a0; font-weight: 700; margin-top: 2px; }}
svg {{ display: block; }}
svg text {{ font-family: 'Noto Sans Arabic', 'DejaVu Sans', sans-serif; }}
.t-title {{ font-size: 16px; font-weight: 700; direction: rtl; unicode-bidi: embed; text-anchor: start; }}
.t-ar {{ font-size: 13.5px; direction: rtl; unicode-bidi: embed; text-anchor: start; fill: #546e7a; }}
.t-missing {{ fill: #c62828; font-weight: 700; }}
.t-code {{ font-family: 'DejaVu Sans Mono', 'Noto Sans Arabic', monospace; font-size: 12.5px; white-space: pre;
           direction: ltr; unicode-bidi: embed; text-anchor: start; fill: #263238; }}
.t-colhead {{ font-size: 19px; font-weight: 700; direction: rtl; unicode-bidi: embed; text-anchor: middle; }}
.t-badge {{ font-family: 'DejaVu Sans', sans-serif; font-size: 12.5px; font-weight: 700; direction: ltr;
            text-anchor: middle; fill: #fff; }}
.mono {{ font-family: 'DejaVu Sans Mono', monospace; direction: ltr; unicode-bidi: isolate; font-size: 13px; }}
.note {{ margin: 0 60px; height: {NOTE_H}px; border: 2px solid #7e57c2; border-radius: 10px; background: #faf8ff;
         padding: 12px 20px; direction: rtl; overflow: hidden; }}
.note-title {{ font-weight: 700; font-size: 16px; color: #4527a0; }}
.note-ar {{ font-size: 14.5px; color: #37474f; margin-top: 2px; }}
.note-ar.small {{ font-size: 13px; color: #c62828; }}
.note-code {{ font-family: 'DejaVu Sans Mono', monospace; font-size: 13px; margin-top: 6px; text-align: left;
              white-space: nowrap; color: #263238; }}
.legend {{ position: absolute; left: 0; right: 0; bottom: 0; height: {LEGEND_H}px; padding: 16px 60px 0;
           border-top: 1px solid #e0e0e0; direction: rtl; background: #fafafa; }}
.legend .items {{ display: flex; flex-wrap: wrap; gap: 10px 34px; align-items: center; font-size: 15px; }}
.legend .item {{ display: flex; align-items: center; gap: 10px; }}
.sw {{ width: 34px; height: 20px; border-radius: 5px; border: 2px solid; flex: none; }}
.sw.dash {{ border-style: dashed; border-color: #9e9e9e; background: #fff; }}
.sw.faded {{ opacity: .45; }}
.foot {{ direction: ltr; font-family: 'DejaVu Sans Mono', monospace; font-size: 11px; color: #9e9e9e;
         margin-top: 12px; text-align: left; }}
"""


OVERFLOW_JS = """
() => {
  const problems = [];
  for (const g of document.querySelectorAll('g.box')) {
    const r = g.querySelector('rect.frame').getBBox();
    for (const t of g.querySelectorAll('text')) {
      const b = t.getBBox();
      const arabic = /[\\u0600-\\u06FF]/.test(t.textContent);
      const mid = b.y + b.height / 2;
      const vBad = arabic ? (mid < r.y + 6 || mid > r.y + r.height - 6)
                          : (b.y < r.y + 2 || b.y + b.height > r.y + r.height - 2);
      if (b.x < r.x + 6 || b.x + b.width > r.x + r.width - 6 || vBad)
        problems.push(`${g.dataset.label}: "${t.textContent}" (${Math.round(b.width)}px in ${r.width}px)`);
    }
  }
  for (const el of document.querySelectorAll('header, .urlrow, .legend .items, .note, .note-code')) {
    if (el.scrollWidth > el.clientWidth + 1 || el.scrollHeight > el.clientHeight + 1)
      problems.push('overflow: ' + (el.className || el.tagName) + ' on ' + el.closest('.page').id + ` w ${el.scrollWidth}/${el.clientWidth} h ${el.scrollHeight}/${el.clientHeight}`);
  }
  for (const p of document.querySelectorAll('.page')) {
    const svg = p.querySelector('svg').getBoundingClientRect();
    const legend = p.querySelector('.legend').getBoundingClientRect();
    const note = p.querySelector('.note');
    const lastBottom = note ? note.getBoundingClientRect().bottom : svg.bottom;
    if (lastBottom > legend.top) problems.push('content overlaps legend on ' + p.id);
    const foot = p.querySelector('.foot').getBoundingClientRect();
    if (foot.bottom > p.getBoundingClientRect().bottom - 4) problems.push('footer clipped on ' + p.id);
  }
  return problems;
}
"""


def render_pdf(html_path, png_dir=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel='chrome')
        except Exception:
            browser = p.chromium.launch()
        pg = browser.new_page(viewport={'width': W, 'height': 1000})
        pg.goto(html_path.as_uri())
        pg.evaluate('document.fonts.ready')
        problems = pg.evaluate(OVERFLOW_JS)
        if problems:
            browser.close()
            print('نصوص تخرج من مربعاتها:\n  ' + '\n  '.join(problems))
            sys.exit(1)
        print('فحص المربعات: لا نص يخرج من مربعه.')
        pg.pdf(path=str(OUT_PDF), prefer_css_page_size=True, print_background=True,
               display_header_footer=False)
        browser.close()


def pdf_page_sizes(pdf):
    data = pdf.read_bytes()
    boxes = re.findall(rb'/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]', data)
    return [(float(b[2]), float(b[3])) for b in boxes]


def pdf_to_png(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        import pypdfium2 as pdfium
    except ImportError:
        try:
            import fitz
        except ImportError:
            sys.exit('--png يحتاج pypdfium2 أو pymupdf.')
        with fitz.open(OUT_PDF) as pdf:
            for i, pg in enumerate(pdf, 1):
                pg.get_pixmap(dpi=96).save(out / f'page-{i}.png')
        return out
    pdf = pdfium.PdfDocument(str(OUT_PDF))
    for i in range(len(pdf)):
        pdf[i].render(scale=1.33).to_pil().save(out / f'page-{i + 1}.png')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--png', help='مجلد لحفظ صورة لكل صفحة من الـ PDF (يحتاج pypdfium2 أو pymupdf)')
    parser.add_argument('--keep-html', action='store_true', help='يحفظ startup_and_request_flow.html بجانب الـ PDF')
    args = parser.parse_args()

    doc, sizes = build_html()
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / 'flow.html'
        html_path.write_text(doc, encoding='utf-8')
        if args.keep_html:
            (HERE / 'startup_and_request_flow.html').write_text(doc, encoding='utf-8')
        render_pdf(html_path)

    got = pdf_page_sizes(OUT_PDF)
    print(f'{OUT_PDF.relative_to(ROOT)}: {len(got)} صفحات')
    for i, ((w, h), want) in enumerate(zip(got, sizes), 1):
        print(f'  صفحة {i}: {w:.0f}x{h:.0f}pt (المطلوب {W * 0.75:.0f}x{want * 0.75:.0f})')
    if len(got) != len(sizes):
        sys.exit(f'عدد الصفحات ({len(got)}) لا يساوي عدد الأقسام ({len(sizes)}): صفحة انقسمت.')
    if args.png:
        print(f'الصور في {pdf_to_png(args.png)}')


if __name__ == '__main__':
    main()
