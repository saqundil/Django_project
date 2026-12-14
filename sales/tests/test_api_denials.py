"""L1: روابط sales:api_* ترفض بـ JSON: 401 لغير المسجّل، 403 للموظف بلا صلاحية. الصفحات العادية كما هي."""
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from catalog.models import Customer

from .test_pos import PosBase, perms

GET_APIS = ('sales:api_products', 'sales:api_customers', 'sales:api_prices')
SESSION_EXPIRED = 'انتهت الجلسة، سجّل الدخول'


class ApiJsonDenialTests(PosBase):

    def call(self, name, client=None):
        client = client or self.client
        if name == 'sales:api_add_customer':
            return client.post(reverse(name), {'name': 'زبون جديد'})
        return client.get(reverse(name), {'q': 'خشب'})

    def assertJson(self, response, status):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response['Content-Type'], 'application/json')
        return response.json()

    def test_anonymous_gets_401_json_with_login_link(self):
        self.client.logout()
        for name in GET_APIS + ('sales:api_add_customer',):
            with self.subTest(url=name):
                data = self.assertJson(self.call(name), 401)
                self.assertEqual(data['error'], SESSION_EXPIRED)
                self.assertTrue(data['login_url'].startswith(reverse('admin:login')))
                self.assertIn(reverse('sales:new'), data['login_url'])
        self.assertFalse(Customer.objects.filter(name='زبون جديد').exists())

    def test_inactive_user_is_treated_as_logged_out(self):
        user = get_user_model().objects.create_user('gone', password='x', is_staff=True, is_active=False)
        user.user_permissions.set(perms('sales.add_sale'))
        self.client.force_login(user)
        self.assertJson(self.call('sales:api_products'), 401)

    def test_staff_without_permission_gets_403_json(self):
        self.client.force_login(self.nobody)
        for name in GET_APIS + ('sales:api_add_customer',):
            with self.subTest(url=name):
                self.assertEqual(self.assertJson(self.call(name), 403)['error'], 'لا تملك صلاحية هذه العملية.')
        self.assertFalse(Customer.objects.filter(name='زبون جديد').exists())

    def test_add_customer_needs_both_permissions(self):
        seller = get_user_model().objects.create_user('seller2', password='x', is_staff=True)
        seller.user_permissions.set(perms('sales.add_sale'))
        self.client.force_login(seller)
        self.assertJson(self.call('sales:api_products'), 200)
        self.assertJson(self.call('sales:api_add_customer'), 403)

    def test_non_staff_with_permission_gets_403_json(self):
        """كما كان admin_view: غير الموظف لا يدخل، حتى لو مُنح الصلاحية."""
        user = get_user_model().objects.create_user('outsider', password='x', is_staff=False)
        user.user_permissions.set(perms('sales.add_sale', 'catalog.add_customer'))
        self.client.force_login(user)
        for name in GET_APIS + ('sales:api_add_customer',):
            with self.subTest(url=name):
                self.assertJson(self.call(name), 403)

    def test_allowed_cashier_still_gets_results(self):
        for name in GET_APIS:
            with self.subTest(url=name):
                self.assertJson(self.call(name), 200)
        self.assertJson(self.call('sales:api_add_customer'), 201)

    def test_never_cache_and_csrf_kept(self):
        response = self.call('sales:api_products')
        self.assertIn('no-cache', response['Cache-Control'])
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.cashier)
        self.assertEqual(self.call('sales:api_add_customer', client).status_code, 403)
        self.assertFalse(Customer.objects.filter(name='زبون جديد').exists())

    def test_normal_pages_unchanged(self):
        sale = self.make_sale([(self.pine, '1', '10')])
        pages = [reverse('sales:new'), reverse('sales:detail', args=[sale.pk]),
                 reverse('sales:print_a4', args=[sale.pk])]
        self.client.logout()
        for url in pages:
            with self.subTest(url=url, who='anon'):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response['Location'].startswith(reverse('admin:login')))
        self.client.force_login(self.nobody)
        for url in pages:
            with self.subTest(url=url, who='nobody'):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)
                self.assertNotEqual(response['Content-Type'], 'application/json')


class PosScriptTests(PosBase):
    """pos.js: عند 401 تظهر "انتهت الجلسة، سجّل الدخول" ورابط الدخول من الرد."""

    def test_pos_js_handles_401(self):
        script = (Path(settings.BASE_DIR) / 'sales' / 'static' / 'sales' / 'pos.js').read_text(encoding='utf-8')
        self.assertIn(f"const SESSION_EXPIRED = '{SESSION_EXPIRED}';", script)
        self.assertIn('response.status === 401', script)
        self.assertIn('data.login_url', script)
        self.assertNotIn('showGlobalError(err.message);', script)
