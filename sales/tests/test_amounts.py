"""قواعد مبالغ الفاتورة (C3 و C4 في تقرير الفحص): الخصم لا يتجاوز مجموع البنود، والمدفوع عند البيع لا يتجاوز
الإجمالي. القاعدة في مكان واحد (sales/services.py: validate_sale_amounts)، وخلفها قيود قاعدة البيانات
(Meta.constraints في sales/models.py، والـ migration 0006).

الحالات الحدّية نفسها التي جُرّبت في التقرير: خصم 50 على فاتورة بـ 10 (كان يُحفظ بإجمالي −40)، ومدفوع 500
على فاتورة حساب بـ 10 (كان يجعل رصيد الزبون −490).
"""
import importlib
import json
import uuid
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.models import StockMovement
from inventory.services import add_opening_stock, stock_balance

from ..models import Payment, PosSubmission, Sale, SaleItem
from ..services import customer_balance, post_sale

D = Decimal


class AmountsBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='فرع')
        cls.pine = Product.objects.create(name='خشب سويدي', default_price=D('10'))
        cls.customer = Customer.objects.create(name='زبون', phone='0790000000', opening_balance=D('0'))
        add_opening_stock(cls.shop, cls.pine, D('100'), cls.today)
        cls.cashier = get_user_model().objects.create_user('cashier', password='x', is_staff=True)
        cls.cashier.user_permissions.set(Permission.objects.filter(
            content_type__app_label='sales', codename__in=['add_sale', 'view_sale']))

    def make_sale(self, qty='1', price='10', discount='0', kind=Sale.Kind.CASH, paid='0'):
        sale = Sale.objects.create(branch=self.shop, kind=kind, date=self.today, discount=D(discount),
                                   customer=self.customer if kind == Sale.Kind.CREDIT else None,
                                   paid_at_sale=D(paid))
        SaleItem.objects.create(sale=sale, product=self.pine, qty=D(qty), unit_price=D(price))
        return sale


# ---------------------------------------------------------------- القاعدة في الـ service

class ValidateAmountsServiceTests(AmountsBase):
    def test_discount_larger_than_subtotal_rejected_on_discount_field(self):
        sale = self.make_sale(discount='50')
        with self.assertRaises(ValidationError) as ctx:
            post_sale(sale)
        self.assertEqual(list(ctx.exception.message_dict), ['discount'])
        self.assertIn('50.000', ctx.exception.message_dict['discount'][0])
        self.assertIn('10.000', ctx.exception.message_dict['discount'][0])
        self.assertFalse(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).exists())

    def test_discount_equal_to_subtotal_gives_zero_total(self):
        sale = self.make_sale(discount='10')
        self.assertEqual(post_sale(sale), [])
        sale.refresh_from_db()
        self.assertEqual(sale.total, D('0'))

    def test_discount_just_above_subtotal_rejected(self):
        with self.assertRaises(ValidationError):
            post_sale(self.make_sale(discount='10.001'))

    def test_credit_paid_larger_than_total_rejected_on_paid_field(self):
        sale = self.make_sale(kind=Sale.Kind.CREDIT, paid='500')
        with self.assertRaises(ValidationError) as ctx:
            post_sale(sale)
        self.assertEqual(list(ctx.exception.message_dict), ['paid_at_sale'])
        self.assertIn('دفعةً مستقلة', ctx.exception.message_dict['paid_at_sale'][0])

    def test_credit_paid_compared_with_total_after_discount(self):
        """المجموع 10 والخصم 2: الإجمالي 8، فالمدفوع 9 مرفوض و 8 مقبول."""
        with self.assertRaises(ValidationError):
            post_sale(self.make_sale(kind=Sale.Kind.CREDIT, discount='2', paid='9'))
        sale = self.make_sale(kind=Sale.Kind.CREDIT, discount='2', paid='8')
        post_sale(sale)
        sale.refresh_from_db()
        self.assertEqual(sale.total, D('8'))

    def test_credit_paid_equal_to_total_leaves_zero_balance(self):
        post_sale(self.make_sale(kind=Sale.Kind.CREDIT, paid='10'))
        self.assertEqual(customer_balance(self.customer), D('0'))

    def test_zero_price_sale_is_allowed(self):
        """السعر صفر مسموح (هدية أو عيّنة): الإجمالي صفر، لا سالب."""
        sale = self.make_sale(price='0')
        post_sale(sale)
        sale.refresh_from_db()
        self.assertEqual(sale.total, D('0'))


# ---------------------------------------------------------------- شاشة البيع

class PosAmountsTests(AmountsBase):
    def setUp(self):
        self.client.force_login(self.cashier)

    def post(self, token=None, **extra):
        data = {'form_token': str(token or uuid.uuid4()), 'branch': self.shop.pk, 'kind': 'cash', 'customer': '',
                'date': self.today.isoformat(), 'discount': '0', 'paid_at_sale': '0',
                'item_product': [self.pine.pk], 'item_qty': ['1'], 'item_price': ['10'],
                'item_price_edited': ['0']}
        data.update(extra)
        return self.client.post(reverse('sales:new'), data)

    @staticmethod
    def state_of(response):
        html = response.content.decode()
        start = html.index('id="pos-state"')
        start = html.index('>', start) + 1
        return json.loads(html[start:html.index('</script>', start)])

    def assert_nothing_saved(self):
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertEqual(PosSubmission.objects.count(), 0)
        self.assertFalse(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).exists())
        self.assertEqual(stock_balance(self.shop, self.pine), D('100'))

    def test_discount_50_on_10_is_rejected_and_nothing_saved(self):
        response = self.post(discount='50')
        self.assertEqual(response.status_code, 400)
        self.assert_nothing_saved()
        state = self.state_of(response)
        self.assertIn('discount', state['errors'])
        self.assertIn('أكبر من مجموع البنود', state['errors']['discount'][0])
        # ما أدخله الموظف باقٍ ليصحّحه
        self.assertEqual(state['discount'], '50')
        self.assertEqual(len(state['items']), 1)

    def test_same_form_can_be_resubmitted_after_fixing(self):
        token = uuid.uuid4()
        self.assertEqual(self.post(token=token, discount='50').status_code, 400)
        response = self.post(token=token, discount='5')
        self.assertEqual(response.status_code, 302)
        sale = Sale.objects.get()
        self.assertEqual(sale.total, D('5'))
        self.assertEqual(sale.pos_submission.token, token)

    def test_credit_paid_500_on_10_is_rejected_and_balance_unchanged(self):
        response = self.post(kind='credit', customer=self.customer.pk, paid_at_sale='500')
        self.assertEqual(response.status_code, 400)
        self.assert_nothing_saved()
        self.assertIn('paid_at_sale', self.state_of(response)['errors'])
        self.assertEqual(customer_balance(self.customer), D('0'))

    def test_discount_equal_to_subtotal_is_saved(self):
        self.assertEqual(self.post(discount='10').status_code, 302)
        self.assertEqual(Sale.objects.get().total, D('0'))

    def test_negative_discount_rejected_by_form(self):
        self.assertEqual(self.post(discount='-5').status_code, 400)
        self.assert_nothing_saved()


# ---------------------------------------------------------------- قيود قاعدة البيانات

class DatabaseConstraintTests(AmountsBase):
    """حزام الأمان الأخير: حتى كود يتجاوز التحقق (سكربت، أو update مباشر) لا يحفظ قيمًا مستحيلة."""

    def assert_rejected(self, queryset, **values):
        with self.assertRaises(IntegrityError), transaction.atomic():
            queryset.update(**values)

    def test_sale_constraints(self):
        sale = self.make_sale()
        post_sale(sale)
        rows = Sale.objects.filter(pk=sale.pk)
        self.assert_rejected(rows, total=D('-40'))
        self.assert_rejected(rows, discount=D('-1'))
        self.assert_rejected(rows, paid_at_sale=D('-1'))
        self.assert_rejected(rows, paid_at_sale=D('5'))   # كاش بمدفوع عند البيع

    def test_sale_item_constraints(self):
        rows = SaleItem.objects.filter(pk=self.make_sale().items.get().pk)
        self.assert_rejected(rows, qty=D('0'))
        self.assert_rejected(rows, qty=D('-1'))
        self.assert_rejected(rows, unit_price=D('-1'))
        self.assert_rejected(rows, line_total=D('-1'))

    def test_payment_amount_positive(self):
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=D('5'))
        self.assert_rejected(Payment.objects.filter(pk=payment.pk), amount=D('0'))

    def test_credit_sale_with_paid_is_allowed(self):
        sale = self.make_sale(kind=Sale.Kind.CREDIT, paid='4')
        post_sale(sale)
        self.assertEqual(Sale.objects.get(pk=sale.pk).paid_at_sale, D('4'))


# ---------------------------------------------------------------- فحص الـ migration للبيانات القديمة

class MigrationPrecheckTests(SimpleTestCase):
    """الـ migration 0006 يرفض التحديث برسالة عربية إن كانت في القاعدة سجلات تخالف القيود."""
    migration = importlib.import_module('sales.migrations.0006_amount_check_constraints')

    @staticmethod
    def fake_get_model(bad):
        """bad: {(اسم النموذج، الوصف): [أرقام]}. نموذج وهمي يرجع الأرقام للشرط المخالف المطلوب."""
        labels = {condition: label for _, condition, label in MigrationPrecheckTests.migration.VIOLATIONS}

        def get_model(app_label, model_name):
            def filter_(condition):
                ids = bad.get((model_name, labels[condition]), [])
                return SimpleNamespace(values_list=lambda *a, **k: ids)
            return SimpleNamespace(objects=SimpleNamespace(filter=filter_))
        return get_model

    def test_clean_data_has_no_problems(self):
        self.assertEqual(self.migration.find_violations(self.fake_get_model({})), [])

    def test_bad_rows_are_listed_with_numbers(self):
        problems = self.migration.find_violations(self.fake_get_model({
            ('Sale', 'فواتير بإجمالي سالب'): [7, 3, 7],
            ('SaleItem', 'بنود بسعر سالب'): [12],
        }))
        self.assertEqual(problems, ['فواتير بإجمالي سالب (الأرقام: 3, 7)', 'بنود بسعر سالب (رقم الفاتورة: 12)'])

    def test_check_existing_data_stops_with_arabic_message(self):
        apps = SimpleNamespace(get_model=self.fake_get_model({('Payment', 'دفعات بمبلغ صفر أو سالب'): [4]}))
        with self.assertRaisesMessage(RuntimeError, 'لم يُحدَّث النظام'):
            self.migration.check_existing_data(apps, None)
