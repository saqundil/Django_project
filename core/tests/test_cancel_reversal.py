"""K-01: إلغاء المستند لا يحذف حركات المخزون؛ يسجّل لكل حركة حركة عكسية بتاريخ الإلغاء.
فالتاريخ لا يُعاد كتابته: رصيد أي يوم قبل الإلغاء يبقى كما كان، وفروقات الجرد القديمة تبقى مطابقة."""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, connection, transaction
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.models import (Receipt, ReceiptItem, StockCount, StockCountItem, StockMovement, Transfer,
                              TransferItem)
from inventory.services import (add_opening_stock, clear_movements, post_receipt, post_stock_count,
                                post_transfer, reverse_movements, stock_balance)
from sales.models import Sale, SaleItem
from sales.services import create_sale_return, post_sale

from ..models import AuditLog
from ..services import cancel_document

D = Decimal
REVERSAL = StockMovement.Kind.REVERSAL


class ReversalBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('boss', 'boss@example.com', 'pass12345')
        cls.shop = Branch.objects.create(name='فرع القويسمة', kind=Branch.Kind.SHOP)
        cls.store = Branch.objects.create(name='مستودع ماركا', kind=Branch.Kind.WAREHOUSE)
        cls.pine = Product.objects.create(name='خشب صنوبر', default_price=D('10'))
        cls.customer = Customer.objects.create(name='أبو أحمد')
        cls.today = timezone.localdate()

    def day(self, offset):
        return self.today + timedelta(days=offset)

    def movements_of(self, doc):
        ct = ContentType.objects.get_for_model(doc)
        return StockMovement.objects.filter(content_type=ct, object_id=doc.pk)

    def receipt(self, qty, date, branch=None):
        receipt = Receipt.objects.create(branch=branch or self.store, date=date)
        ReceiptItem.objects.create(receipt=receipt, product=self.pine, qty=D(qty))
        post_receipt(receipt)
        return receipt

    def sale(self, qty, date):
        sale = Sale.objects.create(branch=self.shop, kind=Sale.Kind.CASH, date=date, created_by=self.admin)
        SaleItem.objects.create(sale=sale, product=self.pine, qty=D(qty), unit_price=D('10'))
        post_sale(sale)
        sale.refresh_from_db()
        return sale


class CancelKeepsHistoryTests(ReversalBase):

    def test_current_balance_after_cancel_equals_balance_before_document(self):
        add_opening_stock(self.store, self.pine, D('5'), self.day(-20))
        before = stock_balance(self.store, self.pine)
        receipt = self.receipt('40', self.day(-10))
        self.assertEqual(stock_balance(self.store, self.pine), before + D('40'))

        cancel_document(receipt, self.admin, 'شحنة مكررة')
        self.assertEqual(stock_balance(self.store, self.pine), before)

    def test_sale_and_transfer_current_balance_restored(self):
        add_opening_stock(self.store, self.pine, D('30'), self.day(-9))
        add_opening_stock(self.shop, self.pine, D('8'), self.day(-9))
        store_before, shop_before = stock_balance(self.store, self.pine), stock_balance(self.shop, self.pine)

        transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.day(-5))
        TransferItem.objects.create(transfer=transfer, product=self.pine, qty=D('12'))
        post_transfer(transfer)
        sale = self.sale('3', self.day(-2))

        cancel_document(sale, self.admin, 'خطأ')
        cancel_document(transfer, self.admin, 'لم يُنفّذ')
        self.assertEqual(stock_balance(self.store, self.pine), store_before)
        self.assertEqual(stock_balance(self.shop, self.pine), shop_before)

    def test_balance_of_a_day_before_cancel_is_unchanged(self):
        add_opening_stock(self.store, self.pine, D('5'), self.day(-20))
        receipt = self.receipt('40', self.day(-10))
        days = [self.day(n) for n in (-15, -10, -5, -1)]
        before = {d: stock_balance(self.store, self.pine, until=d) for d in days}

        cancel_document(receipt, self.admin, 'شحنة مكررة')

        for d in days:
            self.assertEqual(stock_balance(self.store, self.pine, until=d), before[d], d)
        self.assertEqual(stock_balance(self.store, self.pine, until=self.today), D('5'))
        reversal = self.movements_of(receipt).get(kind=REVERSAL)
        self.assertEqual(reversal.date, self.today)

    def test_old_stock_count_difference_still_matches(self):
        """جرد في يوم -5 وجد 40 والنظام 40 (فرق صفر). إلغاء سند التنزيل اليوم لا يجعل الجرد القديم خاطئًا."""
        receipt = self.receipt('40', self.day(-10))
        count = StockCount.objects.create(branch=self.store, kind=StockCount.Kind.COUNT, date=self.day(-5))
        StockCountItem.objects.create(count=count, product=self.pine, counted_qty=D('38'))
        post_stock_count(count)
        item = count.items.get()
        self.assertEqual((item.system_qty, item.difference), (D('40'), D('-2')))

        cancel_document(receipt, self.admin, 'شحنة مكررة')

        item.refresh_from_db()
        on_count_day = stock_balance(self.store, self.pine, until=count.date)
        self.assertEqual(on_count_day, D('38'))                       # 40 − 2، كما بعد الجرد مباشرة
        self.assertEqual(item.counted_qty - (on_count_day - item.difference), item.difference)
        self.assertEqual(item.system_qty, on_count_day - item.difference)

    def test_original_movements_stay_unchanged(self):
        receipt = self.receipt('40', self.day(-10))
        original = self.movements_of(receipt).get()
        snapshot = (original.pk, original.qty, original.date, original.kind, original.branch_id)

        cancel_document(receipt, self.admin, 'شحنة مكررة')

        original.refresh_from_db()
        self.assertEqual((original.pk, original.qty, original.date, original.kind, original.branch_id), snapshot)
        reversal = original.reversed_by
        self.assertEqual((reversal.kind, reversal.qty, reversal.branch_id, reversal.product_id),
                         (REVERSAL, D('-40'), self.store.pk, self.pine.pk))
        self.assertEqual((reversal.content_type_id, reversal.object_id), (original.content_type_id, receipt.pk))
        log = AuditLog.objects.get(action=AuditLog.Action.CANCEL, object_id=receipt.pk,
                                   content_type=ContentType.objects.get_for_model(Receipt))
        self.assertEqual(log.changes, {'reason': 'شحنة مكررة', 'reversals': 1})

    def test_future_dated_movement_reversed_on_its_own_date(self):
        """حركة بتاريخ بعد يوم الإلغاء تُعكس بتاريخها، فلا يظهر رصيد سالب بين اليومين."""
        receipt = self.receipt('6', self.day(2))
        cancel_document(receipt, self.admin, 'خطأ')
        self.assertEqual(self.movements_of(receipt).get(kind=REVERSAL).date, self.day(2))
        self.assertEqual(stock_balance(self.store, self.pine, until=self.day(1)), D('0'))

    def test_sale_return_cancel_is_reversed(self):
        add_opening_stock(self.shop, self.pine, D('10'), self.day(-3))
        sale = self.sale('4', self.day(-2))
        sale_return = create_sale_return(sale, {sale.items.get().pk: D('1')}, self.admin, self.today, 'تالف')
        self.assertEqual(stock_balance(self.shop, self.pine), D('7'))

        cancel_document(sale_return, self.admin, 'خطأ')
        self.assertEqual(stock_balance(self.shop, self.pine), D('6'))
        self.assertEqual(self.movements_of(sale_return).count(), 2)


class CancelOnceTests(ReversalBase):

    def test_repeated_cancel_is_rejected_without_duplicate_reversals(self):
        receipt = self.receipt('40', self.day(-1))
        cancel_document(receipt, self.admin, 'أول')
        with self.assertRaises(ValidationError):
            cancel_document(Receipt.objects.get(pk=receipt.pk), self.admin, 'ثانٍ')
        self.assertEqual(self.movements_of(receipt).filter(kind=REVERSAL).count(), 1)
        self.assertEqual(stock_balance(self.store, self.pine), D('0'))

    def test_reverse_movements_twice_adds_nothing(self):
        receipt = self.receipt('40', self.day(-1))
        self.assertEqual(reverse_movements(receipt, self.today), 1)
        self.assertEqual(reverse_movements(receipt, self.today), 0)
        self.assertEqual(self.movements_of(receipt).count(), 2)

    def test_database_rejects_second_reversal_of_same_movement(self):
        receipt = self.receipt('40', self.day(-1))
        original = self.movements_of(receipt).get()
        reverse_movements(receipt, self.today)
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockMovement.objects.create(branch=self.store, product=self.pine, qty=D('-40'), kind=REVERSAL,
                                         reverses=original)

    def test_cancel_failing_midway_leaves_nothing(self):
        receipt = self.receipt('40', self.day(-1))
        with mock.patch('core.services.audit.record', side_effect=RuntimeError('عطل')):
            with self.assertRaises(RuntimeError):
                cancel_document(receipt, self.admin, 'خطأ')
        receipt.refresh_from_db()
        self.assertFalse(receipt.is_cancelled)
        self.assertIsNone(receipt.cancelled_at)
        self.assertFalse(self.movements_of(receipt).filter(kind=REVERSAL).exists())
        self.assertEqual(stock_balance(self.store, self.pine), D('40'))
        self.assertFalse(AuditLog.objects.filter(action=AuditLog.Action.CANCEL).exists())


class ReversalCannotBeDeletedTests(ReversalBase):

    def test_clear_movements_refuses_cancelled_document(self):
        receipt = self.receipt('40', self.day(-1))
        cancel_document(receipt, self.admin, 'خطأ')
        with self.assertRaises(ValidationError):
            clear_movements(receipt)
        self.assertEqual(self.movements_of(receipt).count(), 2)

    def test_clear_movements_refuses_reversal_movements(self):
        """حتى لو أُعيدت حالة المستند إلى فعّال بطريقة ما، الحركة العكسية والحركة المعكوسة لا تُحذفان."""
        receipt = self.receipt('40', self.day(-1))
        cancel_document(receipt, self.admin, 'خطأ')
        Receipt.objects.filter(pk=receipt.pk).update(status=Receipt.Status.ACTIVE)
        receipt.refresh_from_db()
        with self.assertRaises(ValidationError):
            clear_movements(receipt)
        with self.assertRaises(ValidationError):
            post_receipt(receipt)
        self.assertEqual(self.movements_of(receipt).count(), 2)

    def test_admin_cannot_delete_any_movement(self):
        receipt = self.receipt('40', self.day(-1))
        cancel_document(receipt, self.admin, 'خطأ')
        model_admin = site._registry[StockMovement]
        request = RequestFactory().get('/')
        request.user = self.admin
        self.client.force_login(self.admin)
        for movement in self.movements_of(receipt):
            self.assertFalse(model_admin.has_delete_permission(request, movement))
            url = reverse('admin:inventory_stockmovement_delete', args=[movement.pk])
            self.assertEqual(self.client.post(url, {'post': 'yes'}).status_code, 403)
        self.assertEqual(self.movements_of(receipt).count(), 2)

    def test_admin_list_shows_reversed_movement_number(self):
        receipt = self.receipt('40', self.day(-1))
        original = self.movements_of(receipt).get()
        cancel_document(receipt, self.admin, 'خطأ')
        self.client.force_login(self.admin)
        page = self.client.get(reverse('admin:inventory_stockmovement_changelist'))
        self.assertContains(page, 'يعكس الحركة')
        self.assertContains(page, f'#{original.pk}')


class ReversalConstraintTests(ReversalBase):

    def test_reversal_without_source_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockMovement.objects.create(branch=self.store, product=self.pine, qty=D('1'), kind=REVERSAL)

    def test_other_kind_with_source_is_rejected(self):
        original = add_opening_stock(self.store, self.pine, D('5'), self.today)
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockMovement.objects.create(branch=self.store, product=self.pine, qty=D('-5'),
                                         kind=StockMovement.Kind.ADJUSTMENT, reverses=original)

    def test_valid_rows_are_accepted(self):
        original = add_opening_stock(self.store, self.pine, D('5'), self.today)
        StockMovement.objects.create(branch=self.store, product=self.pine, qty=D('-5'), kind=REVERSAL,
                                     reverses=original)
        self.assertEqual(stock_balance(self.store, self.pine), D('0'))


class SeedClearGuardTests(TestCase):

    @override_settings(DEBUG=False)
    def test_clear_refused_when_debug_is_false_even_with_force(self):
        for args in (['--clear'], ['--clear', '--force']):
            with self.assertRaisesMessage(CommandError, 'DEBUG = False'):
                call_command('seed', *args)

    @override_settings(DEBUG=True)
    def test_clear_refused_on_ocean_wood_database(self):
        with mock.patch.dict(connection.settings_dict, {'NAME': 'ocean_wood'}):
            for args in (['--clear'], ['--clear', '--force']):
                with self.assertRaisesMessage(CommandError, 'ocean_wood'):
                    call_command('seed', *args)
