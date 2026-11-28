"""ينشئ Group "مشاهد المخزن فقط" (warehouse_viewer) بصلاحيات عرض للمخزن فقط، وصلاحية طباعة/تصدير تقرير المخزون.

القائمة منسوخة هنا عمدًا ولا تُستورد من core/permissions.py: الـ migration تبقى كما كُتبت حتى لو تغيّرت الشيفرة لاحقًا.
تشغيلها أكثر من مرة آمن: get_or_create، وإضافة الصلاحيات لا تكرّرها.
"""
from django.contrib.auth.management import create_permissions
from django.db import migrations

GROUP_NAME = 'warehouse_viewer'
PERMISSIONS = [
    ('catalog', 'view_product'),
    ('inventory', 'view_stockmovement'),
    ('inventory', 'view_receipt'),
    ('inventory', 'view_receiptitem'),
    ('inventory', 'view_transfer'),
    ('inventory', 'view_transferitem'),
    ('inventory', 'export_stock_report'),
]


def create_group(apps, schema_editor):
    # على قاعدة جديدة لا تُنشأ الصلاحيات إلا بعد انتهاء كل الـ migrations (post_migrate)، فننشئها هنا أولًا.
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, apps=apps, verbosity=0)
        app_config.models_module = None

    Group = apps.get_model('auth', 'Group')
    Permission = apps.get_model('auth', 'Permission')
    group, _ = Group.objects.get_or_create(name=GROUP_NAME)
    permissions = []
    for app_label, codename in PERMISSIONS:
        try:
            permissions.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
        except Permission.DoesNotExist:
            raise RuntimeError(f'الصلاحية {app_label}.{codename} غير موجودة')
    group.permissions.add(*permissions)


def delete_group(apps, schema_editor):
    apps.get_model('auth', 'Group').objects.filter(name=GROUP_NAME).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('catalog', '0004_branch_users'),
        ('inventory', '0004_stockmovement_export_permission'),
    ]

    operations = [
        migrations.RunPython(create_group, delete_group),
    ]
