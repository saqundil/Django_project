"""اختبارات إصلاحات docs/FIXES.md: كل صنف هنا يثبت بندًا واحدًا (رقمه في اسم الصنف)."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from core.permissions import WAREHOUSE_VIEWER_GROUP
from inventory.services import add_opening_stock
from sales.models import Payment, Sale, SaleItem
from sales.services import post_sale


def perms(*names):
    return [Permission.objects.get(content_type__app_label=n.split('.')[0], codename=n.split('.')[1])
            for n in names]


class FixData(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.today = timezone.localdate()
        cls.branch = Branch.objects.create(name='فرع')
        cls.product = Product.objects.create(name='خشب زان', default_price=Decimal('10'))
        cls.customer = Customer.objects.create(name='زبون', phone='0790000009')
        add_opening_stock(cls.branch, cls.product, Decimal('50'), cls.today)

        cls.superuser = User.objects.create_superuser('f_super', 'f@example.com', 'x')
        cls.manager = User.objects.create_user('f_manager', password='x', is_staff=True)
        cls.manager.user_permissions.set(Permission.objects.all())
        cls.cashier = User.objects.create_user('f_cashier', password='x', is_staff=True)
        cls.cashier.user_permissions.set(perms('sales.add_sale', 'sales.view_sale', 'catalog.add_customer'))
        cls.keeper = User.objects.create_user('f_keeper', password='x', is_staff=True)
        cls.keeper.user_permissions.set(Permission.objects.filter(content_type__app_label='inventory'))
        cls.viewer = User.objects.create_user('f_viewer', password='x', is_staff=True)
        cls.viewer.groups.add(Group.objects.get(name=WAREHOUSE_VIEWER_GROUP))
        cls.branch.users.add(cls.viewer)
        cls.outsider = User.objects.create_user('f_outsider', password='x')   # ليس موظفًا

        cls.sale = Sale.objects.create(branch=cls.branch, kind=Sale.Kind.CREDIT, customer=cls.customer,
                                       date=cls.today, created_by=cls.cashier)
        SaleItem.objects.create(sale=cls.sale, product=cls.product, qty=Decimal('2'), unit_price=Decimal('10'))
        post_sale(cls.sale)
        cls.payment = Payment.objects.create(customer=cls.customer, branch=cls.branch, date=cls.today,
                                             amount=Decimal('5'), created_by=cls.manager)

    def login(self, user):
        self.client.force_login(user)


class Fix01HomeTests(FixData):
    """البند 1: "/" حسب الدور."""

    def test_anonymous_goes_to_login(self):
        response = self.client.get('/')
        self.assertRedirects(response, reverse('admin:login') + '?next=/', fetch_redirect_response=False)

    def test_each_role_goes_to_its_place(self):
        cases = [(self.cashier, reverse('sales:new')), (self.viewer, reverse('inventory:stock')),
                 (self.keeper, reverse('admin:index')), (self.manager, reverse('admin:index')),
                 (self.superuser, reverse('admin:index'))]
        for user, expected in cases:
            with self.subTest(user=user.username):
                self.login(user)
                self.assertRedirects(self.client.get('/'), expected, fetch_redirect_response=False)

    def test_non_staff_is_forbidden(self):
        self.login(self.outsider)
        self.assertEqual(self.client.get('/').status_code, 403)


class Fix02HeaderTests(FixData):
    """البند 2: لا "عرض الموقع"، ورابطا شاشة البيع والكميات حسب الصلاحية."""

    def header(self, user):
        self.login(user)
        return self.client.get(reverse('admin:index')).content.decode()

    def test_view_site_is_gone(self):
        page = self.header(self.superuser)
        self.assertNotIn('عرض الموقع', page)
        self.assertNotIn('href="/"', page)

    def test_links_follow_permissions(self):
        cases = [(self.superuser, True, True), (self.cashier, True, False), (self.keeper, False, True)]
        for user, pos, stock in cases:
            with self.subTest(user=user.username):
                page = self.header(user)
                self.assertEqual('header-pos-link' in page, pos)
                self.assertEqual('header-stock-link' in page, stock)
                # زر unfold: <a href="..." ... class="... header-pos-link">
                if pos:
                    self.assertRegex(page, rf'<a href="{reverse("sales:new")}"[^>]*class="[^"]*header-pos-link"')
                if stock:
                    self.assertRegex(page, rf'<a href="{reverse("inventory:stock")}"[^>]*class="[^"]*header-stock-link"')

    def test_header_on_other_admin_pages(self):
        self.login(self.keeper)
        page = self.client.get(reverse('admin:inventory_receipt_changelist')).content.decode()
        self.assertIn('header-stock-link', page)


class Fix03SaleLinksTests(FixData):
    """البند 3: روابط الفاتورة في الاتجاهين بين الأدمن وصفحات sales/."""

    def urls(self):
        pk = self.sale.pk
        return (reverse('sales:detail', args=[pk]), reverse('sales:print_a4', args=[pk]),
                reverse('sales:print_receipt', args=[pk]))

    def test_get_absolute_url(self):
        self.assertEqual(self.sale.get_absolute_url(), reverse('sales:detail', args=[self.sale.pk]))

    def test_admin_change_page_has_view_and_print_buttons(self):
        for user in (self.superuser, self.cashier):
            with self.subTest(user=user.username):
                self.login(user)
                page = self.client.get(reverse('admin:sales_sale_change', args=[self.sale.pk]))
                self.assertEqual(page.status_code, 200)
                for url in self.urls():
                    self.assertContains(page, f'href="{url}"')
                self.assertNotContains(page, 'class="viewsitelink"')   # لا زر "عرض على الموقع" مكرر

    def test_changelist_has_links_column(self):
        self.login(self.cashier)
        page = self.client.get(reverse('admin:sales_sale_changelist'))
        for url in self.urls():
            self.assertContains(page, f'href="{url}"')

    def test_links_column_hidden_without_view_sale(self):
        """من يملك change_sale بلا view_sale لا يفتح صفحات sales/، فلا يرى روابطها."""
        user = get_user_model().objects.create_user('f_changer', password='x', is_staff=True)
        user.user_permissions.set(perms('sales.change_sale'))
        self.login(user)
        page = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, reverse('sales:print_a4', args=[self.sale.pk]))

    def test_sales_pages_link_back(self):
        """صفحة الفاتورة (داخل اللوحة) تربط لنموذجها في الأدمن؛ صفحتا الطباعة ترجعان لصفحة الفاتورة."""
        admin_url = reverse('admin:sales_sale_change', args=[self.sale.pk])
        detail_url, *print_urls = self.urls()
        self.login(self.cashier)
        self.assertContains(self.client.get(detail_url), f'href="{admin_url}"')
        for url in print_urls:
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertContains(page, f'href="{detail_url}"')
                self.assertNotContains(page, 'رجوع إلى الفاتورة في لوحة الإدارة')

    def test_non_staff_sent_to_login(self):
        """صفحات /dashboard/sales/ جزء من اللوحة (admin_view): غير الموظف يُحوَّل لصفحة الدخول حتى مع view_sale."""
        user = get_user_model().objects.create_user('f_pos_only', password='x')
        user.user_permissions.set(perms('sales.view_sale'))
        self.login(user)
        for url in self.urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response['Location'].startswith(reverse('admin:login')))


class Fix04PrintPagesTests(FixData):
    """البند 4: صفحات الطباعة فيها "رجوع" و"إغلاق"، داخل .no-print المخفي عند الطباعة."""

    def test_stock_print_has_back_and_close(self):
        self.login(self.superuser)
        page = self.client.get(reverse('inventory:stock_print') + f'?branch={self.branch.pk}')
        self.assertContains(page, f'href="{reverse("inventory:stock")}?branch={self.branch.pk}"')
        self.assertContains(page, 'window.close()')
        self.assertContains(page, '@media print { .no-print { display: none; }')
        html = page.content.decode()
        toolbar = html[html.index('<div class="no-print">'):]
        self.assertLess(toolbar.index('رجوع إلى الكميات المتوفرة'), toolbar.index('</div>'))

    def test_sale_print_pages_have_back_and_close(self):
        self.login(self.cashier)
        for name in ('sales:print_a4', 'sales:print_receipt'):
            with self.subTest(page=name):
                html = self.client.get(reverse(name, args=[self.sale.pk])).content.decode()
                toolbar = html[html.index('<div class="print-toolbar no-print">'):]
                toolbar = toolbar[:toolbar.index('</div>')]
                self.assertIn('id="print-close"', toolbar)
                self.assertIn(f'href="{reverse("sales:detail", args=[self.sale.pk])}"', toolbar)


class Fix05SingleSaleEntryTests(FixData):
    """البند 5: شاشة البيع هي الطريق الوحيد لإنشاء فاتورة."""

    def test_admin_add_is_closed_for_everyone(self):
        for user in (self.superuser, self.manager, self.cashier):
            with self.subTest(user=user.username):
                self.login(user)
                self.assertEqual(self.client.get(reverse('admin:sales_sale_add')).status_code, 403)
                self.assertEqual(self.client.post(reverse('admin:sales_sale_add'), {}).status_code, 403)

    def test_changelist_shows_pos_button_only(self):
        self.login(self.manager)
        page = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertContains(page, f'href="{reverse("sales:new")}"')
        self.assertNotContains(page, f'href="{reverse("admin:sales_sale_add")}"')

    def test_pos_button_hidden_without_add_sale(self):
        user = get_user_model().objects.create_user('f_sales_viewer', password='x', is_staff=True)
        user.user_permissions.set(perms('sales.view_sale'))
        self.login(user)
        page = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertNotRegex(page.content.decode(), r'class="[^"]*[" ]pos-link"')   # زر "فاتورة جديدة" في القائمة

    def test_payments_still_added_from_admin(self):
        """الدفعات بلا شاشة مخصّصة، فتبقى إضافتها من الأدمن."""
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse('admin:sales_payment_add')).status_code, 200)


class Fix06ReadOnlyAfterSaveTests(FixData):
    """البند 6: الفاتورة والدفعة المحفوظتان للقراءة فقط، والإلغاء يبقى يعمل ويفحص صلاحيته."""

    def test_number_opens_view_page_without_save_button(self):
        for name, obj in (('sales_sale', self.sale), ('sales_payment', self.payment)):
            for user in (self.superuser, self.manager):
                with self.subTest(model=name, user=user.username):
                    self.login(user)
                    url = reverse(f'admin:{name}_change', args=[obj.pk])
                    changelist = self.client.get(reverse(f'admin:{name}_changelist'))
                    self.assertContains(changelist, f'href="{url}"')
                    page = self.client.get(url)
                    self.assertEqual(page.status_code, 200)
                    self.assertNotContains(page, 'name="_save"')
                    self.assertContains(page, 'عرض ')   # "عرض فاتورة بيع" / "عرض دفعة"

    def test_post_to_change_is_forbidden(self):
        self.login(self.superuser)
        response = self.client.post(reverse('admin:sales_sale_change', args=[self.sale.pk]),
                                    {'branch': self.branch.pk, 'kind': 'cash', 'date': self.today.isoformat(),
                                     'discount': '100', 'paid_at_sale': '0'})
        self.assertEqual(response.status_code, 403)
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.discount, Decimal('0'))

    def test_sale_items_are_read_only(self):
        self.login(self.superuser)
        page = self.client.get(reverse('admin:sales_sale_change', args=[self.sale.pk]))
        self.assertNotContains(page, 'name="items-0-qty"')      # البند الموجود بلا حقل تعديل
        self.assertNotContains(page, 'name="items-0-DELETE"')   # ولا حذف
        self.assertNotContains(page, 'name="items-1-product"')  # ولا أسطر فارغة للإضافة
        # (نموذج الإدارة items-TOTAL_FORMS يرسمه Django دائمًا، حتى للبنود المقروءة فقط)

    def test_cancel_still_shown_and_works_with_its_own_permission(self):
        self.login(self.manager)
        change_url = reverse('admin:sales_sale_change', args=[self.sale.pk])
        cancel_url = reverse('admin:sales_sale_cancel', args=[self.sale.pk])
        self.assertContains(self.client.get(change_url), f'href="{cancel_url}"')
        response = self.client.post(cancel_url, {'reason': 'خطأ في السعر'})
        self.assertRedirects(response, change_url)
        self.sale.refresh_from_db()
        self.assertTrue(self.sale.is_cancelled)

    def test_cancel_refused_without_cancel_permission(self):
        self.login(self.cashier)   # view_sale فقط
        cancel_url = reverse('admin:sales_sale_cancel', args=[self.sale.pk])
        page = self.client.get(reverse('admin:sales_sale_change', args=[self.sale.pk]))
        self.assertNotContains(page, cancel_url)
        self.assertEqual(self.client.post(cancel_url, {'reason': 'x'}).status_code, 403)

    def test_receipts_are_read_only_after_save_too(self):
        """كان القرار للفاتورة والدفعة فقط؛ منذ H6 (تقرير الفحص) سند التنزيل والتحويل مثلهما.
        التفاصيل في inventory/tests/test_locked_documents.py."""
        from inventory.models import Receipt, ReceiptItem
        receipt = Receipt.objects.create(branch=self.branch, date=self.today, created_by=self.manager)
        ReceiptItem.objects.create(receipt=receipt, product=self.product, qty=Decimal('1'))
        self.login(self.manager)
        page = self.client.get(reverse('admin:inventory_receipt_change', args=[receipt.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="_save"')


class Fix07ReadonlyLinksTests(FixData):
    """البند 7: حقل ربط للقراءة يكون رابطًا فقط لمن يفتح وجهته؛ وكذلك عمود "المستند" في حركات المخزون."""

    def change_url(self, model, pk):
        return reverse(f'admin:{model}_change', args=[pk])

    def assert_text_not_link(self, page, model, obj):
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, f'href="{self.change_url(model, obj.pk)}"')
        self.assertContains(page, str(obj))

    def test_cashier_sees_branch_and_customer_as_text_in_sale(self):
        self.login(self.cashier)
        page = self.client.get(self.change_url('sales_sale', self.sale.pk))
        self.assert_text_not_link(page, 'catalog_branch', self.branch)
        self.assert_text_not_link(page, 'catalog_customer', self.customer)

    def test_manager_still_gets_links(self):
        self.login(self.manager)
        page = self.client.get(self.change_url('sales_sale', self.sale.pk))
        self.assertContains(page, f'href="{self.change_url("catalog_branch", self.branch.pk)}"')
        self.assertContains(page, f'href="{self.change_url("catalog_customer", self.customer.pk)}"')

    def test_keeper_cancelled_receipt_and_stock_movement(self):
        from core.services import cancel_document
        from inventory.models import Receipt, ReceiptItem, StockMovement
        from inventory.services import post_receipt
        receipt = Receipt.objects.create(branch=self.branch, date=self.today, created_by=self.keeper)
        ReceiptItem.objects.create(receipt=receipt, product=self.product, qty=Decimal('3'))
        post_receipt(receipt)
        cancel_document(receipt, self.superuser, 'تجربة')
        self.login(self.keeper)
        page = self.client.get(self.change_url('inventory_receipt', receipt.pk))
        self.assert_text_not_link(page, 'catalog_branch', self.branch)
        self.assert_text_not_link(page, 'catalog_product', self.product)   # داخل البنود
        opening = StockMovement.objects.filter(object_id__isnull=True).first()
        page = self.client.get(self.change_url('inventory_stockmovement', opening.pk))
        self.assert_text_not_link(page, 'catalog_branch', self.branch)
        self.assert_text_not_link(page, 'catalog_product', self.product)

    def test_editable_document_keeps_its_widgets(self):
        """في نموذج قابل للتعديل لا يُستبدل شيء: الحقول تبقى حقول إدخال."""
        self.login(self.keeper)
        page = self.client.get(reverse('admin:inventory_receipt_add'))
        self.assertContains(page, 'name="branch"')
        self.assertContains(page, 'name="items-0-product"')

    def test_document_column_links_only_when_openable(self):
        sale_url = self.change_url('sales_sale', self.sale.pk)
        self.login(self.keeper)
        page = self.client.get(reverse('admin:inventory_stockmovement_changelist'))
        self.assertNotContains(page, f'href="{sale_url}"')
        self.assertContains(page, str(self.sale))
        self.login(self.manager)
        page = self.client.get(reverse('admin:inventory_stockmovement_changelist'))
        self.assertContains(page, f'href="{sale_url}"')


class Fix08RedirectAfterSaveTests(FixData):
    """البند 8: بعد حفظ دفعة جديدة يبقى الموظف في صفحتها، كالفاتورة والسند."""

    def test_payment_add_stays_on_its_page(self):
        self.login(self.manager)
        response = self.client.post(reverse('admin:sales_payment_add'), {
            'customer': self.customer.pk, 'branch': self.branch.pk, 'date': self.today.isoformat(),
            'amount': '7', 'method': 'cash', 'note': '', '_save': 'حفظ'})
        payment = Payment.objects.latest('id')
        self.assertRedirects(response, reverse('admin:sales_payment_change', args=[payment.pk]))
        page = self.client.get(response['Location'])
        self.assertContains(page, '7.000')
        self.assertNotContains(page, 'name="_save"')   # للقراءة فقط (البند 6)

    def test_save_and_add_another_unchanged(self):
        self.login(self.manager)
        response = self.client.post(reverse('admin:sales_payment_add'), {
            'customer': self.customer.pk, 'branch': self.branch.pk, 'date': self.today.isoformat(),
            'amount': '7', 'method': 'cash', 'note': '', '_addanother': '1'})
        self.assertRedirects(response, reverse('admin:sales_payment_add'))

    def test_receipt_add_still_stays_on_its_page(self):
        self.login(self.manager)
        response = self.client.post(reverse('admin:inventory_receipt_add'), {
            'branch': self.branch.pk, 'date': self.today.isoformat(), 'source_note': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-product': self.product.pk, 'items-0-qty': '2'})
        from inventory.models import Receipt
        receipt = Receipt.objects.latest('id')
        self.assertRedirects(response, reverse('admin:inventory_receipt_change', args=[receipt.pk]))

    def test_without_view_permission_falls_back_to_django_default(self):
        user = get_user_model().objects.create_user('f_add_only', password='x', is_staff=True)
        user.user_permissions.set(perms('sales.add_payment', 'catalog.view_customer'))
        self.login(user)
        response = self.client.post(reverse('admin:sales_payment_add'), {
            'customer': self.customer.pk, 'branch': self.branch.pk, 'date': self.today.isoformat(),
            'amount': '7', 'method': 'cash', 'note': ''})
        self.assertRedirects(response, reverse('admin:index'), fetch_redirect_response=False)


class Fix09LoginRedirectTests(FixData):
    """البند 9: بعد الدخول بلا next حقيقي → home_url_for؛ و next حقيقي يُحترم."""

    def login_post(self, username, next_url=None):
        data = {'username': username, 'password': 'x'}
        url = reverse('admin:login')
        if next_url is not None:
            data['next'] = next_url
            url += f'?next={next_url}'
        return self.client.post(url, data)

    def test_default_next_goes_to_role_home(self):
        cases = [('f_cashier', reverse('sales:new')), ('f_viewer', reverse('inventory:stock')),
                 ('f_keeper', reverse('admin:index')), ('f_manager', reverse('admin:index'))]
        for username, expected in cases:
            for next_url in (None, '', reverse('admin:index'), '/'):
                with self.subTest(user=username, next=next_url):
                    self.client.logout()
                    response = self.login_post(username, next_url)
                    self.assertRedirects(response, expected, fetch_redirect_response=False)

    def test_real_next_is_respected(self):
        response = self.login_post('f_cashier', reverse('admin:sales_sale_changelist'))
        self.assertRedirects(response, reverse('admin:sales_sale_changelist'), fetch_redirect_response=False)
        self.client.logout()
        response = self.login_post('f_manager', reverse('sales:new'))
        self.assertRedirects(response, reverse('sales:new'), fetch_redirect_response=False)

    def test_external_next_ignored(self):
        response = self.login_post('f_cashier', 'https://evil.example/')
        self.assertRedirects(response, reverse('sales:new'), fetch_redirect_response=False)

    def test_real_browser_flow_without_next(self):
        """صفحة دخول unfold لا تضع حقل next مخفيًا: النموذج يُرسل لعنوان الصفحة نفسه. إرساله كما هو
        (بلا next) يوصل الكاشير لشاشة البيع، ومع ?next= في العنوان يُحترم (test_real_next_is_respected)."""
        page = self.client.get(reverse('admin:login'))
        self.assertContains(page, f'action="{reverse("admin:login")}"')
        self.assertNotContains(page, 'name="next"')
        response = self.client.post(reverse('admin:login'), {'username': 'f_cashier', 'password': 'x'})
        self.assertRedirects(response, reverse('sales:new'), fetch_redirect_response=False)


class Fix10NoDebugCodeTests(FixData):
    """البند 10: لا ?json=1 تشخيصي في صفحة الفاتورة."""

    def test_json_param_is_ignored(self):
        self.login(self.cashier)
        response = self.client.get(reverse('sales:detail', args=[self.sale.pk]), {'json': 1})
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/html', response['Content-Type'])
        self.assertNotIn(b'"permissions"', response.content)


class Fix11CustomerDeleteTests(FixData):
    """البند 11: لا يُحذف زبون له رصيد افتتاحي غير صفري أو فواتير أو دفعات، فرديًا أو جماعيًا."""

    def setUp(self):
        self.login(self.superuser)
        self.debtor = Customer.objects.create(name='مدين', phone='0791111111', opening_balance=Decimal('500'))
        self.creditor = Customer.objects.create(name='دائن', phone='0791111112', opening_balance=Decimal('-20'))
        self.clean = Customer.objects.create(name='بلا أثر', phone='0791111113')

    def delete_url(self, c):
        return reverse('admin:catalog_customer_delete', args=[c.pk])

    def test_blocked_customers_cannot_be_deleted_one_by_one(self):
        # self.customer له فاتورة ودفعة؛ debtor و creditor رصيدهما غير صفري
        for c in (self.customer, self.debtor, self.creditor):
            with self.subTest(customer=c.name):
                self.assertEqual(self.client.get(self.delete_url(c)).status_code, 403)
                self.assertEqual(self.client.post(self.delete_url(c), {'post': 'yes'}).status_code, 403)
                self.assertTrue(Customer.objects.filter(pk=c.pk).exists())
                page = self.client.get(reverse('admin:catalog_customer_change', args=[c.pk]))
                self.assertNotContains(page, self.delete_url(c))   # لا زر حذف

    def test_customer_without_any_trace_can_be_deleted(self):
        response = self.client.post(self.delete_url(self.clean), {'post': 'yes'})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Customer.objects.filter(pk=self.clean.pk).exists())

    def bulk(self, customers, confirm):
        data = {'action': 'delete_selected', '_selected_action': [c.pk for c in customers]}
        if confirm:
            data['post'] = 'yes'
        return self.client.post(reverse('admin:catalog_customer_changelist'), data)

    def test_bulk_delete_with_a_blocked_customer_is_refused(self):
        page = self.bulk([self.clean, self.debtor], confirm=False)
        self.assertContains(page, 'رصيده الافتتاحي غير صفري')
        self.bulk([self.clean, self.debtor], confirm=True)
        self.assertTrue(Customer.objects.filter(pk=self.debtor.pk).exists())
        self.assertTrue(Customer.objects.filter(pk=self.clean.pk).exists())   # لا حذف جزئي

    def test_bulk_delete_of_clean_customers_works(self):
        other = Customer.objects.create(name='بلا أثر 2', phone='0791111114')
        self.bulk([self.clean, other], confirm=True)
        self.assertFalse(Customer.objects.filter(pk__in=[self.clean.pk, other.pk]).exists())

    def test_delete_queryset_safety_net(self):
        from django.contrib import admin as django_admin
        from django.core.exceptions import PermissionDenied
        model_admin = django_admin.site._registry[Customer]
        request = type('R', (), {'user': self.superuser})()
        with self.assertRaises(PermissionDenied):
            model_admin.delete_queryset(request, Customer.objects.filter(pk__in=[self.clean.pk, self.debtor.pk]))
        self.assertEqual(Customer.objects.filter(pk__in=[self.clean.pk, self.debtor.pk]).count(), 2)

    def test_sales_and_payments_protect_customer(self):
        from django.db.models import PROTECT
        self.assertIs(Sale._meta.get_field('customer').remote_field.on_delete, PROTECT)
        self.assertIs(Payment._meta.get_field('customer').remote_field.on_delete, PROTECT)


class Fix12DeleteAuditTests(FixData):
    """البند 12: الحذف من الأدمن يُسجَّل قبل الحذف، في نفس transaction، بنسخة كاملة."""

    def setUp(self):
        from core.models import AuditLog
        self.AuditLog = AuditLog
        self.login(self.superuser)
        self.victim = Customer.objects.create(name='زبون للحذف', phone='0792222221', notes='ملاحظة قديمة')

    def test_single_delete_is_logged_with_full_copy(self):
        pk, text = self.victim.pk, str(self.victim)
        self.client.post(reverse('admin:catalog_customer_delete', args=[pk]), {'post': 'yes'})
        self.assertFalse(Customer.objects.filter(pk=pk).exists())
        log = self.AuditLog.objects.get(action=self.AuditLog.Action.DELETE)
        self.assertEqual((log.object_id, log.object_repr, log.user), (pk, text, self.superuser))
        self.assertEqual(log.content_type.model_class(), Customer)
        fields = log.changes['deleted']['fields']
        self.assertEqual(fields['phone']['value'], '0792222221')
        self.assertEqual(fields['notes'], {'label': 'ملاحظات', 'value': 'ملاحظة قديمة'})
        self.assertIn('created_at', fields)   # النسخة كاملة، لا حقول المقارنة فقط

    def test_bulk_delete_logs_each_object(self):
        other = Customer.objects.create(name='زبون للحذف 2', phone='0792222222')
        self.client.post(reverse('admin:catalog_customer_changelist'), {
            'action': 'delete_selected', '_selected_action': [self.victim.pk, other.pk], 'post': 'yes'})
        logs = self.AuditLog.objects.filter(action=self.AuditLog.Action.DELETE)
        self.assertEqual(set(logs.values_list('object_id', flat=True)), {self.victim.pk, other.pk})

    def test_product_delete_is_logged(self):
        product = Product.objects.create(name='صنف بلا حركات')
        self.client.post(reverse('admin:catalog_product_delete', args=[product.pk]), {'post': 'yes'})
        log = self.AuditLog.objects.get(action=self.AuditLog.Action.DELETE)
        self.assertEqual(log.object_repr, 'صنف بلا حركات')

    def test_log_rolled_back_if_delete_fails(self):
        from unittest import mock
        from django.contrib import admin as django_admin
        model_admin = django_admin.site._registry[Customer]
        request = type('R', (), {'user': self.superuser})()
        with mock.patch.object(django_admin.ModelAdmin, 'delete_model', side_effect=RuntimeError('فشل')):
            with self.assertRaises(RuntimeError):
                model_admin.delete_model(request, self.victim)
        self.assertTrue(Customer.objects.filter(pk=self.victim.pk).exists())
        self.assertFalse(self.AuditLog.objects.filter(action=self.AuditLog.Action.DELETE).exists())

    def test_summary_shown_in_audit_log(self):
        self.client.post(reverse('admin:catalog_customer_delete', args=[self.victim.pk]), {'post': 'yes'})
        page = self.client.get(reverse('admin:core_auditlog_changelist'))
        self.assertContains(page, 'حُذف — ')
        self.assertContains(page, '0792222221')
