"""ينشئ مجموعات الأدوار (مدير، محاسب، بائع) ويعطيها صلاحياتها. الصلاحيات في core/roles.py.

    python manage.py setup_roles            # ينشئ الناقص ويضيف الصلاحيات الناقصة، ولا يحذف شيئًا
    python manage.py setup_roles --reset    # يجعل صلاحيات كل مجموعة مطابقة للدور تمامًا (يحذف الزائد)

آمن للتكرار. شغّله بعد migrate، وأعد تشغيله بعد كل تحديث يضيف صلاحيات.
لا يمسّ المستخدمين: أضف كل موظف لمجموعته من صفحة المستخدم، وفعّل له "حالة الموظف" (is_staff).
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.roles import ROLES, MissingPermissions, apply_role


def _names(permissions):
    return '، '.join(sorted(f'{p.content_type.app_label}.{p.codename}' for p in permissions))


class Command(BaseCommand):
    help = 'ينشئ مجموعات المدير والمحاسب والبائع مع صلاحياتها (آمن للتكرار).'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='احذف من كل مجموعة الصلاحيات التي ليست في دورها (يُلغي أي تعديل يدوي عليها).')

    def handle(self, *args, **options):
        reset = options['reset']
        try:
            with transaction.atomic():
                results = [(name, *apply_role(name, reset=reset)) for name in ROLES]
        except MissingPermissions as error:
            raise CommandError(f'صلاحيات غير موجودة في قاعدة البيانات: {error}. '
                               'شغّل "python manage.py migrate" أولًا ثم أعد الأمر. لم يتغيّر شيء.') from error

        for name, group, created, added, removed in results:
            state = 'أُنشئت' if created else 'موجودة'
            self.stdout.write(self.style.MIGRATE_HEADING(f'{name} ({state}): {group.permissions.count()} صلاحية'))
            self.stdout.write(f'  {ROLES[name]["description"]}')
            if added:
                self.stdout.write(f'  أُضيف {len(added)}: {_names(added)}')
            if removed:
                self.stdout.write(self.style.WARNING(f'  حُذف {len(removed)}: {_names(removed)}'))
            if not added and not removed:
                self.stdout.write('  لا تغيير.')

        not_staff = (get_user_model().objects.filter(groups__name__in=list(ROLES), is_active=True, is_staff=False)
                     .distinct().order_by('username'))
        if not_staff:
            self.stdout.write(self.style.WARNING(
                'هؤلاء في مجموعة دور لكن بلا "حالة الموظف" (is_staff)، فلا يستطيعون دخول اللوحة: '
                + '، '.join(u.get_username() for u in not_staff)))
        self.stdout.write(self.style.SUCCESS('تم إعداد الأدوار.'))
