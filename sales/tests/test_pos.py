"""اختبارات شاشة البيع (/dashboard/sales/): الصلاحيات، و endpoints البحث، والحفظ، والطباعة."""
import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from core.models import AuditLog
from core.services import cancel_document
from inventory.models import StockMovement
from inventory.services import add_opening_stock, stock_balance

from ..models import Payment, PosSubmission, Sale, SaleItem
from ..services import customer_balance, post_sale, suggest_price


def perms(*codenames):
    result = []
    for full in codenames:
        app, codename = full.split('.')
        result.append(Permission.objects.get(content_type__app_label=app, codename=codename))
    return result


class PosBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='فرع القويسمة')
        cls.wasat = Branch.objects.create(name='الفرع الأوسط')
        cls.closed = Branch.objects.create(name='فرع مغلق', is_active=False)
        cls.pine = Product.objects.create(name='خشب صنوبر سويدي', unit='لوح', default_price=Decimal('12.500'))
        cls.mdf = Product.objects.create(name='لوح MDF 18 ملم', unit='لوح', default_price=Decimal('8'))
        cls.old = Product.objects.create(name='خشب صنوبر قديم', default_price=Decimal('1'), is_active=False)
        cls.customer = Customer.objects.create(name='أبو أحمد النجار', phone='0791112233',
                                               opening_balance=Decimal('100'))
        cls.inactive_customer = Customer.objects.create(name='أبو أحمد القديم', is_active=False)
        add_opening_stock(cls.shop, cls.pine, Decimal('20'), cls.today)
        add_opening_stock(cls.wasat, cls.pine, Decimal('5'), cls.today)
        add_opening_stock(cls.shop, cls.mdf, Decimal('3'), cls.today)

        cls.cashier = User.objects.create_user('cashier', password='x', is_staff=True)
        cls.cashier.user_permissions.set(perms('sales.add_sale', 'sales.view_sale', 'catalog.add_customer'))
        cls.viewer = User.objects.create_user('viewer', password='x', is_staff=True)
        cls.viewer.user_permissions.set(perms('sales.view_sale'))
        cls.nobody = User.objects.create_user('nobody', password='x', is_staff=True)

    def setUp(self):
        self.client.force_login(self.cashier)

    def new_token(self):
        return str(uuid.uuid4())

    def post_sale_form(self, items, token=None, **fields):
        data = {
            'form_token': token or self.new_token(),
            'branch': self.shop.pk, 'kind': 'cash', 'customer': '', 'date': self.today.isoformat(),
            'discount': '0', 'paid_at_sale': '0',
            'item_product': [], 'item_qty': [], 'item_price': [], 'item_price_edited': [],
        }
        data.update(fields)
        for product, qty, price in items:
            data['item_product'].append(getattr(product, 'pk', product))
            data['item_qty'].append(qty)
            data['item_price'].append(price)
            data['item_price_edited'].append('0')
        return self.client.post(reverse('sales:new'), data)

    def make_sale(self, items, kind=Sale.Kind.CASH, customer=None, discount='0', paid='0'):
        sale = Sale.objects.create(branch=self.shop, kind=kind, customer=customer, date=self.today,
                                   discount=Decimal(discount), paid_at_sale=Decimal(paid), created_by=self.cashier)
        for product, qty, price in items:
            SaleItem.objects.create(sale=sale, product=product, qty=Decimal(qty), unit_price=Decimal(price))
        post_sale(sale)
        sale.refresh_from_db()
        return sale


class PosAccessTests(PosBase):

    def urls(self):
        sale = self.make_sale([(self.pine, '1', '10')])
        return {
            'add': [reverse('sales:new'), reverse('sales:api_products') + '?q=خشب',
                    reverse('sales:api_customers') + '?q=أبو',
                    reverse('sales:api_prices') + f'?product={self.pine.pk}'],
            'view': [reverse('sales:detail', args=[sale.pk]), reverse('sales:print_a4', args=[sale.pk]),
                     reverse('sales:print_receipt', args=[sale.pk])],
        }

    def test_anonymous_redirected_to_admin_login(self):
        """الصفحات تحوّل لصفحة الدخول؛ روابط api/ ترجع 401 JSON (L1، sales/tests/test_api_denials.py)."""
        urls = self.urls()
        self.client.logout()
        pages = [urls['add'][0]] + urls['view']
        for url in pages:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertTrue(response['Location'].startswith(reverse('admin:login')), url)
        for url in urls['add'][1:]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 401, url)
            self.assertEqual(response['Content-Type'], 'application/json', url)
        response = self.client.post(reverse('sales:api_add_customer'), {'name': 'س'})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(Customer.objects.filter(name='س').count(), 0)

    def test_logged_in_without_permission_gets_403(self):
        urls = self.urls()
        self.client.force_login(self.nobody)
        for url in urls['add'] + urls['view']:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        self.assertEqual(self.client.post(reverse('sales:api_add_customer'), {'name': 'س'}).status_code, 403)
        self.assertEqual(self.post_sale_form([(self.pine, '1', '10')]).status_code, 403)

    def test_view_permission_alone_cannot_open_new_screen_but_can_print(self):
        urls = self.urls()
        self.client.force_login(self.viewer)
        for url in urls['add']:
            self.assertEqual(self.client.get(url).status_code, 403, url)
        for url in urls['view']:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_add_customer_needs_customer_permission(self):
        user = get_user_model().objects.create_user('seller', password='x', is_staff=True)
        user.user_permissions.set(perms('sales.add_sale'))
        self.client.force_login(user)
        response = self.client.post(reverse('sales:api_add_customer'), {'name': 'زبون'})
        self.assertEqual(response.status_code, 403)
        page = self.client.get(reverse('sales:new'))
        self.assertNotContains(page, 'id="customer-new"')

    def test_cashier_can_open_screen(self):
        response = self.client.get(reverse('sales:new'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="customer-new"')
        self.assertContains(response, 'sales/pos.js')

    def test_add_customer_rejects_get_and_requires_csrf(self):
        self.assertEqual(self.client.get(reverse('sales:api_add_customer')).status_code, 405)
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.cashier)
        response = client.post(reverse('sales:api_add_customer'), {'name': 'بلا رمز'})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Customer.objects.filter(name='بلا رمز').exists())


class PosSearchTests(PosBase):

    def test_product_search_returns_available_for_selected_branch_and_skips_inactive(self):
        url = reverse('sales:api_products')
        results = self.client.get(url, {'q': 'صنوبر', 'branch': self.shop.pk}).json()['results']
        self.assertEqual([r['name'] for r in results], [self.pine.name])   # القديم غير فعّال
        self.assertEqual(results[0]['available'], '20.000')
        self.assertEqual(results[0]['unit'], 'لوح')
        self.assertEqual(results[0]['default_price'], '12.500')

        results = self.client.get(url, {'q': 'صنوبر', 'branch': self.wasat.pk}).json()['results']
        self.assertEqual(results[0]['available'], '5.000')

        # بعد بيع 4 من القويسمة
        self.make_sale([(self.pine, '4', '12')])
        results = self.client.get(url, {'q': 'صنوبر', 'branch': self.shop.pk}).json()['results']
        self.assertEqual(Decimal(results[0]['available']), stock_balance(self.shop, self.pine))
        self.assertEqual(results[0]['available'], '16.000')

    def test_product_search_by_part_of_arabic_name_and_several_words(self):
        url = reverse('sales:api_products')
        names = [r['name'] for r in self.client.get(url, {'q': 'سويد'}).json()['results']]
        self.assertEqual(names, [self.pine.name])
        names = [r['name'] for r in self.client.get(url, {'q': 'لوح 18'}).json()['results']]
        self.assertEqual(names, [self.mdf.name])
        self.assertIsNone(self.client.get(url, {'q': 'سويد'}).json()['results'][0]['available'])

    def test_product_search_limited_to_15(self):
        for i in range(20):
            Product.objects.create(name=f'خشب تجريبي {i}')
        results = self.client.get(reverse('sales:api_products'), {'q': 'تجريبي'}).json()['results']
        self.assertEqual(len(results), 15)

    def test_product_lookup_by_ids(self):
        results = self.client.get(reverse('sales:api_products'),
                                  {'ids': f'{self.pine.pk},{self.mdf.pk},{self.old.pk}',
                                   'branch': self.shop.pk}).json()['results']
        self.assertEqual({r['id']: r['available'] for r in results},
                         {self.pine.pk: '20.000', self.mdf.pk: '3.000'})

    def test_customer_search_returns_balance_and_skips_inactive(self):
        self.make_sale([(self.pine, '2', '10')], kind=Sale.Kind.CREDIT, customer=self.customer, paid='5')
        Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('7'))
        results = self.client.get(reverse('sales:api_customers'), {'q': 'أبو أحمد'}).json()['results']
        self.assertEqual([r['name'] for r in results], [self.customer.name])
        self.assertEqual(results[0]['balance'], '108.000')   # 100 + 20 − 5 − 7
        self.assertEqual(Decimal(results[0]['balance']), customer_balance(self.customer))
        self.assertEqual(results[0]['phone'], '0791112233')

    def test_customer_search_by_phone_in_any_format(self):
        for q in ('0791112233', '+962 79 111 2233', '1112'):
            results = self.client.get(reverse('sales:api_customers'), {'q': q}).json()['results']
            self.assertEqual([r['id'] for r in results], [self.customer.pk], q)

    def test_suggested_price_matches_suggest_price(self):
        url = reverse('sales:api_prices')
        data = self.client.get(url, {'customer': self.customer.pk, 'product': self.pine.pk}).json()
        self.assertEqual(data['prices'][str(self.pine.pk)], '12.500')

        self.make_sale([(self.pine, '1', '11.250')], kind=Sale.Kind.CREDIT, customer=self.customer)
        data = self.client.get(url, {'customer': self.customer.pk,
                                     'product': [self.pine.pk, self.mdf.pk]}).json()
        self.assertEqual(Decimal(data['prices'][str(self.pine.pk)]), suggest_price(self.customer, self.pine))
        self.assertEqual(data['prices'][str(self.pine.pk)], '11.250')
        self.assertEqual(data['prices'][str(self.mdf.pk)], '8.000')
        # بلا زبون: السعر الافتراضي
        data = self.client.get(url, {'product': self.pine.pk}).json()
        self.assertEqual(data['prices'][str(self.pine.pk)], '12.500')


class PosSaveTests(PosBase):

    def test_server_ignores_forged_totals(self):
        response = self.post_sale_form(
            [(self.pine, '2', '12.500'), (self.mdf, '1.5', '8')], discount='1',
            total='1', subtotal='1', line_total='1', item_total=['1', '1'], balance_after='0',
        )
        sale = Sale.objects.get()
        self.assertRedirects(response, reverse('sales:detail', args=[sale.pk]))
        self.assertEqual(sale.total, Decimal('36'))    # 25 + 12 − 1
        self.assertEqual(sorted(sale.items.values_list('line_total', flat=True)), [Decimal('12'), Decimal('25')])

    def test_credit_without_customer_saves_nothing_and_keeps_items(self):
        response = self.post_sale_form([(self.pine, '2', '12.500'), (self.mdf, '1', '8')], kind='credit')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
        self.assertEqual(StockMovement.objects.filter(kind=StockMovement.Kind.SALE).count(), 0)
        self.assertEqual(PosSubmission.objects.count(), 0)
        state = response.context['state']
        self.assertEqual(state['errors']['customer'], ['بيع الحساب يحتاج زبونًا.'])
        self.assertEqual([i['product']['id'] for i in state['items']], [self.pine.pk, self.mdf.pk])
        self.assertEqual([i['qty'] for i in state['items']], ['2', '1'])
        self.assertContains(response, 'data-error-for="customer"', status_code=400)
        # نفس الرمز يبقى صالحًا بعد التصحيح
        self.assertEqual(str(response.context['form_token']), response.wsgi_request.POST['form_token'])

    def test_item_errors_return_under_their_row(self):
        response = self.post_sale_form([(self.pine, '0', '12'), (self.old, '1', '1'), ('', '3', '5')])
        self.assertEqual(response.status_code, 400)
        items = response.context['state']['items']
        self.assertIn('qty', items[0]['errors'])
        self.assertIn('product', items[1]['errors'])   # صنف غير فعّال
        self.assertIn('product', items[2]['errors'])
        self.assertEqual(Sale.objects.count(), 0)

    def test_no_items_is_rejected(self):
        response = self.post_sale_form([])
        self.assertEqual(response.status_code, 400)
        self.assertIn('أضف بندًا واحدًا على الأقل.', response.context['state']['non_field_errors'])
        self.assertEqual(Sale.objects.count(), 0)

    def test_cash_with_paid_amount_is_rejected_by_model_rule(self):
        response = self.post_sale_form([(self.pine, '1', '10')], paid_at_sale='5')
        self.assertEqual(response.status_code, 400)
        self.assertIn('paid_at_sale', response.context['state']['errors'])

    def test_save_creates_movements_created_by_and_audit(self):
        response = self.post_sale_form(
            [(self.pine, '4', '12'), (self.mdf, '3', '8')], kind='credit',
            customer=self.customer.pk, paid_at_sale='10', discount='2',
        )
        sale = Sale.objects.get()
        self.assertRedirects(response, reverse('sales:detail', args=[sale.pk]), fetch_redirect_response=False)
        self.assertEqual(sale.created_by, self.cashier)
        self.assertEqual(sale.total, Decimal('70'))
        self.assertEqual(sale.paid_at_sale, Decimal('10'))
        ct = ContentType.objects.get_for_model(Sale)
        movements = StockMovement.objects.filter(content_type=ct, object_id=sale.pk)
        self.assertEqual({m.product_id: m.qty for m in movements}, {self.pine.pk: Decimal('-4'), self.mdf.pk: Decimal('-3')})
        self.assertEqual(stock_balance(self.shop, self.mdf), Decimal('0'))   # كل المتوفر؛ أكثر منه يُرفض (H2)

        log = AuditLog.objects.get(content_type=ct, object_id=sale.pk)
        self.assertEqual(log.action, AuditLog.Action.CREATE)
        self.assertEqual(log.user, self.cashier)
        self.assertEqual(log.changes['fields']['kind']['new'], 'على الحساب')
        self.assertEqual(log.changes['fields']['total']['new'], '70.000')
        self.assertEqual(len(log.changes['items']['new']), 2)
        self.assertEqual(customer_balance(self.customer), Decimal('160'))   # 100 + 70 − 10
        # البيع بلا رصيد ورسالته في الشاشة: sales/tests/test_negative_stock.py (H2)

    def test_audit_log_has_same_shape_as_admin(self):
        """سجل الإنشاء من الشاشة بنفس شكل سجل لوحة الإدارة. كان يُقارَن بفاتورة أُنشئت من الأدمن؛ منذ إغلاق
        ذلك (docs/FIXES.md البند 5) يُقارَن بما يبنيه AuditAdminMixin بإعدادات SaleAdmin نفسها،
        وتعرضه صفحة الفاتورة في الأدمن في "سجل التعديلات"."""
        from core import audit
        from sales.admin import SaleAdmin
        self.post_sale_form([(self.pine, '1', '10')])
        sale = Sale.objects.get()
        pos_log = AuditLog.objects.get(content_type=ContentType.objects.get_for_model(Sale))
        admin_shape = audit.diff(sale, None, audit.snapshot(sale, SaleAdmin.audit_items_attr))
        self.assertEqual(set(admin_shape), set(pos_log.changes))
        self.assertEqual(set(admin_shape['fields']), set(pos_log.changes['fields']))
        self.assertEqual(admin_shape['items'], pos_log.changes['items'])

        admin = get_user_model().objects.create_superuser('boss', 'b@example.com', 'x')
        self.client.force_login(admin)
        page = self.client.get(reverse('admin:sales_sale_change', args=[sale.pk]))
        self.assertContains(page, 'سجل التعديلات')
        self.assertContains(page, audit.summarize(pos_log))

    def test_double_submit_creates_one_sale(self):
        token = self.new_token()
        first = self.post_sale_form([(self.pine, '2', '10')], token=token)
        second = self.post_sale_form([(self.pine, '2', '10')], token=token)
        self.assertEqual(Sale.objects.count(), 1)
        sale = Sale.objects.get()
        self.assertRedirects(first, reverse('sales:detail', args=[sale.pk]))
        self.assertRedirects(second, reverse('sales:detail', args=[sale.pk]))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('18'))
        self.assertEqual(AuditLog.objects.filter(action=AuditLog.Action.CREATE,
                                                 content_type=ContentType.objects.get_for_model(Sale)).count(), 1)

    def test_missing_token_is_rejected(self):
        response = self.client.post(reverse('sales:new'), {
            'branch': self.shop.pk, 'kind': 'cash', 'date': self.today.isoformat(),
            'item_product': [self.pine.pk], 'item_qty': ['1'], 'item_price': ['1'],
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)

    def test_branch_remembered_in_session(self):
        page = self.client.get(reverse('sales:new'))
        self.assertIsNone(page.context['state']['branch'])   # أول مرة: يختار الموظف الفرع

        self.post_sale_form([(self.pine, '1', '10')], branch=self.wasat.pk)
        self.assertEqual(self.client.session['pos_branch_id'], self.wasat.pk)
        page = self.client.get(reverse('sales:new'))
        self.assertEqual(page.context['state']['branch'], self.wasat.pk)

        # زر "فاتورة جديدة بنفس الفرع" يمرّر الفرع، ويُحفظ في الجلسة
        page = self.client.get(reverse('sales:new'), {'branch': self.shop.pk})
        self.assertEqual(page.context['state']['branch'], self.shop.pk)
        self.assertEqual(self.client.get(reverse('sales:new')).context['state']['branch'], self.shop.pk)

        # فرع غير فعّال لا يُعتمد
        page = self.client.get(reverse('sales:new'), {'branch': self.closed.pk})
        self.assertEqual(page.context['state']['branch'], self.shop.pk)

    def test_inactive_branch_rejected_on_save(self):
        response = self.post_sale_form([(self.pine, '1', '10')], branch=self.closed.pk)
        self.assertEqual(response.status_code, 400)
        self.assertIn('branch', response.context['state']['errors'])


class PosAddCustomerTests(PosBase):

    def test_normalizes_phone_and_logs(self):
        response = self.client.post(reverse('sales:api_add_customer'),
                                    {'name': 'سامر الخطيب', 'phone': '+962 77 665-4321'})
        self.assertEqual(response.status_code, 201)
        data = response.json()['customer']
        customer = Customer.objects.get(pk=data['id'])
        self.assertEqual(customer.phone, '0776654321')
        self.assertEqual(data['phone'], '0776654321')
        self.assertEqual(data['balance'], '0.000')
        log = AuditLog.objects.get(content_type=ContentType.objects.get_for_model(Customer), object_id=customer.pk)
        self.assertEqual(log.action, AuditLog.Action.CREATE)
        self.assertEqual(log.user, self.cashier)
        self.assertEqual(log.changes['fields']['phone']['new'], '0776654321')

    def test_rejects_duplicate_phone_in_any_format(self):
        response = self.client.post(reverse('sales:api_add_customer'),
                                    {'name': 'مكرر', 'phone': '00962 79 111 2233'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('phone', response.json()['errors'])
        self.assertFalse(Customer.objects.filter(name='مكرر').exists())
        self.assertFalse(AuditLog.objects.filter(content_type=ContentType.objects.get_for_model(Customer)).exists())

    def test_name_required(self):
        response = self.client.post(reverse('sales:api_add_customer'), {'name': '', 'phone': ''})
        self.assertEqual(response.status_code, 400)
        self.assertIn('name', response.json()['errors'])


class PosPagesTests(PosBase):

    def test_detail_page(self):
        sale = self.make_sale([(self.pine, '3', '12.500')], kind=Sale.Kind.CREDIT,
                              customer=self.customer, paid='7.5')
        response = self.client.get(reverse('sales:detail', args=[sale.pk]))
        self.assertContains(response, 'فاتورة بيع رقم ' + str(sale.pk))
        self.assertContains(response, '37.500')
        self.assertContains(response, '30.000')           # المتبقي
        self.assertContains(response, '130.000')          # الرصيد بعدها: 100 + 37.5 − 7.5
        self.assertContains(response, f'?branch={self.shop.pk}')
        self.assertNotContains(response, 'cancel-banner')

    def test_print_pages(self):
        add_opening_stock(self.shop, self.pine, Decimal('1234'), self.today)
        sale = self.make_sale([(self.pine, '1234', '1')], kind=Sale.Kind.CREDIT, customer=self.customer, paid='34')
        for name in ('sales:print_a4', 'sales:print_receipt'):
            response = self.client.get(reverse(name, args=[sale.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, f'<span class="num">{sale.pk}</span>' if 'a4' in name
                                else f'<b class="num">{sale.pk}</b>', html=False)
            self.assertContains(response, '1,234.000')       # الإجمالي
            self.assertContains(response, '1,200.000')       # المتبقي
            self.assertContains(response, '1,300.000')       # الرصيد بعدها
            self.assertContains(response, 'sales/print.js')
            self.assertContains(response, 'عبر المحيط للأخشاب')
            self.assertNotContains(response, 'ملغاة')
        a4 = self.client.get(reverse('sales:print_a4', args=[sale.pk]))
        self.assertContains(a4, 'توقيع المستلم')
        self.assertContains(a4, '0791112233')
        self.assertContains(a4, 'cashier')

    def test_balance_after_is_as_of_this_invoice(self):
        sale = self.make_sale([(self.pine, '1', '10')], kind=Sale.Kind.CREDIT, customer=self.customer, paid='4')
        self.make_sale([(self.pine, '1', '50')], kind=Sale.Kind.CREDIT, customer=self.customer)
        response = self.client.get(reverse('sales:print_a4', args=[sale.pk]))
        self.assertEqual(response.context['balance_after'], Decimal('106'))

    def test_cancelled_sale_pages(self):
        sale = self.make_sale([(self.pine, '2', '10')])
        cancel_document(sale, self.cashier, 'خطأ في الإدخال')
        detail = self.client.get(reverse('sales:detail', args=[sale.pk]))
        self.assertContains(detail, 'cancel-banner')
        self.assertContains(detail, 'خطأ في الإدخال')
        for name in ('sales:print_a4', 'sales:print_receipt'):
            response = self.client.get(reverse(name, args=[sale.pk]))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'ملغاة')
            self.assertContains(response, 'cancelled-stamp')

    def test_script_in_product_name_is_escaped_everywhere(self):
        evil = Product.objects.create(name='<script>alert(1)</script>', default_price=Decimal('1'))
        bad_customer = Customer.objects.create(name='<img src=x onerror=alert(2)>')
        add_opening_stock(self.shop, evil, Decimal('1'), self.today)
        sale = self.make_sale([(evil, '1', '1')], kind=Sale.Kind.CREDIT, customer=bad_customer)
        pages = [
            self.client.get(reverse('sales:detail', args=[sale.pk])),
            self.client.get(reverse('sales:print_a4', args=[sale.pk])),
            self.client.get(reverse('sales:print_receipt', args=[sale.pk])),
            # إعادة عرض الشاشة بعد خطأ: الصنف والزبون داخل بيانات JSON
            self.post_sale_form([(evil, '0', '1')], kind='credit', customer=bad_customer.pk),
        ]
        for response in pages:
            content = response.content.decode()
            self.assertNotIn('<script>alert(1)</script>', content)
            self.assertNotIn('<img src=x', content)
        self.assertIn('&lt;script&gt;', pages[0].content.decode())
        self.assertIn('\\u003Cscript\\u003E', pages[3].content.decode())
        api = self.client.get(reverse('sales:api_products'), {'q': 'script'})
        self.assertEqual(api['Content-Type'], 'application/json')


class PosAdminLinksTests(PosBase):

    def test_links_in_admin(self):
        admin = get_user_model().objects.create_superuser('boss', 'b@example.com', 'x')
        self.client.force_login(admin)
        new_url = reverse('sales:new')
        self.assertContains(self.client.get(reverse('admin:sales_sale_changelist')), new_url)
        self.assertContains(self.client.get(reverse('admin:index')), new_url)

    def test_detail_links_to_admin(self):
        sale = self.make_sale([(self.pine, '1', '1')])
        response = self.client.get(reverse('sales:detail', args=[sale.pk]))
        self.assertContains(response, reverse('admin:sales_sale_change', args=[sale.pk]))
