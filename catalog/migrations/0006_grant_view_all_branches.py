"""يمنح catalog.view_all_branches لكل من يملك sales.change_sale الآن، حتى لا يتغيّر ما يراه أحد في الرئيسية يوم النشر.

قبل هذه الصلاحية كان المقترح أن "المدير" = من يملك change_sale. الآن الرئيسية تعتمد view_all_branches وحدها،
فمن كان يُعامَل مديرًا يأخذها هنا بنفس الطريق الذي يملك به change_sale:
  - مجموعة تملك change_sale ← تُضاف الصلاحية للمجموعة (فيرثها أعضاؤها الحاليون واللاحقون).
  - مستخدم يملك change_sale مباشرة ← تُضاف له مباشرة.
المدير العام (superuser) يملك كل الصلاحيات أصلًا فلا يحتاج شيئًا.

على قاعدة جديدة لا صلاحيات ولا مستخدمين بعد، فلا شيء يُمنح. التشغيل أكثر من مرة آمن (add لا يكرّر).
الرجوع (reverse) لا يسحب الصلاحية: لا نعرف من مُنحها هنا ومن مُنحها يدويًا بعد ذلك.
"""
from django.contrib.auth.management import create_permissions
from django.db import migrations


def grant(apps, schema_editor):
    # الصلاحية الجديدة لا تُنشأ إلا بعد انتهاء كل الـ migrations (post_migrate)، فننشئها هنا أولًا
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, apps=apps, verbosity=0)
        app_config.models_module = None

    grant_to_change_sale_holders(apps.get_model('auth', 'Permission'), apps.get_model('auth', 'Group'),
                                 apps.get_model('auth', 'User'))


def grant_to_change_sale_holders(Permission, Group, User):
    """منفصلة عن grant ليختبرها core/tests/test_kpis.py بالنماذج الحقيقية."""
    try:
        change_sale = Permission.objects.get(content_type__app_label='sales', codename='change_sale')
    except Permission.DoesNotExist:
        return
    view_all = Permission.objects.get(content_type__app_label='catalog', codename='view_all_branches')
    for group in Group.objects.filter(permissions=change_sale):
        group.permissions.add(view_all)
    for user in User.objects.filter(user_permissions=change_sale):
        user.user_permissions.add(view_all)


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('catalog', '0005_alter_branch_options_product_reorder_level'),
        ('sales', '0005_payment_payment_date_idx_sale_sale_date_idx'),
    ]

    operations = [
        migrations.RunPython(grant, migrations.RunPython.noop),
    ]
