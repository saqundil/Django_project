"""M6 في تقرير الفحص: الفروع والأصناف غير الفعّالة لا تظهر في قوائم الإدخال (سند التنزيل، والتحويل، والجرد،
والدفعة)، والمرسَل منها يُرفض. المستندات القديمة بها تبقى تُعرض، وفلاتر القوائم تبقى تعرضها."""
import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from sales.models import Payment

from ..models import Receipt, ReceiptItem, StockCount, Transfer
from ..services import add_opening_stock, post_receipt

D = Decimal


class ActiveChoicesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')
        cls.shop = Branch.objects.create(name='فرع الوسط')
        cls.store = Branch.objects.create(name='المستودع')
        cls.closed = Branch.objects.create(name='فرع مغلق قديم', is_active=False)
        cls.pine = Product.objects.create(name='خشب سويدي فعال')
        cls.old = Product.objects.create(name='خشب متوقف قديم', is_active=False)
        cls.customer = Customer.objects.create(name='زبون')
        add_opening_stock(cls.store, cls.pine, D('50'), cls.today)

    def setUp(self):
        self.client.force_login(self.admin)

    def page(self, name):
        return self.client.get(reverse(f'admin:{name}_add')).content.decode()

    def test_add_pages_hide_inactive_branches(self):
        for name in ('inventory_receipt', 'inventory_transfer', 'inventory_stockcount', 'sales_payment'):
            with self.subTest(page=name):
                html = self.page(name)
                self.assertIn(self.shop.name, html)
                self.assertNotIn(self.closed.name, html)

    def autocomplete(self, model_name, term='خشب'):
        response = self.client.get(reverse('admin:autocomplete'), {
            'app_label': 'inventory', 'model_name': model_name, 'field_name': 'product', 'term': term})
        self.assertEqual(response.status_code, 200)
        return {row['text'] for row in json.loads(response.content)['results']}

    def test_product_search_hides_inactive_in_documents(self):
        for model_name in ('receiptitem', 'transferitem', 'stockcountitem'):
            with self.subTest(model=model_name):
                names = self.autocomplete(model_name)
                self.assertIn(self.pine.name, names)
                self.assertNotIn(self.old.name, names)

    def test_product_list_still_shows_inactive(self):
        """صفحة الأصناف نفسها تعرض المتوقف (لإعادة تفعيله)."""
        self.assertContains(self.client.get(reverse('admin:catalog_product_changelist')), self.old.name)

    def post_receipt(self, branch, product):
        return self.client.post(reverse('admin:inventory_receipt_add'), {
            'branch': branch.pk, 'date': self.today.isoformat(), 'source_note': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': product.pk, 'items-0-qty': '5'})

    def test_posting_inactive_branch_or_product_is_rejected(self):
        for branch, product in ((self.closed, self.pine), (self.shop, self.old)):
            with self.subTest(branch=branch.name, product=product.name):
                response = self.post_receipt(branch, product)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'انتق خياراً صحيحاً')
        self.assertFalse(Receipt.objects.exists())
        self.assertEqual(self.post_receipt(self.shop, self.pine).status_code, 302)

    def test_transfer_to_inactive_branch_is_rejected(self):
        response = self.client.post(reverse('admin:inventory_transfer_add'), {
            'from_branch': self.store.pk, 'to_branch': self.closed.pk, 'date': self.today.isoformat(), 'note': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': self.pine.pk, 'items-0-qty': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Transfer.objects.exists())

    def test_stock_count_rejects_inactive_product(self):
        response = self.client.post(reverse('admin:inventory_stockcount_add'), {
            'kind': 'count', 'branch': self.shop.pk, 'date': self.today.isoformat(), 'note': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': self.old.pk, 'items-0-counted_qty': '1'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(StockCount.objects.exists())

    def test_inactive_customer_can_still_pay(self):
        """قرار المرحلة الثانية (4): الزبون المعطّل يسدّد دينه القديم؛ القيد على فرع الدفعة وحده."""
        from sales.services import customer_balance
        old = Customer.objects.create(name='زبون معطل قديم', opening_balance=D('80'), is_active=False)
        found = self.client.get(reverse('admin:autocomplete'), {
            'term': 'معطل', 'app_label': 'sales', 'model_name': 'payment', 'field_name': 'customer'}).json()
        self.assertIn(str(old.pk), [row['id'] for row in found['results']])
        response = self.client.post(reverse('admin:sales_payment_add'), {
            'customer': old.pk, 'branch': self.shop.pk, 'date': self.today.isoformat(),
            'amount': '30', 'method': 'cash', 'note': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Payment.objects.get().customer, old)
        self.assertEqual(customer_balance(old), D('50'))

    def test_payment_to_inactive_branch_is_rejected(self):
        response = self.client.post(reverse('admin:sales_payment_add'), {
            'customer': self.customer.pk, 'branch': self.closed.pk, 'date': self.today.isoformat(),
            'amount': '10', 'method': 'cash', 'note': ''})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Payment.objects.exists())

    def test_old_document_with_now_inactive_branch_and_product_still_opens(self):
        branch = Branch.objects.create(name='فرع سيُغلق')
        product = Product.objects.create(name='صنف سيتوقف')
        receipt = Receipt.objects.create(branch=branch, date=self.today, created_by=self.admin)
        ReceiptItem.objects.create(receipt=receipt, product=product, qty=D('2'))
        post_receipt(receipt)
        Branch.objects.filter(pk=branch.pk).update(is_active=False)
        Product.objects.filter(pk=product.pk).update(is_active=False)
        page = self.client.get(reverse('admin:inventory_receipt_change', args=[receipt.pk]))
        self.assertContains(page, 'فرع سيُغلق')
        self.assertContains(page, 'صنف سيتوقف')
        # وفلتر الفرع في القائمة ما زال يعرض الفرع المغلق لتصفية سنداته القديمة
        self.assertContains(self.client.get(reverse('admin:inventory_receipt_changelist')), 'فرع سيُغلق')
