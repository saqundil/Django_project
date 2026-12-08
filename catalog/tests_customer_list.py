"""M2 في تقرير الفحص: قائمة الزبائن كانت تحسب رصيد كل زبون باستعلامات منفصلة (N+1).
الآن الرصيد داخل استعلام القائمة نفسه (core/kpis.py: customers_with_balance)، فعدد الاستعلامات ثابت
مهما زاد عدد الزبائن، والرصيد يساوي customer_balance تمامًا."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.services import add_opening_stock
from sales.models import Payment, Sale, SaleItem
from sales.services import create_sale_return, customer_balance, post_sale

D = Decimal
URL = reverse('admin:catalog_customer_changelist')


class CustomerListQueriesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')
        cls.shop = Branch.objects.create(name='الفرع')
        cls.pine = Product.objects.create(name='خشب سويدي')
        add_opening_stock(cls.shop, cls.pine, D('100000'), cls.today)

    def add_customers(self, count, start=0):
        """زبائن لكل منهم فاتورة حساب ومدفوع عند البيع ودفعة ومرتجع: كل أجزاء معادلة الرصيد."""
        for n in range(start, start + count):
            customer = Customer.objects.create(name=f'زبون {n:03d}', opening_balance=D(n))
            sale = Sale.objects.create(branch=self.shop, kind=Sale.Kind.CREDIT, customer=customer, date=self.today,
                                       paid_at_sale=D('5'), created_by=self.admin)
            item = SaleItem.objects.create(sale=sale, product=self.pine, qty=D('4'), unit_price=D('10'))
            post_sale(sale)
            Payment.objects.create(customer=customer, branch=self.shop, date=self.today, amount=D('3'),
                                   created_by=self.admin)
            create_sale_return(sale, {item.pk: D('1')}, self.admin, self.today, 'تالف')

    def count_queries(self):
        self.client.force_login(self.admin)
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        return len(queries), response

    def test_query_count_does_not_grow_with_customers(self):
        self.add_customers(2)
        few, _ = self.count_queries()
        self.add_customers(23, start=2)
        many, response = self.count_queries()
        self.assertEqual(len(response.context['cl'].result_list), 25)
        self.assertEqual(few, many, f'2 زبائن: {few} استعلام، 25 زبونًا: {many}')

    def test_balances_match_customer_balance(self):
        self.add_customers(3)
        _, response = self.count_queries()
        for customer in response.context['cl'].result_list:
            with self.subTest(customer=customer.name):
                expected = customer_balance(customer)          # n + 40 − 5 − 3 − 10
                self.assertEqual(expected, customer.opening_balance + D('22'))
                self.assertEqual(Decimal(customer.balance).quantize(D('0.001')), expected)

    def test_sort_by_balance(self):
        self.add_customers(3)
        self.client.force_login(self.admin)
        response = self.client.get(URL, {'o': '-3'})   # العمود الثالث: الرصيد الحالي، تنازليًا
        names = [c.name for c in response.context['cl'].result_list]
        self.assertEqual(names, ['زبون 002', 'زبون 001', 'زبون 000'])

    def test_change_page_still_shows_balance(self):
        self.add_customers(1)
        customer = Customer.objects.get()
        self.client.force_login(self.admin)
        page = self.client.get(reverse('admin:catalog_customer_change', args=[customer.pk]))
        self.assertContains(page, '22.000')
