from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from sales.models import Payment

from ..models import PHONE_TAKEN_MESSAGE, Branch, Customer


class AdminTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='pass12345'
        )

    def setUp(self):
        self.client.force_login(self.admin_user)


class AdminLanguageTests(AdminTestBase):

    def test_admin_index_is_arabic_rtl_with_site_header(self):
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'عبر المحيط للأخشاب')
        self.assertContains(response, 'لوحة الإدارة')
        self.assertContains(response, 'dir="rtl"')
        self.assertContains(response, 'lang="ar"')


class CustomerPhoneTests(AdminTestBase):

    def test_duplicate_phone_rejected_with_message_under_field(self):
        Customer.objects.create(name='أبو محمد', phone='0795512347')
        data = {'name': 'أبو محمد 2', 'phone': '0795512347', 'opening_balance': '0', 'is_active': 'on',
                'notes': ''}
        response = self.client.post(reverse('admin:catalog_customer_add'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Customer.objects.count(), 1)
        form = response.context['adminform'].form
        self.assertEqual(form.errors['phone'], [PHONE_TAKEN_MESSAGE])
        self.assertNotIn('__all__', form.errors)   # الرسالة تحت الحقل، لا عامة
        self.assertContains(response, PHONE_TAKEN_MESSAGE, count=1)

    def test_model_full_clean_rejects_duplicate_phone(self):
        Customer.objects.create(name='أ', phone='0791112233')
        with self.assertRaises(ValidationError) as ctx:
            Customer(name='ب', phone='0791112233').full_clean()
        self.assertEqual(ctx.exception.message_dict, {'phone': [PHONE_TAKEN_MESSAGE]})

    def test_editing_customer_keeps_own_phone(self):
        customer = Customer.objects.create(name='أ', phone='0791112233')
        customer.name = 'أ معدّل'
        customer.full_clean()   # لا يعتبر هاتفه هو تكرارًا

    def test_database_constraint_rejects_duplicate_phone(self):
        Customer.objects.create(name='أ', phone='0791112233')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Customer.objects.create(name='ب', phone='0791112233')

    def test_two_customers_with_empty_phone_allowed(self):
        Customer.objects.create(name='أ', phone='')
        second = Customer(name='ب', phone='')
        second.full_clean()
        second.save()
        self.assertEqual(Customer.objects.filter(phone='').count(), 2)

        response = self.client.post(reverse('admin:catalog_customer_add'),
                                    {'name': 'ج', 'phone': '', 'opening_balance': '0', 'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Customer.objects.filter(phone='').count(), 3)


class CustomerOpeningBalanceTests(AdminTestBase):

    def test_opening_balance_editable_on_add(self):
        response = self.client.get(reverse('admin:catalog_customer_add'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="opening_balance"')

        response = self.client.post(reverse('admin:catalog_customer_add'),
                                    {'name': 'زبون جديد', 'phone': '', 'opening_balance': '75.5',
                                     'notes': ''})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Customer.objects.get().opening_balance, Decimal('75.5'))

    def test_opening_balance_readonly_on_change(self):
        customer = Customer.objects.create(name='قديم', opening_balance=Decimal('50'))
        url = reverse('admin:catalog_customer_change', args=[customer.pk])

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="opening_balance"')
        self.assertContains(response, 'الرصيد الافتتاحي')

        # حتى لو أُرسلت القيمة يدويًا، تُتجاهل
        response = self.client.post(url, {'name': 'قديم', 'phone': '', 'opening_balance': '999',
                                          'is_active': 'on', 'notes': ''})
        self.assertEqual(response.status_code, 302)
        customer.refresh_from_db()
        self.assertEqual(customer.opening_balance, Decimal('50'))


class NumberFormatTests(AdminTestBase):

    def test_balance_shown_with_thousand_comma_and_decimal_point(self):
        # الرصيد الافتتاحي 3600 ودفعة 8.75، فالرقم 3591.25 لا يظهر إلا في عمود/حقل الرصيد الحالي
        customer = Customer.objects.create(name='كبير', opening_balance=Decimal('3600'))
        branch = Branch.objects.create(name='فرع')
        Payment.objects.create(customer=customer, branch=branch, amount=Decimal('8.75'))

        response = self.client.get(reverse('admin:catalog_customer_changelist'))
        self.assertContains(response, '3,591.250')

        response = self.client.get(reverse('admin:catalog_customer_change', args=[customer.pk]))
        content = response.content.decode()
        # حقل القراءة فقط: <div class="readonly ..."> (أصناف CSS حسب الثيم)
        self.assertRegex(content, r'<div class="readonly[^"]*">3,591\.250</div>')  # الرصيد الحالي
        self.assertRegex(content, r'<div class="readonly[^"]*">3,600\.000</div>')  # الافتتاحي
        self.assertNotContains(response, '3591.250')
        self.assertNotContains(response, '3.591,250')   # تنسيق locale العربية الافتراضي في Django


class PhoneNormalizationTests(AdminTestBase):

    def test_normalize_phone(self):
        from ..models import normalize_phone
        cases = {
            '+962 79 111 2233': '0791112233',
            '00962-79-111-2233': '0791112233',
            '(079) 111-2233': '0791112233',
            '0791112233': '0791112233',
            '': '',
        }
        for raw, expected in cases.items():
            self.assertEqual(normalize_phone(raw), expected, raw)

    def test_save_stores_normalized_phone(self):
        customer = Customer.objects.create(name='أ', phone='+962 79 111 2233')
        customer.refresh_from_db()
        self.assertEqual(customer.phone, '0791112233')

    def test_international_and_local_forms_are_duplicates(self):
        Customer.objects.create(name='أ', phone='0791112233')
        with self.assertRaises(ValidationError) as ctx:
            Customer(name='ب', phone='+962 79 111 2233').full_clean()
        self.assertEqual(ctx.exception.message_dict, {'phone': [PHONE_TAKEN_MESSAGE]})

        response = self.client.post(reverse('admin:catalog_customer_add'),
                                    {'name': 'ب', 'phone': '00962 79-111-2233', 'opening_balance': '0',
                                     'notes': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['adminform'].form.errors['phone'], [PHONE_TAKEN_MESSAGE])
        self.assertEqual(Customer.objects.count(), 1)
