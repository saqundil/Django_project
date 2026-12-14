"""H6 في تقرير الفحص: سند التنزيل والتحويل للقراءة فقط بعد الحفظ، كالفاتورة والدفعة.
التصحيح بالإلغاء (يعكس حركات السند) ثم سند جديد صحيح. تعديل سند قديم كان يغيّر تاريخ المخزون بأثر رجعي."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product

from ..models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from ..services import add_opening_stock, post_receipt, post_transfer, stock_balance

D = Decimal


class LockedDocumentsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.store = Branch.objects.create(name='المستودع', kind=Branch.Kind.WAREHOUSE)
        cls.shop = Branch.objects.create(name='الفرع')
        cls.pine = Product.objects.create(name='خشب سويدي')
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')

    def setUp(self):
        self.client.force_login(self.admin)
        self.receipt = Receipt.objects.create(branch=self.store, date=self.today, created_by=self.admin)
        ReceiptItem.objects.create(receipt=self.receipt, product=self.pine, qty=D('10'))
        post_receipt(self.receipt)
        self.transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.today)
        TransferItem.objects.create(transfer=self.transfer, product=self.pine, qty=D('4'))
        post_transfer(self.transfer)

    def change_url(self, doc):
        return reverse(f'admin:inventory_{doc._meta.model_name}_change', args=[doc.pk])

    def test_saved_documents_open_read_only(self):
        for doc in (self.receipt, self.transfer):
            with self.subTest(doc=str(doc)):
                page = self.client.get(self.change_url(doc))
                self.assertEqual(page.status_code, 200)
                self.assertNotContains(page, 'name="_save"')
                self.assertNotContains(page, 'name="_continue"')
                self.assertNotContains(page, 'name="items-0-qty"')     # البند بلا حقل تعديل
                self.assertNotContains(page, 'name="items-0-DELETE"')  # ولا حذف
                self.assertNotContains(page, 'name="items-1-product"') # ولا أسطر جديدة

    def test_post_to_saved_receipt_is_forbidden_and_changes_nothing(self):
        item = self.receipt.items.get()
        response = self.client.post(self.change_url(self.receipt), {
            'branch': self.shop.pk, 'date': self.today.isoformat(), 'source_note': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '1', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-id': item.pk, 'items-0-receipt': self.receipt.pk,
            'items-0-product': self.pine.pk, 'items-0-qty': '99',
        })
        self.assertEqual(response.status_code, 403)
        self.receipt.refresh_from_db()
        self.assertEqual(self.receipt.branch, self.store)
        self.assertEqual(stock_balance(self.store, self.pine), D('6'))   # 10 − 4 المحوّلة

    def test_post_to_saved_transfer_is_forbidden(self):
        response = self.client.post(self.change_url(self.transfer), {
            'from_branch': self.store.pk, 'to_branch': self.shop.pk, 'date': self.today.isoformat(), 'note': '',
            'items-TOTAL_FORMS': '0', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '0',
            'items-MAX_NUM_FORMS': '1000',
        })
        self.assertEqual(response.status_code, 403)
        self.assertEqual(stock_balance(self.shop, self.pine), D('4'))

    def test_add_page_still_works(self):
        for model in ('receipt', 'transfer'):
            with self.subTest(model=model):
                page = self.client.get(reverse(f'admin:inventory_{model}_add'))
                self.assertEqual(page.status_code, 200)
                self.assertContains(page, 'name="_save"')
                self.assertContains(page, 'name="items-0-qty"')

    def test_cancel_button_still_shown(self):
        for doc in (self.receipt, self.transfer):
            with self.subTest(doc=str(doc)):
                cancel_url = reverse(f'admin:inventory_{doc._meta.model_name}_cancel', args=[doc.pk])
                self.assertContains(self.client.get(self.change_url(doc)), f'href="{cancel_url}"')

    def test_correction_is_cancel_then_new_document(self):
        """سند بـ 10 والصحيح 7: يُلغى السند (تُعكس حركاته)، ثم يُدخل سند جديد بـ 7."""
        self.client.post(reverse('admin:inventory_transfer_cancel', args=[self.transfer.pk]), {'reason': 'خطأ'})
        response = self.client.post(reverse('admin:inventory_receipt_cancel', args=[self.receipt.pk]),
                                    {'reason': 'الكمية الصحيحة 7'})
        self.assertRedirects(response, self.change_url(self.receipt))
        original = StockMovement.objects.get(object_id=self.receipt.pk, kind=StockMovement.Kind.RECEIPT)
        self.assertEqual(original.reversed_by.qty, -original.qty)   # K-01: الحركة باقية ولها عكس
        self.assertEqual(stock_balance(self.store, self.pine), D('0'))

        response = self.client.post(reverse('admin:inventory_receipt_add'), {
            'branch': self.store.pk, 'date': self.today.isoformat(), 'source_note': 'تصحيح',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': self.pine.pk, 'items-0-qty': '7',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(stock_balance(self.store, self.pine), D('7'))

    def test_cancelled_document_stays_read_only(self):
        add_opening_stock(self.store, self.pine, D('100'), self.today)
        self.client.post(reverse('admin:inventory_receipt_cancel', args=[self.receipt.pk]), {'reason': 'x'})
        page = self.client.get(self.change_url(self.receipt))
        self.assertNotContains(page, 'name="_save"')
        self.assertContains(page, 'x')
