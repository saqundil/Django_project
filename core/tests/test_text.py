"""توحيد النص العربي للبحث: الدالة، وحقل search_name، والبحث في شاشة البيع ولوحة الإدارة و autocomplete."""
import importlib
from decimal import Decimal

from django.apps import apps
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from catalog.models import Customer, Product
from core.models import AuditLog

from ..text import normalize_arabic


class NormalizeArabicTests(SimpleTestCase):

    def test_alef_forms(self):
        self.assertEqual(normalize_arabic('أحمد إبراهيم آمنة ٱلنور'), 'احمد ابراهيم امنه النور')

    def test_teh_marbuta(self):
        self.assertEqual(normalize_arabic('مكتبة'), 'مكتبه')

    def test_alef_maqsura(self):
        self.assertEqual(normalize_arabic('مصطفى'), 'مصطفي')

    def test_hamza_on_waw_and_yeh(self):
        self.assertEqual(normalize_arabic('مؤسسة'), 'موسسه')
        self.assertEqual(normalize_arabic('هيئة'), 'هييه')

    def test_strips_diacritics(self):
        # فتحة، ضمة، كسرة، سكون، شدة، وتنوين بأنواعه الثلاثة
        self.assertEqual(normalize_arabic('مُحَمَّد'), 'محمد')
        self.assertEqual(normalize_arabic('عِلْم'), 'علم')
        self.assertEqual(normalize_arabic('كتابًا كتابٌ كتابٍ'), 'كتابا كتاب كتاب')

    def test_strips_tatweel(self):
        self.assertEqual(normalize_arabic('خشـــب'), 'خشب')

    def test_collapses_spaces(self):
        self.assertEqual(normalize_arabic('  لوح   سويدي \t 2  سم '), 'لوح سويدي 2 سم')

    def test_keeps_latin_digits_and_empty(self):
        self.assertEqual(normalize_arabic('MDF 18 ملم'), 'MDF 18 ملم')
        self.assertEqual(normalize_arabic(''), '')
        self.assertEqual(normalize_arabic(None), '')


class SearchBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ahmad = Customer.objects.create(name='أحمد الخطيب', phone='0791112233')
        cls.library = Customer.objects.create(name='مكتبة النور', phone='0782223344')
        cls.abu_ali = Customer.objects.create(name='أبو علي', phone='0773334455')
        cls.mustafa = Customer.objects.create(name='مُصطفى')
        cls.swedish = Product.objects.create(name='لوح سويدي 2 سم', default_price=Decimal('12.500'))
        cls.beech = Product.objects.create(name='خشب زان', default_price=Decimal('6'))
        cls.admin = get_user_model().objects.create_superuser('boss', 'boss@example.com', 'x')

    def setUp(self):
        self.client.force_login(self.admin)


class SearchNameFieldTests(SearchBase):

    def test_filled_on_save_and_updated_with_name(self):
        self.assertEqual(self.ahmad.search_name, 'احمد الخطيب')
        self.assertEqual(Customer.objects.get(pk=self.mustafa.pk).search_name, 'مصطفي')
        self.beech.name = 'خشب زانٍ مُستورد'
        self.beech.save(update_fields=['name'])
        self.assertEqual(Product.objects.get(pk=self.beech.pk).search_name, 'خشب زان مستورد')

    def test_not_editable_and_not_in_audit(self):
        self.assertFalse(Customer._meta.get_field('search_name').editable)
        self.client.post(reverse('admin:catalog_customer_add'),
                         {'name': 'زبون جديد', 'phone': '', 'opening_balance': '0', 'is_active': 'on', 'notes': ''})
        log = AuditLog.objects.get(action=AuditLog.Action.CREATE)
        self.assertNotIn('search_name', log.changes['fields'])

    def test_migration_fills_existing_rows(self):
        Customer.objects.update(search_name='')
        Product.objects.update(search_name='')
        migration = importlib.import_module('catalog.migrations.0003_search_name')
        migration.fill_search_name(apps, None)
        self.assertEqual(Customer.objects.get(pk=self.abu_ali.pk).search_name, 'ابو علي')
        self.assertEqual(Product.objects.get(pk=self.swedish.pk).search_name, 'لوح سويدي 2 سم')
        self.assertEqual(Customer.objects.get(pk=self.ahmad.pk).name, 'أحمد الخطيب')   # الاسم الأصلي كما هو


class PosSearchNormalizationTests(SearchBase):

    def customers(self, q):
        return [r['name'] for r in self.client.get(reverse('sales:api_customers'), {'q': q}).json()['results']]

    def products(self, q):
        return [r['name'] for r in self.client.get(reverse('sales:api_products'), {'q': q}).json()['results']]

    def test_customer_spelling_variants(self):
        self.assertEqual(self.customers('احمد'), ['أحمد الخطيب'])
        self.assertEqual(self.customers('مكتبه'), ['مكتبة النور'])
        self.assertEqual(self.customers('ابو علي'), ['أبو علي'])
        self.assertEqual(self.customers('مصطفي'), ['مُصطفى'])
        self.assertEqual(self.customers('أحـمـد'), ['أحمد الخطيب'])

    def test_phone_search_unchanged(self):
        self.assertEqual(self.customers('0791112233'), ['أحمد الخطيب'])
        self.assertEqual(self.customers('+962 78 222 3344'), ['مكتبة النور'])

    def test_product_words_still_searched_separately(self):
        self.assertEqual(self.products('سويدي 2'), ['لوح سويدي 2 سم'])
        self.assertEqual(self.products('2   سويدي'), ['لوح سويدي 2 سم'])
        self.assertEqual(self.products('سويدي 3'), [])


class AdminSearchNormalizationTests(SearchBase):

    def changelist_names(self, url_name, q):
        response = self.client.get(reverse(url_name), {'q': q})
        self.assertEqual(response.status_code, 200)
        return sorted(str(obj) for obj in response.context['cl'].result_list)

    def test_customer_changelist(self):
        self.assertEqual(self.changelist_names('admin:catalog_customer_changelist', 'احمد'), ['أحمد الخطيب'])
        self.assertEqual(self.changelist_names('admin:catalog_customer_changelist', 'مكتبه'), ['مكتبة النور'])
        self.assertEqual(self.changelist_names('admin:catalog_customer_changelist', 'ابو علي'), ['أبو علي'])
        self.assertEqual(self.changelist_names('admin:catalog_customer_changelist', '0773334455'), ['أبو علي'])

    def test_product_changelist(self):
        self.assertEqual(self.changelist_names('admin:catalog_product_changelist', 'سويدي 2'), ['لوح سويدي 2 سم'])
        self.assertEqual(self.changelist_names('admin:catalog_product_changelist', 'خشـب'), ['خشب زان'])

    def autocomplete(self, model_name, field_name, term):
        response = self.client.get(reverse('admin:autocomplete'), {
            'term': term, 'app_label': 'sales', 'model_name': model_name, 'field_name': field_name})
        self.assertEqual(response.status_code, 200)
        return [r['text'] for r in response.json()['results']]

    def test_sale_customer_autocomplete(self):
        self.assertEqual(self.autocomplete('sale', 'customer', 'احمد'), ['أحمد الخطيب'])
        self.assertEqual(self.autocomplete('sale', 'customer', 'مكتبه'), ['مكتبة النور'])
        self.assertEqual(self.autocomplete('sale', 'customer', 'ابو علي'), ['أبو علي'])

    def test_sale_item_product_autocomplete(self):
        self.assertEqual(self.autocomplete('saleitem', 'product', 'سويدي 2'), ['لوح سويدي 2 سم'])
        self.assertEqual(self.autocomplete('saleitem', 'product', 'زان'), ['خشب زان'])
