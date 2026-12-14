"""C2 في تقرير الفحص: الرصيد الافتتاحي وتسوية الجرد (StockCount و post_stock_count).
الموظف يكتب الكمية الموجودة فعلًا، والنظام يسجّل الفرق عن رصيده في تاريخ السند."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product
from core.models import AuditLog

from ..models import StockCount, StockCountItem, StockMovement
from ..services import add_opening_stock, post_stock_count, stock_balance

D = Decimal


class StockCountBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='الفرع')
        cls.closed = Branch.objects.create(name='فرع مغلق', is_active=False)
        cls.pine = Product.objects.create(name='خشب سويدي', unit='لوح')
        cls.mdf = Product.objects.create(name='MDF', unit='لوح')
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')

    def make_count(self, items, kind=StockCount.Kind.COUNT, date=None):
        count = StockCount.objects.create(branch=self.shop, kind=kind, date=date or self.today)
        for product, qty in items:
            StockCountItem.objects.create(count=count, product=product, counted_qty=D(qty))
        post_stock_count(count)
        return count

    def movements_of(self, count):
        return StockMovement.objects.filter(object_id=count.pk, kind__in=['opening', 'adjustment'])


class PostStockCountTests(StockCountBase):
    def test_opening_balance_on_empty_branch(self):
        count = self.make_count([(self.pine, '50'), (self.mdf, '12.5')], kind=StockCount.Kind.OPENING)
        self.assertEqual(stock_balance(self.shop, self.pine), D('50'))
        self.assertEqual(stock_balance(self.shop, self.mdf), D('12.5'))
        movement = self.movements_of(count).get(product=self.pine)
        self.assertEqual(movement.kind, StockMovement.Kind.OPENING)
        item = count.items.get(product=self.pine)
        self.assertEqual((item.system_qty, item.difference), (D('0'), D('50')))

    def test_count_with_shortage_records_negative_adjustment(self):
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        count = self.make_count([(self.pine, '7')])
        movement = self.movements_of(count).get()
        self.assertEqual((movement.kind, movement.qty), (StockMovement.Kind.ADJUSTMENT, D('-3')))
        self.assertEqual(stock_balance(self.shop, self.pine), D('7'))
        item = count.items.get()
        self.assertEqual((item.system_qty, item.difference), (D('10'), D('-3')))

    def test_count_with_surplus(self):
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        self.make_count([(self.pine, '12')])
        self.assertEqual(stock_balance(self.shop, self.pine), D('12'))

    def test_no_difference_means_no_movement(self):
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        count = self.make_count([(self.pine, '10')])
        self.assertFalse(self.movements_of(count).exists())
        self.assertEqual(count.items.get().difference, D('0'))

    def test_zero_counted_clears_stock(self):
        add_opening_stock(self.shop, self.pine, D('4'), self.today)
        self.make_count([(self.pine, '0')])
        self.assertEqual(stock_balance(self.shop, self.pine), D('0'))

    def test_negative_balance_is_corrected_by_count(self):
        """رصيد صار سالبًا (بيع بلا رصيد مسجّل): الجرد يعيده للحقيقة."""
        add_opening_stock(self.shop, self.pine, D('-5'), self.today)
        count = self.make_count([(self.pine, '3')])
        self.assertEqual(count.items.get().difference, D('8'))
        self.assertEqual(stock_balance(self.shop, self.pine), D('3'))

    def test_system_qty_is_as_of_count_date(self):
        """جرد بتاريخ أمس: حركات اليوم لا تدخل في رصيد النظام، وتبقى بعده."""
        yesterday = self.today - timedelta(days=1)
        add_opening_stock(self.shop, self.pine, D('10'), yesterday)
        add_opening_stock(self.shop, self.pine, D('5'), self.today)     # وصل اليوم بعد الجرد
        count = self.make_count([(self.pine, '9')], date=yesterday)
        self.assertEqual(count.items.get().system_qty, D('10'))
        self.assertEqual(stock_balance(self.shop, self.pine), D('14'))   # 9 + 5

    def test_saved_difference_does_not_change_later(self):
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        count = self.make_count([(self.pine, '7')])
        add_opening_stock(self.shop, self.pine, D('100'), self.today)
        item = count.items.get()
        self.assertEqual((item.system_qty, item.difference), (D('10'), D('-3')))

    def test_other_branch_not_affected(self):
        other = Branch.objects.create(name='فرع آخر')
        add_opening_stock(other, self.pine, D('20'), self.today)
        self.make_count([(self.pine, '0')])
        self.assertEqual(stock_balance(other, self.pine), D('20'))

    def test_cancel_reverses_adjustment(self):
        """K-01: الإلغاء يُبقي حركة التسوية ويسجّل عكسها، فيعود الرصيد كما كان قبل الجرد."""
        from core.services import cancel_document
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        count = self.make_count([(self.pine, '7')])
        adjustment = self.movements_of(count).get()
        cancel_document(count, self.admin, 'عدّ خاطئ')
        adjustment.refresh_from_db()
        self.assertEqual(adjustment.qty, D('-3'))
        self.assertEqual(adjustment.reversed_by.qty, D('3'))
        self.assertEqual(stock_balance(self.shop, self.pine), D('10'))


class StockCountAdminTests(StockCountBase):
    def setUp(self):
        self.client.force_login(self.admin)

    def post_add(self, lines, kind='count', date=None, branch=None):
        data = {'kind': kind, 'branch': (branch or self.shop).pk, 'date': (date or self.today).isoformat(),
                'note': 'جرد نهاية الشهر', 'items-TOTAL_FORMS': str(len(lines)), 'items-INITIAL_FORMS': '0',
                'items-MIN_NUM_FORMS': '1', 'items-MAX_NUM_FORMS': '1000'}
        for n, (product, qty) in enumerate(lines):
            data[f'items-{n}-product'] = product.pk
            data[f'items-{n}-counted_qty'] = qty
        return self.client.post(reverse('admin:inventory_stockcount_add'), data)

    def test_add_page_and_save(self):
        self.assertEqual(self.client.get(reverse('admin:inventory_stockcount_add')).status_code, 200)
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        response = self.post_add([(self.pine, '8'), (self.mdf, '2')])
        count = StockCount.objects.get()
        self.assertRedirects(response, reverse('admin:inventory_stockcount_change', args=[count.pk]))
        self.assertEqual(count.created_by, self.admin)
        self.assertEqual(stock_balance(self.shop, self.pine), D('8'))
        self.assertEqual(stock_balance(self.shop, self.mdf), D('2'))
        create = AuditLog.objects.get(object_id=count.pk, action=AuditLog.Action.CREATE,
                                      content_type__model='stockcount')
        self.assertEqual(len(create.changes['items']['new']), 2)

    def test_saved_count_is_read_only_and_shows_difference(self):
        add_opening_stock(self.shop, self.pine, D('10'), self.today)
        self.post_add([(self.pine, '8')])
        count = StockCount.objects.get()
        page = self.client.get(reverse('admin:inventory_stockcount_change', args=[count.pk]))
        self.assertNotContains(page, 'name="_save"')
        self.assertNotContains(page, 'name="items-0-counted_qty"')
        self.assertContains(page, 'رصيد النظام')
        self.assertContains(page, '-2.000')
        self.assertContains(page, reverse('admin:inventory_stockcount_cancel', args=[count.pk]))

    def test_duplicate_product_is_rejected(self):
        response = self.post_add([(self.pine, '8'), (self.pine, '3')])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'مكرر في هذا السند')
        self.assertEqual(StockCount.objects.count(), 0)

    def test_future_date_is_rejected(self):
        response = self.post_add([(self.pine, '8')], date=self.today + timedelta(days=1))
        self.assertContains(response, 'لا يمكن أن يكون تاريخ الجرد في المستقبل.')
        self.assertEqual(StockCount.objects.count(), 0)

    def test_negative_quantity_is_rejected(self):
        response = self.post_add([(self.pine, '-1')])
        self.assertContains(response, 'الكمية لا يمكن أن تكون سالبة.')
        self.assertEqual(StockCount.objects.count(), 0)

    def test_inactive_branch_not_offered(self):
        page = self.client.get(reverse('admin:inventory_stockcount_add')).content.decode()
        self.assertIn(self.shop.name, page)
        self.assertNotIn(self.closed.name, page)
        response = self.post_add([(self.pine, '1')], branch=self.closed)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(StockCount.objects.count(), 0)

    def test_opening_kind_via_admin(self):
        self.post_add([(self.pine, '30')], kind='opening')
        self.assertTrue(StockMovement.objects.filter(kind=StockMovement.Kind.OPENING, qty=D('30')).exists())

    def test_sidebar_link_follows_permission(self):
        url = reverse('admin:inventory_stockcount_changelist')
        self.assertContains(self.client.get(reverse('admin:index')), url)
        clerk = get_user_model().objects.create_user('clerk', password='x', is_staff=True)
        clerk.user_permissions.set(Permission.objects.filter(codename='view_receipt'))
        self.client.force_login(clerk)
        self.assertNotContains(self.client.get(reverse('admin:index')), url)
        self.assertEqual(self.client.get(url).status_code, 403)
