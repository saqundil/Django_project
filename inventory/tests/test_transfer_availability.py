"""H1 في تقرير الفحص: لا تحويل بأكثر من الكمية المتوفرة في الفرع المرسِل.
الحالة الحدّية من التقرير: تحويل 99 من فرع رصيده صفر كان يُقبل بصمت، فيصير رصيد المرسِل −99
ويُضاف للمستقبِل 99 لوحًا وهميًا. القاعدة في inventory/services.py: transfer_shortages."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product

from ..models import StockMovement, Transfer, TransferItem
from ..services import add_opening_stock, post_transfer, stock_balance, transfer_shortages

D = Decimal


class TransferAvailabilityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.store = Branch.objects.create(name='المستودع', kind=Branch.Kind.WAREHOUSE)
        cls.shop = Branch.objects.create(name='الفرع')
        cls.empty = Branch.objects.create(name='فرع فارغ')
        cls.pine = Product.objects.create(name='خشب سويدي', unit='لوح')
        cls.mdf = Product.objects.create(name='MDF', unit='لوح')
        add_opening_stock(cls.store, cls.pine, D('10'), cls.today)
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')

    def make_transfer(self, from_branch, items):
        transfer = Transfer.objects.create(from_branch=from_branch, to_branch=self.shop, date=self.today)
        for product, qty in items:
            TransferItem.objects.create(transfer=transfer, product=product, qty=D(qty))
        return transfer

    # ---- القاعدة نفسها

    def test_shortage_message_names_product_branch_and_available(self):
        messages = transfer_shortages(self.store, [(self.pine, D('12'))])
        self.assertEqual(messages, ['لا يمكن تحويل 12 لوح من "خشب سويدي": المتوفر في المستودع 10 فقط.'])

    def test_exact_available_quantity_is_allowed(self):
        self.assertEqual(transfer_shortages(self.store, [(self.pine, D('10'))]), [])

    def test_same_product_on_two_lines_is_summed(self):
        self.assertEqual(transfer_shortages(self.store, [(self.pine, D('6')), (self.pine, D('4'))]), [])
        self.assertEqual(len(transfer_shortages(self.store, [(self.pine, D('6')), (self.pine, D('5'))])), 1)

    def test_product_never_in_branch_has_zero_available(self):
        messages = transfer_shortages(self.store, [(self.mdf, D('0.001'))])
        self.assertIn('المتوفر في المستودع 0 فقط', messages[0])

    # ---- post_transfer (حزام أمان خلف نموذج الإدارة)

    def test_report_case_99_from_empty_branch_is_rejected(self):
        transfer = self.make_transfer(self.empty, [(self.pine, '99')])
        with self.assertRaises(ValidationError):
            post_transfer(transfer)
        self.assertFalse(StockMovement.objects.filter(object_id=transfer.pk,
                                                      kind__startswith='transfer').exists())
        self.assertEqual(stock_balance(self.empty, self.pine), D('0'))
        self.assertEqual(stock_balance(self.shop, self.pine), D('0'))

    def test_allowed_transfer_moves_stock(self):
        post_transfer(self.make_transfer(self.store, [(self.pine, '10')]))
        self.assertEqual(stock_balance(self.store, self.pine), D('0'))
        self.assertEqual(stock_balance(self.shop, self.pine), D('10'))

    def test_second_transfer_sees_first_one(self):
        post_transfer(self.make_transfer(self.store, [(self.pine, '7')]))
        with self.assertRaises(ValidationError):
            post_transfer(self.make_transfer(self.store, [(self.pine, '4')]))
        self.assertEqual(stock_balance(self.store, self.pine), D('3'))

    def test_cancelled_transfer_is_not_checked(self):
        transfer = self.make_transfer(self.empty, [(self.pine, '99')])
        transfer.status = Transfer.Status.CANCELLED
        self.assertIsNone(post_transfer(transfer))

    # ---- شاشة الإضافة في اللوحة

    def post_add(self, from_branch, qty_lines):
        data = {'from_branch': from_branch.pk, 'to_branch': self.shop.pk, 'date': self.today.isoformat(),
                'note': '', 'items-TOTAL_FORMS': str(len(qty_lines)), 'items-INITIAL_FORMS': '0',
                'items-MIN_NUM_FORMS': '1', 'items-MAX_NUM_FORMS': '1000'}
        for n, (product, qty) in enumerate(qty_lines):
            data[f'items-{n}-product'] = product.pk
            data[f'items-{n}-qty'] = qty
        self.client.force_login(self.admin)
        return self.client.post(reverse('admin:inventory_transfer_add'), data)

    def test_admin_shows_message_and_saves_nothing(self):
        response = self.post_add(self.store, [(self.pine, '8'), (self.pine, '5')])
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'لا يمكن تحويل 13 لوح من')
        self.assertContains(response, 'المتوفر في المستودع 10 فقط')
        self.assertEqual(Transfer.objects.count(), 0)
        self.assertEqual(stock_balance(self.store, self.pine), D('10'))

    def test_admin_allowed_transfer_is_saved(self):
        response = self.post_add(self.store, [(self.pine, '10')])
        self.assertEqual(response.status_code, 302)
        self.assertEqual(stock_balance(self.shop, self.pine), D('10'))

    def test_admin_same_branch_error_still_shown_first(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse('admin:inventory_transfer_add'), {
            'from_branch': self.store.pk, 'to_branch': self.store.pk, 'date': self.today.isoformat(),
            'note': '', 'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': self.pine.pk, 'items-0-qty': '3'})
        self.assertContains(response, 'لا يمكن التحويل من الفرع إلى نفسه.')
        self.assertEqual(Transfer.objects.count(), 0)
