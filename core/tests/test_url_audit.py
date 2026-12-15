"""تدقيق الروابط والصلاحيات (التقارير في settings.TEST_REPORTS_DIR/audit/؛ نسخة ثابتة في docs/audit/).

التشغيل:  python manage.py test core.tests.test_url_audit -v 2

ثلاث مجموعات:
  UrlMatrixTests     كل رابط في get_resolver() × سبعة حسابات بطلب GET حقيقي. يكتب النتائج في
                     <TEST_REPORTS_DIR>/audit/permission_matrix.md و .json و url_inventory.json.
                     يفشل إن ظهر 500 أو 200 لحساب لا يملك الصلاحية.
  AuditGuardTests    حمايات موجودة اليوم ويجب أن تبقى (GET لا يغيّر شيئًا، CSRF، صلاحية الإلغاء، الروابط الميتة...).
  AuditFindingTests  كل اختبار هنا يصف السلوك الآمن المطلوب، ويفشل ما دامت المشكلة موجودة.
                     فشله الآن هو الإثبات، ونجاحه بعد الإصلاح هو التحقق.
"""
import inspect
import json
import re
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.test import Client, TestCase
from django.urls import URLResolver, get_resolver, reverse
from django.urls.exceptions import NoReverseMatch
from django.utils import timezone

from catalog.models import Branch, Customer, Product, ProductUnit, Unit
from core.models import CompanySettings, LoginLock
from inventory.models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from inventory.services import add_opening_stock, post_receipt, post_transfer
from sales.models import Payment, Sale, SaleItem
from sales.services import post_sale

AUDIT_DIR = Path(settings.TEST_REPORTS_DIR) / 'audit'
LOGIN_PATH = '/dashboard/login/'

# الحسابات السبعة بالترتيب الذي تظهر به في المصفوفة
ACCOUNTS = [
    ('anon', 'زائر'),
    ('regular', 'مستخدم عادي'),
    ('staff', 'staff بلا صلاحيات'),
    ('cashier', 'كاشير'),
    ('keeper', 'أمين مخزن'),
    ('inactive', 'معطّل (كل الصلاحيات)'),
    ('superuser', 'superuser'),
]

# صلاحيات الكاشير = وسائط pos_permission في sales/views.py (الأسطر 99، 117، 132، 147، 255، 368، 392، 397)
CASHIER_PERMS = ('sales.add_sale', 'sales.view_sale', 'catalog.add_customer')

# صلاحيات روابط sales/ و inventory/ كما في الكود
MANUAL_PERMS = {
    'sales:new': ('sales.add_sale',),
    'sales:detail': ('sales.view_sale',),
    'sales:print_a4': ('sales.view_sale',),
    'sales:print_receipt': ('sales.view_sale',),
    'sales:new_return': ('sales.view_sale', 'sales.add_salereturn'),
    'sales:print_return_a4': ('sales.view_salereturn',),
    'sales:print_return_receipt': ('sales.view_salereturn',),
    'sales:api_products': ('sales.add_sale',),
    'sales:api_customers': ('sales.add_sale',),
    'sales:api_add_customer': ('sales.add_sale', 'catalog.add_customer'),
    'sales:api_prices': ('sales.add_sale',),
    'inventory:stock': ('inventory.view_stockmovement',),
    'inventory:stock_print': ('inventory.view_stockmovement', 'inventory.export_stock_report'),
    'inventory:stock_export': ('inventory.view_stockmovement', 'inventory.export_stock_report'),
}
STAFF_ONLY_MANUAL = {'inventory:stock', 'inventory:stock_print', 'inventory:stock_export'}

# عمليات لا يجب أن يصل إليها أحد، ولا حتى superuser (سياسة المشروع: سجلات مالية/تدقيق لا تُحذف ولا تُضاف يدويًا)
NEVER = {
    'core_auditlog_add', 'core_auditlog_delete',
    'core_companysettings_add', 'core_companysettings_delete',
    'core_loginlock_add',   # المحاولات يسجّلها django-axes   # سجل واحد يُعدّل فقط
    'inventory_stockmovement_add', 'inventory_stockmovement_delete',
    'inventory_receipt_delete', 'inventory_transfer_delete',
    'sales_sale_delete', 'sales_payment_delete',
    'sales_salereturn_add', 'sales_salereturn_delete',   # المرتجع من صفحة الفاتورة، ويُلغى ولا يُحذف
    'sales_sale_add',   # الفاتورة تُنشأ من شاشة البيع فقط (docs/FIXES.md البند 5)
}

QUERY = {
    'admin:autocomplete': '?app_label=sales&model_name=sale&field_name=customer&term=',
    'sales:api_products': '?q=خشب',
    'sales:api_customers': '?q=أبو',
}


def perms(*names):
    result = []
    for full in names:
        app, codename = full.split('.')
        result.append(Permission.objects.get(content_type__app_label=app, codename=codename))
    return result


# ---------------------------------------------------------------- الجرد

def _source(callback):
    """الملف والسطر للـ view الأصلي بعد فك الـ decorators."""
    func = inspect.unwrap(callback)
    func = getattr(func, '__func__', func)
    try:
        path = Path(inspect.getsourcefile(func)).resolve()
        line = inspect.getsourcelines(func)[1]
    except (TypeError, OSError):
        return '', 0
    try:
        path = path.relative_to(Path(settings.BASE_DIR).resolve()).as_posix()
    except ValueError:
        path = 'django/' + path.as_posix().split('/django/', 1)[-1]
    return path, line


def iter_urls(patterns=None, prefix='', namespace=None):
    """مثل route:list في لارافيل: كل رابط بنمطه الكامل واسمه مع الـ namespace."""
    if patterns is None:
        patterns = get_resolver().url_patterns
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            ns = namespace
            if pattern.namespace:
                ns = f'{namespace}:{pattern.namespace}' if namespace else pattern.namespace
            yield from iter_urls(pattern.url_patterns, prefix + str(pattern.pattern), ns)
            continue
        callback = pattern.callback
        name = f'{namespace}:{pattern.name}' if namespace and pattern.name else pattern.name
        view = f'{callback.__module__}.{getattr(callback, "__qualname__", callback)}'
        route = prefix + str(pattern.pattern)
        if (route == '' or route.startswith(('dashboard/sales/', 'dashboard/inventory/'))
                or view in ('inventory.views.admin_login', 'core.views.legacy_redirect')):
            kind = 'يدوي'
        elif name and name.endswith('_cancel'):
            kind = 'إضافي داخل الأدمن (get_urls)'
        else:
            kind = 'مولّد من الأدمن'
        file, line = _source(callback)
        yield {'route': route, 'name': name, 'view': view, 'kind': kind, 'file': file, 'line': line}


def _admin_model_action(name):
    """'admin:sales_sale_change' → ('sales', 'sale', 'change')، أو None."""
    if not name or not name.startswith('admin:'):
        return None
    short = name.split(':', 1)[1]
    for model_admin in admin.site._registry.values():
        opts = model_admin.opts
        head = f'{opts.app_label}_{opts.model_name}_'
        if short.startswith(head):
            return opts.app_label, opts.model_name, short[len(head):]
    return None


# ---------------------------------------------------------------- بيانات الاختبار

class AuditData(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        today = timezone.localdate()
        cls.b1 = Branch.objects.create(name='فرع أول')
        cls.b2 = Branch.objects.create(name='فرع ثانٍ')
        cls.unit = Unit.objects.get(name='لوح')
        cls.product = Product.objects.create(name='خشب زان', stock_unit=cls.unit,
                                            default_price=Decimal('10'))
        cls.product_unit = ProductUnit.objects.create(
            product=cls.product, unit=Unit.objects.get(name='متر طولي'),
            per_stock_unit=Decimal('2'))
        cls.customer = Customer.objects.create(name='أبو سالم', phone='0790000001')
        add_opening_stock(cls.b1, cls.product, Decimal('100'), today)
        add_opening_stock(cls.b2, cls.product, Decimal('100'), today)

        cls.users = {}
        cls.users['regular'] = User.objects.create_user('a_regular', password='x')
        cls.users['staff'] = User.objects.create_user('a_staff', password='x', is_staff=True)
        cashier = User.objects.create_user('a_cashier', password='x', is_staff=True)
        cashier.user_permissions.set(perms(*CASHIER_PERMS))
        cls.users['cashier'] = cashier
        keeper = User.objects.create_user('a_keeper', password='x', is_staff=True)
        keeper.user_permissions.set(Permission.objects.filter(content_type__app_label='inventory'))
        cls.users['keeper'] = keeper
        inactive = User.objects.create_user('a_inactive', password='x', is_staff=True, is_superuser=True,
                                            is_active=False)
        inactive.user_permissions.set(Permission.objects.all())
        cls.users['inactive'] = inactive
        cls.users['superuser'] = User.objects.create_superuser('a_super', 'a@example.com', 'x')
        cls.view_only = User.objects.create_user('a_view_sale', password='x', is_staff=True)
        cls.view_only.user_permissions.set(perms('sales.view_sale'))

        su = cls.users['superuser']
        cls.sale1 = cls._sale(cls.b1, su, today)
        cls.sale2 = cls._sale(cls.b2, su, today)
        cls.receipt = Receipt.objects.create(branch=cls.b1, date=today, created_by=su)
        ReceiptItem.objects.create(receipt=cls.receipt, product=cls.product, qty=Decimal('5'))
        post_receipt(cls.receipt)
        cls.transfer = Transfer.objects.create(from_branch=cls.b1, to_branch=cls.b2, date=today, created_by=su)
        TransferItem.objects.create(transfer=cls.transfer, product=cls.product, qty=Decimal('2'))
        post_transfer(cls.transfer)
        from inventory.models import StockCount, StockCountItem
        from inventory.services import post_stock_count
        cls.stockcount = StockCount.objects.create(branch=cls.b1, date=today, created_by=su)
        StockCountItem.objects.create(count=cls.stockcount, product=cls.product, counted_qty=Decimal('100'))
        post_stock_count(cls.stockcount)
        from sales.services import create_sale_return
        returned_sale = cls._sale(cls.b1, su, today)   # فاتورة مستقلة: فاتورة لها مرتجع نشط لا تُلغى
        cls.salereturn = create_sale_return(returned_sale, {returned_sale.items.get().pk: Decimal('1')}, su,
                                            today, 'تجربة')
        cls.payment = Payment.objects.create(customer=cls.customer, branch=cls.b1, date=today,
                                             amount=Decimal('5'), created_by=su)
        from core.models import AuditLog
        from core import audit
        audit.record(su, AuditLog.Action.CREATE, cls.sale1, {})
        cls.auditlog = AuditLog.objects.first()
        cls.movement = StockMovement.objects.first()
        cls.loginlock = LoginLock.objects.create(username='locked.user', ip_address='10.0.0.9', user_agent='test', http_accept='', path_info='/dashboard/login/', get_data='', post_data='', failures_since_start=5)
        from django.contrib.auth.models import Group
        cls.group = Group.objects.get(name='warehouse_viewer')

    @staticmethod
    def _sale(branch, user, date):
        sale = Sale.objects.create(branch=branch, kind=Sale.Kind.CASH, date=date, created_by=user)
        SaleItem.objects.create(sale=sale, product=Product.objects.first(), qty=Decimal('1'),
                                unit_price=Decimal('10'))
        post_sale(sale)
        sale.refresh_from_db()
        return sale

    # ------------------------------------------------------------ أدوات

    def client_for(self, key, **kwargs):
        client = Client(raise_request_exception=False, **kwargs)
        if key != 'anon':
            client.force_login(self.users[key] if key in self.users else key)
        return client

    def object_for(self, app_label, model_name):
        return {
            ('auth', 'group'): self.group,
            ('auth', 'user'): self.users['superuser'],
            ('core', 'auditlog'): self.auditlog,
            ('core', 'companysettings'): CompanySettings.load(),
            ('core', 'loginlock'): self.loginlock,
            ('catalog', 'branch'): self.b1,
            ('catalog', 'unit'): self.unit,
            ('catalog', 'productunit'): self.product_unit,
            ('catalog', 'product'): self.product,
            ('catalog', 'customer'): self.customer,
            ('inventory', 'stockmovement'): self.movement,
            ('inventory', 'receipt'): self.receipt,
            ('inventory', 'transfer'): self.transfer,
            ('inventory', 'stockcount'): self.stockcount,
            ('sales', 'sale'): self.sale1,
            ('sales', 'payment'): self.payment,
            ('sales', 'salereturn'): self.salereturn,
        }[(app_label, model_name)]

    def concrete_path(self, entry):
        """نمط الرابط → رابط حقيقي بمعرّفات موجودة."""
        route, name = entry['route'], entry['name']
        if name == 'admin:app_list':
            return '/dashboard/sales/'
        if entry['view'].endswith('catch_all_view'):
            return '/dashboard/no-such-page/'
        if entry['view'].endswith('legacy_redirect'):
            return '/sales/new/'
        if name == 'admin:view_on_site':
            ct = ContentType.objects.get_for_model(Sale)
            return f'/dashboard/r/{ct.pk}/{self.sale1.pk}/'
        path = '/' + route
        match = re.match(r'dashboard/(\w+)/(\w+)/', route)
        if match and (match.group(1), match.group(2)) != ('r', '<path:content_type_id>'):
            try:
                obj = self.object_for(match.group(1), match.group(2))
            except KeyError:
                obj = None
            if obj is not None:
                path = path.replace('<path:object_id>', str(obj.pk)).replace('<id>', str(obj.pk))
        if route.startswith('dashboard/sales/returns/'):
            path = path.replace('<int:pk>', str(self.salereturn.pk))
        path = path.replace('<int:pk>', str(self.sale1.pk))
        return path + QUERY.get(name, '')

    def should_allow(self, key, entry):
        """هل يجب أن يفتح هذا الحساب الرابط؟ True / False / None (رابط عام أو لا ينطبق)."""
        name, view = entry['name'], entry['view']
        public = (name in (None, 'admin:login', 'admin:jsi18n', 'admin:view_on_site', 'admin:logout')
                  or view.endswith('admin_login'))
        if public:
            return None
        if key == 'anon':
            return False
        user = self.users[key]
        user = get_user_model().objects.get(pk=user.pk)   # بلا كاش صلاحيات
        if not user.is_active:
            return False
        has = lambda *p: all(user.has_perm(x) for x in p)   # noqa: E731
        if name in MANUAL_PERMS:
            ok = has(*MANUAL_PERMS[name])
            return ok and (user.is_staff or name not in STAFF_ONLY_MANUAL)
        if not user.is_staff:
            return False
        if name in ('admin:index', 'admin:password_change', 'admin:password_change_done'):
            return True
        if name == 'admin:autocomplete':
            return has('catalog.view_customer')
        if name == 'admin:app_list':
            return user.has_module_perms('sales')
        parsed = _admin_model_action(name)
        if parsed is None:
            return None
        app, model, action = parsed
        if f'{app}_{model}_{action}' in NEVER:
            return False
        if f'{app}_{model}_{action}' == 'catalog_customer_delete':
            from catalog.admin import CustomerAdmin   # زبون له أثر مالي لا يُحذف (docs/FIXES.md البند 11)
            if CustomerAdmin.delete_blockers(self.object_for('catalog', 'customer')):
                return False
        if action in ('changelist', 'change', 'history'):
            return has(f'{app}.view_{model}') or has(f'{app}.change_{model}')
        if action == 'password_change':
            return has('auth.change_user')
        return has(f'{app}.{action}_{model}')

    @staticmethod
    def describe(response):
        status = response.status_code
        if status in (301, 302):
            location = response['Location']
            if location.startswith(LOGIN_PATH):
                return f'{status}→login'
            return f'{status}→{location.split("?")[0]}'
        return str(status)


# ---------------------------------------------------------------- المصفوفة

class UrlMatrixTests(AuditData):
    maxDiff = None

    def test_matrix(self):
        entries = list(iter_urls())
        resolver_count = sum(1 for _ in iter_urls())
        self.assertEqual(len(entries), resolver_count)

        rows, problems = [], []
        # الروابط التي تقبل POST فقط تُطلب مرة ثانية بـ POST فارغ (لا يغيّر شيئًا: النموذج غير صالح)،
        # حتى تُختبر صلاحيتها فعلًا لا قاعدة الطريقة (405) فقط.
        post_only = {'sales:api_add_customer', 'admin:logout'}
        requests = [(entry, 'GET') for entry in entries]
        requests += [(entry, 'POST') for entry in entries if entry['name'] in post_only]
        for entry, method in requests:
            path = self.concrete_path(entry)
            cells = {}
            for key, _ in ACCOUNTS:
                client = self.client_for(key)
                response = client.get(path) if method == 'GET' else client.post(path, {})
                text = self.describe(response)
                allow = self.should_allow(key, entry)
                flag = ''
                # 405 قاعدة طريقة لا صلاحية، فلا تُعلَّم
                denied = response.status_code in (401, 403, 404) or text.endswith('→login')
                if response.status_code >= 500:
                    flag = 'red'
                elif allow is False and response.status_code in (200, 201):
                    flag = 'red'
                elif allow is True and denied:
                    flag = 'yellow'
                cells[key] = {'status': response.status_code, 'text': text, 'expected_allow': allow,
                              'flag': flag}
                if flag == 'red':
                    problems.append(f'{key} {method} {path} → {text}')
            rows.append({**entry, 'path': path, 'method': method, 'cells': cells})
        self.assertEqual(sum(1 for r in rows if r['method'] == 'GET'), resolver_count)

        AUDIT_DIR.mkdir(parents=True, exist_ok=True)
        (AUDIT_DIR / 'url_inventory.json').write_text(
            json.dumps(entries, ensure_ascii=False, indent=1), encoding='utf-8')
        (AUDIT_DIR / 'permission_matrix.json').write_text(
            json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
        (AUDIT_DIR / 'permission_matrix.md').write_text(self.render_matrix(rows), encoding='utf-8')

        self.assertEqual(problems, [], 'روابط فتحت لمن لا يملك الصلاحية، أو أرجعت 500')

    @staticmethod
    def render_matrix(rows):
        icon = {'red': '🔴 ', 'yellow': '🟡 ', '': ''}
        gets = sum(1 for r in rows if r['method'] == 'GET')
        header = '| # | الطريقة | الرابط | الاسم | ' + ' | '.join(label for _, label in ACCOUNTS) + ' |'
        lines = [
            '# مصفوفة الصلاحيات',
            '',
            'مولّدة آليًا من `core/tests/test_url_audit.py` (`UrlMatrixTests.test_matrix`) بطلب GET حقيقي على قاعدة '
            'الاختبار لكل رابط × كل حساب. لا تعدّلها يدويًا: أعد تشغيل الاختبار.',
            '',
            f'عدد الروابط: **{gets}** (يساوي ما يُرجعه `get_resolver()`)، كل منها بـ GET، '
            f'ومعها {len(rows) - gets} صفوف POST للروابط التي تقبل POST فقط. عدد الطلبات: '
            f'**{len(rows) * len(ACCOUNTS)}**.',
            '',
            'الرموز: `302→login` تحويل لصفحة الدخول، `302→/path/` تحويل لمكان آخر، 405 = الطريقة غير مسموحة. '
            '🔴 = 500، أو 200/201 لحساب لا يجب أن يفتح الرابط. '
            '🟡 = رفض (403/404/تحويل للدخول) لحساب يملك الصلاحية حسب الكود؛ تفسيره في REPORT.md.',
            '',
            'صف POST يرسل نموذجًا فارغًا بلا CSRF إجباري (Client العادي)، فلا يُنشئ شيئًا: '
            '400 = وصل للـ view وفشل التحقق، أي أن الصلاحية سمحت.',
            '',
            'حساب "معطّل" هو superuser و staff ومعه كل الصلاحيات لكن `is_active=False`، ودخل بـ `force_login`.',
            '',
            header,
            '|' + '---|' * (3 + len(ACCOUNTS)),
        ]
        for index, row in enumerate(rows, 1):
            cells = ' | '.join(icon[row['cells'][k]['flag']] + row['cells'][k]['text'] for k, _ in ACCOUNTS)
            lines.append(f'| {index} | {row["method"]} | `{row["path"]}` | `{row["name"] or "—"}` | {cells} |')
        flagged = [(row, k) for row in rows for k, _ in ACCOUNTS if row['cells'][k]['flag']]
        lines += ['', f'## الخلايا المعلَّمة ({len(flagged)})', '']
        if not flagged:
            lines.append('لا شيء.')
        for row, k in flagged:
            cell = row['cells'][k]
            lines.append(f'- {icon[cell["flag"]]}{row["method"]} `{row["path"]}` — {dict(ACCOUNTS)[k]}: '
                         f'{cell["text"]}')
        return '\n'.join(lines) + '\n'


# ---------------------------------------------------------------- حمايات موجودة يجب أن تبقى

class AuditGuardTests(AuditData):

    def _documents(self):
        return [('inventory', 'receipt', self.receipt), ('inventory', 'transfer', self.transfer),
                ('sales', 'sale', self.sale1), ('sales', 'payment', self.payment)]

    def test_get_on_cancel_changes_nothing(self):
        client = self.client_for('superuser')
        movements = StockMovement.objects.count()
        for app, model, obj in self._documents():
            with self.subTest(model=model):
                response = client.get(reverse(f'admin:{app}_{model}_cancel', args=[obj.pk]))
                self.assertEqual(response.status_code, 200)   # صفحة تأكيد فيها form method=post
                self.assertContains(response, 'method="post"')
                obj.refresh_from_db()
                self.assertFalse(obj.is_cancelled)
        self.assertEqual(StockMovement.objects.count(), movements)

    def test_get_on_api_add_customer_changes_nothing(self):
        before = Customer.objects.count()
        response = self.client_for('cashier').get(reverse('sales:api_add_customer'),
                                                  {'name': 'زبون GET', 'phone': '0799999999'})
        self.assertEqual(response.status_code, 405)
        self.assertEqual(Customer.objects.count(), before)

    def test_post_without_csrf_is_rejected(self):
        cashier = self.client_for('cashier', enforce_csrf_checks=True)
        response = cashier.post(reverse('sales:api_add_customer'), {'name': 'بلا رمز', 'phone': '0798888888'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Customer.objects.filter(name='بلا رمز').exists())

        sales_before = Sale.objects.count()
        response = cashier.post(reverse('sales:new'), {'branch': self.b1.pk, 'kind': 'cash'})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Sale.objects.count(), sales_before)

        superuser = self.client_for('superuser', enforce_csrf_checks=True)
        for app, model, obj in self._documents():
            with self.subTest(model=model):
                response = superuser.post(reverse(f'admin:{app}_{model}_cancel', args=[obj.pk]),
                                          {'reason': 'بلا رمز'})
                self.assertEqual(response.status_code, 403)
                obj.refresh_from_db()
                self.assertFalse(obj.is_cancelled)

    def test_view_sale_only_cannot_cancel(self):
        client = self.client_for(self.view_only)
        url = reverse('admin:sales_sale_cancel', args=[self.sale1.pk])
        self.assertEqual(client.get(url).status_code, 403)
        self.assertEqual(client.post(url, {'reason': 'محاولة'}).status_code, 403)
        self.sale1.refresh_from_db()
        self.assertFalse(self.sale1.is_cancelled)
        # والزر غير ظاهر له في صفحة الفاتورة
        page = client.get(reverse('admin:sales_sale_change', args=[self.sale1.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'cancel-document-link')

    def test_cancel_button_shown_only_with_permission(self):
        page = self.client_for('superuser').get(reverse('admin:sales_sale_change', args=[self.sale1.pk]))
        self.assertContains(page, reverse('admin:sales_sale_cancel', args=[self.sale1.pk]))
        page = self.client_for('keeper').get(reverse('admin:inventory_receipt_change', args=[self.receipt.pk]))
        self.assertContains(page, reverse('admin:inventory_receipt_cancel', args=[self.receipt.pk]))

    def test_superuser_admin_pages_render(self):
        """الصفحة الرئيسية وصفحة كل تطبيق، و changelist و add و change لكل موديل مسجّل: 200 بلا أخطاء قوالب."""
        client = self.client_for('superuser')
        client.raise_request_exception = True
        self.assertEqual(client.get(reverse('admin:index')).status_code, 200)
        apps = set()
        su = self.users['superuser']
        request = type('R', (), {'user': su})()
        for model, model_admin in admin.site._registry.items():
            opts = model._meta
            apps.add(opts.app_label)
            with self.subTest(model=opts.label):
                base = f'admin:{opts.app_label}_{opts.model_name}'
                # follow: قائمة بيانات الشركة (سجل واحد) تحوّل إلى صفحة السجل نفسه
                self.assertEqual(client.get(reverse(f'{base}_changelist'), follow=True).status_code, 200)
                if model_admin.has_add_permission(request):
                    self.assertEqual(client.get(reverse(f'{base}_add')).status_code, 200)
                obj = self.object_for(opts.app_label, opts.model_name)
                self.assertEqual(client.get(reverse(f'{base}_change', args=[obj.pk])).status_code, 200)
        for app in apps:
            with self.subTest(app=app):
                self.assertEqual(client.get(reverse('admin:app_list', args=[app])).status_code, 200)

    def test_template_url_tags_resolve(self):
        """كل {% url 'اسم' ... %} باسم ثابت في قوالب المشروع: الاسم موجود وعدد الوسائط صحيح."""
        base = Path(settings.BASE_DIR)
        tag = re.compile(r"{%\s*url\s+'([^']+)'(.*?)%}")
        checked = []
        for template in sorted(base.glob('*/templates/**/*.html')):
            if 'venv' in template.parts:
                continue
            for name, rest in tag.findall(template.read_text(encoding='utf-8')):
                tokens = [t for t in rest.split() if t]
                if 'as' in tokens:
                    tokens = tokens[:tokens.index('as')]
                kwargs = {t.split('=')[0]: 'sales' for t in tokens if '=' in t}
                args = [1 for t in tokens if '=' not in t]
                with self.subTest(template=template.relative_to(base).as_posix(), name=name):
                    reverse(name, args=args or None, kwargs=kwargs or None)
                checked.append(name)
        self.assertTrue(checked)

    def test_python_reverse_and_redirect_names_resolve(self):
        base = Path(settings.BASE_DIR)
        call = re.compile(r"(?:reverse|reverse_lazy|redirect)\(\s*'([\w:]+)'")
        for source in ('sales/views.py', 'inventory/views.py', 'core/admin.py', 'core/admin_mixins.py',
                       'inventory/admin.py'):
            for name in call.findall((base / source).read_text(encoding='utf-8')):
                with self.subTest(source=source, name=name):
                    for attempt in ({}, {'args': [1]}, {'kwargs': {'pk': 1}}, {'args': ['sales']}):
                        try:
                            reverse(name, **attempt)
                            break
                        except NoReverseMatch:
                            continue
                    else:
                        self.fail(f'{name} لا يطابق أي رابط')

    def test_api_not_found_is_json(self):
        response = self.client_for('cashier').get(reverse('sales:api_prices'), {'customer': 999999})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response['Content-Type'], 'application/json')

    def test_readonly_models_cannot_be_added_or_deleted(self):
        client = self.client_for('superuser')
        for name, obj in (('core_auditlog', self.auditlog), ('inventory_stockmovement', self.movement)):
            with self.subTest(model=name):
                self.assertEqual(client.get(reverse(f'admin:{name}_add')).status_code, 403)
                self.assertEqual(client.get(reverse(f'admin:{name}_delete', args=[obj.pk])).status_code, 403)
                page = client.get(reverse(f'admin:{name}_change', args=[obj.pk]))
                self.assertNotContains(page, 'name="_save"')
        for name, obj in (('inventory_receipt', self.receipt), ('inventory_transfer', self.transfer),
                          ('sales_sale', self.sale1), ('sales_payment', self.payment)):
            with self.subTest(model=name):
                self.assertEqual(client.get(reverse(f'admin:{name}_delete', args=[obj.pk])).status_code, 403)


# ---------------------------------------------------------------- مشاكل قائمة: تفشل حتى تُصلَح

class AuditFindingTests(AuditData):

    def test_finding_cross_branch_invoice_access(self):
        """كان [حرجة]: كاشير الفرع الأول يفتح فاتورة الفرع الثاني بتغيير الرقم (sales/views.py: _sale_context
        يجلب الفاتورة بالرقم فقط).

        القرار (docs/FIXES.md البند 14): الكاشير غير مقيّد بفرع. نفس الموظف يبيع من الفروع الثلاثة ويختار الفرع
        في كل فاتورة، فـ pos_branch_id في الجلسة "آخر فرع اختاره" لا قيد. لذلك فتح فاتورة أي فرع مسموح عمدًا،
        والاختبار يثبت هذا السلوك. إن تغيّر القرار لاحقًا، فالإصلاح المقترح في docs/audit/REPORT.md (ح1)."""
        cashier = self.users['cashier']
        self.b1.users.add(cashier)
        client = self.client_for('cashier')
        session = client.session
        session['pos_branch_id'] = self.b1.pk
        session.save()
        for name in ('sales:detail', 'sales:print_a4', 'sales:print_receipt'):
            with self.subTest(url=name):
                response = client.get(reverse(name, args=[self.sale2.pk]))
                self.assertEqual(response.status_code, 200,
                                 f'{name} لفاتورة فرع آخر يجب أن يُفتح (الكاشير غير مقيّد بفرع)')

    def test_finding_debug_json_dump_in_sale_detail(self):
        """[متوسطة] ?json=1 في sales/views.py:375-388 (تعديل غير مُودَع، معلَّم TEMP) يتجاوز القالب
        ويُرجع JSON فيه صلاحيات المستخدم كاملة وبيانات الفاتورة والشركة."""
        response = self.client_for('cashier').get(reverse('sales:detail', args=[self.sale1.pk]), {'json': 1})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('application/json', response['Content-Type'])
        self.assertNotIn(b'"permissions"', response.content)

    def test_finding_customer_with_balance_can_be_deleted(self):
        """[حرجة] زبون عليه رصيد افتتاحي ولا فواتير له يُحذف من لوحة الإدارة، فيختفي الدين بلا أثر:
        CustomerAdmin (catalog/admin.py:55) لا يمنع الحذف، و AuditAdminMixin (core/admin_mixins.py:26-47)
        يسجّل الإنشاء والتعديل فقط، لا الحذف."""
        from core.models import AuditLog
        debtor = Customer.objects.create(name='زبون عليه دين', phone='0797777777',
                                         opening_balance=Decimal('500'))
        logs = AuditLog.objects.count()
        response = self.client_for('superuser').post(
            reverse('admin:catalog_customer_delete', args=[debtor.pk]), {'post': 'yes'})
        still_there = Customer.objects.filter(pk=debtor.pk).exists()
        audited = AuditLog.objects.count() > logs
        self.assertTrue(still_there or audited,
                        f'حُذف الزبون ورصيده 500 بلا سجل تدقيق (الرد {response.status_code})')
        self.assertTrue(still_there, 'الزبون صاحب الرصيد يجب ألا يُحذف؛ التعطيل is_active=False بدلًا منه')

    def test_finding_api_denials_are_not_json(self):
        """[تحسين، أُصلح في L1] روابط api/ كانت تُرجع صفحة HTML عند 403 وتحويلًا لصفحة الدخول للزائر، لا JSON.
        الإصلاح: api_permission في sales/views.py و api() في sales/urls.py بدل admin_view لهذه الروابط وحدها."""
        staff = self.client_for('staff')
        for name in ('sales:api_products', 'sales:api_customers', 'sales:api_prices'):
            with self.subTest(url=name, who='staff'):
                response = staff.get(reverse(name), {'q': 'x'})
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response['Content-Type'], 'application/json')
        with self.subTest(who='anon'):
            response = self.client_for('anon').get(reverse('sales:api_products'), {'q': 'x'})
            self.assertIn(response.status_code, (401, 403))
            self.assertEqual(response['Content-Type'], 'application/json')

    def test_finding_keeper_cannot_pick_products_in_receipt(self):
        """[متوسطة] أمين مخزن بصلاحيات inventory فقط يفتح صفحة إضافة سند تنزيل (200)، لكن بحث الصنف في البنود
        (autocomplete_fields = ['product'] في inventory/admin.py) يرفضه 403 لأنه يتطلب catalog.view_product.

        القرار (docs/FIXES.md البند 13): أمين المخزن يأخذ catalog.view_product عبر مجموعته. المجموعة لا تُنشأ
        في الكود (لا migration ولا أمر إداري)، فهي خطوة يدوية؛ هنا تُبنى كما في القرار ويُضاف إليها الحساب."""
        from django.contrib.auth.models import Group
        group = Group.objects.create(name='أمين مخزن')
        group.permissions.set(perms('catalog.view_product'))
        self.users['keeper'].groups.add(group)
        client = self.client_for('keeper')
        self.assertEqual(client.get(reverse('admin:inventory_receipt_add')).status_code, 200)
        response = client.get(reverse('admin:autocomplete'), {
            'app_label': 'inventory', 'model_name': 'receiptitem', 'field_name': 'product', 'term': 'خشب'})
        self.assertEqual(response.status_code, 200)

    def test_finding_admin_sale_page_links_to_print(self):
        """[متوسطة] صفحة الفاتورة في لوحة الإدارة لا تحتوي رابط صفحة الفاتورة ولا الطباعة A4 / 80mm.
        القالب core/templates/admin/core/document_change_form.html:3-8 يضيف زر الإلغاء فقط."""
        page = self.client_for('superuser').get(reverse('admin:sales_sale_change', args=[self.sale1.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, reverse('sales:print_a4', args=[self.sale1.pk]))
        self.assertContains(page, reverse('sales:print_receipt', args=[self.sale1.pk]))
