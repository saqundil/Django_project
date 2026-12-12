"""تدقيق التنقّل وبنية الروابط (التقارير في settings.TEST_REPORTS_DIR/nav-audit/؛ نسخة ثابتة في docs/nav-audit/).

التشغيل:  python manage.py test core.tests.test_nav_audit -v 2

  NavCrawlTests.test_crawl
      زاحف لكل دور (superuser، مدير، كاشير، أمين مخزن، زائر): يبدأ من / ثم /admin/، يفتح كل رابط داخلي
      بـ GET فقط، ولا يتبع ما يغيّر البيانات (حذف، إلغاء، خروج، أي form بطريقة POST)، بل يسجّله.
      يكتب في <TEST_REPORTS_DIR>/nav-audit/: crawl.json و crawl_results.md و sitemap.html.
      يفشل إن تغيّر عدد السجلات في أي جدول أثناء الزحف.
  NavFlowTests.test_redirect_flows
      وجهات التحويل بعد العمليات (حفظ فاتورة من شاشة البيع، إلغاء، دفعة، دخول/خروج...). هذه تغيّر بيانات
      قاعدة الاختبار عمدًا، ولهذا هي خارج الزاحف. يكتب <TEST_REPORTS_DIR>/nav-audit/redirect_flows.md.
  NavScreenshotTests.test_screens
      لقطات بمتصفح حقيقي (Edge أو Chrome عبر Playwright) على قاعدة الاختبار: / و /admin/ و /admin/sales/sale/
      و /sales/new/ لكل دور، في <TEST_REPORTS_DIR>/nav-audit/screens/. يُتخطّى إن لم يتوفّر Playwright أو متصفح.

هذا الاختبار وصفي: لا يفشل لوجود رابط ميت أو صفحة يتيمة؛ يكتب التقرير فقط. الفشل فقط عند تغيّر البيانات
أو استثناء غير متوقع.
"""
import html
import json
import os
import re
import uuid
from collections import Counter, defaultdict, deque
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urljoin, urlsplit

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.urls import Resolver404, URLResolver, get_resolver, resolve, reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from core.models import CompanySettings, LoginLock
from core.services import cancel_document
from inventory.models import (Receipt, ReceiptItem, StockCount, StockCountItem, StockMovement, Transfer,
                              TransferItem)
from inventory.services import add_opening_stock, post_receipt, post_stock_count, post_transfer
from sales.models import Payment, Sale, SaleItem
from sales.services import post_sale

OUT = Path(settings.TEST_REPORTS_DIR) / 'nav-audit'
ROLES = [
    ('superuser', 'superuser'),
    ('manager', 'مدير'),
    ('cashier', 'كاشير'),
    ('keeper', 'أمين مخزن'),
    ('anon', 'زائر'),
]
ROLE_LABEL = dict(ROLES)
START = ['/', '/dashboard/']
PER_KEY = 2          # نفس الاسم ونفس مفاتيح الـ query: أول رابطين فقط
PER_NAME = 6         # حد أعلى لكل اسم رابط (تركيبات الفلاتر في القوائم)
MAX_PAGES = 800      # حزام أمان لكل دور
LOGIN_PATH = '/dashboard/login/'
ARABIC = re.compile(r'[\u0600-\u06FF]')


def perms(*names):
    result = []
    for full in names:
        app, codename = full.split('.')
        result.append(Permission.objects.get(content_type__app_label=app, codename=codename))
    return result


# ---------------------------------------------------------------- البيانات التجريبية

def build_data():
    """فرعان، أصناف، زبائن، فواتير نشطة وملغاة (كاش وحساب)، سندات، تحويلات، دفعات، وخمسة أدوار."""
    User = get_user_model()
    today = timezone.localdate()
    users = {
        'superuser': User.objects.create_superuser('n_super', 'n@example.com', 'x', first_name='المدير العام'),
    }
    manager = User.objects.create_user('n_manager', password='x', is_staff=True, first_name='مدير')
    manager.user_permissions.set(Permission.objects.all())
    users['manager'] = manager
    cashier = User.objects.create_user('n_cashier', password='x', is_staff=True, first_name='كاشير')
    cashier.user_permissions.set(perms('sales.add_sale', 'sales.view_sale', 'catalog.add_customer'))
    users['cashier'] = cashier
    keeper = User.objects.create_user('n_keeper', password='x', is_staff=True, first_name='أمين مخزن')
    keeper.user_permissions.set(Permission.objects.filter(content_type__app_label='inventory'))
    users['keeper'] = keeper

    b1 = Branch.objects.create(name='فرع القويسمة')
    b2 = Branch.objects.create(name='المستودع', kind=Branch.Kind.WAREHOUSE)
    products = [Product.objects.create(name=n, category=c, default_price=Decimal(p)) for n, c, p in (
        ('خشب زان', 'خشب', '12.5'), ('لوح MDF', 'ألواح', '8'), ('خشب صنوبر', 'خشب', '10'))]
    customers = [Customer.objects.create(name=n, phone=ph, opening_balance=Decimal(b)) for n, ph, b in (
        ('أبو أحمد النجار', '0791110001', '100'), ('محمد الحداد', '0791110002', '0'),
        ('ورشة السلام', '0791110003', '50'))]
    for branch in (b1, b2):
        for product in products:
            add_opening_stock(branch, product, Decimal('100'), today)

    def sale(branch, kind, customer=None, paid='0'):
        s = Sale.objects.create(branch=branch, kind=kind, customer=customer, date=today,
                                paid_at_sale=Decimal(paid), created_by=cashier)
        SaleItem.objects.create(sale=s, product=products[0], qty=Decimal('2'), unit_price=Decimal('12.5'))
        SaleItem.objects.create(sale=s, product=products[1], qty=Decimal('1'), unit_price=Decimal('8'))
        post_sale(s)
        return s

    sales = [sale(b1, Sale.Kind.CASH), sale(b1, Sale.Kind.CREDIT, customers[0], '10'),
             sale(b2, Sale.Kind.CASH), sale(b2, Sale.Kind.CREDIT, customers[2])]
    cancel_document(sales[2], users['superuser'], 'خطأ في الإدخال')
    from sales.services import create_sale_return
    returns = [create_sale_return(sales[1], {sales[1].items.order_by('id')[0].pk: Decimal('1')},
                                  users['superuser'], today, 'لوح مكسور')]

    receipts = []
    for branch in (b1, b2):
        r = Receipt.objects.create(branch=branch, date=today, source_note='شحنة 1', created_by=keeper)
        ReceiptItem.objects.create(receipt=r, product=products[2], qty=Decimal('20'))
        post_receipt(r)
        receipts.append(r)
    cancel_document(receipts[1], users['superuser'], 'سند مكرر')

    transfers = []
    for src, dst in ((b2, b1), (b1, b2)):
        t = Transfer.objects.create(from_branch=src, to_branch=dst, date=today, created_by=keeper)
        TransferItem.objects.create(transfer=t, product=products[0], qty=Decimal('5'))
        post_transfer(t)
        transfers.append(t)
    cancel_document(transfers[1], users['superuser'], 'تحويل خاطئ')

    LoginLock.objects.create(username='locked.user', ip_address='10.0.0.9', user_agent='test', http_accept='',
                             path_info='/dashboard/login/', get_data='', post_data='', failures_since_start=5)
    counts = []
    for branch in (b1, b2):
        CompanySettings.load()   # موجود قبل الزحف، وإلا أنشأته أول صفحة طباعة فـ"تغيّر" عدد السجلات
        c = StockCount.objects.create(branch=branch, date=today, note='جرد', created_by=keeper)
        StockCountItem.objects.create(count=c, product=products[1], counted_qty=Decimal('90'))
        post_stock_count(c)
        counts.append(c)
    cancel_document(counts[1], users['superuser'], 'عدّ خاطئ')

    payments = [Payment.objects.create(customer=customers[0], branch=b1, date=today, amount=Decimal(a),
                                       created_by=cashier) for a in ('20', '30')]
    cancel_document(payments[1], users['superuser'], 'شيك مرتجع')
    return {'users': users, 'branches': [b1, b2], 'products': products, 'customers': customers,
            'sales': sales, 'receipts': receipts, 'transfers': transfers, 'payments': payments, 'counts': counts,
            'returns': returns}


def table_counts():
    """عدد السجلات في كل جدول (عدا الجلسات: الدخول وحده يغيّرها)."""
    return {m._meta.label: m._default_manager.count() for m in apps.get_models() if m is not Session}


# ---------------------------------------------------------------- الروابط من get_resolver()

def iter_routes(patterns=None, prefix='', namespace=None):
    if patterns is None:
        patterns = get_resolver().url_patterns
    for p in patterns:
        if isinstance(p, URLResolver):
            ns = namespace
            if p.namespace:
                ns = f'{namespace}:{p.namespace}' if namespace else p.namespace
            yield from iter_routes(p.url_patterns, prefix + str(p.pattern), ns)
        else:
            name = f'{namespace}:{p.name}' if namespace and p.name else p.name
            cb = p.callback
            yield {'route': norm_route(prefix + str(p.pattern)), 'name': name,
                   'view': f'{cb.__module__}.{getattr(cb, "__qualname__", cb)}'}


def norm_route(route):
    return route.replace('^', '')


def route_of(path):
    try:
        match = resolve(path)
    except Resolver404:
        return None, None
    return norm_route(match.route), match.view_name


def is_mutating(name, route):
    """روابط لا تُفتح أبدًا في الزحف، حتى بـ GET."""
    if not name:
        return False
    return name == 'admin:logout' or name.endswith('_delete') or name.endswith('_cancel')


# ---------------------------------------------------------------- استخراج الروابط من HTML

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
ZONES = (('readonly', 'حقل للقراءة فقط'), ('breadcrumbs', 'مسار التنقّل'), ('object-tools', 'أزرار الصفحة'), ('user-tools', 'رأس الأدمن'),
         ('nav-sidebar', 'القائمة الجانبية'), ('changelist-filter', 'الفلاتر'), ('paginator', 'الترقيم'),
         ('submit-row', 'أزرار الحفظ'), ('topbar', 'رأس شاشة البيع'), ('sale-actions', 'أزرار الفاتورة'),
         ('app-', 'قائمة التطبيقات'), ('recent-actions', 'آخر الإجراءات'), ('toplinks', 'التنقّل بالتاريخ'))


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.links, self.forms = [], [], []
        self.title, self.h1 = '', ''
        self._a = self._form = None
        self._in = None

    def zone(self):
        for tag, attrs in reversed(self.stack):
            if tag in ('body', 'html'):   # body يحمل class="app-sales ..." فلا يُعتبر منطقة
                continue
            ident = f'{attrs.get("id") or ""} {attrs.get("class") or ""}'
            for key, label in ZONES:
                if key in ident:
                    return label
            if tag == 'table':
                return 'جدول'
            if tag in ('header', 'nav'):
                return 'رأس الصفحة'
        return 'المحتوى'

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a' and attrs.get('href') is not None:
            self._a = {'href': attrs['href'], 'zone': self.zone(), 'text': '', 'kind': 'a', 'method': 'GET'}
        elif tag == 'form':
            self._form = {'href': attrs.get('action') or '', 'zone': self.zone(), 'text': '', 'kind': 'form',
                          'method': (attrs.get('method') or 'GET').upper()}
            self.forms.append(self._form)
        elif tag in ('button', 'input') and self._form is not None and attrs.get('type', 'submit') == 'submit':
            label = attrs.get('value') or ''
            if label and not self._form['text']:
                self._form['text'] = label
            if tag == 'button':
                self._in = 'button'
        elif tag == 'title':
            self._in = 'title'
        elif tag == 'h1' and not self.h1:
            self._in = 'h1'
        if tag not in VOID:
            self.stack.append((tag, attrs))

    def handle_endtag(self, tag):
        if tag == 'a' and self._a is not None:
            self._a['text'] = ' '.join(self._a['text'].split())
            self.links.append(self._a)
            self._a = None
        if tag == 'form':
            self._form = None
        if tag in ('title', 'h1', 'button'):
            self._in = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self._a is not None:
            self._a['text'] += data
        if self._in == 'title':
            self.title += data
        elif self._in == 'h1':
            self.h1 += data
        elif self._in == 'button' and self._form is not None and not self._form['text'].strip():
            self._form['text'] += data.strip()


# ---------------------------------------------------------------- الزاحف

class Crawler:
    def __init__(self, client, role):
        self.client, self.role = client, role
        self.pages = {}          # url → سجل الصفحة
        self.edges = []          # كل رابط وُجد في كل صفحة
        self.parent = {}         # url → الصفحة التي اكتُشف منها أولًا (شجرة)
        self.key_count, self.name_count = Counter(), Counter()

    def _allowed(self, url, name, route):
        query = tuple(sorted(k for k, _ in parse_qsl(urlsplit(url).query, keep_blank_values=True)))
        key = (name or route or url.split('?')[0], query)
        if self.key_count[key] >= PER_KEY or self.name_count[key[0]] >= PER_NAME:
            return False
        self.key_count[key] += 1
        self.name_count[key[0]] += 1
        return True

    def normalize(self, base, href):
        if href is None:
            return None
        href = href.strip()
        if href.startswith(('javascript:', 'mailto:', 'tel:', '#')):
            return None
        url = urljoin('http://testserver' + base, href)
        parts = urlsplit(url)
        if parts.netloc != 'testserver' or parts.path.startswith(settings.STATIC_URL if
                                                                 settings.STATIC_URL.startswith('/') else
                                                                 '/' + settings.STATIC_URL):
            return None
        return parts.path + (f'?{parts.query}' if parts.query else '')

    def run(self):
        queue = deque((url, None, 'نقطة البداية', 'بداية') for url in START)
        while queue and len(self.pages) < MAX_PAGES:
            url, source, text, how = queue.popleft()
            if url in self.pages:
                continue
            route, name = route_of(url.split('?')[0])
            if source is not None and how != 'تحويل' and not self._allowed(url, name, route):
                continue
            response = self.client.get(url)
            status = response.status_code
            location = response.get('Location', '')
            content_type = response.get('Content-Type', '')
            parser = PageParser()
            if 'text/html' in content_type and status == 200:
                parser.feed(response.content.decode('utf-8', 'replace'))
            self.pages[url] = {
                'url': url, 'role': self.role, 'status': status, 'location': location,
                'title': ' '.join(parser.title.split()), 'h1': ' '.join(parser.h1.split()),
                'from': source, 'link_text': text, 'how': how, 'route': route, 'name': name,
                'content_type': content_type.split(';')[0],
            }
            self.parent.setdefault(url, source)
            if status in (301, 302) and location:
                target = self.normalize(url, location)
                if target:
                    self.edges.append({'from': url, 'to': target, 'text': '(تحويل تلقائي)', 'zone': 'تحويل',
                                       'kind': 'redirect', 'method': 'GET', 'followed': True, 'why': ''})
                    queue.append((target, url, f'تحويل من {url}', 'تحويل'))
                continue
            for link in parser.links + parser.forms:
                target = self.normalize(url, link['href'] if link['href'] or link['kind'] == 'form' else None)
                if link['kind'] == 'form' and not link['href']:
                    target = url
                if not target:
                    continue
                t_route, t_name = route_of(target.split('?')[0])
                followed, why = True, ''
                if link['kind'] == 'form':
                    followed, why = False, f'نموذج {link["method"]}' + (' (يغيّر البيانات)' if link['method'] == 'POST' else ' (بحث/فلترة)')
                elif is_mutating(t_name, t_route):
                    followed, why = False, 'رابط يغيّر البيانات (حذف/إلغاء/خروج)'
                self.edges.append({'from': url, 'to': target, 'text': link['text'][:80], 'zone': link['zone'],
                                   'kind': link['kind'], 'method': link['method'], 'followed': followed,
                                   'why': why, 'to_name': t_name, 'to_route': t_route})
                if followed and target not in self.pages:
                    queue.append((target, url, link['text'][:80], link['zone']))
        return self


def client_for(role, users):
    client = Client(raise_request_exception=False)
    if role != 'anon':
        client.force_login(users[role])
    return client


# ---------------------------------------------------------------- الاختبار الرئيسي

class NavData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.data = build_data()
        cls.users = cls.data['users']

    @classmethod
    def concrete_path(cls, route, name):
        """نمط → رابط حقيقي، للفحص المباشر (هل يستطيع الدور فتحه لو عرف الرابط؟)."""
        d = cls.data
        objects = {
            'auth/group': None, 'auth/user': cls.users['cashier'], 'core/auditlog': None,
            'catalog/branch': d['branches'][0], 'catalog/product': d['products'][0],
            'catalog/customer': d['customers'][0], 'inventory/stockmovement': StockMovement.objects.first(),
            'inventory/receipt': d['receipts'][0], 'inventory/transfer': d['transfers'][0],
            'inventory/stockcount': d['counts'][0], 'core/companysettings': CompanySettings.load(),
            'core/loginlock': LoginLock.objects.first(),
            'sales/sale': d['sales'][0], 'sales/payment': d['payments'][0], 'sales/salereturn': d['returns'][0],
        }
        from core.models import AuditLog
        from django.contrib.auth.models import Group
        objects['core/auditlog'] = AuditLog.objects.first()
        objects['auth/group'] = Group.objects.first()
        if name == 'admin:app_list':
            return '/dashboard/sales/'
        if route.startswith('dashboard/(?P<url>'):
            return '/dashboard/no-such-page/'
        if '(?P<old_prefix>' in route:
            return '/sales/new/'
        if name == 'admin:view_on_site':
            return f'/dashboard/r/{ContentType.objects.get_for_model(Sale).pk}/{d["sales"][0].pk}/'
        path = '/' + route
        m = re.match(r'dashboard/(\w+)/(\w+)/', route)
        if m and objects.get(f'{m.group(1)}/{m.group(2)}') is not None:
            pk = str(objects[f'{m.group(1)}/{m.group(2)}'].pk)
            path = path.replace('<path:object_id>', pk).replace('<id>', pk)
        if route.startswith('dashboard/sales/returns/'):
            return path.replace('<int:pk>', str(d['returns'][0].pk))
        return path.replace('<int:pk>', str(d['sales'][0].pk))


# ---------------------------------------------------------------- استثناءات الصفحات اليتيمة

# كل نمط لا رابط إليه في الواجهة يجب أن يكون هنا مع سببه، وإلا يفشل test_guard_no_unexplained_orphans.
# (النمط: تعبير منتظم على المسار كما في get_resolver()، أو اسم الرابط.)
FORBIDDEN_REASON = 'ممنوعة على كل الأدوار (403)'
ORPHAN_EXCEPTIONS = [
    (r'^dashboard/[a-z_]+/[a-z_]+/<path:object_id>/$',
     'تحويل توافقي من Django: admin/<model>/<id>/ → صفحة change؛ لا يُربط إليه، والصفحة نفسها مربوطة'),
    (r'^dashboard/jsi18n/$', 'ليست صفحة: ترجمات JavaScript يحمّلها المتصفح'),
    (r'^dashboard/search/$', 'ليست صفحة: نتائج البحث السريع (Ctrl+K) في unfold، جزء HTML يحمّله المتصفح'),
    (r'^dashboard/autocomplete/$', 'ليست صفحة: JSON لبحث القوائم المنسدلة في الأدمن'),
    (r'^dashboard/r/', 'ليست صفحة: view_on_site؛ لا ModelAdmin يعرض زر "عرض على الموقع" (SaleAdmin.view_on_site = False)'),
    (r'^dashboard/\(\?P<url>', 'ليست صفحة: التقاط الروابط الخاطئة داخل الأدمن (404)'),
    (r'^dashboard/sales/api/', 'ليست صفحة: JSON تستدعيه شاشة البيع (sales/static/sales/pos.js)'),
    (r'^dashboard/password_change/done/$',
     'تصلها بعد إرسال نموذج تغيير كلمة المرور (POST)، لا برابط'),
    (r'\(\?P<old_prefix>', 'ليست صفحة: تحويل 301 من الروابط القديمة /admin/ و /sales/ و /inventory/ (core/views.py)'),
    # صفحات إضافة وحذف يرفضها has_*_permission للجميع، فلا يُعرض رابطها عمدًا:
    ('admin:core_auditlog_add', f'{FORBIDDEN_REASON}: سجل التدقيق لا يُضاف يدويًا (core/admin.py)'),
    ('admin:core_auditlog_delete', f'{FORBIDDEN_REASON}: سجل التدقيق لا يُحذف (core/admin.py)'),
    ('admin:inventory_stockmovement_add', f'{FORBIDDEN_REASON}: الحركات تُولّدها المستندات فقط (inventory/admin.py)'),
    ('admin:inventory_stockmovement_delete', f'{FORBIDDEN_REASON}: الحركات لا تُحذف يدويًا (inventory/admin.py)'),
    ('admin:inventory_receipt_delete', f'{FORBIDDEN_REASON}: المستند يُلغى ولا يُحذف (DocumentAdmin)'),
    ('admin:inventory_transfer_delete', f'{FORBIDDEN_REASON}: المستند يُلغى ولا يُحذف (DocumentAdmin)'),
    ('admin:core_loginlock_add', f'{FORBIDDEN_REASON}: محاولات الدخول يسجّلها النظام (django-axes)'),
    ('admin:core_loginlock_change', 'تفاصيل محاولة الدخول للعرض فقط؛ القائمة فيها كل الأعمدة، ولا رابط إليها عمدًا'),
    ('admin:core_loginlock_history', 'سجل Django لصفحة التفاصيل، وصفحة التفاصيل نفسها بلا رابط (أعلاه)'),
    ('admin:core_loginlock_delete', 'فك القفل من القائمة بإجراء "فك القفل" (يسجّل في سجل التعديلات)، لا من صفحة الحذف'),
    ('admin:core_companysettings_add', f'{FORBIDDEN_REASON}: بيانات الشركة سجل واحد يُعدّل فقط (core/admin.py)'),
    ('admin:core_companysettings_delete', f'{FORBIDDEN_REASON}: بيانات الشركة لا تُحذف (core/admin.py)'),
    ('admin:inventory_stockcount_delete', f'{FORBIDDEN_REASON}: المستند يُلغى ولا يُحذف (DocumentAdmin)'),
    ('admin:sales_salereturn_add', f'{FORBIDDEN_REASON}: المرتجع يُنشأ من صفحة الفاتورة (زر "مرتجع")'),
    ('admin:sales_salereturn_delete', f'{FORBIDDEN_REASON}: المرتجع يُلغى ولا يُحذف (DocumentAdmin)'),
    ('admin:sales_sale_delete', f'{FORBIDDEN_REASON}: الفاتورة تُلغى ولا تُحذف (DocumentAdmin)'),
    ('admin:sales_payment_delete', f'{FORBIDDEN_REASON}: الدفعة تُلغى ولا تُحذف (PaymentAdmin)'),
    ('admin:sales_sale_add', f'{FORBIDDEN_REASON}: الفاتورة تُنشأ من شاشة البيع فقط (SaleAdmin.has_add_permission)'),
]


def orphan_exception(route):
    """سبب استثناء النمط من "اليتيمة"، أو None."""
    for pattern, reason in ORPHAN_EXCEPTIONS:
        if pattern == route['name'] or (not pattern.startswith('admin:') and re.search(pattern, route['route'])):
            return reason
    return None


# نتيجة الزحف تُحفظ هنا لا على الصنف: Django ينسخ (deepcopy) كل ما يُسند في setUpTestData لكل اختبار،
# والتقرير كبير.
_CRAWL = {}


class NavCrawlTests(NavData):
    """الزحف يجري مرة واحدة (setUpTestData) ويكتب التقارير الوصفية؛ ثم الحراس (test_guard_*) تفشل عند رابط
    ميت، أو رابط ظاهر يُرجع 403 لنفس الدور، أو صفحة يتيمة خارج ORPHAN_EXCEPTIONS."""
    maxDiff = None

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        clients = {role: client_for(role, cls.users) for role, _ in ROLES}
        before = table_counts()
        crawls = {role: Crawler(clients[role], role).run() for role, _ in ROLES}
        after = table_counts()
        changed = {k: (before[k], after[k]) for k in before if before[k] != after[k]}

        routes = list(iter_routes())
        direct = {}
        for r in routes:
            path = cls.concrete_path(r['route'], r['name'])
            for role, _ in ROLES:
                if is_mutating(r['name'], r['route']) or r['name'] == 'admin:logout':
                    direct[(r['route'], role)] = None
                    continue
                response = client_for(role, cls.users).get(path)
                direct[(r['route'], role)] = response.status_code
            r['path'] = path

        report = analyse(crawls, routes, direct)
        report['table_counts'] = {'before': before, 'after': after, 'changed': changed}
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'crawl.json').write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str),
                                        encoding='utf-8')
        (OUT / 'crawl_results.md').write_text(render_results(report), encoding='utf-8')
        (OUT / 'sitemap.html').write_text(render_sitemap(report), encoding='utf-8')
        _CRAWL['report'], _CRAWL['routes'] = report, routes

    # ------------------------------------------------------------ الجزء الوصفي

    def test_crawl(self):
        """الزحف لم يغيّر أي بيانات، وغطّى كل أنماط get_resolver()."""
        report = _CRAWL['report']
        self.assertEqual(report['table_counts']['changed'], {}, 'الزحف غيّر عدد السجلات في جداول')
        self.assertEqual(len(report['routes']), len(_CRAWL['routes']))

    # ------------------------------------------------------------ الحراس

    def dead_links(self, forbidden):
        """الروابط الظاهرة الميتة: forbidden=True لـ 403 وحدها، و False لغيرها (404، 5xx، دخول لمسجّل)."""
        found = []
        for role, _ in ROLES:
            for p in _CRAWL['report']['roles'][role]['dead']:
                if (p['status'] == 403) == forbidden:
                    found.append(f'{ROLE_LABEL[role]}: {p["url"]} → {p["status"]} {p["location"]} '
                                 f'(من {p["from"]}، نص الرابط "{p["link_text"]}")')
        return found

    def test_guard_no_dead_links(self):
        """رابط ظاهر لا يُرجع 404 ولا 5xx، ولا يحوّل مستخدمًا مسجّلًا إلى صفحة الدخول."""
        self.assertEqual(self.dead_links(forbidden=False), [], 'روابط ميتة في الواجهة')

    def test_guard_no_forbidden_links(self):
        """رابط ظاهر لدور لا يُرجع 403 لنفس الدور."""
        self.assertEqual(self.dead_links(forbidden=True), [], 'روابط ظاهرة تُرجع 403 لمن رآها')

    def test_guard_no_unexplained_orphans(self):
        """كل نمط في get_resolver() إما وصله الزاحف بالنقر، أو ظهر رابطه (ولم يُفتح لأنه يغيّر البيانات)،
        أو هو في ORPHAN_EXCEPTIONS بسبب مكتوب."""
        orphans = [r for r in _CRAWL['report']['routes'] if not r['reached_by'] and not r['linked_by']]
        unexplained = [f'{r["route"]} ({r["name"] or "بلا اسم"})' for r in orphans if orphan_exception(r) is None]
        self.assertEqual(unexplained, [], 'صفحات يتيمة بلا سبب في ORPHAN_EXCEPTIONS')

    def test_guard_forbidden_exceptions_are_really_forbidden(self):
        """استثناء "ممنوعة على كل الأدوار" صحيح فقط ما دامت الصفحة لا تُفتح حتى للـ superuser؛ وإلا فهي يتيمة فعلًا.
        GET على صفحة الحذف يعرض التأكيد فقط ولا يحذف شيئًا."""
        client = client_for('superuser', self.users)
        wrong = []
        for r in _CRAWL['report']['routes']:
            if (orphan_exception(r) or '').startswith(FORBIDDEN_REASON):
                status = client.get(r['path']).status_code
                if status == 200:
                    wrong.append(f'{r["route"]} → 200')
        self.assertEqual(wrong, [])


# ---------------------------------------------------------------- التحليل

HOME_NAMES = ('admin:index', 'sales:new', 'inventory:stock')   # الصفحات الرئيسية للأدوار (core.views)

NON_PAGE_NAMES = {'admin:jsi18n', 'admin:autocomplete', 'admin:view_on_site', 'sales:api_products',
                  'sales:api_customers', 'sales:api_add_customer', 'sales:api_prices'}


def route_kind(r):
    """تصنيف نمط لم يُفتح بالنقر، لتمييز اليتيم الحقيقي عمّا ليس صفحة أصلًا."""
    if r['name'] in NON_PAGE_NAMES:
        return 'ليس صفحة (JSON/JS يستدعيه المتصفح)'
    if r['route'].startswith('admin/(?P<url>'):
        return 'ليس صفحة (التقاط الروابط الخاطئة في الأدمن → 404)'
    if r['name'] is None and 'RedirectView' in r['view'] or (r['name'] is None and '<locals>' in r['view']):
        return 'تحويل توافقي من Django (admin/<model>/<id>/ → change)'
    if r['name'] == 'admin:login':
        return 'محجوب: نفس المسار مأخوذ بصفحة الدخول المخصّصة (config/urls.py:14)'
    if r['name'] == 'admin:password_change_done':
        return 'تصلها بعد إرسال نموذج تغيير كلمة المرور (POST)، لا برابط'
    return 'صفحة'


def is_dead(page, role):
    status = page['status']
    if status >= 500 or status in (403, 404):
        return True
    return role != 'anon' and status in (301, 302) and page['location'].startswith(LOGIN_PATH)


def analyse(crawls, routes, direct):
    report = {'roles': {}, 'routes': []}
    reached_by = defaultdict(set)
    linked_by = defaultdict(set)     # ظهر كرابط أو نموذج ولم يُفتح عمدًا (يغيّر البيانات)
    for role, crawl in crawls.items():
        for e in crawl.edges:
            if e.get('to_route') is not None:   # '' (الجذر) نمط صحيح
                linked_by[e['to_route']].add(role)
        pages = list(crawl.pages.values())
        for p in pages:
            if p['route'] is not None and p['how'] != 'بداية':
                reached_by[p['route']].add(role)
            elif p['route'] is not None and p['status'] < 400:
                reached_by[p['route']].add(role)
        out_links = defaultdict(list)
        for e in crawl.edges:
            out_links[e['from']].append(e)
        # رابط ميت = رابط ظاهر (a أو تحويل) تُرجع وجهته 404/403/500 أو دخولًا لمسجّل.
        # يُحكم عليه لكل رابط لا لكل صفحة: "/" مثلًا تُفتح أولًا كنقطة بداية، ثم يشير إليها "عرض الموقع".
        dead, seen = [], set()
        for e in crawl.edges:
            target = crawl.pages.get(e['to'])
            if e['kind'] == 'form' or target is None or not is_dead(target, role):
                continue
            source = crawl.pages[e['from']]
            key = (target['route'] or target['url'], source['route'] or source['url'], e['text'])
            if key in seen:
                continue
            seen.add(key)
            dead.append({**target, 'from': e['from'], 'link_text': e['text'], 'zones': [e['zone']]})
        # طريق مسدود = صفحة لا يوجد منها أي مسار بالنقر إلى صفحة رئيسية (اللوحة، أو شاشة البيع، أو الكميات).
        # يُحسب على رسم الروابط بين الأنماط بالعكس: ما يصل إلى الرئيسية مباشرة، ثم ما يصل إلى ذلك، وهكذا.
        page_routes = {q['url']: q['route'] for q in pages}
        graph = defaultdict(set)
        for e in crawl.edges:
            source_route = page_routes.get(e['from'])
            target = crawl.pages.get(e['to'])
            if e['kind'] == 'a' and source_route is not None and e.get('to_route') is not None and not (target and is_dead(target, role)):
                graph[source_route].add(e['to_route'])
        reaches_home = {route_of(reverse(n))[0] for n in HOME_NAMES}
        grew = True
        while grew:
            grew = False
            for source_route, targets in graph.items():
                if source_route not in reaches_home and targets & reaches_home:
                    reaches_home.add(source_route)
                    grew = True
        dead_ends = []
        for p in pages:
            if p['status'] != 200 or 'html' not in p['content_type'] or '_popup=' in p['url']:
                continue   # النوافذ المنبثقة (+ إضافة) تُغلق نفسها بعد الحفظ، فليست طريقًا مسدودًا
            targets = {t for t in graph.get(p['route'], ()) if t != p['route']}
            if p['route'] not in reaches_home:
                dead_ends.append({'url': p['url'], 'title': p['title'], 'route': p['route'],
                                  'links': len(targets), 'has_home': False})
        report['roles'][role] = {
            'pages': pages, 'edges': crawl.edges, 'dead': dead, 'dead_ends': dead_ends,
            'parent': crawl.parent,
            'skipped': [e for e in crawl.edges if not e['followed']],
        }
    for r in routes:
        report['routes'].append({
            **r,
            'reached_by': sorted(reached_by.get(r['route'], ())),
            'linked_by': sorted(linked_by.get(r['route'], ())),
            'direct': {role: direct.get((r['route'], role)) for role, _ in ROLES},
            'kind': route_kind(r),
        })
        entry = report['routes'][-1]
        if entry['kind'] == 'صفحة' and not entry['linked_by'] and all(
                v in (None, 302, 403, 404) for k, v in entry['direct'].items() if k != 'anon') and \
                not any(v == 200 for v in entry['direct'].values()):
            entry['kind'] = 'ممنوعة على كل الأدوار (403)، وغياب رابطها مقصود'
    # صفحات يفتحها الدور مباشرة (200) ولا رابط إليها في أي صفحة وصلها (الصفحات فقط، لا JSON/JS)
    for role, _ in ROLES:
        report['roles'][role]['hidden'] = [
            {'route': r['route'], 'name': r['name'], 'path': r['path']} for r in report['routes']
            if r['direct'][role] == 200 and role not in r['reached_by'] and role not in r['linked_by']
            and r['kind'] == 'صفحة']
    return report


# ---------------------------------------------------------------- المخرجات

def _md(text):
    return str(text or '').replace('|', '\\|').replace('\n', ' ')


def render_results(report):
    lines = ['# نتائج الزاحف', '',
             'مولّدة آليًا من `core/tests/test_nav_audit.py` (`NavCrawlTests.test_crawl`)، بطلبات GET حقيقية على قاعدة '
             'الاختبار. لا تعدّلها يدويًا: أعد تشغيل الاختبار.', '',
             f'نقاط البداية: {", ".join(f"`{s}`" for s in START)}. الحد: أول {PER_KEY} روابط لكل '
             f'(اسم رابط + مفاتيح query)، و{PER_NAME} كحد أعلى لكل اسم. الروابط التي تغيّر البيانات '
             '(حذف، إلغاء، خروج، نماذج POST) سُجّلت ولم تُفتح.', '']
    counts = report['table_counts']
    lines += ['## سلامة البيانات', '',
              f'عدد الجداول المفحوصة: {len(counts["before"])}. '
              + ('**لم يتغيّر عدد السجلات في أي جدول.**' if not counts['changed']
                 else f'**تغيّر:** {counts["changed"]}'), '']
    lines += ['## ملخص لكل دور', '', '| الدور | صفحات مفتوحة | روابط مسجّلة | لم تُفتح (تغيّر البيانات/نماذج) | '
              'روابط ميتة | صفحات مسدودة/بلا عودة | يفتحها مباشرة ولم يصلها بالنقر |', '|---|---|---|---|---|---|---|']
    for role, label in ROLES:
        r = report['roles'][role]
        lines.append(f'| {label} | {len(r["pages"])} | {len(r["edges"])} | {len(r["skipped"])} | '
                     f'{len(r["dead"])} | {len(r["dead_ends"])} | {len(r["hidden"])} |')
    lines += ['', '## تغطية الروابط (`get_resolver()`)', '',
              f'{len(report["routes"])} نمطًا. ✅ = وصله الدور بالنقر، · = لم يصله. '
              'العمود "مباشر" = كود الحالة عند فتح الرابط مكتوبًا يدويًا لكل دور (بنفس الترتيب)؛ '
              '"—" = رابط يغيّر البيانات لم يُطلب.', '',
              '| النمط | الاسم | ' + ' | '.join(l for _, l in ROLES) + ' | مباشر (' +
              '/'.join(l for _, l in ROLES) + ') |', '|---|---|' + '---|' * len(ROLES) + '---|']
    for r in report['routes']:
        marks = ' | '.join('✅' if role in r['reached_by'] else '·' for role, _ in ROLES)
        codes = '/'.join('—' if r['direct'][role] is None else str(r['direct'][role]) for role, _ in ROLES)
        lines.append(f'| `{_md(r["route"])}` | `{r["name"] or "—"}` | {marks} | {codes} |')
    not_opened = [r for r in report['routes'] if not r['reached_by']]
    linked = [r for r in not_opened if r['linked_by']]
    others = [r for r in not_opened if not r['linked_by']]
    lines += ['', f'### لم يُفتح بالنقر لأي دور ({len(not_opened)} = {len(linked)} مرتبط ولم يُفتح عمدًا + '
              f'{len(others)} بلا أي رابط)', '',
              f'#### روابطها موجودة في الواجهة لكنها تغيّر البيانات فلم تُفتح ({len(linked)})', '']
    for r in linked:
        who = ', '.join(ROLE_LABEL[x] for x in r['linked_by'])
        lines.append(f'- `{r["route"]}` (`{r["name"] or "—"}`) — الرابط ظاهر لـ: {who}')
    lines += ['', f'#### لا رابط إليها في أي صفحة ({len(others)})', '',
              '| النمط | الاسم | التصنيف | يفتحها مباشرة (200) |', '|---|---|---|---|']
    for r in sorted(others, key=lambda x: (x['kind'] != 'صفحة', x['kind'], x['route'])):
        ok = [ROLE_LABEL[role] for role, _ in ROLES if r['direct'][role] == 200]
        flag = '❌ ' if r['kind'] == 'صفحة' else ''
        lines.append(f'| `{_md(r["route"])}` | `{r["name"] or "—"}` | {flag}{r["kind"]} | {", ".join(ok) or "—"} |')
    for role, label in ROLES:
        r = report['roles'][role]
        groups = defaultdict(list)
        for p in r['dead']:
            groups[(p['route'] or p['url'].split('?')[0], p['status'], p['location'].split('?')[0],
                    ', '.join(p['zones']))].append(p)
        lines += ['', f'## {label}', '',
                  f'### الروابط الميتة ({len(r["dead"])} رابطًا، {len(groups)} نوعًا)', '']
        if groups:
            lines += ['| الوجهة | الحالة | المكان في الصفحة | نصوص الروابط | عدد الصفحات المصدر | مثال لصفحة مصدر |',
                      '|---|---|---|---|---|---|']
            for (target, status, location, zone), items in groups.items():
                texts = sorted({p['link_text'] for p in items})
                shown = '، '.join(texts[:4]) + (f' (+{len(texts) - 4})' if len(texts) > 4 else '')
                code = f'{status}→{location}' if location else str(status)
                lines.append(f'| `{_md(target)}` | {code} | {zone} | {_md(shown)} | '
                             f'{len({p["from"] for p in items})} | `{_md(items[0]["from"])}` |')
        else:
            lines.append('لا شيء.')
        lines += ['', f'### صفحات مسدودة أو بلا طريق للعودة ({len(r["dead_ends"])})', '',
                  '"روابط" = عدد الصفحات المختلفة التي تربط إليها. مسدودة = لا مسار منها بالنقر إلى لوحة الإدارة أو شاشة البيع أو الكميات المتوفرة.', '']
        if r['dead_ends']:
            lines += ['| الصفحة | العنوان | روابط | عودة |', '|---|---|---|---|']
            for p in r['dead_ends']:
                lines.append(f'| `{_md(p["url"])}` | {_md(p["title"])} | {p["links"]} | ❌ |')
        else:
            lines.append('لا شيء.')
        lines += ['', f'### يفتحها مباشرة (200) ولا يصلها بالنقر ({len(r["hidden"])})', '']
        lines += [f'- `{h["path"]}` (`{h["name"] or "—"}`)' for h in r['hidden']] or ['لا شيء.']
        lines += ['', f'### كل الصفحات ({len(r["pages"])})', '',
                  '| # | الرابط | الحالة | التحويل إلى | `<title>` | `<h1>` | جاء من | نص الرابط |',
                  '|---|---|---|---|---|---|---|---|']
        for i, p in enumerate(r['pages'], 1):
            flag = '🔴 ' if is_dead(p, role) and p['from'] else ''
            lines.append(f'| {i} | `{_md(p["url"])}` | {flag}{p["status"]} | {_md(p["location"])} | '
                         f'{_md(p["title"])} | {_md(p["h1"])} | `{_md(p["from"] or "—")}` | {_md(p["link_text"])} |')
        lines += ['', f'#### روابط سُجّلت ولم تُفتح ({len(r["skipped"])})', '',
                  '| من | إلى | النص | السبب |', '|---|---|---|---|']
        seen = set()
        for e in r['skipped']:
            key = (e.get('to_name') or e['to'], e['why'])
            if key in seen:
                continue
            seen.add(key)
            lines.append(f'| `{_md(e["from"])}` | `{_md(e["to"])}` | {_md(e["text"])} | {e["why"]} |')
    return '\n'.join(lines) + '\n'


PAGE_NAMES = {   # عناوين عربية للصفحات التي لم يفتحها الزاحف (فلا <title> لها)
    'sales:detail': 'صفحة الفاتورة', 'sales:print_a4': 'طباعة الفاتورة A4',
    'sales:print_receipt': 'طباعة إيصال 80mm', 'sales:new_return': 'مرتجع من فاتورة',
    'sales:print_return_a4': 'طباعة المرتجع A4', 'sales:print_return_receipt': 'إيصال المرتجع 80mm', 'admin:password_change_done': 'تم تغيير كلمة المرور',
}


def _pretty_route(route, name):
    if name == 'admin:app_list':
        return 'admin/<app>/'
    return route or ''


def _node_label(route, name, title):
    text = title or PAGE_NAMES.get(name) or name or route or '?'
    text = text.replace(' | عبر المحيط للأخشاب', '').replace(' — عبر المحيط للأخشاب', '')
    # ‹› قبل الـ escape: Mermaid يفكّ &lt; ثم يعامل <path:object_id> كوسم HTML فيحذفه
    safe = lambda s: html.escape(str(s).replace('<', '‹').replace('>', '›')).replace('"', '#quot;')  # noqa: E731
    return f'{safe(text)}<br/><small>/{safe(_pretty_route(route, name))}</small>'


def render_sitemap(report):
    sections, toc = [], []
    for role, label in ROLES:
        r = report['roles'][role]
        pages = {p['url']: p for p in r['pages']}
        dead_routes = {p['route'] or p['url'] for p in r['dead']}
        dead_end_routes = {d['route'] for d in r['dead_ends']}
        nodes, edges, ids = {}, set(), {}

        def node_id(key):
            if key not in ids:
                ids[key] = f'n{len(ids)}'
            return ids[key]

        for p in r['pages']:
            key = p['route'] or p['url']
            if key not in nodes:
                cls = 'dead' if key in dead_routes else 'deadend' if key in dead_end_routes else 'ok'
                if p['status'] in (301, 302):
                    cls = 'redirect'
                if key in dead_routes:
                    cls = 'dead'
                fallback = {404: 'غير موجودة (404)', 403: 'ممنوعة (403)'}.get(p['status'], str(p['status']))
                if p['status'] == 200 and 'html' not in p['content_type']:
                    fallback = f'{p["link_text"]} (ملف {p["content_type"]})'
                nodes[key] = (_node_label(p['route'], p['name'], p['title'] or fallback), cls)
            parent = r['parent'].get(p['url'])
            if parent and parent in pages:
                pk = pages[parent]['route'] or parent
                if pk != key:
                    edges.add((pk, key))
        for h in r['hidden']:
            if h['route'] not in nodes:
                nodes[h['route']] = (_node_label(h['route'], h['name'], h['name']), 'orphan')
        lines = ['flowchart RL']
        for key, (text, cls) in nodes.items():
            lines.append(f'  {node_id(key)}["{text}"]:::{cls}')
        for a, b in sorted(edges):
            lines.append(f'  {node_id(a)} --> {node_id(b)}')
        lines += ['  classDef ok fill:#e8f5e9,stroke:#2e7d32,color:#1b1b1b',
                  '  classDef redirect fill:#e3f2fd,stroke:#1565c0,color:#1b1b1b',
                  '  classDef dead fill:#ffebee,stroke:#c62828,stroke-width:2px,color:#1b1b1b',
                  '  classDef deadend fill:#fff3e0,stroke:#ef6c00,color:#1b1b1b',
                  '  classDef orphan fill:#eeeeee,stroke:#757575,stroke-dasharray:5 5,color:#1b1b1b']
        anchor = f'role-{role}'
        toc.append(f'<a href="#{anchor}">{label}</a>')
        sections.append(
            f'<section id="{anchor}"><h2>{label}</h2>'
            f'<p class="meta">{len(r["pages"])} صفحة مفتوحة · {len(r["dead"])} رابط ميت · '
            f'{len(r["dead_ends"])} صفحة مسدودة أو بلا عودة · {len(r["hidden"])} صفحة يفتحها ولا يصلها بالنقر</p>'
            f'<div class="chart"><pre class="mermaid">{chr(10).join(lines)}</pre></div></section>')
    return f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>خريطة الموقع لكل دور — عبر المحيط للأخشاب</title>
<style>
  body {{ font-family: system-ui, "Segoe UI", Tahoma, sans-serif; margin: 0; background: #fafafa; color: #1b1b1b; }}
  header {{ background: #fff; border-bottom: 1px solid #ddd; padding: 12px 20px; z-index: 2; }}
  header h1 {{ margin: 0 0 6px; font-size: 1.3rem; }}
  nav a {{ margin-left: 14px; color: #0b5c6b; font-weight: 600; text-decoration: none; }}
  .legend span {{ display: inline-block; padding: 2px 10px; margin: 4px 0 0 8px; border-radius: 4px; font-size: .85rem; }}
  section {{ padding: 16px 20px 32px; border-bottom: 1px solid #e5e5e5; }}
  section h2 {{ margin: 0 0 4px; }}
  .meta {{ color: #555; margin: 0 0 12px; }}
  .chart {{ overflow: auto; background: #fff; border: 1px solid #e5e5e5; border-radius: 6px; padding: 12px; }}
  .mermaid {{ direction: ltr; }}
</style>
</head>
<body>
<header>
  <h1>خريطة الموقع كما يصلها كل دور بالنقر</h1>
  <nav>{" ".join(toc)}</nav>
  <div class="legend">
    <span style="background:#e8f5e9;border:1px solid #2e7d32">صفحة تعمل</span>
    <span style="background:#e3f2fd;border:1px solid #1565c0">تحويل</span>
    <span style="background:#ffebee;border:2px solid #c62828">ميتة (404/403/500/دخول لمسجّل)</span>
    <span style="background:#fff3e0;border:1px solid #ef6c00">مسدودة أو بلا طريق للعودة</span>
    <span style="background:#eee;border:1px dashed #757575">يتيمة: يفتحها الدور مباشرة ولا رابط إليها</span>
  </div>
  <p class="meta">العقدة = صفحة (عنوانها ونمط رابطها). السهم = الصفحة التي وصلها الزاحف منها أول مرة (شجرة)،
  من الأب إلى الابن. الصفحات المتكررة (فاتورتان، فلاتر القوائم) مجمّعة في عقدة واحدة لكل نمط.
  مولّدة آليًا من core/tests/test_nav_audit.py.</p>
</header>
{"".join(sections)}
<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
  mermaid.initialize({{ startOnLoad: true, securityLevel: 'loose', flowchart: {{ htmlLabels: true, useMaxWidth: false }},
                        maxTextSize: 200000, maxEdges: 2000 }});
</script>
</body>
</html>
'''


# ---------------------------------------------------------------- وجهات التحويل بعد العمليات

class NavFlowTests(NavData):
    """كل تدفق هنا يغيّر بيانات قاعدة الاختبار عمدًا؛ لذلك هو منفصل عن الزاحف."""

    def flow(self, rows, title, response, expected=None, note=''):
        location = response.get('Location', '')
        rows.append({'flow': title, 'status': response.status_code, 'location': location,
                     'expected': expected or '', 'note': note})
        return location

    def test_redirect_flows(self):
        rows = []
        today = timezone.localdate().isoformat()
        b1 = self.data['branches'][0]
        product = self.data['products'][0]
        customer = self.data['customers'][1]

        # 1) حفظ فاتورة من شاشة البيع
        cashier = client_for('cashier', self.users)
        response = cashier.post(reverse('sales:new'), {
            'form_token': str(uuid.uuid4()), 'branch': b1.pk, 'kind': 'cash', 'customer': '', 'date': today,
            'discount': '0', 'paid_at_sale': '0', 'item_product': [product.pk], 'item_qty': ['1'],
            'item_price': ['12.5'], 'item_price_edited': ['0']})
        location = self.flow(rows, 'حفظ فاتورة من شاشة البيع (كاشير)', response, 'صفحة الفاتورة /dashboard/sales/<pk>/')
        detail = cashier.get(location)
        parser = PageParser()
        parser.feed(detail.content.decode())
        rows.append({'flow': '↳ روابط صفحة الفاتورة بعد الحفظ', 'status': detail.status_code, 'location': '',
                     'expected': '', 'note': '؛ '.join(f'{l["text"]} → {l["href"]}' for l in parser.links)})

        # 2) الإلغاء من الأدمن
        su = client_for('superuser', self.users)
        sale = self.data['sales'][0]
        response = su.post(reverse('admin:sales_sale_cancel', args=[sale.pk]), {'reason': 'اختبار التنقّل'})
        self.flow(rows, 'تأكيد إلغاء فاتورة (superuser)', response, 'صفحة الفاتورة في الأدمن')

        # 3) إضافة دفعة من الأدمن
        response = su.post(reverse('admin:sales_payment_add'), {
            'customer': customer.pk, 'branch': b1.pk, 'date': today, 'amount': '15', 'method': 'cash',
            'note': '', '_save': 'حفظ'})
        self.flow(rows, 'حفظ دفعة جديدة من الأدمن (زر "حفظ")', response, '؟',
                  'PaymentAdmin لا يغيّر response_add، فيطبّق Django الافتراضي')
        payment = Payment.objects.latest('id')
        response = su.post(reverse('admin:sales_payment_change', args=[payment.pk]), {
            'customer': customer.pk, 'branch': b1.pk, 'date': today, 'amount': '16', 'method': 'cash',
            'note': '', '_save': 'حفظ'})
        self.flow(rows, 'حفظ تعديل دفعة (زر "حفظ")', response, '؟')

        # 4) إضافة فاتورة من الأدمن
        response = su.post(reverse('admin:sales_sale_add'), {
            'branch': b1.pk, 'kind': 'cash', 'customer': '', 'date': today, 'discount': '0', 'paid_at_sale': '0',
            'note': '', 'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': product.pk, 'items-0-qty': '1',
            'items-0-unit_price': '12.5', '_save': 'حفظ'})
        self.flow(rows, 'حفظ فاتورة جديدة من الأدمن (زر "حفظ")', response, 'DocumentAdmin.response_add: صفحة الفاتورة')

        # 5) الدخول
        anon = Client()
        response = anon.get(reverse('sales:new'))
        self.flow(rows, 'زائر يفتح شاشة البيع', response, 'صفحة الدخول مع ?next=')
        pos_url = reverse('sales:new')
        response = anon.post(f'{LOGIN_PATH}?next={pos_url}', {
            'username': 'n_cashier', 'password': 'x', 'next': pos_url})
        self.flow(rows, f'دخول كاشير مع next={pos_url}', response, pos_url)
        response = Client().post(LOGIN_PATH, {'username': 'n_cashier', 'password': 'x'})
        self.flow(rows, 'دخول كاشير بلا next', response, '؟ (الكاشير عمله في شاشة البيع)')
        response = Client().post(LOGIN_PATH, {'username': 'n_keeper', 'password': 'x'})
        self.flow(rows, 'دخول أمين مخزن بلا next', response, '؟')
        response = Client().post(LOGIN_PATH + '?next=https://evil.example/', {
            'username': 'n_cashier', 'password': 'x', 'next': 'https://evil.example/'})
        self.flow(rows, 'دخول مع next خارجي', response, 'يُتجاهل next')

        # 6) الخروج
        response = cashier.post(reverse('admin:logout'))
        parser = PageParser()
        parser.feed(response.content.decode())
        self.flow(rows, 'خروج من شاشة البيع (قائمة المستخدم في رأس اللوحة)', response, '؟',
                  f'العنوان: {" ".join(parser.title.split())} — الروابط: '
                  + '؛ '.join(f'{l["text"]} → {l["href"]}' for l in parser.links))

        # 7) رقم الفاتورة في القائمة: إلى أين؟
        for role in ('cashier', 'manager'):
            client = client_for(role, self.users)
            page = client.get(reverse('admin:sales_sale_changelist'))
            parser = PageParser()
            parser.feed(page.content.decode())
            first = next(l for l in parser.links if re.search(r'/dashboard/sales/sale/\d+/change/', l['href']))
            target = client.get(first['href'])
            p2 = PageParser()
            p2.feed(target.content.decode())
            rows.append({'flow': f'رقم الفاتورة في القائمة ({ROLE_LABEL[role]})', 'status': target.status_code,
                         'location': first['href'], 'expected': 'عرض الفاتورة',
                         'note': f'h1: {" ".join(p2.h1.split())} — زر حفظ: {"نعم" if "name=\"_save\"" in target.content.decode() else "لا"}'})

        # 8) "عرض الموقع"
        page = su.get(reverse('admin:index'))
        parser = PageParser()
        parser.feed(page.content.decode())
        site = [l for l in parser.links if l['zone'] == 'رأس الأدمن']
        rows.append({'flow': 'روابط رأس الأدمن', 'status': page.status_code, 'location': '', 'expected': '',
                     'note': '؛ '.join(f'{l["text"]} → {l["href"]}' for l in site)
                             + '؛ ' + '؛ '.join(f'[form {f["method"]}] {f["text"]} → {f["href"]}' for f in parser.forms)})
        response = su.get('/')
        self.flow(rows, '"عرض الموقع" → /', response, 'صفحة موجودة')

        OUT.mkdir(parents=True, exist_ok=True)
        lines = ['# وجهات التحويل بعد العمليات', '',
                 'مولّدة آليًا من `NavFlowTests.test_redirect_flows` على قاعدة الاختبار (تغيّر بياناتها عمدًا).', '',
                 '| العملية | الحالة | الوجهة | المتوقَّع منطقيًا | ملاحظة |', '|---|---|---|---|---|']
        for r in rows:
            lines.append(f'| {_md(r["flow"])} | {r["status"]} | `{_md(r["location"])}` | {_md(r["expected"])} | '
                         f'{_md(r["note"])} |')
        (OUT / 'redirect_flows.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        (OUT / 'redirect_flows.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')


# ---------------------------------------------------------------- لقطات الشاشة

from django.contrib.staticfiles.testing import StaticLiveServerTestCase  # noqa: E402


class NavScreenshotTests(StaticLiveServerTestCase):
    PAGES = [('root', '/'), ('admin', '/dashboard/'), ('sales_list', '/dashboard/sales/sale/'), ('pos', '/dashboard/sales/new/')]

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            cls.playwright = None
            super().setUpClass()
            return
        os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')   # Playwright sync يشغّل event loop
        super().setUpClass()
        cls.playwright = sync_playwright().start()
        cls.browser = None
        for channel in ('msedge', 'chrome', None):
            try:
                cls.browser = cls.playwright.chromium.launch(channel=channel) if channel else \
                    cls.playwright.chromium.launch()
                break
            except Exception:   # noqa: BLE001 — نجرّب المتصفح التالي
                continue

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, 'browser', None):
            cls.browser.close()
        if getattr(cls, 'playwright', None):
            cls.playwright.stop()
        super().tearDownClass()

    def test_screens(self):
        if not self.playwright or not self.browser:
            self.skipTest('Playwright أو المتصفح غير متوفّر')
        users = build_data()['users']
        folder = OUT / 'screens'
        folder.mkdir(parents=True, exist_ok=True)
        host = urlsplit(self.live_server_url).hostname
        for role, _ in ROLES:
            context = self.browser.new_context(viewport={'width': 1366, 'height': 900}, locale='ar')
            if role != 'anon':
                client = Client()
                client.force_login(users[role])
                context.add_cookies([{'name': settings.SESSION_COOKIE_NAME,
                                      'value': client.cookies[settings.SESSION_COOKIE_NAME].value,
                                      'domain': host, 'path': '/'}])
            page = context.new_page()
            for slug, path in self.PAGES:
                page.goto(self.live_server_url + path)
                page.wait_for_load_state('networkidle')
                page.screenshot(path=str(folder / f'{role}_{slug}.png'), full_page=True)
            context.close()
