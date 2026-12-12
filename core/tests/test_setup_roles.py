"""M7 في تقرير الفحص: الأمر setup_roles ينشئ مجموعات المدير والمحاسب والبائع بصلاحياتها (core/roles.py)."""
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management import CommandError, call_command
from django.test import TestCase
from django.urls import reverse

from ..roles import ACCOUNTANT, MANAGER, ROLES, SELLER


def run(*args):
    out = StringIO()
    call_command('setup_roles', *args, stdout=out)
    return out.getvalue()


def perms_of(name):
    return {f'{p.content_type.app_label}.{p.codename}'
            for p in Group.objects.get(name=name).permissions.select_related('content_type')}


class SetupRolesCommandTests(TestCase):
    def test_creates_three_groups(self):
        output = run()
        for name in (MANAGER, ACCOUNTANT, SELLER):
            self.assertTrue(Group.objects.filter(name=name).exists())
            self.assertIn(f'{name} (أُنشئت)', output)
        self.assertIn('تم إعداد الأدوار.', output)

    def test_manager_permissions(self):
        run()
        manager = perms_of(MANAGER)
        for perm in ('sales.backdate_sale', 'sales.cancel_sale', 'sales.cancel_payment', 'sales.add_sale',
                     'sales.change_sale', 'catalog.change_product', 'catalog.view_all_branches',
                     'inventory.cancel_receipt', 'inventory.cancel_transfer', 'inventory.cancel_stockcount',
                     'inventory.add_stockcount', 'inventory.export_stock_report',
                     'core.view_auditlog', 'core.change_companysettings'):
            self.assertIn(perm, manager)
        self.assertFalse({p for p in manager if p.startswith('auth.')})   # إدارة المستخدمين للمدير العام وحده
        self.assertNotIn('core.change_auditlog', manager)

    def test_backdate_sale_only_for_manager(self):
        run()
        self.assertNotIn('sales.backdate_sale', perms_of(ACCOUNTANT))
        self.assertNotIn('sales.backdate_sale', perms_of(SELLER))

    def test_accountant_permissions(self):
        run()
        accountant = perms_of(ACCOUNTANT)
        for perm in ('sales.view_sale', 'sales.add_payment', 'sales.cancel_payment', 'catalog.change_customer',
                     'catalog.view_all_branches', 'inventory.view_stockmovement', 'core.view_auditlog'):
            self.assertIn(perm, accountant)
        for perm in ('sales.add_sale', 'sales.cancel_sale', 'sales.change_sale', 'catalog.change_product',
                     'inventory.add_receipt', 'core.change_companysettings'):
            self.assertNotIn(perm, accountant)

    def test_seller_permissions_match_existing_group(self):
        """نفس صلاحيات مجموعة "بائع" الموجودة اليوم، فلا يتغيّر شيء على البائع الحالي."""
        run()
        self.assertEqual(perms_of(SELLER), {
            'sales.view_sale', 'sales.add_sale', 'sales.view_payment', 'sales.add_payment',
            'catalog.view_customer', 'catalog.add_customer', 'catalog.view_product'})

    def test_running_twice_changes_nothing(self):
        run()
        before = {name: perms_of(name) for name in ROLES}
        output = run()
        self.assertEqual({name: perms_of(name) for name in ROLES}, before)
        self.assertEqual(Group.objects.filter(name__in=list(ROLES)).count(), 3)
        self.assertIn(f'{SELLER} (موجودة)', output)
        self.assertEqual(output.count('لا تغيير.'), 3)

    def test_default_keeps_manual_additions_and_members(self):
        seller = Group.objects.create(name=SELLER)
        extra = Permission.objects.get(codename='view_stockmovement')
        seller.permissions.add(extra)
        user = get_user_model().objects.create_user('khaled', password='x', is_staff=True)
        user.groups.add(seller)
        run()
        self.assertIn('inventory.view_stockmovement', perms_of(SELLER))
        self.assertIn('sales.add_sale', perms_of(SELLER))
        self.assertTrue(user.groups.filter(name=SELLER).exists())

    def test_reset_removes_extra_permissions(self):
        seller = Group.objects.create(name=SELLER)
        seller.permissions.add(Permission.objects.get(codename='cancel_sale'))
        output = run('--reset')
        self.assertNotIn('sales.cancel_sale', perms_of(SELLER))
        self.assertIn('حُذف 1: sales.cancel_sale', output)

    def test_missing_permission_aborts_without_changes(self):
        """قبل migrate (صلاحية من القائمة غير موجودة): رسالة واضحة ولا تُنشأ أي مجموعة."""
        Permission.objects.filter(codename='cancel_payment').delete()
        with self.assertRaisesMessage(CommandError, 'sales.cancel_payment'):
            run()
        self.assertFalse(Group.objects.filter(name__in=list(ROLES)).exists())

    def test_partial_failure_rolls_back(self):
        from core import roles
        real = roles.apply_role

        def fail_on_seller(name, reset=False):
            if name == SELLER:
                raise roles.MissingPermissions({('sales', 'x')})
            return real(name, reset)
        with mock.patch('core.management.commands.setup_roles.apply_role', fail_on_seller):
            with self.assertRaises(CommandError):
                run()
        self.assertFalse(Group.objects.filter(name__in=list(ROLES)).exists())

    def test_warns_about_members_without_staff_status(self):
        run()
        user = get_user_model().objects.create_user('no_staff', password='x', is_staff=False)
        user.groups.add(Group.objects.get(name=SELLER))
        self.assertIn('no_staff', run())


class RolesInUseTests(TestCase):
    """الأدوار تعمل فعلًا في الشاشات، لا مجرد أسماء صلاحيات."""

    @classmethod
    def setUpTestData(cls):
        run()
        User = get_user_model()
        cls.users = {}
        for name in ROLES:
            user = User.objects.create_user(f'u_{len(cls.users)}', password='x', is_staff=True)
            user.groups.add(Group.objects.get(name=name))
            cls.users[name] = user

    def get(self, role, url):
        self.client.force_login(self.users[role])
        return self.client.get(url)

    def test_pos_screen(self):
        url = reverse('sales:new')
        self.assertEqual(self.get(SELLER, url).status_code, 200)
        self.assertEqual(self.get(MANAGER, url).status_code, 200)
        self.assertEqual(self.get(ACCOUNTANT, url).status_code, 403)

    def test_company_settings_page(self):
        url = reverse('admin:core_companysettings_changelist')
        self.assertEqual(self.get(MANAGER, url).status_code, 302)
        self.assertEqual(self.get(ACCOUNTANT, url).status_code, 302)   # للقراءة
        self.assertEqual(self.get(SELLER, url).status_code, 403)

    def test_stock_count_and_audit_log(self):
        self.assertEqual(self.get(MANAGER, reverse('admin:inventory_stockcount_add')).status_code, 200)
        self.assertEqual(self.get(ACCOUNTANT, reverse('admin:inventory_stockcount_add')).status_code, 403)
        self.assertEqual(self.get(ACCOUNTANT, reverse('admin:core_auditlog_changelist')).status_code, 200)
        self.assertEqual(self.get(SELLER, reverse('admin:core_auditlog_changelist')).status_code, 403)

    def test_backdate_permission_effective(self):
        self.assertTrue(self.users[MANAGER].has_perm('sales.backdate_sale'))
        self.assertFalse(self.users[SELLER].has_perm('sales.backdate_sale'))


class SeederUsesRolesTests(TestCase):
    def test_seed_creates_roles_and_clear_keeps_them(self):
        from django.test import override_settings
        with override_settings(DEBUG=True):
            call_command('seed', stdout=StringIO())
            self.assertEqual(perms_of(SELLER), {
                'sales.view_sale', 'sales.add_sale', 'sales.view_payment', 'sales.add_payment',
                'catalog.view_customer', 'catalog.add_customer', 'catalog.view_product'})
            self.assertIn('sales.backdate_sale', perms_of(MANAGER))
            call_command('seed', '--clear', stdout=StringIO())
        # مجموعات الأدوار حقيقية الآن: --clear يحذف المستخدمين التجريبيين فقط
        self.assertEqual(Group.objects.filter(name__in=list(ROLES)).count(), 3)
        self.assertFalse(get_user_model().objects.filter(username='khaled.sales').exists())
