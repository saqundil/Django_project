from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product

from .models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from .services import add_opening_stock, post_receipt, post_transfer, stock_balance


class InventoryTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.warehouse = Branch.objects.create(name='المستودع الرئيسي', kind=Branch.Kind.WAREHOUSE)
        cls.shop = Branch.objects.create(name='فرع المدينة', kind=Branch.Kind.SHOP)
        cls.pine = Product.objects.create(name='خشب صنوبر')
        cls.mdf = Product.objects.create(name='لوح MDF')
        cls.today = timezone.localdate()

    def movements_of(self, doc):
        ct = ContentType.objects.get_for_model(doc)
        return StockMovement.objects.filter(content_type=ct, object_id=doc.pk)

    def make_receipt(self, branch, items):
        receipt = Receipt.objects.create(branch=branch, date=self.today)
        for product, qty in items:
            ReceiptItem.objects.create(receipt=receipt, product=product, qty=Decimal(qty))
        return receipt


# ---------------------------------------------------------------- services

class ReceiptServiceTests(InventoryTestBase):

    # 1
    def test_post_receipt_creates_positive_movements_and_balances(self):
        receipt = self.make_receipt(self.warehouse, [(self.pine, '10'), (self.mdf, '25.5')])
        post_receipt(receipt)

        movements = self.movements_of(receipt)
        self.assertEqual(movements.count(), 2)
        self.assertTrue(all(m.kind == StockMovement.Kind.RECEIPT for m in movements))
        self.assertEqual(movements.get(product=self.pine).qty, Decimal('10'))
        self.assertEqual(movements.get(product=self.mdf).qty, Decimal('25.5'))
        self.assertTrue(all(m.branch == self.warehouse for m in movements))

        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('10'))
        self.assertEqual(stock_balance(self.warehouse, self.mdf), Decimal('25.5'))

    # 2
    def test_repost_after_qty_change_updates_without_duplicates(self):
        receipt = self.make_receipt(self.warehouse, [(self.pine, '10'), (self.mdf, '5')])
        post_receipt(receipt)
        self.assertEqual(self.movements_of(receipt).count(), 2)

        item = receipt.items.get(product=self.pine)
        item.qty = Decimal('7')
        item.save()
        post_receipt(receipt)

        movements = self.movements_of(receipt)
        self.assertEqual(movements.count(), 2)
        self.assertEqual(movements.get(product=self.pine).qty, Decimal('7'))
        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('7'))
        self.assertEqual(stock_balance(self.warehouse, self.mdf), Decimal('5'))

    # 3
    def test_repost_after_item_delete_removes_its_movement(self):
        add_opening_stock(self.warehouse, self.mdf, Decimal('3'), self.today)
        balance_before = stock_balance(self.warehouse, self.mdf)

        receipt = self.make_receipt(self.warehouse, [(self.pine, '10'), (self.mdf, '5')])
        post_receipt(receipt)
        self.assertEqual(stock_balance(self.warehouse, self.mdf), balance_before + Decimal('5'))

        receipt.items.get(product=self.mdf).delete()
        post_receipt(receipt)

        movements = self.movements_of(receipt)
        self.assertEqual(movements.count(), 1)
        self.assertFalse(movements.filter(product=self.mdf).exists())
        self.assertEqual(stock_balance(self.warehouse, self.mdf), balance_before)
        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('10'))


class TransferServiceTests(InventoryTestBase):

    # 4
    def test_post_transfer_creates_out_and_in_movements(self):
        add_opening_stock(self.warehouse, self.pine, Decimal('50'), self.today)
        add_opening_stock(self.shop, self.pine, Decimal('4'), self.today)
        total_before = stock_balance(self.warehouse, self.pine) + stock_balance(self.shop, self.pine)

        transfer = Transfer.objects.create(from_branch=self.warehouse, to_branch=self.shop, date=self.today)
        TransferItem.objects.create(transfer=transfer, product=self.pine, qty=Decimal('12'))
        TransferItem.objects.create(transfer=transfer, product=self.mdf, qty=Decimal('2.5'))
        post_transfer(transfer)

        movements = self.movements_of(transfer)
        self.assertEqual(movements.count(), 4)
        for product, qty in [(self.pine, Decimal('12')), (self.mdf, Decimal('2.5'))]:
            out = movements.get(product=product, kind=StockMovement.Kind.TRANSFER_OUT)
            inn = movements.get(product=product, kind=StockMovement.Kind.TRANSFER_IN)
            self.assertEqual(out.branch, self.warehouse)
            self.assertEqual(out.qty, -qty)
            self.assertEqual(inn.branch, self.shop)
            self.assertEqual(inn.qty, qty)

        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('38'))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('16'))
        total_after = stock_balance(self.warehouse, self.pine) + stock_balance(self.shop, self.pine)
        self.assertEqual(total_after, total_before)

    # 5
    def test_transfer_to_same_branch_fails_validation(self):
        transfer = Transfer(from_branch=self.shop, to_branch=self.shop, date=self.today)
        with self.assertRaises(ValidationError):
            transfer.full_clean()


class StockBalanceTests(InventoryTestBase):

    # 6
    def test_opening_stock_twice_sums_and_has_no_source(self):
        add_opening_stock(self.shop, self.pine, Decimal('10'), self.today)
        add_opening_stock(self.shop, self.pine, Decimal('2.250'), self.today)

        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('12.25'))
        movements = StockMovement.objects.filter(branch=self.shop, product=self.pine)
        self.assertEqual(movements.count(), 2)
        for m in movements:
            self.assertEqual(m.kind, StockMovement.Kind.OPENING)
            self.assertIsNone(m.content_type)
            self.assertIsNone(m.object_id)

    # 7
    def test_stock_balance_until_excludes_future_movements(self):
        tomorrow = self.today + timedelta(days=1)
        add_opening_stock(self.shop, self.pine, Decimal('5'), self.today)
        add_opening_stock(self.shop, self.pine, Decimal('8'), tomorrow)

        self.assertEqual(stock_balance(self.shop, self.pine, until=self.today), Decimal('5'))
        self.assertEqual(stock_balance(self.shop, self.pine, until=tomorrow), Decimal('13'))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('13'))


# ---------------------------------------------------------------- admin

class AdminTests(InventoryTestBase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='pass12345'
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    @staticmethod
    def management_form(prefix, total, initial):
        return {
            f'{prefix}-TOTAL_FORMS': str(total),
            f'{prefix}-INITIAL_FORMS': str(initial),
            f'{prefix}-MIN_NUM_FORMS': '1',
            f'{prefix}-MAX_NUM_FORMS': '1000',
        }

    # 8
    def test_admin_add_and_edit_receipt_posts_movements_once(self):
        add_url = reverse('admin:inventory_receipt_add')
        data = {
            'branch': self.warehouse.pk,
            'date': self.today.isoformat(),
            'source_note': 'شحنة 1',
            **self.management_form('items', 2, 0),
            'items-0-product': self.pine.pk,
            'items-0-qty': '10',
            'items-1-product': self.mdf.pk,
            'items-1-qty': '4',
        }
        response = self.client.post(add_url, data)
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None)
                         and response.context.get('errors'))

        self.assertEqual(Receipt.objects.count(), 1)
        receipt = Receipt.objects.get()
        self.assertEqual(receipt.created_by, self.admin_user)
        self.assertEqual(receipt.items.count(), 2)
        self.assertEqual(self.movements_of(receipt).count(), 2)
        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('10'))

        # تعديل كمية البند الأول
        pine_item = receipt.items.get(product=self.pine)
        mdf_item = receipt.items.get(product=self.mdf)
        change_url = reverse('admin:inventory_receipt_change', args=[receipt.pk])
        data = {
            'branch': self.warehouse.pk,
            'date': self.today.isoformat(),
            'source_note': 'شحنة 1',
            **self.management_form('items', 2, 2),
            'items-0-id': pine_item.pk,
            'items-0-receipt': receipt.pk,
            'items-0-product': self.pine.pk,
            'items-0-qty': '15',
            'items-1-id': mdf_item.pk,
            'items-1-receipt': receipt.pk,
            'items-1-product': self.mdf.pk,
            'items-1-qty': '4',
        }
        response = self.client.post(change_url, data)
        self.assertEqual(response.status_code, 302)

        movements = self.movements_of(receipt)
        self.assertEqual(movements.count(), 2)
        self.assertEqual(movements.get(product=self.pine).qty, Decimal('15'))
        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('15'))
        self.assertEqual(stock_balance(self.warehouse, self.mdf), Decimal('4'))

    # 9
    def test_admin_transfer_to_same_branch_is_rejected(self):
        url = reverse('admin:inventory_transfer_add')
        data = {
            'from_branch': self.shop.pk,
            'to_branch': self.shop.pk,
            'date': self.today.isoformat(),
            'note': '',
            **self.management_form('items', 1, 0),
            'items-0-product': self.pine.pk,
            'items-0-qty': '3',
        }
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'لا يمكن التحويل من الفرع إلى نفسه.')
        self.assertEqual(Transfer.objects.count(), 0)
        self.assertEqual(TransferItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.count(), 0)

    # 10
    def test_stock_movement_admin_has_no_add(self):
        changelist = self.client.get(reverse('admin:inventory_stockmovement_changelist'))
        self.assertEqual(changelist.status_code, 200)
        add_url = reverse('admin:inventory_stockmovement_add')
        self.assertNotContains(changelist, f'href="{add_url}"')
        self.assertFalse(changelist.context['has_add_permission'])

        response = self.client.get(add_url)
        self.assertEqual(response.status_code, 403)

        # GET مباشر بالرابط الحرفي، دون الاعتماد على reverse
        self.assertEqual(add_url, reverse('admin:inventory_stockmovement_add'))
        response = self.client.get(reverse('admin:inventory_stockmovement_add'))
        self.assertEqual(response.status_code, 403)

    # 11
    def test_admin_delete_receipt_item_removes_its_movement(self):
        add_opening_stock(self.warehouse, self.mdf, Decimal('3'), self.today)
        mdf_before = stock_balance(self.warehouse, self.mdf)

        receipt = self.make_receipt(self.warehouse, [(self.pine, '10'), (self.mdf, '5')])
        post_receipt(receipt)
        self.assertEqual(stock_balance(self.warehouse, self.mdf), mdf_before + Decimal('5'))
        pine_item = receipt.items.get(product=self.pine)
        mdf_item = receipt.items.get(product=self.mdf)

        change_url = reverse('admin:inventory_receipt_change', args=[receipt.pk])
        data = {
            'branch': self.warehouse.pk,
            'date': self.today.isoformat(),
            'source_note': '',
            **self.management_form('items', 2, 2),
            'items-0-id': pine_item.pk,
            'items-0-receipt': receipt.pk,
            'items-0-product': self.pine.pk,
            'items-0-qty': '10',
            'items-1-id': mdf_item.pk,
            'items-1-receipt': receipt.pk,
            'items-1-product': self.mdf.pk,
            'items-1-qty': '5',
            'items-1-DELETE': 'on',
        }
        response = self.client.post(change_url, data)
        self.assertEqual(response.status_code, 302)

        # البند المحذوف وحركته اختفيا، ورصيد صنفه عاد
        self.assertFalse(ReceiptItem.objects.filter(pk=mdf_item.pk).exists())
        movements = self.movements_of(receipt)
        self.assertFalse(movements.filter(product=self.mdf).exists())
        self.assertEqual(stock_balance(self.warehouse, self.mdf), mdf_before)

        # البند الآخر وحركته كما هما (الكمية والفرع والنوع)
        pine_item.refresh_from_db()
        self.assertEqual(pine_item.qty, Decimal('10'))
        self.assertEqual(movements.count(), 1)
        pine_movement = movements.get(product=self.pine)
        self.assertEqual(pine_movement.qty, Decimal('10'))
        self.assertEqual(pine_movement.branch, self.warehouse)
        self.assertEqual(pine_movement.kind, StockMovement.Kind.RECEIPT)
        self.assertEqual(stock_balance(self.warehouse, self.pine), Decimal('10'))

    # 12
    def test_admin_add_receipt_redirects_to_its_change_page(self):
        data = {
            'branch': self.warehouse.pk,
            'date': self.today.isoformat(),
            'source_note': '',
            **self.management_form('items', 1, 0),
            'items-0-product': self.pine.pk,
            'items-0-qty': '4',
        }
        response = self.client.post(reverse('admin:inventory_receipt_add'), data)
        receipt = Receipt.objects.get()
        self.assertRedirects(response, reverse('admin:inventory_receipt_change', args=[receipt.pk]))

    # 13
    def test_movement_list_document_column_links_to_source(self):
        add_opening_stock(self.warehouse, self.mdf, Decimal('3'), self.today)
        receipt = self.make_receipt(self.warehouse, [(self.pine, '10')])
        post_receipt(receipt)

        response = self.client.get(reverse('admin:inventory_stockmovement_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'column-document')
        self.assertNotContains(response, 'column-source')
        self.assertContains(response, 'المستند')
        receipt_url = reverse('admin:inventory_receipt_change', args=[receipt.pk])
        self.assertContains(response, f'<a href="{receipt_url}">{receipt}</a>', html=True)

        # الرصيد الافتتاحي: خلية المستند فارغة
        opening = StockMovement.objects.get(kind=StockMovement.Kind.OPENING)
        admin_obj = response.context['cl'].model_admin
        self.assertEqual(admin_obj.document(opening), '')

    # 14
    def test_movement_qty_shown_ltr_with_sign_and_color(self):
        add_opening_stock(self.warehouse, self.pine, Decimal('40'), self.today)
        transfer = Transfer.objects.create(from_branch=self.warehouse, to_branch=self.shop, date=self.today)
        TransferItem.objects.create(transfer=transfer, product=self.pine, qty=Decimal('37'))
        post_transfer(transfer)
        response = self.client.get(reverse('admin:inventory_stockmovement_changelist'))
        # اللون بأصناف CSS (core/static/core/dashboard.css: .dash-qty-neg أحمر و .dash-qty-pos أخضر)
        self.assertContains(response, '<span dir="ltr" class="num dash-qty-neg">-37.000</span>', html=True)
        self.assertContains(response, '<span dir="ltr" class="num dash-qty-pos">37.000</span>', html=True)


# ---------------------------------------------------------------- stock pages access

class StockPagesAccessTests(TestCase):
    """شروط الوصول المكتوبة فوق stock_report و stock_print و stock_export في views.py."""
    NAMES = ('stock', 'stock_print', 'stock_export')

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        view_perm = Permission.objects.get(content_type__app_label='inventory', codename='view_stockmovement')
        export_perm = Permission.objects.get(content_type__app_label='inventory', codename='export_stock_report')

        cls.not_staff = User.objects.create_user('not_staff', password='pass12345')
        cls.not_staff.user_permissions.add(view_perm, export_perm)   # الصلاحية وحدها لا تكفي بلا is_staff
        cls.staff_no_perm = User.objects.create_user('staff_no_perm', password='pass12345', is_staff=True)
        cls.staff_view = User.objects.create_user('staff_view', password='pass12345', is_staff=True)
        cls.staff_view.user_permissions.add(view_perm)
        cls.staff_export = User.objects.create_user('staff_export', password='pass12345', is_staff=True)
        cls.staff_export.user_permissions.add(view_perm, export_perm)
        cls.superuser = get_user_model().objects.create_superuser('boss', password='pass12345')

    def url(self, name):
        return reverse(f'inventory:{name}')

    def assert_admin_login_redirect(self, response, url):
        self.assertRedirects(response, f"{reverse('admin:login')}?next={url}", fetch_redirect_response=False)

    def test_anonymous_redirected_to_admin_login(self):
        for name in self.NAMES:
            with self.subTest(name):
                url = self.url(name)
                self.assert_admin_login_redirect(self.client.get(url), url)

    def test_non_staff_redirected_to_admin_login(self):
        self.client.force_login(self.not_staff)
        for name in self.NAMES:
            with self.subTest(name):
                url = self.url(name)
                self.assert_admin_login_redirect(self.client.get(url), url)

    def test_staff_without_stock_permission_gets_403(self):
        self.client.force_login(self.staff_no_perm)
        for name in self.NAMES:
            with self.subTest(name):
                self.assertEqual(self.client.get(self.url(name)).status_code, 403)

    def test_staff_with_view_only(self):
        self.client.force_login(self.staff_view)
        self.assertEqual(self.client.get(self.url('stock')).status_code, 200)
        self.assertEqual(self.client.get(self.url('stock_print')).status_code, 403)
        self.assertEqual(self.client.get(self.url('stock_export')).status_code, 403)

    def test_staff_with_view_and_export(self):
        self.client.force_login(self.staff_export)
        for name in self.NAMES:
            with self.subTest(name):
                self.assertEqual(self.client.get(self.url(name)).status_code, 200)
        response = self.client.get(self.url('stock_export'))
        self.assertTrue(response['Content-Type'].startswith('text/csv'))

    def test_superuser_gets_all(self):
        self.client.force_login(self.superuser)
        for name in self.NAMES:
            with self.subTest(name):
                response = self.client.get(self.url(name))
                self.assertEqual(response.status_code, 200)
                self.assertIn('no-store', response['Cache-Control'])   # never_cache

    def test_post_not_allowed(self):
        for user in (None, self.superuser):
            if user:
                self.client.force_login(user)
            for name in self.NAMES:
                with self.subTest(name=name, user=user):
                    self.assertEqual(self.client.post(self.url(name)).status_code, 405)
