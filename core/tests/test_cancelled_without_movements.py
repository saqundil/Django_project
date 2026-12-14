"""الأمر cancelled_without_movements: يعدّ المستندات الملغاة التي فقدت حركاتها (قبل K-01)، ولا يغيّر شيئًا."""
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import InternalError, connection
from django.db.utils import DatabaseError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from catalog.models import Branch, Product
from core.management.commands import cancelled_without_movements as command
from core.management.commands.cancelled_without_movements import cancelled_without_movements
from core.services import cancel_document
from inventory.models import Receipt, ReceiptItem, StockCount, StockCountItem, StockMovement
from inventory.services import add_opening_stock, post_receipt, post_stock_count

D = Decimal


def by_label(rows):
    return {model._meta.label: (missing, harmless) for model, missing, harmless in rows}


class CancelledWithoutMovementsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('boss', 'boss@example.com', 'pass12345')
        cls.store = Branch.objects.create(name='مستودع', kind=Branch.Kind.WAREHOUSE)
        cls.pine = Product.objects.create(name='خشب صنوبر')
        cls.today = timezone.localdate()

    def receipt(self, post=True):
        receipt = Receipt.objects.create(branch=self.store, date=self.today)
        ReceiptItem.objects.create(receipt=receipt, product=self.pine, qty=D('5'))
        if post:
            post_receipt(receipt)
        return receipt

    def test_counts_old_style_cancelled_document(self):
        """مستند أُلغي قبل K-01: ملغى وبنوده موجودة، وحركاته محذوفة."""
        old = self.receipt(post=False)
        Receipt.objects.filter(pk=old.pk).update(status=Receipt.Status.CANCELLED)
        new = self.receipt()
        cancel_document(new, self.admin, 'إلغاء بعد K-01')   # حركاته وعكسها باقية: لا يُعدّ
        self.receipt()                                       # فعّال: لا يُعدّ

        rows = by_label(cancelled_without_movements())
        self.assertEqual(rows['inventory.Receipt'], ([old.pk], []))
        self.assertEqual(set(rows), {'inventory.Receipt', 'inventory.Transfer', 'inventory.StockCount',
                                     'sales.Sale', 'sales.SaleReturn'})

    def test_stock_count_without_difference_is_listed_separately(self):
        add_opening_stock(self.store, self.pine, D('5'), self.today)
        count = StockCount.objects.create(branch=self.store, kind=StockCount.Kind.COUNT, date=self.today)
        StockCountItem.objects.create(count=count, product=self.pine, counted_qty=D('5'))
        post_stock_count(count)                              # فرق صفر: لا حركة
        cancel_document(count, self.admin, 'تكرار')

        self.assertEqual(by_label(cancelled_without_movements())['inventory.StockCount'], ([], [count.pk]))

    def test_output_and_nothing_changes(self):
        old = self.receipt(post=False)
        Receipt.objects.filter(pk=old.pk).update(status=Receipt.Status.CANCELLED)
        movements = StockMovement.objects.count()
        out = StringIO()
        call_command('cancelled_without_movements', '--ids', stdout=out)
        text = out.getvalue()
        self.assertIn('المجموع: 1', text)
        self.assertIn(f'#{old.pk}', text)
        self.assertEqual(StockMovement.objects.count(), movements)
        old.refresh_from_db()
        self.assertTrue(old.is_cancelled)

    def test_zero_message(self):
        out = StringIO()
        call_command('cancelled_without_movements', stdout=out)
        self.assertIn('المجموع: 0', out.getvalue())


class ReadOnlyTransactionTests(TransactionTestCase):
    """خارج transaction الاختبار: الأمر يفتح transaction للقراءة فقط، فأي كتابة ترفضها PostgreSQL."""

    def test_writes_are_refused_inside_the_command(self):
        def try_write():
            Branch.objects.create(name='كتابة ممنوعة')
            return []

        with mock.patch.object(command, 'cancelled_without_movements', side_effect=try_write):
            with self.assertRaises((InternalError, DatabaseError)):
                call_command('cancelled_without_movements', stdout=StringIO())
        self.assertFalse(Branch.objects.filter(name='كتابة ممنوعة').exists())
        self.assertFalse(connection.in_atomic_block)
