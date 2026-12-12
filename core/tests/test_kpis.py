"""مؤشرات الرئيسية (core/kpis.py و core.dashboard.dashboard_callback): الحساب، واستبعاد الملغى، ونطاق الفروع،
والصلاحيات، وعدد الاستعلامات، وصلاحية view_all_branches ومنحها لمن يملك change_sale (catalog/migrations/0006)."""
import importlib
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from core import kpis
from core.services import cancel_document
from inventory.services import add_opening_stock
from sales.models import Payment, Sale, SaleItem
from sales.services import customer_balance, post_sale

D = Decimal


def perms(*names):
    return [Permission.objects.get(content_type__app_label=n.split('.')[0], codename=n.split('.')[1]) for n in names]


class KpiData(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.today = timezone.localdate()
        cls.admin = User.objects.create_superuser('k_admin', 'k@example.com', 'x')
        cls.shop = Branch.objects.create(name='فرع أ')
        cls.store = Branch.objects.create(name='فرع ب')
        cls.closed = Branch.objects.create(name='فرع مغلق', is_active=False)
        cls.wood = Product.objects.create(name='خشب', default_price=D('10'), reorder_level=D('5'))
        cls.board = Product.objects.create(name='لوح', default_price=D('20'))            # بلا حد إعادة طلب
        cls.old = Product.objects.create(name='صنف قديم', default_price=D('1'), is_active=False)
        for branch in (cls.shop, cls.store):
            add_opening_stock(branch, cls.wood, D('10'), cls.today - timedelta(days=40))
            add_opening_stock(branch, cls.board, D('3'), cls.today - timedelta(days=40))
        add_opening_stock(cls.shop, cls.old, D('-2'), cls.today)
        cls.ali = Customer.objects.create(name='علي', opening_balance=D('100'))
        cls.sami = Customer.objects.create(name='سامي')
        cls.rich = Customer.objects.create(name='له رصيد دائن', opening_balance=D('-50'))

        cls.cash_a = cls.sale(cls.shop, Sale.Kind.CASH, None, [(cls.wood, '2', '10')])             # 20
        cls.credit_b = cls.sale(cls.store, Sale.Kind.CREDIT, cls.ali, [(cls.board, '3', '20')],
                                paid='15')                                                         # 60، دفع 15
        cls.cancelled = cls.sale(cls.shop, Sale.Kind.CASH, None, [(cls.wood, '1', '999')])
        cancel_document(cls.cancelled, cls.admin, 'خطأ')
        cls.old_sale = cls.sale(cls.shop, Sale.Kind.CREDIT, cls.sami, [(cls.wood, '1', '7')],
                                date=cls.today - timedelta(days=3))
        Payment.objects.create(customer=cls.ali, branch=cls.shop, amount=D('30'), method='cash', date=cls.today)
        Payment.objects.create(customer=cls.ali, branch=cls.store, amount=D('5'), method='cheque', date=cls.today)
        Payment.objects.create(customer=cls.ali, branch=cls.store, amount=D('2'), method='transfer', date=cls.today)
        cancelled_payment = Payment.objects.create(customer=cls.ali, branch=cls.shop, amount=D('1000'), date=cls.today)
        cancel_document(cancelled_payment, cls.admin, 'خطأ')

        cls.manager = User.objects.create_user('k_manager', password='x', is_staff=True)
        cls.manager.user_permissions.set(perms('catalog.view_all_branches', 'sales.view_sale', 'sales.view_payment',
                                               'catalog.view_customer', 'inventory.view_stockmovement'))
        cls.seller = User.objects.create_user('k_seller', password='x', is_staff=True)
        cls.seller.user_permissions.set(perms('sales.view_sale', 'sales.add_sale', 'sales.view_payment',
                                              'catalog.view_customer', 'inventory.view_stockmovement'))
        cls.shop.users.add(cls.seller)
        cls.nobranch = User.objects.create_user('k_nobranch', password='x', is_staff=True)
        cls.nobranch.user_permissions.set(perms('sales.view_sale', 'sales.add_sale'))

    @classmethod
    def sale(cls, branch, kind, customer, items, paid='0', date=None):
        sale = Sale.objects.create(branch=branch, kind=kind, customer=customer, date=date or cls.today,
                                   paid_at_sale=D(paid), created_by=cls.admin)
        for product, qty, price in items:
            SaleItem.objects.create(sale=sale, product=product, qty=D(qty), unit_price=D(price))
        post_sale(sale)
        sale.refresh_from_db()
        return sale

    def scope(self, user, branch=None):
        return kpis.branch_scope(get_user_model().objects.get(pk=user.pk), branch)

    def home(self, user, **params):
        self.client.force_login(user)
        return self.client.get(reverse('admin:index'), params)


class KpiCalculationTests(KpiData):

    def test_sales_today_excludes_cancelled_and_other_days(self):
        data = kpis.sales_today(self.scope(self.admin), self.today)
        self.assertEqual((data['cash'], data['credit'], data['paid_at_sale'], data['count']),
                         (D('20'), D('60'), D('15'), 2))
        self.assertEqual(data['total'], D('80'))
        self.assertEqual(data['average'], D('40.000'))

    def test_payments_today_by_method_without_cancelled(self):
        data = kpis.payments_today(self.scope(self.admin), self.today)
        self.assertEqual((data['cash'], data['cheque'], data['transfer'], data['total'], data['count']),
                         (D('30'), D('5'), D('2'), D('37'), 3))

    def test_cash_in_drawer(self):
        """الكاش 20 + المدفوع عند البيع 15 + الدفعات النقدية 30؛ الشيك والتحويل خارج الرقم البارز."""
        kpi = self.home(self.manager).context['kpi']
        self.assertEqual(kpi['cash_in_drawer'], D('65'))

    def test_receivables_match_customer_balance(self):
        data = kpis.receivables()
        positives = [b for b in (customer_balance(c) for c in Customer.objects.all()) if b > 0]
        self.assertEqual(data['total'], sum(positives))                  # الرصيد الدائن (−50) لا يُطرح
        self.assertEqual(data['count'], len(positives))
        self.assertEqual([(r['name'], r['balance']) for r in data['top']],
                         [('علي', customer_balance(self.ali)), ('سامي', customer_balance(self.sami))])
        self.assertEqual(customer_balance(self.ali), D('108'))           # 100 + 60 − 15 − 30 − 5 − 2

    def test_stock_levels(self):
        """خشب: 10 − 2 − 1 = 7 في أ (فوق الحد 5)، و 10 في ب. لوح: 3 في أ، و 3 − 3 = 0 في ب (نافد).
        لوح بلا حد إعادة طلب فلا "قارب النفاد" له. الصنف غير الفعّال والفرع المغلق لا يظهران."""
        data = kpis.stock_alerts(self.scope(self.admin))
        self.assertEqual([(r['branch__name'], r['product__name'], r['qty']) for r in data['out']],
                         [('فرع ب', 'لوح', D('0'))])
        self.assertEqual(data['low'], [])
        add_opening_stock(self.shop, self.wood, D('-4'), self.today)    # خشب في أ: 3 ≤ 5
        data = kpis.stock_alerts(self.scope(self.admin))
        self.assertEqual([(r['branch__name'], r['product__name'], r['qty']) for r in data['low']],
                         [('فرع أ', 'خشب', D('3'))])

    def test_chart_has_30_days_with_zeros(self):
        days = kpis.sales_last_days(self.scope(self.admin), self.today)
        self.assertEqual(len(days), 30)
        self.assertEqual(days[-1], {'date': self.today, 'cash': D('20'), 'credit': D('60'), 'total': D('80'),
                                    'returns': D('0'), 'net': D('80')})
        three_ago = days[-4]
        self.assertEqual((three_ago['cash'], three_ago['credit']), (D('0'), D('7')))
        self.assertEqual(sum(d['total'] for d in days), D('87'))       # الملغاة (999) خارج الرسم

    def test_latest_shows_cancelled_but_totals_exclude_it(self):
        latest = kpis.latest_sales(self.scope(self.admin))
        self.assertIn(self.cancelled, latest)
        page = self.home(self.admin)
        self.assertContains(page, '<span class="dash-badge dash-badge-danger">ملغاة</span>', html=True)
        self.assertEqual(page.context['kpi']['sales']['total'], D('80'))


class KpiQueryCountTests(KpiData):

    def test_each_kpi_is_one_query(self):
        scope = self.scope(self.admin)
        # المبيعات والرسم: استعلام للمبيعات وآخر للمرتجعات (الصافي = المبيعات − المرتجعات)
        for name, queries, call in [
                ('sales_today', 2, lambda: kpis.sales_today(scope, self.today)),
                ('payments_today', 1, lambda: kpis.payments_today(scope, self.today)),
                ('stock_alerts', 1, lambda: kpis.stock_alerts(scope)),
                ('sales_last_days', 2, lambda: kpis.sales_last_days(scope, self.today)),
                ('latest_sales', 1, lambda: [str(s.customer) + str(s.branch) for s in kpis.latest_sales(scope)])]:
            with self.subTest(kpi=name), self.assertNumQueries(queries):
                call()
        with self.assertNumQueries(2):                                 # الملخص + أعلى 5
            kpis.receivables()

    def test_whole_home_page_query_budget(self):
        for user, budget in ((self.admin, 13), (self.manager, 15), (self.seller, 15)):
            self.client.force_login(user)
            with self.subTest(user=user.username), CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)
            self.assertLessEqual(len(queries), budget, [q['sql'][:90] for q in queries])


class KpiScopeAndPermissionTests(KpiData):

    def test_manager_sees_all_branches_and_can_filter(self):
        kpi = self.home(self.manager).context['kpi']
        self.assertTrue(kpi['scope'].sees_all)
        self.assertEqual(kpi['sales']['total'], D('80'))
        self.assertIsNotNone(kpi['receivables'])
        filtered = self.home(self.manager, branch=self.shop.pk).context['kpi']
        self.assertEqual(filtered['scope'].selected, self.shop)
        self.assertEqual((filtered['sales']['total'], filtered['payments']['total']), (D('20'), D('30')))
        self.assertContains(self.home(self.manager), 'id="kpi-branch"')

    def test_invalid_or_closed_branch_filter_means_all(self):
        for value in ('abc', '999999', self.closed.pk):
            with self.subTest(branch=value):
                kpi = self.home(self.manager, branch=value).context['kpi']
                self.assertIsNone(kpi['scope'].ids)

    def test_seller_sees_only_assigned_branch_and_no_receivables(self):
        page = self.home(self.seller, branch=self.store.pk)            # ?branch لا يوسّع نطاق البائع
        kpi = page.context['kpi']
        self.assertFalse(kpi['scope'].sees_all)
        self.assertEqual(kpi['scope'].ids, [self.shop.pk])
        self.assertEqual(kpi['sales']['total'], D('20'))
        self.assertEqual(kpi['payments']['total'], D('30'))
        self.assertTrue(all(s.branch_id == self.shop.pk for s in kpi['latest']))
        self.assertIsNone(kpi['receivables'])                           # الذمم للمدير فقط
        self.assertNotContains(page, 'id="kpi-receivables"')
        self.assertNotContains(page, 'id="kpi-branch"')                 # لا فلتر فروع
        self.assertContains(page, 'فرع أ')

    def test_user_without_branch_sees_message_not_company_numbers(self):
        page = self.home(self.nobranch)
        self.assertContains(page, 'id="kpi-no-branch"')
        kpi = page.context['kpi']
        self.assertIsNone(kpi['sales'])
        self.assertNotContains(page, 'id="kpi-sales-today"')

    def test_cards_follow_permissions(self):
        clerk = get_user_model().objects.create_user('k_clerk', password='x', is_staff=True)
        clerk.user_permissions.set(perms('catalog.view_all_branches', 'sales.view_sale'))
        page = self.home(clerk)
        self.assertContains(page, 'id="kpi-sales-today"')
        self.assertContains(page, 'id="kpi-collections"')
        self.assertContains(page, 'بلا دفعات الزبائن')
        for hidden in ('kpi-receivables', 'kpi-stock', 'kpi-top-debtors'):
            self.assertNotContains(page, f'id="{hidden}"')
        self.assertEqual(page.context['kpi']['cash_in_drawer'], D('35'))   # بلا الدفعات النقدية

    def test_superuser_sees_everything(self):
        page = self.home(self.admin)
        for card in ('kpi-sales-today', 'kpi-collections', 'kpi-receivables', 'kpi-stock', 'kpi-chart-panel',
                     'kpi-top-debtors', 'kpi-latest', 'kpi-stock-alerts'):
            self.assertContains(page, f'id="{card}"')


class ViewAllBranchesGrantTests(TestCase):
    """catalog/migrations/0006: من يملك change_sale (مباشرة أو عبر مجموعة) يأخذ view_all_branches بنفس الطريق."""

    def test_grant_follows_how_change_sale_is_held(self):
        migration = importlib.import_module('catalog.migrations.0006_grant_view_all_branches')
        User = get_user_model()
        direct = User.objects.create_user('g_direct', is_staff=True)
        direct.user_permissions.set(perms('sales.change_sale'))
        managers = Group.objects.create(name='مدراء قدامى')
        managers.permissions.set(perms('sales.change_sale'))
        member = User.objects.create_user('g_member', is_staff=True)
        member.groups.add(managers)
        cashier = User.objects.create_user('g_cashier', is_staff=True)
        cashier.user_permissions.set(perms('sales.add_sale', 'sales.view_sale'))

        migration.grant_to_change_sale_holders(Permission, Group, User)
        migration.grant_to_change_sale_holders(Permission, Group, User)   # التكرار آمن

        view_all = perms('catalog.view_all_branches')[0]
        self.assertIn(view_all, direct.user_permissions.all())
        self.assertIn(view_all, managers.permissions.all())
        self.assertNotIn(view_all, member.user_permissions.all())        # يرثها من المجموعة
        for user, expected in ((direct, True), (member, True), (cashier, False)):
            with self.subTest(user=user.username):
                self.assertEqual(User.objects.get(pk=user.pk).has_perm('catalog.view_all_branches'), expected)

    def test_reorder_level_is_in_product_form(self):
        admin = get_user_model().objects.create_superuser('g_admin', 'g@example.com', 'x')
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('admin:catalog_product_add')), 'name="reorder_level"')


class UsersWithoutBranchCommandTests(KpiData):

    def run_command(self):
        from io import StringIO

        from django.core.management import call_command
        out = StringIO()
        call_command('users_without_branch', stdout=out)
        return out.getvalue()

    def test_lists_only_scoped_staff_without_branch(self):
        legacy_manager = get_user_model().objects.create_user('k_legacy', password='x', is_staff=True)
        legacy_manager.user_permissions.set(perms('sales.change_sale'))   # يأخذ view_all_branches من الـ migration
        output = self.run_command()
        self.assertIn('k_nobranch', output)
        for name in ('k_seller', 'k_manager', 'k_admin', 'k_legacy'):
            self.assertNotIn(name, output)

    def test_says_none_when_everyone_is_covered(self):
        self.shop.users.add(self.nobranch)
        self.assertIn('لا أحد', self.run_command())
