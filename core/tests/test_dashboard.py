"""النظام تحت بادئة واحدة /dashboard/، وتحويل الروابط القديمة، وصفحة الفاتورة داخل هيكل اللوحة."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.services import add_opening_stock
from sales.models import Sale, SaleItem
from sales.services import post_sale


class DashboardData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = get_user_model().objects.create_superuser('d_boss', 'd@example.com', 'x')
        cls.branch = Branch.objects.create(name='فرع')
        product = Product.objects.create(name='خشب', default_price=Decimal('10'))
        cls.customer = Customer.objects.create(name='أبو سالم', phone='0790000009')
        add_opening_stock(cls.branch, product, Decimal('10'), timezone.localdate())
        cls.sale = Sale.objects.create(branch=cls.branch, kind=Sale.Kind.CREDIT, customer=cls.customer,
                                       date=timezone.localdate(), created_by=cls.superuser)
        SaleItem.objects.create(sale=cls.sale, product=product, qty=Decimal('1'), unit_price=Decimal('10'))
        post_sale(cls.sale)

    def setUp(self):
        self.client.force_login(self.superuser)


class DashboardUrlsTests(DashboardData):

    def test_everything_under_dashboard(self):
        pk = self.sale.pk
        expected = {
            reverse('admin:index'): '/dashboard/',
            reverse('admin:login'): '/dashboard/login/',
            reverse('admin:sales_sale_changelist'): '/dashboard/sales/sale/',
            reverse('admin:app_list', args=['sales']): '/dashboard/sales/',
            reverse('sales:new'): '/dashboard/sales/new/',
            reverse('sales:detail', args=[pk]): f'/dashboard/sales/{pk}/',
            reverse('sales:print_a4', args=[pk]): f'/dashboard/sales/{pk}/print/a4/',
            reverse('sales:print_receipt', args=[pk]): f'/dashboard/sales/{pk}/print/receipt/',
            reverse('inventory:stock'): '/dashboard/inventory/stock/',
        }
        for actual, wanted in expected.items():
            self.assertEqual(actual, wanted)
            if wanted != '/dashboard/login/':   # المسجّل يُحوَّل من صفحة الدخول للرئيسية
                self.assertEqual(self.client.get(actual).status_code, 200, actual)

    def test_old_links_redirect_permanently(self):
        pk = self.sale.pk
        cases = {
            '/admin/': '/dashboard/',
            '/admin/sales/sale/?status__exact=active': '/dashboard/sales/sale/?status__exact=active',
            f'/admin/sales/sale/{pk}/change/': f'/dashboard/sales/sale/{pk}/change/',
            '/sales/new/?branch=3': '/dashboard/sales/new/?branch=3',
            f'/sales/{pk}/': f'/dashboard/sales/{pk}/',
            f'/sales/{pk}/print/a4/': f'/dashboard/sales/{pk}/print/a4/',
            f'/sales/{pk}/print/receipt/': f'/dashboard/sales/{pk}/print/receipt/',
            '/inventory/stock/?q=خشب': '/dashboard/inventory/stock/?q=%D8%AE%D8%B4%D8%A8',
        }
        for old, new in cases.items():
            with self.subTest(old=old):
                response = self.client.get(old)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response['Location'], new)

    def test_old_post_keeps_method(self):
        response = self.client.post('/sales/new/', {'x': '1'})
        self.assertEqual(response.status_code, 308)
        self.assertEqual(response['Location'], '/dashboard/sales/new/')

    def test_old_links_never_leave_the_site(self):
        response = self.client.get('/admin//evil.example.com/')
        self.assertTrue(response['Location'].startswith('/dashboard/'))

    def test_old_admin_without_slash(self):
        response = self.client.get('/admin')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(self.client.get(response['Location'])['Location'], '/dashboard/')


class SaleDetailInDashboardTests(DashboardData):

    def test_detail_uses_dashboard_layout(self):
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk]))
        self.assertTemplateUsed(page, 'admin/base_site.html')
        content = page.content.decode()
        self.assertIn('id="nav-sidebar"', content)             # نفس القائمة الجانبية
        self.assertIn('lang="ar" dir="rtl"', content)
        for crumb in (reverse('admin:index'), reverse('admin:app_list', args=['sales']),
                      reverse('admin:sales_sale_changelist')):
            self.assertIn(f'href="{crumb}"', content)
        self.assertIn(f'فاتورة رقم {self.sale.pk}', content)

    def test_edit_button_replaces_back_link(self):
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk]))
        self.assertContains(page, f'href="{reverse("admin:sales_sale_change", args=[self.sale.pk])}"')
        self.assertContains(page, '>تعديل</a>')
        self.assertNotContains(page, 'رجوع إلى الفاتورة في لوحة الإدارة')

    def test_customer_links_to_statement(self):
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk]))
        self.assertContains(page, reverse('admin:catalog_customer_change', args=[self.customer.pk]))

    def test_view_only_user_has_no_edit_label(self):
        user = get_user_model().objects.create_user('d_viewer', password='x', is_staff=True)
        user.user_permissions.set([Permission.objects.get(codename='view_sale')])
        self.client.force_login(user)
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk]))
        self.assertNotContains(page, '>تعديل</a>')
        self.assertNotContains(page, 'customer-statement-link')   # لا صلاحية على الزبائن


class ThemeHeaderPermissionTests(DashboardData):
    """unfold يبني مسار العنوان (التطبيق › النموذج) بلا فحص صلاحية؛ templates/unfold/helpers/header_title.html
    يجعل الجزء رابطًا فقط لمن يفتحه."""

    def test_add_only_user_sees_no_link_to_forbidden_changelist(self):
        user = get_user_model().objects.create_user('d_adder', password='x', is_staff=True)
        user.user_permissions.set(Permission.objects.filter(codename__in=['add_sale', 'add_customer']))
        self.client.force_login(user)
        page = self.client.get(reverse('admin:catalog_customer_add'))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, f'href="{reverse("admin:catalog_customer_changelist")}"')
        self.assertContains(page, 'الزبائن')   # العنوان نفسه يبقى نصًا

    def test_superuser_keeps_links(self):
        page = self.client.get(reverse('admin:catalog_customer_add'))
        self.assertContains(page, f'href="{reverse("admin:catalog_customer_changelist")}"')


class ArabicThemeTextTests(DashboardData):
    """ترجمة نصوص unfold (locale/ar) ومصادر النص الإنجليزي التي عولجت في الكود."""

    def test_mo_is_compiled_from_current_po(self):
        """django.mo يطابق django.po الحالي: من عدّل الترجمة ونسي compile_translations يفشل هنا."""
        import tempfile
        from pathlib import Path

        from django.conf import settings

        from core.management.commands.compile_translations import parse_po, write_mo
        po = Path(settings.BASE_DIR) / 'locale' / 'ar' / 'LC_MESSAGES' / 'django.po'
        with tempfile.TemporaryDirectory() as folder:
            fresh = Path(folder) / 'django.mo'
            write_mo(parse_po(po.read_text(encoding='utf-8')), fresh)
            self.assertEqual(fresh.read_bytes(), po.with_suffix('.mo').read_bytes())

    def test_unfold_strings_in_arabic(self):
        from django.utils import translation
        with translation.override('ar'):
            for english, arabic in [('Filters', 'الفلاتر'), ('Type to search', 'اكتب للبحث'),
                                    ('Search apps and models...', 'ابحث في الأقسام والصفحات...'),
                                    ('Light', 'فاتح'), ('Dark', 'داكن'), ('Welcome back to', 'مرحبًا بك في')]:
                self.assertEqual(translation.gettext(english), arabic)
        page = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertContains(page, 'اكتب للبحث')
        self.assertNotContains(page, 'Type to search')

    def test_command_search_is_arabic_and_permission_aware(self):
        from django.test import RequestFactory

        from core.dashboard import command_search
        request = RequestFactory().get('/')
        request.user = self.superuser
        results = command_search(request, 'سالم')
        self.assertTrue(any(r.description == 'البيانات الأساسية - زبون' for r in results), results)
        self.assertTrue(all(r.description.isascii() is False for r in results))

        clerk = get_user_model().objects.create_user('d_clerk', password='x', is_staff=True)
        clerk.user_permissions.set([Permission.objects.get(codename='view_sale')])
        request.user = clerk
        self.assertFalse(any('زبون' in r.description for r in command_search(request, 'سالم')))

    def test_permission_labels_in_arabic(self):
        page = self.client.get(reverse('admin:auth_group_add'))
        self.assertContains(page, 'المبيعات والحسابات | فاتورة بيع | إضافة فاتورة بيع')
        self.assertNotContains(page, 'Can add فاتورة بيع')

    def test_audit_summary_shows_booleans_in_arabic(self):
        from core import audit
        from core.models import AuditLog
        log = AuditLog(action=AuditLog.Action.CREATE,
                       changes={'fields': {'is_active': {'label': 'فعّال', 'old': None, 'new': True}}})
        self.assertEqual(audit.summarize(log), 'فعّال: نعم')

    def test_detail_breadcrumbs(self):
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk])).content.decode()
        header = page[page.find('<h1'):page.find('</h1>')]
        for text in ('الرئيسية', 'المبيعات والحسابات', 'فواتير البيع', f'فاتورة رقم {self.sale.pk}'):
            self.assertIn(text, header)
        self.assertLess(header.find('الرئيسية'), header.find('فواتير البيع'))


class PosInDashboardTests(DashboardData):
    """شاشة البيع داخل هيكل اللوحة (sales/templates/sales/new.html)."""

    def test_pos_uses_dashboard_layout_not_old_topbar(self):
        page = self.client.get(reverse('sales:new'))
        self.assertTemplateUsed(page, 'admin/base_site.html')
        self.assertTemplateNotUsed(page, 'sales/base.html')
        content = page.content.decode()
        self.assertIn('id="nav-sidebar"', content)
        self.assertIn('lang="ar" dir="rtl"', content)
        self.assertNotIn('class="topbar', content)
        self.assertIn('core/static/core/dashboard.css'.split('static/')[1], content)   # نفس طبقة التصميم
        self.assertIn('sales/pos.css', content)

    def test_focus_mode_and_shortcuts_are_offered(self):
        content = self.client.get(reverse('sales:new')).content.decode()
        self.assertIn('id="pos-sidebar-toggle"', content)
        self.assertIn('x-on:click="sidebarToggle()"', content)
        self.assertIn('id="keys-dialog"', content)
        for key in ('F2', 'F4', 'F9', 'Shift+F9', 'F1'):
            self.assertIn(key, content)
        self.assertIn('id="save-print-btn"', content)

    def test_totals_are_in_sticky_side_panel(self):
        content = self.client.get(reverse('sales:new')).content.decode()
        side = content[content.find('<aside class="pos-side"'):content.find('</aside>')]
        for element_id in ('total', 'remaining', 'save-btn', 'save-print-btn'):
            self.assertIn(f'id="{element_id}"', side)

    def test_receipt_can_be_framed_by_same_origin_only(self):
        receipt = self.client.get(reverse('sales:print_receipt', args=[self.sale.pk]))
        self.assertEqual(receipt['X-Frame-Options'], 'SAMEORIGIN')
        for name in ('sales:detail', 'sales:print_a4'):
            self.assertEqual(self.client.get(reverse(name, args=[self.sale.pk]))['X-Frame-Options'], 'DENY')

    def test_detail_page_knows_its_receipt_for_print_after_save(self):
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk]))
        self.assertContains(page, f'data-receipt-url="{reverse("sales:print_receipt", args=[self.sale.pk])}"')
        self.assertContains(page, 'sales/detail.js')


class CancelledSaleDetailTests(DashboardData):

    def test_cancelled_invoice_has_no_edit_label(self):
        from core.services import cancel_document
        cancel_document(self.sale, self.superuser, 'اختبار')
        page = self.client.get(reverse('sales:detail', args=[self.sale.pk]))
        self.assertContains(page, 'cancel-banner')
        self.assertNotContains(page, '>تعديل</a>')
        self.assertContains(page, '>التفاصيل والسجل</a>')
