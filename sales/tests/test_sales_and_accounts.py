import uuid
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.models import Receipt, StockMovement
from inventory.services import add_opening_stock, stock_balance

from ..models import Payment, Sale, SaleItem
from ..services import customer_balance, customer_statement, post_sale, suggest_price


class SalesTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.shop = Branch.objects.create(name='فرع المدينة', kind=Branch.Kind.SHOP)
        cls.pine = Product.objects.create(name='خشب صنوبر', default_price=Decimal('12.500'))
        cls.mdf = Product.objects.create(name='لوح MDF', default_price=Decimal('8'))
        cls.customer = Customer.objects.create(name='أبو أحمد')
        cls.today = timezone.localdate()
        # مُدخِل الفواتير في هذه الاختبارات: مدير يملك البيع بلا رصيد (H2)، فتبقى اختبارات تحذير الرصيد السالب
        # والأرصدة كما هي. قاعدة المنع نفسها في sales/tests/test_negative_stock.py.
        cls.manager = get_user_model().objects.create_superuser('sales_manager', password='x')

    def movements_of(self, doc):
        ct = ContentType.objects.get_for_model(doc)
        return StockMovement.objects.filter(content_type=ct, object_id=doc.pk)

    def stock(self, product, qty):
        add_opening_stock(self.shop, product, Decimal(qty), self.today)

    def make_sale(self, items, discount='0', kind=Sale.Kind.CASH, customer=None):
        sale = Sale.objects.create(branch=self.shop, kind=kind, customer=customer,
                                   date=self.today, discount=Decimal(discount), created_by=self.manager)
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
    def test_discount_larger_than_subtotal_is_rejected(self):
        """كان تحذيرًا بعد الحفظ وإجماليًا سالبًا؛ الآن يُرفض (sales/services.py: validate_sale_amounts).
        التفاصيل في sales/tests/test_amounts.py."""
        self.stock(self.pine, '10')
        sale = self.make_sale([(self.pine, '1', '12')], discount='20')
        with self.assertRaises(ValidationError) as ctx:
            post_sale(sale)
        self.assertIn('discount', ctx.exception.message_dict)
        self.assertEqual(self.movements_of(sale).count(), 0)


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


# ---------------------------------------------------------------- إنشاء الفاتورة

class SaleAdminTests(SalesTestBase):
    """إنشاء الفاتورة. كانت هذه الاختبارات تُرسل نموذج الأدمن (admin:sales_sale_add)؛ منذ إغلاقه
    (docs/FIXES.md البند 5) الطريق الوحيد هو شاشة البيع، فتُرسل إليها نفس البيانات بنفس التوقعات."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='pass12345'
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    def post_sale(self, items, kind=Sale.Kind.CASH, customer='', discount='0', paid_at_sale='0', **kwargs):
        data = {
            'form_token': str(uuid.uuid4()),
            'branch': self.shop.pk, 'kind': kind, 'customer': customer, 'date': self.today.isoformat(),
            'discount': discount, 'paid_at_sale': paid_at_sale,
            'item_product': [p.pk for p, _, _ in items], 'item_qty': [q for _, q, _ in items],
            'item_price': [pr for _, _, pr in items], 'item_price_edited': ['0'] * len(items),
        }
        return self.client.post(reverse('sales:new'), data, **kwargs)

    def test_admin_add_form_is_closed(self):
        self.assertEqual(self.client.get(reverse('admin:sales_sale_add')).status_code, 403)

    # 9
    def test_admin_add_cash_sale_saves_movements_creator_and_total(self):
        self.stock(self.pine, '20')
        self.stock(self.mdf, '20')
        response = self.post_sale([(self.pine, '2', '12.5'), (self.mdf, '3', '8')], discount='1')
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
        response = self.post_sale([(self.pine, '4', '12')], follow=True)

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
        response = self.post_sale([(self.pine, '1', '12')], kind=Sale.Kind.CREDIT, customer='')

        self.assertEqual(response.status_code, 400)
        self.assertIn('بيع الحساب يحتاج زبونًا.', response.context['state']['errors']['customer'])
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertFalse(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).exists())


# ---------------------------------------------------------------- customer accounts

class CustomerAccountTestBase(SalesTestBase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.customer.opening_balance = Decimal('50')
        cls.customer.save()
        cls.other_customer = Customer.objects.create(name='أبو خالد')

    def credit_sale(self, items, paid='0', date=None, customer=None):
        sale = Sale.objects.create(branch=self.shop, kind=Sale.Kind.CREDIT,
                                   customer=customer or self.customer, date=date or self.today,
                                   paid_at_sale=Decimal(paid), created_by=self.manager)
        for product, qty, price in items:
            SaleItem.objects.create(sale=sale, product=product,
                                    qty=Decimal(qty), unit_price=Decimal(price))
        post_sale(sale)
        sale.refresh_from_db()
        return sale

    def payment(self, amount, date=None, note='', customer=None):
        return Payment.objects.create(customer=customer or self.customer, branch=self.shop,
                                      date=date or self.today, amount=Decimal(amount), note=note)


class CustomerBalanceTests(CustomerAccountTestBase):

    # A1
    def test_balance_follows_rule(self):
        self.credit_sale([(self.pine, '10', '10')], paid='30')   # 100 مدفوع منها 30
        self.payment('20')
        self.assertEqual(customer_balance(self.customer), Decimal('100'))  # 50 + 100 − 30 − 20

    # A2
    def test_cash_sale_with_customer_does_not_change_balance(self):
        before = customer_balance(self.customer)
        sale = self.make_sale([(self.pine, '3', '10')], customer=self.customer)
        post_sale(sale)
        sale.refresh_from_db()
        self.assertEqual(sale.total, Decimal('30'))
        self.assertEqual(before, Decimal('50'))
        self.assertEqual(customer_balance(self.customer), before)

    # A3
    def test_editing_credit_sale_then_post_updates_balance(self):
        sale = self.credit_sale([(self.pine, '2', '10')])
        self.assertEqual(customer_balance(self.customer), Decimal('70'))

        item = sale.items.get()
        item.qty = Decimal('5')
        item.save()
        post_sale(sale)
        self.assertEqual(customer_balance(self.customer), Decimal('100'))


class CustomerStatementTests(CustomerAccountTestBase):

    # A4
    def test_statement_order_opening_row_and_final_balance(self):
        d1 = self.today - timedelta(days=3)
        d2 = self.today - timedelta(days=2)
        d3 = self.today - timedelta(days=1)
        # أُدخلت بترتيب مختلف عن ترتيب التواريخ
        sale2 = self.credit_sale([(self.mdf, '1', '40')], date=d3)
        pay = self.payment('25', date=d2)
        sale1 = self.credit_sale([(self.pine, '2', '30')], paid='15', date=d1)

        rows = customer_statement(self.customer)
        self.assertEqual(len(rows), 5)

        self.assertIsNone(rows[0]['date'])
        self.assertEqual(rows[0]['description'], 'رصيد افتتاحي')
        self.assertEqual(rows[0]['balance'], Decimal('50'))

        self.assertIn(f'فاتورة #{sale1.pk}', rows[1]['description'])
        self.assertEqual(rows[1]['debit'], Decimal('60'))
        self.assertEqual(rows[2]['description'], f'مدفوع عند استلام فاتورة #{sale1.pk}')
        self.assertEqual(rows[2]['credit'], Decimal('15'))
        self.assertEqual(rows[2]['date'], d1)
        self.assertIn(f'دفعة #{pay.pk}', rows[3]['description'])
        self.assertIn(f'فاتورة #{sale2.pk}', rows[4]['description'])

        dates = [row['date'] for row in rows[1:]]
        self.assertEqual(dates, sorted(dates))
        self.assertEqual([row['balance'] for row in rows],
                         [Decimal(v) for v in ('50', '110', '95', '70', '110')])
        self.assertEqual(rows[-1]['balance'], customer_balance(self.customer))

    # A5
    def test_same_day_sale_and_payment_ordered_by_entry_time(self):
        sale = self.credit_sale([(self.pine, '1', '10')], paid='4')
        pay = self.payment('5')

        # الدفعة أُدخلت قبل الفاتورة بساعة، رغم أن رقمها أكبر
        Payment.objects.filter(pk=pay.pk).update(created_at=sale.created_at - timedelta(hours=1))
        rows = customer_statement(self.customer)
        self.assertIn(f'دفعة #{pay.pk}', rows[1]['description'])
        self.assertIn(f'فاتورة #{sale.pk}', rows[2]['description'])
        self.assertEqual(rows[3]['description'], f'مدفوع عند استلام فاتورة #{sale.pk}')

        # والعكس: الدفعة بعد الفاتورة بساعة
        Payment.objects.filter(pk=pay.pk).update(created_at=sale.created_at + timedelta(hours=1))
        rows = customer_statement(self.customer)
        self.assertIn(f'فاتورة #{sale.pk}', rows[1]['description'])
        self.assertEqual(rows[2]['description'], f'مدفوع عند استلام فاتورة #{sale.pk}')
        self.assertIn(f'دفعة #{pay.pk}', rows[3]['description'])
        self.assertEqual(rows[-1]['balance'], customer_balance(self.customer))


class SuggestPriceTests(CustomerAccountTestBase):

    # A6
    def test_suggest_price(self):
        self.assertEqual(suggest_price(self.customer, self.pine), Decimal('12.500'))

        self.credit_sale([(self.pine, '1', '11')], date=self.today - timedelta(days=5))
        self.credit_sale([(self.pine, '1', '11.750')], date=self.today - timedelta(days=1))
        # فاتورة أقدم تاريخًا أُدخلت لاحقًا: لا يجب أن تغلب
        self.credit_sale([(self.pine, '1', '9')], date=self.today - timedelta(days=10))
        self.assertEqual(suggest_price(self.customer, self.pine), Decimal('11.750'))

        self.assertEqual(suggest_price(self.other_customer, self.pine), Decimal('12.500'))
        self.assertEqual(suggest_price(self.customer, self.mdf), Decimal('8'))
        self.assertEqual(suggest_price(None, self.pine), Decimal('12.500'))


class CustomerAdminTests(CustomerAccountTestBase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='pass12345'
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    # A7
    def test_admin_add_payment_sets_creator_and_delete_is_forbidden(self):
        data = {
            'customer': self.customer.pk,
            'branch': self.shop.pk,
            'date': self.today.isoformat(),
            'amount': '20',
            'method': Payment.Method.CHEQUE,
            'note': 'شيك رقم 7',
        }
        response = self.client.post(reverse('admin:sales_payment_add'), data)
        self.assertEqual(response.status_code, 302)

        payment = Payment.objects.get()
        self.assertEqual(payment.created_by, self.admin_user)
        self.assertEqual(payment.amount, Decimal('20'))
        self.assertEqual(customer_balance(self.customer), Decimal('30'))

        response = self.client.get(reverse('admin:sales_payment_delete', args=[payment.pk]))
        self.assertEqual(response.status_code, 403)

    # A8
    def test_admin_customer_change_and_add_pages(self):
        self.credit_sale([(self.pine, '3', '41.15')])   # 123.45
        self.assertEqual(customer_balance(self.customer), Decimal('173.450'))

        response = self.client.get(reverse('admin:catalog_customer_change', args=[self.customer.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'الرصيد الحالي')
        self.assertContains(response, '173.450')
        self.assertContains(response, 'رصيد افتتاحي')

        response = self.client.get(reverse('admin:catalog_customer_add'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<td>رصيد افتتاحي</td>')

    # A9
    def test_admin_customer_list_shows_balance_column(self):
        self.payment('7.25')
        response = self.client.get(reverse('admin:catalog_customer_changelist'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'الرصيد الحالي')
        self.assertContains(response, '42.750')   # 50 − 7.25

    # A10
    def test_admin_statement_escapes_html(self):
        evil = Product.objects.create(name='<script>alert("p")</script>', default_price=Decimal('1'))
        self.credit_sale([(evil, '1', '5')])
        self.payment('1', note='<b>bold</b><script>alert("n")</script>')

        response = self.client.get(reverse('admin:catalog_customer_change', args=[self.customer.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '<script>alert("p")</script>')
        self.assertNotContains(response, '<script>alert("n")</script>')
        self.assertNotContains(response, '<b>bold</b>')
        self.assertContains(response, '&lt;script&gt;alert(&quot;p&quot;)&lt;/script&gt;')
        self.assertContains(response, '&lt;b&gt;bold&lt;/b&gt;')

    # B6
    def test_admin_statement_items_on_separate_lines_with_bdi(self):
        sale = self.credit_sale([(self.mdf, '2', '14.750'), (self.pine, '10', '6')])
        response = self.client.get(reverse('admin:catalog_customer_change', args=[self.customer.pk]))
        self.assertContains(response, f'<bdi>فاتورة #{sale.pk} من {self.shop}</bdi>:')
        self.assertContains(response, f'<br><bdi>{self.mdf.name}</bdi> × 2 بسعر 14.75')
        self.assertContains(response, f'<br><bdi>{self.pine.name}</bdi> × 10 بسعر 6')
        self.assertNotContains(response, '× 2.000')   # الكميات بلا أصفار زائدة


# ---------------------------------------------------------------- admin hardening

class AdminHardeningTests(SalesTestBase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='pass12345'
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    def assert_no_edit_delete_icons(self, response):
        self.assertEqual(response.status_code, 200)
        for css in ('change-related', 'delete-related', 'view-related'):
            self.assertNotContains(response, css)

    # B2 — نموذج إضافة الفاتورة في الأدمن مغلق (docs/FIXES.md البند 5)، فلا أيقونات تُفحص فيه؛
    # يبقى في القائمة زر شاشة البيع وحده.
    def test_sale_add_form_is_closed_and_list_offers_pos_only(self):
        self.assertEqual(self.client.get(reverse('admin:sales_sale_add')).status_code, 403)
        changelist = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertContains(changelist, f'href="{reverse("sales:new")}"')
        self.assertNotContains(changelist, f'href="{reverse("admin:sales_sale_add")}"')

    def test_payment_form_icons(self):
        response = self.client.get(reverse('admin:sales_payment_add'))
        self.assert_no_edit_delete_icons(response)
        self.assertNotContains(response, 'id="add_id_branch"')
        self.assertContains(response, 'id="add_id_customer"')

    def test_receipt_and_transfer_forms_have_no_related_icons(self):
        for url in (reverse('admin:inventory_receipt_add'), reverse('admin:inventory_transfer_add')):
            response = self.client.get(url)
            self.assert_no_edit_delete_icons(response)
            self.assertNotContains(response, 'add-related')

    def receipt_post_data(self, qty='2'):
        return {
            'branch': self.shop.pk, 'date': self.today.isoformat(), 'source_note': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '1', 'items-MAX_NUM_FORMS': '1000',
            'items-0-product': self.pine.pk, 'items-0-qty': qty,
        }

    # B3 — DocumentAdmin.response_add. كان يُختبر بإضافة فاتورة من الأدمن؛ منذ إغلاقها (docs/FIXES.md
    # البند 5) يُختبر بسند التنزيل، وهو يرث نفس السلوك.
    def test_add_document_redirects_to_its_change_page(self):
        response = self.client.post(reverse('admin:inventory_receipt_add'), self.receipt_post_data(qty='3'),
                                    follow=True)
        receipt = Receipt.objects.get()
        self.assertRedirects(response, reverse('admin:inventory_receipt_change', args=[receipt.pk]))
        self.assertContains(response, self.pine.name)   # الموظف يرى المستند الذي حفظه
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('3'))

    def test_save_and_add_another_still_goes_to_add_page(self):
        data = {**self.receipt_post_data(), '_addanother': '1'}
        response = self.client.post(reverse('admin:inventory_receipt_add'), data)
        self.assertRedirects(response, reverse('admin:inventory_receipt_add'))

    # B1
    def test_sales_list_number_and_date_format(self):
        self.stock(self.pine, '1000')
        sale = self.make_sale([(self.pine, '1', '3591.25')])
        post_sale(sale)
        response = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertContains(response, '3,591.250')
        self.assertContains(response, self.today.strftime('%Y-%m-%d'))

    def test_number_column_has_no_thousand_separator(self):
        self.stock(self.pine, '10')
        Sale.objects.create(id=1024, branch=self.shop, date=self.today)
        response = self.client.get(reverse('admin:sales_sale_changelist'))
        change_url = reverse('admin:sales_sale_change', args=[1024])
        self.assertRegex(response.content.decode(), rf'<a href="{change_url}"[^>]*>1024</a>')
        self.assertNotContains(response, '1,024')
        self.assertContains(response, 'الرقم')
