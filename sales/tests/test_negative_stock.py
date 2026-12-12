"""H2 في تقرير الفحص: لا بيع بأكثر من رصيد الفرع إلا لمن يملك sales.allow_negative_stock (المدير في setup_roles).
القاعدة في inventory/services.py: stock_shortages (نفسها للتحويل H1)، وتستدعيها sales/services.py: post_sale.
تقفل سجل الفرع (select_for_update)، فبيعان متزامنان لا يبيعان نفس الكمية مرتين (SimultaneousSalesTests)."""
import json
import threading
import time
import uuid
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product
from inventory.models import StockMovement
from inventory.services import add_opening_stock, stock_balance

from ..models import PosSubmission, Sale, SaleItem
from ..services import create_sale_return, post_sale

D = Decimal


def make_user(username, *perms, superuser=False):
    User = get_user_model()
    if superuser:
        return User.objects.create_superuser(username, password='x')
    user = User.objects.create_user(username, password='x', is_staff=True)
    user.user_permissions.set(Permission.objects.filter(
        content_type__app_label='sales', codename__in=perms))
    return user


class NegativeStockRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='فرع الوسط')
        cls.other = Branch.objects.create(name='فرع ماركا')
        cls.pine = Product.objects.create(name='خشب سويدي', unit='لوح')
        cls.mdf = Product.objects.create(name='MDF', unit='لوح')
        add_opening_stock(cls.shop, cls.pine, D('10'), cls.today)
        add_opening_stock(cls.other, cls.mdf, D('50'), cls.today)
        cls.seller = make_user('seller', 'add_sale', 'view_sale')
        cls.allowed = make_user('allowed', 'add_sale', 'view_sale', 'allow_negative_stock')
        cls.boss = make_user('boss', superuser=True)

    def sale(self, user, lines):
        sale = Sale.objects.create(branch=self.shop, date=self.today, created_by=user)
        for product, qty in lines:
            SaleItem.objects.create(sale=sale, product=product, qty=D(qty), unit_price=D('5'))
        return sale

    def test_seller_cannot_sell_more_than_branch_stock(self):
        sale = self.sale(self.seller, [(self.pine, '12')])
        with self.assertRaises(ValidationError) as caught:
            post_sale(sale)
        self.assertEqual(caught.exception.messages,
                         ['لا يمكن بيع 12 لوح من "خشب سويدي": المتوفر في فرع الوسط 10 فقط.'])
        self.assertFalse(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).exists())
        self.assertEqual(stock_balance(self.shop, self.pine), D('10'))

    def test_exact_stock_is_allowed(self):
        self.assertEqual(post_sale(self.sale(self.seller, [(self.pine, '10')])), [])
        self.assertEqual(stock_balance(self.shop, self.pine), D('0'))

    def test_same_product_on_two_lines_is_summed(self):
        with self.assertRaises(ValidationError):
            post_sale(self.sale(self.seller, [(self.pine, '6'), (self.pine, '5')]))

    def test_stock_in_another_branch_does_not_count(self):
        """MDF في ماركا 50، وفي فرع الوسط صفر."""
        with self.assertRaises(ValidationError) as caught:
            post_sale(self.sale(self.seller, [(self.mdf, '1')]))
        self.assertIn('المتوفر في فرع الوسط 0 فقط', caught.exception.messages[0])

    def test_all_short_products_listed(self):
        with self.assertRaises(ValidationError) as caught:
            post_sale(self.sale(self.seller, [(self.pine, '11'), (self.mdf, '2')]))
        self.assertEqual(len(caught.exception.messages), 2)

    def test_permission_allows_with_warning(self):
        for user in (self.allowed, self.boss):
            with self.subTest(user=user.username):
                warnings = post_sale(self.sale(user, [(self.pine, '12')]))
                self.assertEqual(len(warnings), 1)
                self.assertIn('خشب سويدي', warnings[0])
        self.assertEqual(stock_balance(self.shop, self.pine), D('-14'))

    def test_inactive_user_with_permission_is_refused(self):
        self.allowed.is_active = False
        self.allowed.save()
        with self.assertRaises(ValidationError):
            post_sale(self.sale(self.allowed, [(self.pine, '12')]))

    def test_sale_without_creator_is_refused(self):
        with self.assertRaises(ValidationError):
            post_sale(self.sale(None, [(self.pine, '12')]))

    def test_previous_sale_and_return_are_counted(self):
        first = self.sale(self.seller, [(self.pine, '8')])
        post_sale(first)
        with self.assertRaises(ValidationError):
            post_sale(self.sale(self.seller, [(self.pine, '3')]))
        create_sale_return(first, {first.items.get().pk: D('1')}, self.boss, self.today, 'تالف')
        post_sale(self.sale(self.seller, [(self.pine, '3')]))     # 10 − 8 + 1 = 3
        self.assertEqual(stock_balance(self.shop, self.pine), D('0'))

    def test_manager_role_has_permission_seller_does_not(self):
        call_command('setup_roles', stdout=StringIO())
        perm = 'sales.allow_negative_stock'
        self.assertTrue(Group.objects.get(name='مدير').permissions.filter(codename='allow_negative_stock').exists())
        for role in ('بائع', 'محاسب'):
            self.assertFalse(Group.objects.get(name=role).permissions.filter(
                codename='allow_negative_stock').exists(), role)
        manager = make_user('m')
        manager.groups.add(Group.objects.get(name='مدير'))
        self.assertTrue(get_user_model().objects.get(pk=manager.pk).has_perm(perm))


class NegativeStockPosTests(TestCase):
    """شاشة البيع: الرسالة تظهر فوق الفاتورة، ولا يُحفظ شيء، ويمكن التصحيح وإعادة الإرسال بنفس الرمز."""

    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='فرع الوسط')
        cls.pine = Product.objects.create(name='خشب سويدي', unit='لوح', default_price=D('5'))
        add_opening_stock(cls.shop, cls.pine, D('10'), cls.today)
        cls.seller = make_user('seller', 'add_sale', 'view_sale')

    def post(self, qty, token):
        self.client.force_login(self.seller)
        return self.client.post(reverse('sales:new'), {
            'form_token': token, 'branch': self.shop.pk, 'kind': 'cash', 'customer': '',
            'date': self.today.isoformat(), 'discount': '0', 'paid_at_sale': '0',
            'item_product': [self.pine.pk], 'item_qty': [qty], 'item_price': ['5'], 'item_price_edited': ['0']})

    @staticmethod
    def state_of(response):
        html = response.content.decode()
        start = html.index('>', html.index('id="pos-state"')) + 1
        return json.loads(html[start:html.index('</script>', start)])

    def test_rejected_then_corrected(self):
        token = str(uuid.uuid4())
        response = self.post('15', token)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.state_of(response)['non_field_errors'],
                         ['لا يمكن بيع 15 لوح من "خشب سويدي": المتوفر في فرع الوسط 10 فقط.'])
        self.assertEqual((Sale.objects.count(), PosSubmission.objects.count()), (0, 0))
        self.assertEqual(stock_balance(self.shop, self.pine), D('10'))

        response = self.post('10', token)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(stock_balance(self.shop, self.pine), D('0'))


class SimultaneousSalesTests(TransactionTestCase):
    """بيعان في نفس اللحظة من فرع رصيده 10، كل منهما 8 (من اتصالين منفصلين بقاعدة البيانات، كجهازين).
    الأول يقفل الفرع؛ الثاني ينتظر حتى يُكمل الأول، ثم يرى الرصيد 2 فيُرفض. بلا القفل كان الاثنان يُقبلان
    والرصيد −6."""

    def setUp(self):
        today = timezone.localdate()
        self.shop = Branch.objects.create(name='فرع الوسط')
        self.pine = Product.objects.create(name='خشب سويدي', unit='لوح')
        add_opening_stock(self.shop, self.pine, D('10'), today)
        seller = make_user('seller', 'add_sale')
        self.sales = []
        for _ in range(2):
            sale = Sale.objects.create(branch=self.shop, date=today, created_by=seller)
            SaleItem.objects.create(sale=sale, product=self.pine, qty=D('8'), unit_price=D('5'))
            self.sales.append(sale.pk)

    def test_second_sale_waits_and_is_rejected(self):
        first_locked, release_first = threading.Event(), threading.Event()
        results = {}

        def first():
            try:
                with transaction.atomic():
                    post_sale(Sale.objects.get(pk=self.sales[0]))
                    first_locked.set()
                    release_first.wait(10)   # الفرع مقفول حتى نهاية هذه الـ transaction
                results['first'] = 'ok'
            except Exception as error:   # noqa: BLE001
                results['first'] = error
            finally:
                first_locked.set()
                connection.close()

        def second():
            first_locked.wait(10)
            try:
                with transaction.atomic():
                    post_sale(Sale.objects.get(pk=self.sales[1]))
                results['second'] = 'ok'
            except ValidationError as error:
                results['second'] = error.messages
            except Exception as error:   # noqa: BLE001
                results['second'] = error
            finally:
                results['second_done_at'] = time.monotonic()
                connection.close()

        threads = [threading.Thread(target=first), threading.Thread(target=second)]
        for thread in threads:
            thread.start()
        first_locked.wait(10)
        time.sleep(0.5)
        self.assertNotIn('second', results, 'البيع الثاني يجب أن ينتظر قفل الفرع')
        released_at = time.monotonic()
        release_first.set()
        for thread in threads:
            thread.join(20)

        self.assertEqual(results['first'], 'ok')
        self.assertGreaterEqual(results['second_done_at'], released_at)
        self.assertEqual(results['second'], ['لا يمكن بيع 8 لوح من "خشب سويدي": المتوفر في فرع الوسط 2 فقط.'])
        self.assertEqual(stock_balance(self.shop, self.pine), D('2'))
        self.assertEqual(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).count(), 1)
