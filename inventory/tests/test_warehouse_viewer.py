"""اختبارات دور "مشاهد المخزن فقط" (warehouse_viewer): الوصول للمخزن، منع التعديل، منع الفواتير والعملاء،
قيد الفرع، إخفاء السعر، صلاحية الطباعة/التصدير، والتحويل بعد الدخول. وأن الأدوار الأخرى لم يتغيّر سلوكها."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product, Unit
from core.permissions import WAREHOUSE_VIEWER_GROUP, WAREHOUSE_VIEWER_PERMISSIONS
from sales.models import Sale

from ..models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from ..services import add_opening_stock, post_receipt, post_transfer

User = get_user_model()
PASSWORD = 'pass12345'


class WarehouseViewerTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        today = timezone.localdate()
        cls.warehouse = Branch.objects.create(name='المستودع الرئيسي', kind=Branch.Kind.WAREHOUSE)
        cls.shop = Branch.objects.create(name='فرع المدينة')
        cls.other = Branch.objects.create(name='فرع الزرقاء')   # غير مسند للمشاهد
        board = Unit.objects.get(name='لوح')
        cls.pine = Product.objects.create(name='خشب صنوبر', stock_unit=board,
                                         default_price=Decimal('12.345'))
        cls.mdf = Product.objects.create(name='لوح MDF', stock_unit=board,
                                         default_price=Decimal('7.5'))
        cls.customer = Customer.objects.create(name='زبون تجريبي')

        cls.m_warehouse = add_opening_stock(cls.warehouse, cls.pine, Decimal('10'), today)
        cls.m_shop = add_opening_stock(cls.shop, cls.pine, Decimal('4'), today)
        cls.m_other = add_opening_stock(cls.other, cls.mdf, Decimal('99'), today)

        cls.receipt_mine = Receipt.objects.create(branch=cls.warehouse, date=today)
        ReceiptItem.objects.create(receipt=cls.receipt_mine, product=cls.mdf, qty=Decimal('3'))
        post_receipt(cls.receipt_mine)
        cls.receipt_other = Receipt.objects.create(branch=cls.other, date=today)
        ReceiptItem.objects.create(receipt=cls.receipt_other, product=cls.mdf, qty=Decimal('1'))
        post_receipt(cls.receipt_other)

        # تحويل من فرع غير مسند إلى فرع مسند: يظهر للمشاهد لأن أحد طرفيه فرعه
        cls.transfer_in = Transfer.objects.create(from_branch=cls.other, to_branch=cls.shop, date=today)
        TransferItem.objects.create(transfer=cls.transfer_in, product=cls.mdf, qty=Decimal('2'))
        post_transfer(cls.transfer_in)
        cls.sale = Sale.objects.create(branch=cls.warehouse, date=today)

        group = Group.objects.get(name=WAREHOUSE_VIEWER_GROUP)
        cls.viewer = User.objects.create_user('viewer', password=PASSWORD, is_staff=True)
        cls.viewer.groups.add(group)
        cls.warehouse.users.add(cls.viewer)
        cls.shop.users.add(cls.viewer)

        cls.viewer_no_branch = User.objects.create_user('viewer2', password=PASSWORD, is_staff=True)
        cls.viewer_no_branch.groups.add(group)

        cls.manager = User.objects.create_superuser('manager', password=PASSWORD)

        # موظف بدور موجود سابقًا (صلاحيات مباشرة، ليس في المجموعة): يجب ألا يتغير شيء عليه
        cls.clerk = User.objects.create_user('clerk', password=PASSWORD, is_staff=True)
        cls.clerk.user_permissions.add(*Permission.objects.filter(
            codename__in=['view_stockmovement', 'view_product', 'change_product']))

    def login(self, user):
        self.client.force_login(user)

    def admin_url(self, name, *args):
        return reverse(f'admin:{name}', args=args)


class GroupSetupTests(WarehouseViewerTestBase):

    def test_group_has_exactly_the_warehouse_permissions(self):
        group = Group.objects.get(name=WAREHOUSE_VIEWER_GROUP)
        actual = set(group.permissions.values_list('content_type__app_label', 'codename'))
        self.assertEqual(actual, set(WAREHOUSE_VIEWER_PERMISSIONS))
        self.assertFalse(any(codename.startswith(('add_', 'change_', 'delete_', 'cancel_'))
                             for _, codename in actual))

    def test_group_is_editable_in_admin(self):
        self.login(self.manager)
        group = Group.objects.get(name=WAREHOUSE_VIEWER_GROUP)
        self.assertEqual(self.client.get(self.admin_url('auth_group_change', group.pk)).status_code, 200)
        response = self.client.get(self.admin_url('auth_user_change', self.viewer.pk))
        self.assertContains(response, 'الفروع المسندة')


class WarehouseAccessTests(WarehouseViewerTestBase):

    def test_viewer_can_open_warehouse_pages(self):
        self.login(self.viewer)
        for url in [
            reverse('inventory:stock'),
            self.admin_url('catalog_product_changelist'),
            self.admin_url('catalog_product_change', self.pine.pk),
            self.admin_url('inventory_stockmovement_changelist'),
            self.admin_url('inventory_stockmovement_change', self.m_warehouse.pk),
            self.admin_url('inventory_receipt_changelist'),
            self.admin_url('inventory_receipt_change', self.receipt_mine.pk),
            self.admin_url('inventory_transfer_changelist'),
            self.admin_url('inventory_transfer_change', self.transfer_in.pk),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse('inventory:stock'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('admin:login'), response['Location'])

    def test_user_without_permission_gets_403_on_stock_page(self):
        self.login(User.objects.create_user('nobody', password=PASSWORD, is_staff=True))
        self.assertEqual(self.client.get(reverse('inventory:stock')).status_code, 403)

    def test_admin_index_hides_sales_and_customers(self):
        self.login(self.viewer)
        response = self.client.get(self.admin_url('index'))
        self.assertContains(response, reverse('inventory:stock'))
        self.assertNotContains(response, reverse('sales:new'))
        self.assertNotContains(response, self.admin_url('catalog_customer_changelist'))
        self.assertNotContains(response, self.admin_url('sales_sale_changelist'))


class WriteBlockedTests(WarehouseViewerTestBase):

    def assert403(self, method, url, data=None):
        response = getattr(self.client, method)(url, data or {})
        self.assertEqual(response.status_code, 403, f'{method.upper()} {url}')

    def test_viewer_cannot_add_change_delete_or_cancel(self):
        self.login(self.viewer)
        product_change = self.admin_url('catalog_product_change', self.pine.pk)
        self.assert403('post', product_change, {'name': 'اسم جديد', 'default_price': '1', 'unit': 'لوح'})
        self.assert403('get', self.admin_url('catalog_product_add'))
        self.assert403('post', self.admin_url('catalog_product_add'), {'name': 'جديد'})
        self.assert403('post', self.admin_url('catalog_product_delete', self.pine.pk), {'post': 'yes'})
        # list_editable للسعر في قائمة الأصناف
        self.assert403('post', self.admin_url('catalog_product_changelist'), {
            '_save': '1', 'form-TOTAL_FORMS': '1', 'form-INITIAL_FORMS': '1',
            'form-0-id': str(self.pine.pk), 'form-0-default_price': '1'})
        self.assert403('get', self.admin_url('inventory_receipt_add'))
        self.assert403('post', self.admin_url('inventory_receipt_add'), {'branch': self.warehouse.pk})
        self.assert403('post', self.admin_url('inventory_receipt_change', self.receipt_mine.pk),
                       {'branch': self.warehouse.pk})
        self.assert403('get', self.admin_url('inventory_transfer_add'))
        self.assert403('post', self.admin_url('inventory_transfer_add'),
                       {'from_branch': self.warehouse.pk, 'to_branch': self.shop.pk})
        self.assert403('post', self.admin_url('inventory_receipt_cancel', self.receipt_mine.pk),
                       {'reason': 'تجربة'})
        self.assert403('post', self.admin_url('inventory_stockmovement_change', self.m_warehouse.pk))
        self.assert403('get', self.admin_url('inventory_stockmovement_add'))
        self.assert403('get', self.admin_url('catalog_branch_changelist'))

        self.pine.refresh_from_db()
        self.assertEqual(self.pine.name, 'خشب صنوبر')
        self.assertEqual(self.pine.default_price, Decimal('12.345'))
        self.assertFalse(self.receipt_mine.is_cancelled)

    def test_read_only_pages_show_no_edit_buttons(self):
        self.login(self.viewer)
        response = self.client.get(self.admin_url('catalog_product_change', self.pine.pk))
        self.assertNotContains(response, 'name="_save"')
        self.assertNotContains(response, self.admin_url('catalog_product_delete', self.pine.pk))
        response = self.client.get(self.admin_url('inventory_receipt_changelist'))
        self.assertNotContains(response, self.admin_url('inventory_receipt_add'))
        response = self.client.get(self.admin_url('inventory_receipt_change', self.receipt_mine.pk))
        self.assertNotContains(response, self.admin_url('inventory_receipt_cancel', self.receipt_mine.pk))

    def test_stock_page_is_get_only(self):
        self.login(self.viewer)
        self.assertEqual(self.client.post(reverse('inventory:stock')).status_code, 405)


class SalesAndCustomersBlockedTests(WarehouseViewerTestBase):

    def test_viewer_gets_403_on_sales_customers_and_audit(self):
        self.login(self.viewer)
        for url in [
            self.admin_url('sales_sale_changelist'),
            self.admin_url('sales_sale_change', self.sale.pk),
            self.admin_url('sales_payment_changelist'),
            self.admin_url('catalog_customer_changelist'),
            self.admin_url('catalog_customer_change', self.customer.pk),
            self.admin_url('core_auditlog_changelist'),
            reverse('sales:new'),
            reverse('sales:detail', args=[self.sale.pk]),
            reverse('sales:print_a4', args=[self.sale.pk]),
            reverse('sales:api_products') + '?q=خشب',
            reverse('sales:api_customers') + '?q=زبون',
            reverse('sales:api_prices'),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)


class BranchFilterTests(WarehouseViewerTestBase):

    def changelist_ids(self, name):
        response = self.client.get(self.admin_url(name))
        self.assertEqual(response.status_code, 200)
        return set(response.context['cl'].queryset.values_list('pk', flat=True))

    def test_movements_documents_and_transfers_limited_to_assigned_branches(self):
        self.login(self.viewer)
        movements = self.changelist_ids('inventory_stockmovement_changelist')
        self.assertIn(self.m_warehouse.pk, movements)
        self.assertIn(self.m_shop.pk, movements)
        self.assertNotIn(self.m_other.pk, movements)
        branches = set(StockMovement.objects.filter(pk__in=movements).values_list('branch', flat=True))
        self.assertEqual(branches, {self.warehouse.pk, self.shop.pk})

        self.assertEqual(self.changelist_ids('inventory_receipt_changelist'), {self.receipt_mine.pk})
        self.assertEqual(self.changelist_ids('inventory_transfer_changelist'), {self.transfer_in.pk})

    def test_other_branch_detail_pages_do_not_open(self):
        self.login(self.viewer)
        for url in [self.admin_url('inventory_stockmovement_change', self.m_other.pk),
                    self.admin_url('inventory_receipt_change', self.receipt_other.pk)]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)   # Django: "غير موجود" وتحويل للرئيسية
                self.assertEqual(response['Location'], self.admin_url('index'))

    def test_stock_page_shows_only_assigned_branches(self):
        self.login(self.viewer)
        response = self.client.get(reverse('inventory:stock'))
        self.assertEqual([b.pk for b in response.context['branches']], sorted(
            [self.warehouse.pk, self.shop.pk], key=lambda pk: Branch.objects.get(pk=pk).name))
        self.assertNotContains(response, self.other.name)
        pine_row = next(r for r in response.context['rows'] if r['product'] == self.pine)
        self.assertEqual(pine_row['total'], Decimal('14'))
        mdf_row = next(r for r in response.context['rows'] if r['product'] == self.mdf)
        self.assertEqual(mdf_row['total'], Decimal('5'))   # 3 سند + 2 تحويل وارد، بلا رصيد الفرع الآخر (99)

    def test_branch_from_url_outside_assignment_is_ignored(self):
        self.login(self.viewer)
        response = self.client.get(reverse('inventory:stock'), {'branch': self.other.pk})
        self.assertNotIn(self.other, response.context['branches'])
        self.assertNotContains(response, self.other.name)

    def test_viewer_without_branch_sees_nothing(self):
        self.login(self.viewer_no_branch)
        response = self.client.get(reverse('inventory:stock'))
        self.assertContains(response, 'لا يوجد فرع مسند')
        self.assertEqual(response.context['branches'], [])
        self.assertEqual(self.changelist_ids('inventory_stockmovement_changelist'), set())

    def test_sale_movement_shows_no_link_to_invoice(self):
        StockMovement.objects.create(branch=self.warehouse, product=self.pine, qty=Decimal('-1'),
                                     kind=StockMovement.Kind.SALE, date=self.sale.date,
                                     content_type=ContentType.objects.get_for_model(Sale), object_id=self.sale.pk)
        self.login(self.viewer)
        response = self.client.get(self.admin_url('inventory_stockmovement_changelist'))
        self.assertContains(response, str(self.sale))
        self.assertNotContains(response, self.admin_url('sales_sale_change', self.sale.pk))
        self.assertContains(response, self.admin_url('inventory_receipt_change', self.receipt_mine.pk))


class PriceHiddenTests(WarehouseViewerTestBase):

    def test_price_and_audit_hidden_from_viewer(self):
        self.login(self.viewer)
        response = self.client.get(self.admin_url('catalog_product_changelist'))
        self.assertNotIn('default_price', response.context['cl'].list_display)
        self.assertNotContains(response, 'default_price')
        response = self.client.get(self.admin_url('catalog_product_change', self.pine.pk))
        self.assertNotContains(response, 'default_price')
        self.assertNotContains(response, '12.345')
        self.assertNotContains(response, 'audit_history')

    def test_product_page_shows_stock_of_assigned_branches_only(self):
        self.login(self.viewer)
        response = self.client.get(self.admin_url('catalog_product_change', self.pine.pk))
        self.assertContains(response, 'الرصيد حسب الفرع')
        rows = {row['branch'].pk: row['qty'] for row in response.context['stock_by_branch']}
        self.assertEqual(rows, {self.warehouse.pk: Decimal('10'), self.shop.pk: Decimal('4')})
        self.assertNotContains(response, self.other.name)


class ExportPermissionTests(WarehouseViewerTestBase):

    def test_viewer_can_print_and_export_own_branches(self):
        self.login(self.viewer)
        page = self.client.get(reverse('inventory:stock'))
        self.assertContains(page, reverse('inventory:stock_export'))
        self.assertContains(page, reverse('inventory:stock_print'))
        self.assertEqual(self.client.get(reverse('inventory:stock_print')).status_code, 200)

        response = self.client.get(reverse('inventory:stock_export'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response['Content-Disposition'])
        content = response.content.decode('utf-8-sig')
        self.assertIn(self.warehouse.name, content)
        self.assertIn('خشب صنوبر', content)
        self.assertNotIn(self.other.name, content)
        self.assertNotIn('12.345', content)

    def test_export_can_be_switched_off(self):
        Group.objects.get(name=WAREHOUSE_VIEWER_GROUP).permissions.remove(
            Permission.objects.get(codename='export_stock_report'))
        self.login(self.viewer)
        page = self.client.get(reverse('inventory:stock'))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, reverse('inventory:stock_export'))
        self.assertNotContains(page, reverse('inventory:stock_print'))
        self.assertEqual(self.client.get(reverse('inventory:stock_export')).status_code, 403)
        self.assertEqual(self.client.get(reverse('inventory:stock_print')).status_code, 403)


class LoginRedirectTests(WarehouseViewerTestBase):

    def post_login(self, username, next_url=None):
        data = {'username': username, 'password': PASSWORD}
        if next_url is not None:
            data['next'] = next_url
        return self.client.post(reverse('admin:login'), data)

    def test_viewer_goes_to_stock_page_after_login(self):
        response = self.post_login('viewer', next_url=reverse('admin:index'))
        self.assertRedirects(response, reverse('inventory:stock'))
        self.client.logout()
        self.assertRedirects(self.post_login('viewer'), reverse('inventory:stock'))

    def test_explicit_next_is_respected(self):
        target = self.admin_url('inventory_stockmovement_changelist')
        self.assertRedirects(self.post_login('viewer', next_url=target), target)

    def test_other_roles_keep_default_redirect(self):
        self.assertRedirects(self.post_login('manager', next_url=reverse('admin:index')), reverse('admin:index'))

    def test_wrong_password_still_shows_form(self):
        response = self.client.post(reverse('admin:login'), {'username': 'viewer', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)


class OtherRolesUnchangedTests(WarehouseViewerTestBase):

    def test_staff_outside_group_sees_all_branches_and_prices(self):
        self.login(self.clerk)
        response = self.client.get(self.admin_url('inventory_stockmovement_changelist'))
        ids = set(response.context['cl'].queryset.values_list('pk', flat=True))
        self.assertTrue({self.m_warehouse.pk, self.m_shop.pk, self.m_other.pk} <= ids)
        response = self.client.get(self.admin_url('catalog_product_changelist'))
        self.assertIn('default_price', response.context['cl'].list_display)
        self.assertNotIn('stock_by_branch', self.client.get(
            self.admin_url('catalog_product_change', self.pine.pk)).context)

    def test_superuser_in_group_is_not_restricted(self):
        self.manager.groups.add(Group.objects.get(name=WAREHOUSE_VIEWER_GROUP))
        self.login(self.manager)
        response = self.client.get(reverse('inventory:stock'))
        self.assertIn(self.other, response.context['branches'])
        response = self.client.get(self.admin_url('catalog_product_changelist'))
        self.assertIn('default_price', response.context['cl'].list_display)


class ReviewFixesTests(WarehouseViewerTestBase):
    """اختبارات مراجعة الدور: الـ migration على قاعدة بلا صلاحيات، صفحة التاريخ، البنود، next، ترميز CSV."""

    def test_group_migration_creates_missing_permissions(self):
        """على قاعدة جديدة لا توجد الصلاحيات قبل post_migrate. نحذفها ونحذف الـ Group، ثم نشغّل دالة الـ migration
        على حالة الموديلات عند 0005، فيجب أن تنشئ الصلاحيات الناقصة والـ Group بكل صلاحياته."""
        import importlib

        from django.db import connection
        from django.db.migrations.executor import MigrationExecutor

        migration = importlib.import_module('inventory.migrations.0005_warehouse_viewer_group')
        Group.objects.filter(name=WAREHOUSE_VIEWER_GROUP).delete()
        Permission.objects.filter(codename__in=['export_stock_report', 'view_receiptitem', 'view_product']).delete()

        state_apps = MigrationExecutor(connection).loader.project_state(
            [('inventory', '0005_warehouse_viewer_group')]).apps
        migration.create_group(state_apps, None)

        group = Group.objects.get(name=WAREHOUSE_VIEWER_GROUP)
        self.assertEqual(set(group.permissions.values_list('content_type__app_label', 'codename')),
                         set(WAREHOUSE_VIEWER_PERMISSIONS))
        migration.create_group(state_apps, None)   # تشغيلها مرة ثانية لا يكرّر ولا يفشل
        self.assertEqual(group.permissions.count(), len(WAREHOUSE_VIEWER_PERMISSIONS))

    def test_product_history_is_blocked_for_viewer(self):
        self.login(self.manager)
        change_url = self.admin_url('catalog_product_change', self.pine.pk)
        self.client.post(change_url, {'name': self.pine.name, 'stock_unit': self.pine.stock_unit_id,
                                      'default_price': '99.125', 'reorder_level': '0', 'category': '',
                                      'is_active': 'on', 'length_mm': '', 'width_mm': '', 'thickness_mm': '',
                                      'notes': '',
                                      'alt_units-TOTAL_FORMS': '0', 'alt_units-INITIAL_FORMS': '0',
                                      'alt_units-MIN_NUM_FORMS': '0', 'alt_units-MAX_NUM_FORMS': '1000'})
        history_url = self.admin_url('catalog_product_history', self.pine.pk)
        manager_history = self.client.get(history_url)
        self.assertContains(manager_history, 'السعر الافتراضي')   # المدير يراها كما كان

        self.login(self.viewer)
        self.assertEqual(self.client.get(history_url).status_code, 403)
        self.assertNotContains(self.client.get(change_url), history_url)

    def test_document_items_have_no_price_fields(self):
        """بنود السند والتحويل: الصنف والكمية فقط. إن أُضيف لها حقل سعر لاحقًا يفشل هذا الاختبار لمراجعة إخفائه."""
        for model, parent in [(ReceiptItem, 'receipt'), (TransferItem, 'transfer')]:
            with self.subTest(model=model.__name__):
                self.assertEqual({f.name for f in model._meta.concrete_fields}, {'id', parent, 'product', 'qty'})
        self.login(self.viewer)
        for url in [self.admin_url('inventory_receipt_change', self.receipt_mine.pk),
                    self.admin_url('inventory_transfer_change', self.transfer_in.pk)]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, self.mdf.name)
                self.assertNotContains(response, '7.500')   # سعر لوح MDF
                self.assertNotContains(response, 'default_price')

    def test_external_next_is_never_followed(self):
        for evil in ['https://evil.example.com/', '//evil.example.com/', 'javascript:alert(1)']:
            with self.subTest(next=evil):
                self.client.logout()
                response = self.client.post(reverse('admin:login'),
                                            {'username': 'viewer', 'password': PASSWORD, 'next': evil})
                self.assertRedirects(response, reverse('inventory:stock'))
                self.client.logout()
                response = self.client.post(reverse('admin:login'),
                                            {'username': 'manager', 'password': PASSWORD, 'next': evil})
                self.assertEqual(response.status_code, 302)
                self.assertNotIn('evil', response['Location'])
                self.assertNotIn('javascript', response['Location'])

    def test_csv_starts_with_utf8_bom_for_excel(self):
        import codecs
        self.login(self.viewer)
        content = self.client.get(reverse('inventory:stock_export')).content
        self.assertTrue(content.startswith(codecs.BOM_UTF8))
        self.assertFalse(content[len(codecs.BOM_UTF8):].startswith(codecs.BOM_UTF8))   # BOM واحد فقط
        self.assertIn('الصنف'.encode('utf-8'), content)


class HistoryAndLoginRedirectTests(WarehouseViewerTestBase):
    """صفحة "التاريخ" ممنوعة عن المشاهد في كل أدمن يصل إليه، وزرها مخفي. و LOGIN_REDIRECT_URL للوحة الإدارة."""

    def objects(self):
        return [('catalog_product', self.pine.pk),
                ('inventory_stockmovement', self.m_warehouse.pk),
                ('inventory_receipt', self.receipt_mine.pk),
                ('inventory_transfer', self.transfer_in.pk)]

    def test_history_blocked_and_button_hidden_for_viewer(self):
        self.login(self.viewer)
        for prefix, pk in self.objects():
            with self.subTest(admin=prefix):
                history_url = self.admin_url(f'{prefix}_history', pk)
                self.assertEqual(self.client.get(history_url).status_code, 403)
                change = self.client.get(self.admin_url(f'{prefix}_change', pk))
                self.assertEqual(change.status_code, 200)
                self.assertNotContains(change, history_url)
                self.assertNotContains(change, 'historylink')

    def test_history_unchanged_for_other_roles(self):
        for user in (self.manager, self.clerk):
            self.login(user)
            for prefix, pk in self.objects():
                if user is self.clerk and prefix in ('inventory_receipt', 'inventory_transfer'):
                    continue   # الموظف التجريبي لا يملك صلاحية السندات أصلًا
                with self.subTest(user=user.username, admin=prefix):
                    history_url = self.admin_url(f'{prefix}_history', pk)
                    self.assertEqual(self.client.get(history_url).status_code, 200)
                    self.assertContains(self.client.get(self.admin_url(f'{prefix}_change', pk)), history_url)

    def test_login_with_unsafe_next_goes_to_admin(self):
        response = self.client.post(reverse('admin:login'), {
            'username': 'manager', 'password': PASSWORD, 'next': 'https://evil.example.com/'})
        self.assertRedirects(response, reverse('admin:index'))
