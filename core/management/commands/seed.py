"""يضيف بيانات تجريبية (سطرين لكل جدول). آمن للتكرار ولا يحذف شيئًا. لبيئة التطوير فقط.

    python manage.py seed            # يضيف البيانات التجريبية
    python manage.py seed --clear    # يحذف البيانات التجريبية وحدها
    python manage.py seed --force    # يتجاوز منع التشغيل حين DEBUG = False (للإضافة فقط)

--clear يحذف، فيُرفض دائمًا إن كانت DEBUG = False أو كانت القاعدة ocean_wood (قاعدة العمل)، و--force لا يتجاوز ذلك.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import ProtectedError

from core.seeders import DatabaseSeeder, clear_seed_data


PROTECTED_DATABASES = {'ocean_wood'}


class Command(BaseCommand):
    help = 'يضيف سطرين من البيانات التجريبية في كل جدول (آمن للتكرار)، أو يحذفها بـ --clear.'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true',
                            help='احذف البيانات التجريبية وحدها، ولا تمسّ أي سجل آخر.')
        parser.add_argument('--force', action='store_true',
                            help='شغّل الأمر حتى لو كانت DEBUG = False (خطر على قاعدة الإنتاج).')

    def handle(self, *args, **options):
        if not settings.DEBUG and not options['force']:
            raise CommandError(
                'رُفض التشغيل: DEBUG = False، أي أن هذه قد تكون قاعدة الإنتاج. '
                'البيانات التجريبية لبيئة التطوير فقط. إن كنت متأكدًا فأعد التشغيل مع --force.')

        if options['clear']:
            if not settings.DEBUG:
                raise CommandError('رُفض الحذف: DEBUG = False. --clear لبيئة التطوير فقط، و--force لا يتجاوز ذلك.')
            if connection.settings_dict['NAME'] in PROTECTED_DATABASES:
                raise CommandError(f'رُفض الحذف: القاعدة "{connection.settings_dict["NAME"]}" قاعدة العمل. '
                                   '--clear يعمل على قواعد التطوير والاختبار فقط.')
            try:
                with transaction.atomic():
                    deleted = clear_seed_data()
            except ProtectedError as exc:
                blockers = ', '.join(sorted({f'{type(o)._meta.verbose_name} #{o.pk}'
                                             for o in exc.protected_objects}))
                raise CommandError(
                    f'لم يُحذف شيء: سجلات حقيقية تشير إلى البيانات التجريبية ({blockers}). '
                    'ألغِ ارتباطها أو احذفها يدويًا أولًا.') from exc
            for label, count in deleted:
                self.stdout.write(f'  {label}: {count}')
            self.stdout.write(self.style.SUCCESS('تم حذف البيانات التجريبية.'))
            return

        with transaction.atomic():
            DatabaseSeeder().run(log=self.stdout.write)
        self.stdout.write(self.style.SUCCESS('تمت إضافة البيانات التجريبية.'))
