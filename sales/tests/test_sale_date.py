"""قاعدة تاريخ الفاتورة (H3 في تقرير الفحص): المستقبل ممنوع على الجميع، والبائع يرجع 3 أيام فقط
(settings.SALES_BACKDATE_DAYS)، ومن يملك sales.backdate_sale بلا حد. القاعدة في sales/forms.py: sale_date_limits.

الحالة الحدّية من التقرير: فاتورة بتاريخ بعد 400 يوم كانت تُحفظ.
"""
import json
import uuid
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product
from inventory.services import add_opening_stock

from ..forms import sale_date_limits
from ..models import Sale


def perms(*codenames):
    return [Permission.objects.get(content_type__app_label='sales', codename=c) for c in codenames]


@override_settings(SALES_BACKDATE_DAYS=3)
class SaleDateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.today = timezone.localdate()
        cls.shop = Branch.objects.create(name='فرع')
        cls.pine = Product.objects.create(name='خشب سويدي', default_price=Decimal('10'))
        add_opening_stock(cls.shop, cls.pine, Decimal('100'), cls.today)
        cls.seller = User.objects.create_user('seller', password='x', is_staff=True)
        cls.seller.user_permissions.set(perms('add_sale', 'view_sale'))
        cls.manager = User.objects.create_user('manager', password='x', is_staff=True)
        cls.manager.user_permissions.set(perms('add_sale', 'view_sale', 'backdate_sale'))
        cls.boss = User.objects.create_superuser('boss', password='x')

    def post(self, user, days_offset):
        self.client.force_login(user)
        return self.client.post(reverse('sales:new'), {
            'form_token': str(uuid.uuid4()), 'branch': self.shop.pk, 'kind': 'cash', 'customer': '',
            'date': (self.today + timedelta(days=days_offset)).isoformat(), 'discount': '0', 'paid_at_sale': '0',
            'item_product': [self.pine.pk], 'item_qty': ['1'], 'item_price': ['10'], 'item_price_edited': ['0'],
        })

    def assert_saved(self, response, days_offset):
        self.assertEqual(response.status_code, 302, response.content.decode()[:300])
        self.assertEqual(Sale.objects.latest('id').date, self.today + timedelta(days=days_offset))

    @staticmethod
    def date_errors(response):
        """رسائل حقل التاريخ من حالة الشاشة (json_script يرمّز العربية، فلا يُبحث في HTML مباشرة)."""
        html = response.content.decode()
        start = html.index('>', html.index('id="pos-state"')) + 1
        return ' '.join(json.loads(html[start:html.index('</script>', start)])['errors'].get('date', []))

    def assert_rejected(self, response, text):
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertIn(text, self.date_errors(response))

    # ---- المستقبل ممنوع على الجميع

    def test_future_date_rejected_for_everyone(self):
        for user in (self.seller, self.manager, self.boss):
            with self.subTest(user=user.username):
                self.assert_rejected(self.post(user, 1), 'في المستقبل')

    def test_400_days_in_future_rejected(self):
        self.assert_rejected(self.post(self.boss, 400), 'في المستقبل')

    # ---- البائع: اليوم حتى 3 أيام للخلف

    def test_seller_today_and_up_to_3_days_back_allowed(self):
        for offset in (0, -1, -3):
            with self.subTest(offset=offset):
                self.assert_saved(self.post(self.seller, offset), offset)

    def test_seller_4_days_back_rejected(self):
        response = self.post(self.seller, -4)
        self.assert_rejected(response, 'أقدم من 3 أيام')
        self.assertIn((self.today - timedelta(days=3)).isoformat(), self.date_errors(response))

    @override_settings(SALES_BACKDATE_DAYS=0)
    def test_zero_days_means_today_only(self):
        self.assert_rejected(self.post(self.seller, -1), 'أقدم من 0 أيام')
        self.assert_saved(self.post(self.seller, 0), 0)

    # ---- صلاحية backdate_sale والمدير العام: بلا حد للخلف

    def test_backdate_permission_has_no_limit(self):
        self.assert_saved(self.post(self.manager, -400), -400)

    def test_superuser_has_no_limit(self):
        self.assert_saved(self.post(self.boss, -30), -30)

    # ---- حدود حقل التاريخ في الشاشة (عرض فقط)

    def test_limits_function(self):
        self.assertEqual(sale_date_limits(self.seller, self.today), (self.today - timedelta(days=3), self.today))
        self.assertEqual(sale_date_limits(self.manager, self.today), (None, self.today))
        self.assertEqual(sale_date_limits(None, self.today), (self.today - timedelta(days=3), self.today))

    def test_date_input_has_min_and_max_for_seller(self):
        self.client.force_login(self.seller)
        page = self.client.get(reverse('sales:new')).content.decode()
        self.assertIn(f'max="{self.today.isoformat()}"', page)
        self.assertIn(f'min="{(self.today - timedelta(days=3)).isoformat()}"', page)

    def test_date_input_has_no_min_with_backdate_permission(self):
        self.client.force_login(self.manager)
        page = self.client.get(reverse('sales:new')).content.decode()
        self.assertIn(f'max="{self.today.isoformat()}"', page)
        self.assertNotRegex(page, r'id="sale-date"[^>]*min=')
