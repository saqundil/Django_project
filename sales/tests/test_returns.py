"""H5 في تقرير الفحص: مرتجع المبيعات الجزئي (SaleReturn و create_sale_return).
  - لا إرجاع أكثر مما بيع، مع احتساب المرتجعات السابقة النشطة.
  - البضاعة تعود لفرع الفاتورة (حركة موجبة)، والقيمة بعد حصة البند من خصم الفاتورة.
  - فاتورة الحساب: يُنقص رصيد الزبون. الكاش: نقد يُعاد (يُطرح من "نقدًا في الصندوق").
  - يُلغى ولا يُحذف، والفاتورة التي لها مرتجع نشط لا تُلغى."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.management import call_command
from io import StringIO
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from core import kpis
from core.models import AuditLog
from core.services import cancel_document
from inventory.models import StockMovement
from inventory.services import add_opening_stock, stock_balance

from ..models import Sale, SaleItem, SaleReturn
from ..services import create_sale_return, customer_balance, customer_statement, post_sale, returnable_lines

D = Decimal


class ReturnBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='فرع الوسط')
        cls.other = Branch.objects.create(name='فرع ماركا')
        cls.pine = Product.objects.create(name='خشب سويدي', unit='لوح')
        cls.mdf = Product.objects.create(name='MDF', unit='لوح')
        cls.customer = Customer.objects.create(name='أبو أحمد', phone='0791110001')
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')
        for branch in (cls.shop, cls.other):
            for product in (cls.pine, cls.mdf):
                add_opening_stock(branch, product, D('100'), cls.today)

    def make_sale(self, kind=Sale.Kind.CASH, discount='0', paid='0', lines=(('pine', '10', '5'), ('mdf', '4', '25')),
                  date=None):
        sale = Sale.objects.create(branch=self.shop, kind=kind, date=date or self.today, discount=D(discount),
                                   paid_at_sale=D(paid), created_by=self.admin,
                                   customer=self.customer if kind == Sale.Kind.CREDIT else None)
        for name, qty, price in lines:
            SaleItem.objects.create(sale=sale, product=getattr(self, name), qty=D(qty), unit_price=D(price))
        post_sale(sale)
        sale.refresh_from_db()
        return sale

    def item(self, sale, product):
        return sale.items.get(product=product)

    def ret(self, sale, qtys, date=None, reason='بضاعة تالفة'):
        return create_sale_return(sale, {self.item(sale, p).pk: D(q) for p, q in qtys}, self.admin,
                                  date or self.today, reason)


class CreateReturnTests(ReturnBase):
    def test_partial_cash_return_moves_stock_back_to_sale_branch(self):
        sale = self.make_sale()                              # 10×5 + 4×25 = 150
        self.assertEqual(stock_balance(self.shop, self.pine), D('90'))
        ret = self.ret(sale, [(self.pine, '3')])
        self.assertEqual(ret.total, D('15'))
        self.assertEqual((ret.branch, ret.created_by), (self.shop, self.admin))
        self.assertEqual(stock_balance(self.shop, self.pine), D('93'))
        self.assertEqual(stock_balance(self.other, self.pine), D('100'))
        movement = StockMovement.objects.get(kind=StockMovement.Kind.SALE_RETURN)
        self.assertEqual((movement.qty, movement.branch, movement.source), (D('3'), self.shop, ret))
        self.assertEqual(ret.refund_label, 'نقدًا للزبون')

    def test_discount_is_shared_pro_rata(self):
        sale = self.make_sale(discount='15')                 # 150 − 15 = 135 → كل دينار بـ 0.9
        ret = self.ret(sale, [(self.mdf, '2')])              # 2 × 25 = 50 → 45
        self.assertEqual(ret.total, D('45'))
        item = ret.items.get()
        self.assertEqual((item.unit_price, item.line_total), (D('25'), D('45')))

    def test_full_return_never_exceeds_invoice_total(self):
        """تقريب الحصص: إرجاع كل شيء على دفعات يساوي الإجمالي بالضبط، لا أكثر."""
        sale = self.make_sale(discount='10', lines=(('pine', '3', '3.333'), ('mdf', '7', '1.111')))
        first = self.ret(sale, [(self.pine, '1'), (self.mdf, '3')])
        second = self.ret(sale, [(self.pine, '2'), (self.mdf, '4')])
        self.assertEqual(sale.total, D('9.999') + D('7.777') - D('10'))
        self.assertEqual(first.total + second.total, sale.total)   # آخر مرتجع يأخذ الباقي بالضبط

    def test_partial_return_never_takes_more_than_its_share(self):
        sale = self.make_sale(discount='10', lines=(('pine', '3', '3.333'), ('mdf', '7', '1.111')))
        first = self.ret(sale, [(self.pine, '1')])
        self.assertEqual(first.total, D('1.458'))                # 3.333 × 7.776 ÷ 17.776

    def test_cannot_return_more_than_sold(self):
        sale = self.make_sale()
        with self.assertRaises(ValidationError) as caught:
            self.ret(sale, [(self.pine, '11')])
        message = caught.exception.message_dict[f'qty_{self.item(sale, self.pine).pk}'][0]
        self.assertEqual(message, 'لا يمكن إرجاع 11 لوح من "خشب سويدي": بيع منه 10، فالمتبقي 10.')
        self.assertFalse(SaleReturn.objects.exists())

    def test_previous_returns_are_counted(self):
        sale = self.make_sale()
        self.ret(sale, [(self.pine, '6')])
        with self.assertRaises(ValidationError) as caught:
            self.ret(sale, [(self.pine, '5')])
        self.assertIn('بيع منه 10 وأُرجع 6، فالمتبقي 4.', str(caught.exception))
        self.ret(sale, [(self.pine, '4')])                  # المتبقي بالضبط مقبول
        self.assertEqual(returnable_lines(sale)[0]['available'], D('0'))

    def test_cancelled_return_frees_quantity_and_stock(self):
        sale = self.make_sale()
        ret = self.ret(sale, [(self.pine, '10')])
        cancel_document(ret, self.admin, 'إدخال خاطئ')
        self.assertEqual(stock_balance(self.shop, self.pine), D('90'))
        self.assertEqual(returnable_lines(sale)[0]['available'], D('10'))
        self.ret(sale, [(self.pine, '10')])

    def test_validation_rules(self):
        sale = self.make_sale(date=self.today - timedelta(days=5))
        pine = self.item(sale, self.pine).pk
        cases = [
            ({pine: D('1')}, self.today + timedelta(days=1), 'x', 'date'),
            ({pine: D('1')}, self.today - timedelta(days=6), 'x', 'date'),
            ({pine: D('1')}, self.today, '  ', 'reason'),
            ({pine: D('0')}, self.today, 'x', '__all__'),
            ({pine: D('-1')}, self.today, 'x', f'qty_{pine}'),
            ({999999: D('1')}, self.today, 'x', '__all__'),
        ]
        for quantities, date, reason, key in cases:
            with self.subTest(key=key, date=date):
                with self.assertRaises(ValidationError) as caught:
                    create_sale_return(sale, quantities, self.admin, date, reason)
                self.assertIn(key, caught.exception.message_dict)
        self.assertFalse(SaleReturn.objects.exists())

    def test_item_of_another_invoice_is_rejected(self):
        sale, other = self.make_sale(), self.make_sale()
        with self.assertRaises(ValidationError):
            create_sale_return(sale, {self.item(other, self.pine).pk: D('1')}, self.admin, self.today, 'x')

    def test_cancelled_sale_cannot_be_returned(self):
        sale = self.make_sale()
        cancel_document(sale, self.admin, 'خطأ')
        with self.assertRaises(ValidationError):
            self.ret(sale, [(self.pine, '1')])

    def test_sale_with_active_return_cannot_be_cancelled(self):
        sale = self.make_sale()
        ret = self.ret(sale, [(self.pine, '1')])
        with self.assertRaisesMessage(ValidationError, f'لها مرتجعات نشطة (#{ret.pk})'):
            cancel_document(sale, self.admin, 'خطأ')
        sale.refresh_from_db()
        self.assertFalse(sale.is_cancelled)
        cancel_document(ret, self.admin, 'خطأ')
        cancel_document(sale, self.admin, 'خطأ')             # بعد إلغاء المرتجع: مسموح
        self.assertEqual(stock_balance(self.shop, self.pine), D('100'))

    def test_audit_log_records_creation_with_items(self):
        ret = self.ret(self.make_sale(), [(self.pine, '2'), (self.mdf, '1')])
        log = AuditLog.objects.get(content_type__model='salereturn', object_id=ret.pk)
        self.assertEqual(log.action, AuditLog.Action.CREATE)
        self.assertEqual(len(log.changes['items']['new']), 2)


class ReturnBalanceTests(ReturnBase):
    def test_credit_return_reduces_customer_balance_everywhere(self):
        sale = self.make_sale(kind=Sale.Kind.CREDIT, paid='50')   # 150 − 50 = 100 دين
        self.assertEqual(customer_balance(self.customer), D('100'))
        ret = self.ret(sale, [(self.mdf, '2')])                  # 50
        self.assertEqual(ret.refund_label, 'يُخصم من رصيد الزبون')
        self.assertEqual(customer_balance(self.customer), D('50'))
        self.assertEqual(kpis.customers_with_balance().get(pk=self.customer.pk).balance, D('50'))
        rows = customer_statement(self.customer)
        self.assertEqual(rows[-1]['balance'], D('50'))
        self.assertIn(f'مرتجع #{ret.pk} من فاتورة #{sale.pk}', rows[-1]['description'])
        self.assertEqual(rows[-1]['credit'], D('50'))

    def test_cancelled_credit_return_restores_balance(self):
        sale = self.make_sale(kind=Sale.Kind.CREDIT)
        ret = self.ret(sale, [(self.pine, '10')])
        cancel_document(ret, self.admin, 'خطأ')
        self.assertEqual(customer_balance(self.customer), D('150'))
        self.assertEqual(kpis.customers_with_balance().get(pk=self.customer.pk).balance, D('150'))
        self.assertIn('(ملغى)', customer_statement(self.customer)[-1]['description'])

    def test_cash_return_does_not_touch_customer_balance_and_reduces_drawer(self):
        sale = self.make_sale()
        self.ret(sale, [(self.pine, '2')])
        scope = kpis.BranchScope(True, None)
        self.assertEqual(kpis.cash_returns_today(scope, self.today), D('10'))
        self.assertEqual(kpis.cash_returns_today(kpis.BranchScope(False, [self.other.pk]), self.today), D('0'))

    def test_dashboard_cash_in_drawer_subtracts_cash_returns(self):
        self.ret(self.make_sale(), [(self.pine, '2')])           # 150 كاش − 10 مرتجع
        self.client.force_login(self.admin)
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.context['kpi']['cash_in_drawer'], D('140'))
        self.assertContains(response, 'نقد مرتجعات (يُطرح)')


class ReturnScreenTests(ReturnBase):
    def setUp(self):
        self.client.force_login(self.admin)

    def post(self, sale, qtys, **extra):
        data = {'date': self.today.isoformat(), 'reason': 'تالف'}
        data.update({f'qty_{self.item(sale, p).pk}': q for p, q in qtys})
        data.update(extra)
        return self.client.post(reverse('sales:new_return', args=[sale.pk]), data)

    def test_page_lists_lines_with_available(self):
        sale = self.make_sale()
        self.ret(sale, [(self.pine, '4')])
        page = self.client.get(reverse('sales:new_return', args=[sale.pk]))
        self.assertEqual(page.status_code, 200)
        line = next(line for line in page.context['lines'] if line['item'].product == self.pine)
        self.assertEqual((line['sold'], line['returned'], line['available']), (D('10'), D('4'), D('6')))
        self.assertContains(page, f'name="qty_{self.item(sale, self.pine).pk}"')

    def test_save_redirects_to_return_page_with_print_buttons(self):
        sale = self.make_sale()
        response = self.post(sale, [(self.pine, '2')])
        ret = SaleReturn.objects.get()
        self.assertRedirects(response, reverse('admin:sales_salereturn_change', args=[ret.pk]))
        page = self.client.get(response.url)
        self.assertContains(page, reverse('sales:print_return_a4', args=[ret.pk]))
        self.assertContains(page, reverse('sales:print_return_receipt', args=[ret.pk]))
        self.assertContains(page, reverse('admin:sales_salereturn_cancel', args=[ret.pk]))
        self.assertNotContains(page, 'name="_save"')

    def test_errors_are_shown_and_nothing_saved(self):
        sale = self.make_sale()
        response = self.post(sale, [(self.pine, '12')], reason='')
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, 'فالمتبقي 10', status_code=400)
        self.assertContains(response, 'سبب الإرجاع مطلوب.', status_code=400)
        self.assertContains(response, 'value="12"', status_code=400)
        response = self.post(sale, [(self.pine, 'abc')])
        self.assertContains(response, 'أدخل رقمًا صحيحًا.', status_code=400)
        self.assertFalse(SaleReturn.objects.exists())

    def test_invoice_page_shows_button_and_returns(self):
        sale = self.make_sale()
        url = reverse('sales:detail', args=[sale.pk])
        self.assertContains(self.client.get(url), reverse('sales:new_return', args=[sale.pk]))
        ret = self.ret(sale, [(self.pine, '10'), (self.mdf, '4')])       # أُرجع كل شيء
        page = self.client.get(url)
        self.assertNotContains(page, reverse('sales:new_return', args=[sale.pk]))
        self.assertContains(page, reverse('admin:sales_salereturn_change', args=[ret.pk]))

    def test_print_a4_and_receipt(self):
        sale = self.make_sale(kind=Sale.Kind.CREDIT)
        ret = self.ret(sale, [(self.pine, '2')])
        for name in ('sales:print_return_a4', 'sales:print_return_receipt'):
            with self.subTest(name=name):
                page = self.client.get(reverse(name, args=[ret.pk]))
                self.assertEqual(page.status_code, 200)
                for text in ('مرتجع مبيعات', 'خشب سويدي', 'يُخصم من رصيد الزبون', 'بضاعة تالفة', '10.000',
                             'أبو أحمد'):
                    self.assertContains(page, text)
        self.assertEqual(self.client.get(reverse('sales:print_return_receipt', args=[ret.pk]))
                         ['X-Frame-Options'], 'SAMEORIGIN')

    def test_cannot_add_or_delete_from_admin(self):
        ret = self.ret(self.make_sale(), [(self.pine, '1')])
        self.assertEqual(self.client.get(reverse('admin:sales_salereturn_add')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:sales_salereturn_delete', args=[ret.pk])).status_code, 403)

    def test_cancel_sale_from_admin_shows_reason(self):
        sale = self.make_sale()
        self.ret(sale, [(self.pine, '1')])
        response = self.client.post(reverse('admin:sales_sale_cancel', args=[sale.pk]), {'reason': 'خطأ'})
        self.assertContains(response, 'ألغِ المرتجعات أولًا')
        sale.refresh_from_db()
        self.assertFalse(sale.is_cancelled)


class CreditOverpayWarningTests(ReturnBase):
    """قرار المرحلة الثانية (3): مرتجع آجل أكبر من دين الزبون مسموح، بعد تحذير يعرض رصيده الناتج."""

    def setUp(self):
        self.client.force_login(self.admin)
        self.sale = self.make_sale(kind=Sale.Kind.CREDIT, paid='100')      # 150، دفع 100 → رصيده 50

    def post(self, qtys, **extra):
        data = {'date': self.today.isoformat(), 'reason': 'تالف'}
        data.update({f'qty_{self.item(self.sale, p).pk}': q for p, q in qtys})
        data.update(extra)
        return self.client.post(reverse('sales:new_return', args=[self.sale.pk]), data)

    def test_return_above_debt_shows_warning_and_saves_nothing(self):
        response = self.post([(self.mdf, '4')])                              # 100 > 50
        self.assertEqual(response.status_code, 200)
        self.assertFalse(SaleReturn.objects.exists())
        self.assertEqual(response.context['overpay'],
                         {'total': D('100'), 'balance': D('50'), 'after': D('-50'), 'token': '100.000'})
        self.assertContains(response, 'id="overpay-warning"')
        self.assertContains(response, 'قيمة المرتجع أكبر من دين الزبون')
        self.assertContains(response, '-50.000')
        self.assertContains(response, 'name="confirm_overpay" value="100.000"')
        self.assertContains(response, 'تأكيد الحفظ')
        self.assertContains(response, f'name="qty_{self.item(self.sale, self.mdf).pk}" value="4"')

    def test_confirm_saves_and_balance_goes_negative(self):
        response = self.post([(self.mdf, '4')], confirm_overpay='100.000')
        ret = SaleReturn.objects.get()
        self.assertRedirects(response, reverse('admin:sales_salereturn_change', args=[ret.pk]))
        self.assertEqual(ret.total, D('100'))
        self.assertEqual(customer_balance(self.customer), D('-50'))

    def test_changed_quantities_after_warning_warn_again(self):
        response = self.post([(self.mdf, '3')], confirm_overpay='100.000')  # 75 ≠ القيمة المؤكَّدة
        self.assertFalse(SaleReturn.objects.exists())
        self.assertEqual(response.context['overpay']['after'], D('-25'))

    def test_within_debt_saves_without_warning(self):
        response = self.post([(self.mdf, '2')])                              # 50 = الرصيد تمامًا
        self.assertEqual(response.status_code, 302)
        self.assertEqual(customer_balance(self.customer), D('0'))

    def test_cash_sale_never_warns(self):
        cash = self.make_sale()
        data = {'date': self.today.isoformat(), 'reason': 'تالف', f'qty_{self.item(cash, self.mdf).pk}': '4'}
        response = self.client.post(reverse('sales:new_return', args=[cash.pk]), data)
        self.assertEqual(response.status_code, 302)

    def test_validation_errors_come_before_the_warning(self):
        response = self.post([(self.mdf, '9')])                              # أكثر من المباع
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(response.context['overpay'])
        self.assertContains(response, 'فالمتبقي 4', status_code=400)

    def test_price_sale_return_saves_nothing_and_matches_save(self):
        from ..services import price_sale_return
        quantities = {self.item(self.sale, self.pine).pk: D('3'), self.item(self.sale, self.mdf).pk: D('1')}
        _chosen, values, _reason = price_sale_return(self.sale, quantities, self.today, 'تالف')
        self.assertFalse(SaleReturn.objects.exists())
        self.assertEqual(self.ret(self.sale, [(self.pine, '3'), (self.mdf, '1')]).total, sum(values))


class ReturnPermissionTests(ReturnBase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        call_command('setup_roles', stdout=StringIO())
        User = get_user_model()
        cls.role_users = {}
        for name in ('مدير', 'محاسب', 'بائع'):
            user = User.objects.create_user(f'user_{len(cls.role_users)}', password='x', is_staff=True)
            user.groups.add(Group.objects.get(name=name))
            cls.role_users[name] = user

    def test_only_manager_can_create(self):
        sale = self.make_sale()
        url = reverse('sales:new_return', args=[sale.pk])
        for role, status in (('مدير', 200), ('محاسب', 403), ('بائع', 403)):
            with self.subTest(role=role):
                self.client.force_login(self.role_users[role])
                self.assertEqual(self.client.get(url).status_code, status)
                detail = self.client.get(reverse('sales:detail', args=[sale.pk]))
                (self.assertContains if role == 'مدير' else self.assertNotContains)(detail, url)

    def test_accountant_sees_returns_seller_does_not(self):
        ret = self.ret(self.make_sale(), [(self.pine, '1')])
        change = reverse('admin:sales_salereturn_change', args=[ret.pk])
        self.client.force_login(self.role_users['محاسب'])
        self.assertEqual(self.client.get(change).status_code, 200)
        self.assertEqual(self.client.get(reverse('sales:print_return_a4', args=[ret.pk])).status_code, 200)
        self.assertNotContains(self.client.get(change), reverse('admin:sales_salereturn_cancel', args=[ret.pk]))
        self.client.force_login(self.role_users['بائع'])
        self.assertEqual(self.client.get(change).status_code, 403)
        self.assertEqual(self.client.get(reverse('sales:print_return_a4', args=[ret.pk])).status_code, 403)

    def test_manager_can_cancel(self):
        self.assertTrue(self.role_users['مدير'].has_perm('sales.cancel_salereturn'))
        self.assertFalse(Permission.objects.filter(group__name='محاسب', codename='add_salereturn').exists())
