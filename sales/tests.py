from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.models import StockMovement
from inventory.services import add_opening_stock, stock_balance

from .models import Sale, SaleItem
from .services import post_sale


class SalesTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.shop = Branch.objects.create(name='فرع المدينة', kind=Branch.Kind.SHOP)
        cls.pine = Product.objects.create(name='خشب صنوبر', default_price=Decimal('12.500'))
        cls.mdf = Product.objects.create(name='لوح MDF', default_price=Decimal('8'))
        cls.customer = Customer.objects.create(name='أبو أحمد')
        cls.today = timezone.localdate()

    def movements_of(self, doc):
        ct = ContentType.objects.get_for_model(doc)
        return StockMovement.objects.filter(content_type=ct, object_id=doc.pk)

    def stock(self, product, qty):
        add_opening_stock(self.shop, product, Decimal(qty), self.today)

    def make_sale(self, items, discount='0', kind=Sale.Kind.CASH, customer=None):
        sale = Sale.objects.create(branch=self.shop, kind=kind, customer=customer,
                                   date=self.today, discount=Decimal(discount))
        for product, qty, price in items:
            SaleItem.objects.create(sale=sale, product=product,
                                    qty=Decimal(qty), unit_price=Decimal(price))
        return sale


# ---------------------------------------------------------------- services

class SaleTotalsTests(SalesTestBase):

    # 1
    def test_line_total_rounded_and_total_is_sum_minus_discount(self):
        self.stock(self.pine, '100')
        self.stock(self.mdf, '100')
        sale = self.make_sale([
            (self.pine, '2.5', '1.333'),   # 3.3325 → 3.333 (ROUND_HALF_UP)
            (self.mdf, '3', '10.250'),     # 30.750
        ], discount='1.5')

        pine_item = sale.items.get(product=self.pine)
        mdf_item = sale.items.get(product=self.mdf)
        pine_item.refresh_from_db()
        mdf_item.refresh_from_db()
        self.assertEqual(pine_item.line_total, Decimal('3.333'))
        self.assertEqual(mdf_item.line_total, Decimal('30.750'))

        post_sale(sale)
        sale.refresh_from_db()
        self.assertEqual(sale.total, Decimal('3.333') + Decimal('30.750') - Decimal('1.5'))
        self.assertEqual(sale.total, Decimal('32.583'))


class SaleMovementTests(SalesTestBase):

    # 2
    def test_post_sale_creates_negative_movements_and_reduces_balance(self):
        self.stock(self.pine, '20')
        self.stock(self.mdf, '10')
        sale = self.make_sale([(self.pine, '5', '12'), (self.mdf, '2.5', '8')])
        warnings = post_sale(sale)

        self.assertEqual(warnings, [])
        movements = self.movements_of(sale)
        self.assertEqual(movements.count(), 2)
        for m in movements:
            self.assertEqual(m.kind, StockMovement.Kind.SALE)
            self.assertEqual(m.branch, self.shop)
        self.assertEqual(movements.get(product=self.pine).qty, Decimal('-5'))
        self.assertEqual(movements.get(product=self.mdf).qty, Decimal('-2.5'))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('15'))
        self.assertEqual(stock_balance(self.shop, self.mdf), Decimal('7.5'))

    # 3
    def test_repost_after_qty_change_updates_without_duplicates(self):
        self.stock(self.pine, '20')
        self.stock(self.mdf, '10')
        sale = self.make_sale([(self.pine, '5', '12'), (self.mdf, '2', '8')])
        post_sale(sale)
        sale.refresh_from_db()
        self.assertEqual(sale.total, Decimal('76'))

        item = sale.items.get(product=self.pine)
        item.qty = Decimal('8')
        item.save()
        post_sale(sale)
        sale.refresh_from_db()

        movements = self.movements_of(sale)
        self.assertEqual(movements.count(), 2)
        self.assertEqual(movements.get(product=self.pine).qty, Decimal('-8'))
        self.assertEqual(sale.total, Decimal('112'))  # 8×12 + 2×8
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('12'))
        self.assertEqual(stock_balance(self.shop, self.mdf), Decimal('8'))


class SaleWarningTests(SalesTestBase):

    # 4
    def test_overselling_is_saved_and_warns_with_product_name(self):
        self.stock(self.pine, '3')
        sale = self.make_sale([(self.pine, '5', '12')])
        warnings = post_sale(sale)

        self.assertTrue(Sale.objects.filter(pk=sale.pk).exists())
        self.assertEqual(self.movements_of(sale).get().qty, Decimal('-5'))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('-2'))
        self.assertEqual(len(warnings), 1)
        self.assertIn(self.pine.name, warnings[0])

    # 5
    def test_duplicate_product_lines_give_single_warning(self):
        self.stock(self.pine, '3')
        sale = self.make_sale([(self.pine, '2', '12'), (self.pine, '4', '12')])
        warnings = post_sale(sale)

        self.assertEqual(self.movements_of(sale).count(), 2)
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('-3'))
        pine_warnings = [w for w in warnings if self.pine.name in w]
        self.assertEqual(len(pine_warnings), 1)

    # 6
    def test_discount_larger_than_subtotal_warns(self):
        self.stock(self.pine, '10')
        sale = self.make_sale([(self.pine, '1', '12')], discount='20')
        warnings = post_sale(sale)

        sale.refresh_from_db()
        self.assertEqual(sale.total, Decimal('-8'))
        self.assertEqual(len(warnings), 1)
        self.assertIn('الخصم', warnings[0])


class SaleValidationTests(SalesTestBase):

    # 7
    def test_credit_sale_without_customer_fails_on_customer(self):
        sale = Sale(branch=self.shop, kind=Sale.Kind.CREDIT, customer=None, date=self.today)
        with self.assertRaises(ValidationError) as ctx:
            sale.full_clean()
        self.assertIn('customer', ctx.exception.message_dict)

    # 8
    def test_cash_sale_with_paid_at_sale_fails_on_paid_at_sale(self):
        sale = Sale(branch=self.shop, kind=Sale.Kind.CASH, date=self.today,
                    paid_at_sale=Decimal('5'))
        with self.assertRaises(ValidationError) as ctx:
            sale.full_clean()
        self.assertIn('paid_at_sale', ctx.exception.message_dict)


# ---------------------------------------------------------------- admin

class SaleAdminTests(SalesTestBase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='pass12345'
        )

    def setUp(self):
        self.client.force_login(self.admin_user)
        self.add_url = reverse('admin:sales_sale_add')

    def sale_data(self, items, kind=Sale.Kind.CASH, customer='', discount='0', paid_at_sale='0'):
        data = {
            'branch': self.shop.pk,
            'kind': kind,
            'customer': customer,
            'date': self.today.isoformat(),
            'discount': discount,
            'paid_at_sale': paid_at_sale,
            'note': '',
            'items-TOTAL_FORMS': str(len(items)),
            'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000',
        }
        for i, (product, qty, price) in enumerate(items):
            data[f'items-{i}-product'] = product.pk
            data[f'items-{i}-qty'] = qty
            data[f'items-{i}-unit_price'] = price
        return data

    # 9
    def test_admin_add_cash_sale_saves_movements_creator_and_total(self):
        self.stock(self.pine, '20')
        self.stock(self.mdf, '20')
        data = self.sale_data([(self.pine, '2', '12.5'), (self.mdf, '3', '8')], discount='1')
        response = self.client.post(self.add_url, data)
        self.assertEqual(response.status_code, 302)

        sale = Sale.objects.get()
        self.assertEqual(sale.created_by, self.admin_user)
        self.assertEqual(sale.items.count(), 2)
        self.assertEqual(sale.total, Decimal('48'))  # 25 + 24 − 1
        movements = self.movements_of(sale)
        self.assertEqual(movements.count(), 2)
        self.assertEqual(movements.get(product=self.pine).qty, Decimal('-2'))
        self.assertEqual(stock_balance(self.shop, self.mdf), Decimal('17'))

    # 10
    def test_admin_overselling_saves_and_shows_warning_message(self):
        self.stock(self.pine, '1')
        data = self.sale_data([(self.pine, '4', '12')])
        response = self.client.post(self.add_url, data, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('-3'))

        warning_msgs = [m for m in response.context['messages'] if m.level == messages.WARNING]
        self.assertEqual(len(warning_msgs), 1)
        self.assertIn(self.pine.name, warning_msgs[0].message)
        self.assertContains(response, self.pine.name)

    # 11
    def test_admin_credit_sale_without_customer_is_rejected(self):
        self.stock(self.pine, '10')
        data = self.sale_data([(self.pine, '1', '12')], kind=Sale.Kind.CREDIT, customer='')
        response = self.client.post(self.add_url, data)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'بيع الحساب يحتاج زبونًا.')
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertFalse(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).exists())
