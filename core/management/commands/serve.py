"""تشغيل النظام بخادم الإنتاج waitress على المنفذ المكتوب في .env (PORT، الافتراضي 8080).

    venv\\Scripts\\python.exe manage.py serve

هو الأمر الذي تشغّله المهمة المجدولة "OceanWood Server" (README.md). المنفذ من الإعدادات، لا من سطر الأمر،
فتغييره يكون في .env وحده ثم إعادة تشغيل المهمة. --port للتجربة اليدوية فقط.
لا تستخدم runserver على جهاز التشغيل: هو للتطوير فقط."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'تشغيل النظام بخادم waitress على المنفذ PORT من ملف .env (الافتراضي 8080).'

    def add_arguments(self, parser):
        parser.add_argument('--host', default='0.0.0.0',
                            help='العنوان الذي يستمع عليه الخادم. 0.0.0.0 = كل أجهزة الشبكة (الافتراضي).')
        parser.add_argument('--port', type=int, default=None,
                            help='منفذ مؤقت للتجربة بدل PORT في .env.')

    def handle(self, *args, host, port, **options):
        from waitress import serve

        from config.wsgi import application

        port = port or settings.PORT
        if not 1 <= port <= 65535:
            raise CommandError(f'المنفذ {port} غير صالح: اكتب رقمًا بين 1 و 65535.')
        self.stdout.write(f'عبر المحيط للأخشاب: الخادم يعمل على http://{host}:{port}/ '
                          f'({settings.SERVER_THREADS} طلبات متزامنة). للإيقاف: Ctrl+C.')
        self.stdout.flush()   # تظهر فورًا حتى لو وُجِّه الناتج إلى ملف (المهمة المجدولة)
        try:
            serve(application, listen=f'{host}:{port}', threads=settings.SERVER_THREADS)
        except OSError as error:
            # أشهرها: المنفذ مشغول ببرنامج آخر (WinError 10048 / Address already in use)
            raise CommandError(
                f'تعذّر تشغيل الخادم على المنفذ {port}: {error}. إن كان برنامج آخر يستعمل هذا المنفذ '
                'فاختر منفذًا آخر في ملف .env (مثل PORT=8081) ثم شغّل الأمر من جديد.') from error
