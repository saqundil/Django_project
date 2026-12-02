"""قائمة المستخدمين الذين سيرون في الرئيسية "لا يوجد فرع مسند" بدل الأرقام، لإسناد فروعهم قبل النشر.

    python manage.py users_without_branch

يعمل قبل تطبيق catalog/migrations/0006 وبعده: من يملك sales.change_sale يُعدّ مديرًا (الـ migration تمنحه
view_all_branches)، ومن يملك view_all_branches مدير أصلًا. المدير العام (superuser) يرى كل الفروع دائمًا.
لا يغيّر شيئًا في قاعدة البيانات.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'يعرض الموظفين النشطين بلا فرع مسند ممن لا يرون كل الفروع (لإسناد فروعهم قبل النشر).'

    def handle(self, *args, **options):
        users = (get_user_model().objects.filter(is_active=True, is_staff=True, is_superuser=False)
                 .prefetch_related('groups').order_by('username'))
        missing = []
        for user in users:
            sees_all = user.has_perm('catalog.view_all_branches') or user.has_perm('sales.change_sale')
            if not sees_all and not user.assigned_branches.filter(is_active=True).exists():
                missing.append(user)
        if not missing:
            self.stdout.write(self.style.SUCCESS('لا أحد: كل موظف نشط إما يرى كل الفروع أو له فرع مسند فعّال.'))
            return
        self.stdout.write(f'{len(missing)} مستخدم بلا فرع مسند (أسند فروعهم من صفحة المستخدم في اللوحة):')
        for user in missing:
            groups = '، '.join(g.name for g in user.groups.all()) or 'بلا مجموعة'
            self.stdout.write(f'  - {user.get_username()} | {user.get_full_name() or "—"} | {groups}')
