"""H4 في تقرير الفحص: بيانات الشركة (CompanySettings) سجل واحد يُعدَّل من اللوحة، ويظهر في الفاتورة A4 والإيصال 80mm.
كانت قيمًا مؤقتة في config/settings.py (COMPANY_INFO)."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product
from sales.models import Sale, SaleItem
from sales.services import post_sale

from ..models import LOGO_MAX_BYTES, AuditLog, CompanySettings, detect_logo_type

PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 40
JPEG = b'\xff\xd8\xff\xe0' + b'\x00' * 40
WEBP = b'RIFF\x00\x00\x00\x00WEBPVP8 ' + b'\x00' * 20
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'


class CompanySettingsModelTests(TestCase):
    @override_settings(COMPANY_DEFAULT_NAME='شركة تجربة')
    def test_load_creates_single_row_with_default_name(self):
        first = CompanySettings.load()
        self.assertEqual(first.name, 'شركة تجربة')
        self.assertEqual(first.invoice_footer, 'شكرًا لتعاملكم معنا')
        self.assertEqual(CompanySettings.load().pk, first.pk)
        self.assertEqual(CompanySettings.objects.count(), 1)

    def test_saving_a_new_object_overwrites_the_single_row(self):
        CompanySettings.load()
        CompanySettings(name='اسم آخر').save()
        self.assertEqual(CompanySettings.objects.count(), 1)
        self.assertEqual(CompanySettings.load().name, 'اسم آخر')

    def test_detect_logo_type(self):
        self.assertEqual(detect_logo_type(PNG), 'image/png')
        self.assertEqual(detect_logo_type(JPEG), 'image/jpeg')
        self.assertEqual(detect_logo_type(b'GIF89a' + b'\x00' * 10), 'image/gif')
        self.assertEqual(detect_logo_type(WEBP), 'image/webp')
        self.assertIsNone(detect_logo_type(SVG))
        self.assertIsNone(detect_logo_type(b''))

    def test_logo_data_uri(self):
        company = CompanySettings.load()
        self.assertEqual(company.logo_data_uri, '')
        company.logo, company.logo_type = PNG, 'image/png'
        self.assertTrue(company.logo_data_uri.startswith('data:image/png;base64,iVBORw0KGgo'))
        company.logo_type = 'text/html'   # نوع غير معروف لا يُكتب في الصفحة
        self.assertEqual(company.logo_data_uri, '')


class CompanySettingsAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')
        cls.company = CompanySettings.load()
        cls.url = reverse('admin:core_companysettings_change', args=[cls.company.pk])

    def setUp(self):
        self.client.force_login(self.admin)

    def post(self, upload=None, **extra):
        data = {'name': 'عبر المحيط للأخشاب', 'phone': '0790000000', 'address': 'عمّان - سحاب',
                'tax_number': '123456', 'invoice_footer': 'البضاعة المباعة لا تُرد بعد 7 أيام'}
        data.update(extra)
        if upload is not None:
            data['logo_upload'] = upload
        return self.client.post(self.url, data)

    def test_changelist_opens_the_single_record(self):
        response = self.client.get(reverse('admin:core_companysettings_changelist'))
        self.assertRedirects(response, self.url)

    def test_add_and_delete_are_forbidden(self):
        self.assertEqual(self.client.get(reverse('admin:core_companysettings_add')).status_code, 403)
        self.assertEqual(self.client.get(
            reverse('admin:core_companysettings_delete', args=[self.company.pk])).status_code, 403)

    def test_edit_fields_and_audit_log(self):
        response = self.post()
        self.assertEqual(response.status_code, 302)
        company = CompanySettings.load()
        self.assertEqual((company.phone, company.tax_number), ('0790000000', '123456'))
        log = AuditLog.objects.get(content_type__model='companysettings', action=AuditLog.Action.UPDATE)
        change = log.changes['fields']['tax_number']
        self.assertEqual((change['old'], change['new']), ('', '123456'))

    def test_upload_png_logo(self):
        self.post(SimpleUploadedFile('logo.png', PNG, content_type='image/png'))
        company = CompanySettings.load()
        self.assertEqual((bytes(company.logo), company.logo_type, company.logo_name), (PNG, 'image/png', 'logo.png'))
        self.assertContains(self.client.get(self.url), 'data:image/png;base64,')

    def test_content_type_comes_from_bytes_not_from_name(self):
        """ملف JPEG باسم .png يُحفظ JPEG."""
        self.post(SimpleUploadedFile('logo.png', JPEG, content_type='image/png'))
        self.assertEqual(CompanySettings.load().logo_type, 'image/jpeg')

    def test_svg_is_rejected(self):
        """SVG قد يحمل سكربت، فلا يُقبل."""
        response = self.post(SimpleUploadedFile('logo.svg', SVG, content_type='image/svg+xml'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'الملف ليس صورة PNG أو JPEG أو WebP أو GIF.')
        self.assertIsNone(CompanySettings.load().logo)

    def test_too_large_logo_is_rejected(self):
        big = PNG + b'\x00' * LOGO_MAX_BYTES
        response = self.post(SimpleUploadedFile('big.png', big, content_type='image/png'))
        self.assertContains(response, 'والحد 300 كيلوبايت')
        self.assertIsNone(CompanySettings.load().logo)

    def test_logo_kept_when_saving_without_upload_then_removed(self):
        self.post(SimpleUploadedFile('logo.png', PNG, content_type='image/png'))
        self.post()
        self.assertEqual(CompanySettings.load().logo_type, 'image/png')
        self.post(remove_logo='on')
        company = CompanySettings.load()
        self.assertEqual((company.logo, company.logo_type, company.logo_name), (None, '', ''))

    def test_name_is_required(self):
        response = self.post(name='')
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(CompanySettings.load().name, '')

    def test_permissions(self):
        url_list = reverse('admin:core_companysettings_changelist')
        seller = get_user_model().objects.create_user('seller', password='x', is_staff=True)
        seller.user_permissions.set(Permission.objects.filter(codename='add_sale'))
        self.client.force_login(seller)
        self.assertEqual(self.client.get(url_list).status_code, 403)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertNotContains(self.client.get(reverse('admin:index')), url_list)

        viewer = get_user_model().objects.create_user('viewer', password='x', is_staff=True)
        viewer.user_permissions.set(Permission.objects.filter(codename='view_companysettings'))
        self.client.force_login(viewer)
        self.assertRedirects(self.client.get(url_list), self.url)
        page = self.client.get(self.url)
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="_save"')
        self.assertEqual(self.post(phone='1').status_code, 403)

    def test_sidebar_link_for_superuser(self):
        self.assertContains(self.client.get(reverse('admin:index')),
                            reverse('admin:core_companysettings_changelist'))


class CompanyOnPrintTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser('boss', password='x')
        branch = Branch.objects.create(name='الفرع')
        product = Product.objects.create(name='خشب سويدي', unit='لوح')
        cls.sale = Sale.objects.create(branch=branch, kind=Sale.Kind.CASH, date=timezone.localdate(),
                                       created_by=cls.admin)
        SaleItem.objects.create(sale=cls.sale, product=product, qty=Decimal('1'), unit_price=Decimal('10'))
        post_sale(cls.sale)

    def setUp(self):
        self.client.force_login(self.admin)

    def pages(self):
        return [self.client.get(reverse(name, args=[self.sale.pk]))
                for name in ('sales:print_a4', 'sales:print_receipt')]

    def test_all_fields_on_both_templates(self):
        company = CompanySettings.load()
        company.name, company.phone, company.address = 'شركة الاختبار', '0791112223', 'الزرقاء'
        company.tax_number, company.invoice_footer = 'TX-998', 'سطر أول\nسطر ثانٍ'
        company.logo, company.logo_type = PNG, 'image/png'
        company.save()
        for page in self.pages():
            with self.subTest(template=page.templates[0].name):
                self.assertEqual(page.status_code, 200)
                for text in ('شركة الاختبار', '0791112223', 'الزرقاء', 'الرقم الضريبي', 'TX-998',
                             'سطر أول<br>سطر ثانٍ', 'src="data:image/png;base64,'):
                    self.assertContains(page, text)

    def test_empty_fields_are_hidden(self):
        company = CompanySettings.load()
        company.phone = company.address = company.tax_number = company.invoice_footer = ''
        company.save()
        for page in self.pages():
            with self.subTest(template=page.templates[0].name):
                self.assertContains(page, company.name)
                self.assertNotContains(page, 'هاتف:')
                self.assertNotContains(page, 'الرقم الضريبي')
                self.assertNotContains(page, 'شكرًا لتعاملكم معنا')
                self.assertNotContains(page, 'class="logo"')

    def test_footer_text_is_escaped(self):
        company = CompanySettings.load()
        company.invoice_footer = '<script>x()</script>'
        company.save()
        for page in self.pages():
            self.assertNotContains(page, '<script>x()</script>')
            self.assertContains(page, '&lt;script&gt;')

    def test_first_print_works_without_saved_settings(self):
        """نظام جديد بلا سجل: الطباعة تنشئه بالاسم الافتراضي."""
        CompanySettings.objects.all().delete()
        for page in self.pages():
            self.assertContains(page, 'عبر المحيط للأخشاب')
        self.assertEqual(CompanySettings.objects.count(), 1)
