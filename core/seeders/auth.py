from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, Permission

from core.permissions import WAREHOUSE_VIEWER_GROUP

from .base import Seeder

SALES_GROUP = 'بائع'
SALES_PERMISSIONS = [
    ('sales', 'view_sale'), ('sales', 'add_sale'), ('sales', 'view_payment'), ('sales', 'add_payment'),
    ('catalog', 'view_customer'), ('catalog', 'add_customer'), ('catalog', 'view_product'),
]

MANAGERS_GROUP = 'مدير'
# المدير: كل صلاحيات المبيعات والبيانات الأساسية والمخزون، وسجل التعديلات للقراءة، وأرقام كل الفروع في الرئيسية
MANAGER_APPS = ('sales', 'catalog', 'inventory')
MANAGER_EXTRA_PERMISSIONS = [('core', 'view_auditlog'), ('catalog', 'view_all_branches')]

# (اسم الدخول، الاسم الأول، اسم العائلة، البريد)
USERS = [
    ('khaled.sales', 'خالد', 'العمري', 'khaled.sales@example.com'),
    ('mahmoud.store', 'محمود', 'الزعبي', 'mahmoud.store@example.com'),
]


def seed_users():
    """(خالد البائع، محمود مشاهد المخزن)"""
    User = get_user_model()
    return tuple(User.objects.get(username=u[0]) for u in USERS)


class GroupSeeder(Seeder):
    """auth_group: مجموعة warehouse_viewer موجودة من الـ migration، ونضيف مجموعتي البائع والمدير
    مع صلاحياتهما (auth_group_permissions). البائع يرى في الرئيسية أرقام فروعه المسندة فقط،
    والمدير (view_all_branches) يرى كل الفروع."""

    def run(self):
        Group.objects.get_or_create(name=WAREHOUSE_VIEWER_GROUP)
        sales, _ = Group.objects.get_or_create(name=SALES_GROUP)
        sales.permissions.add(*[Permission.objects.get(content_type__app_label=app, codename=code)
                                for app, code in SALES_PERMISSIONS])
        managers, _ = Group.objects.get_or_create(name=MANAGERS_GROUP)
        managers.permissions.add(*Permission.objects.filter(content_type__app_label__in=MANAGER_APPS))
        managers.permissions.add(*[Permission.objects.get(content_type__app_label=app, codename=code)
                                   for app, code in MANAGER_EXTRA_PERMISSIONS])


class UserSeeder(Seeder):
    def run(self):
        User = get_user_model()
        for username, first, last, email in USERS:
            User.objects.get_or_create(username=username, defaults={
                'first_name': first, 'last_name': last, 'email': email,
                'is_staff': True, 'password': make_password('password'),
            })


class UserGroupsSeeder(Seeder):
    """auth_user_groups: خالد بائع، ومحمود مشاهد مخزن."""

    def run(self):
        khaled, mahmoud = seed_users()
        khaled.groups.add(Group.objects.get(name=SALES_GROUP))
        mahmoud.groups.add(Group.objects.get(name=WAREHOUSE_VIEWER_GROUP))


class UserPermissionsSeeder(Seeder):
    """auth_user_user_permissions: صلاحيتان مباشرتان للبائع خارج مجموعته."""

    def run(self):
        khaled, _ = seed_users()
        khaled.user_permissions.add(
            Permission.objects.get(content_type__app_label='inventory', codename='view_stockmovement'),
            Permission.objects.get(content_type__app_label='inventory', codename='export_stock_report'),
        )
