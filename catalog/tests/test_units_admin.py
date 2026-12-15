"""شاشات الوحدات في لوحة الإدارة: قائمة الوحدات، وعمود الوحدة، وبطاقة التحويلات في صفحة الصنف."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.admin import product_conversions
from catalog.models import Product, ProductUnit, Unit

D = Decimal


class UnitsAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = get_user_model().objects.create_superuser('boss', 'boss@example.com', 'pass12345')
        cls.board = Unit.objects.get(name='لوح')
        cls.cubic = Unit.objects.get(name='متر مكعب')
        cls.plank = Product.objects.create(name='لوح مقاس', stock_unit=cls.board, length_mm=D('2000'),
                                           width_mm=D('95'), thickness_mm=D('18'))
        cls.legacy = Product.objects.create(name='صنف قديم', unit='متر')

    def setUp(self):
        self.client.force_login(self.boss)

    def test_units_list_opens(self):
        response = self.client.get(reverse('admin:catalog_unit_changelist'))
        self.assertContains(response, 'متر مكعب')
        self.assertContains(response, 'متر طولي')

    def test_product_list_marks_a_product_without_a_stock_unit(self):
        response = self.client.get(reverse('admin:catalog_product_changelist'))
        self.assertContains(response, 'لوح')
        self.assertContains(response, 'لم تُحدَّد وحدة رصيد بعد')
        self.assertContains(response, '2000×95×18')

    def test_conversions_card_lists_what_one_stock_unit_equals(self):
        url = reverse('admin:catalog_product_change', args=[self.plank.pk])
        response = self.client.get(url)
        self.assertContains(response, 'التحويلات المتاحة')
        self.assertContains(response, '0.00342')
        self.assertContains(response, 'الأبعاد')

    def test_conversions_card_says_so_when_there_is_no_rule(self):
        plain = Product.objects.create(name='صنف بلا أبعاد', stock_unit=self.board)
        response = self.client.get(reverse('admin:catalog_product_change', args=[plain.pk]))
        self.assertContains(response, 'غير قابلة للتحويل')

    def test_conversions_rows(self):
        rows = {row['unit']: row for row in product_conversions(self.plank)}
        self.assertEqual(rows['متر طولي']['measure'], '2')
        self.assertEqual(rows['متر مربع']['measure'], '0.19')
        self.assertEqual(rows['متر مكعب']['measure'], '0.00342')
        self.assertEqual(rows['متر مكعب']['source'], 'الأبعاد')
        self.assertNotIn('قطعة', rows)   # لا قاعدة لها: لا تظهر بصفر

    def test_explicit_factor_is_labelled(self):
        bundle = Unit.objects.create(name='ربطة')
        plain = Product.objects.create(name='صنف بربطة', stock_unit=self.board)
        ProductUnit.objects.create(product=plain, unit=bundle, per_stock_unit=D('0.083333333'))
        rows = {row['unit']: row for row in product_conversions(plain)}
        self.assertEqual(rows['ربطة']['source'], 'معامل صريح')

    def test_product_without_stock_unit_has_no_conversions(self):
        self.assertEqual(product_conversions(self.legacy), [])

    def test_product_form_requires_a_stock_unit(self):
        response = self.client.post(reverse('admin:catalog_product_add'), {
            'name': 'صنف جديد', 'category': '', 'stock_unit': '', 'length_mm': '', 'width_mm': '',
            'thickness_mm': '', 'default_price': '10', 'reorder_level': '0', 'notes': '',
            'alt_units-TOTAL_FORMS': '0', 'alt_units-INITIAL_FORMS': '0',
            'alt_units-MIN_NUM_FORMS': '0', 'alt_units-MAX_NUM_FORMS': '1000'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(name='صنف جديد').exists())

    def test_product_form_saves_with_a_stock_unit(self):
        response = self.client.post(reverse('admin:catalog_product_add'), {
            'name': 'صنف جديد', 'category': '', 'stock_unit': self.board.pk, 'length_mm': '2440',
            'width_mm': '1220', 'thickness_mm': '18', 'default_price': '10', 'reorder_level': '0',
            'notes': '', 'alt_units-TOTAL_FORMS': '0', 'alt_units-INITIAL_FORMS': '0',
            'alt_units-MIN_NUM_FORMS': '0', 'alt_units-MAX_NUM_FORMS': '1000'})
        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(name='صنف جديد')
        self.assertEqual(product.stock_unit, self.board)
        self.assertEqual(product.unit_label, 'لوح')
