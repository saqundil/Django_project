"""جاهزية التشغيل (C5 في تقرير الفحص): صفحات الأخطاء، والسجلات، والملفات الثابتة، والمتطلبات، وسكربت النسخ الاحتياطي."""
import logging.handlers
import re
import shutil
import subprocess

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import path, reverse
from django.views.defaults import server_error

BASE = settings.BASE_DIR


def broken_view(request):
    raise RuntimeError('عطل تجريبي للاختبار')


urlpatterns = [
    path('boom/', broken_view),
    path('ok/', lambda request: HttpResponse('ok')),
]


class ErrorPagesTests(TestCase):
    def test_404_page_is_arabic_and_rtl(self):
        response = self.client.get('/no-such-page/')
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, 'الصفحة غير موجودة', status_code=404)
        self.assertContains(response, 'dir="rtl"', status_code=404)
        self.assertNotContains(response, 'Traceback', status_code=404)

    def test_403_page_is_arabic(self):
        user = get_user_model().objects.create_user('noperm', password='x', is_staff=True)
        self.client.force_login(user)
        response = self.client.get(reverse('sales:new'))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'لا تملك صلاحية', status_code=403)

    def test_500_page_renders_without_context(self):
        """Django يعرض 500.html بلا context ولا قاعدة بيانات؛ القالب يجب أن يعمل كذلك."""
        response = server_error(RequestFactory().get('/'))
        self.assertEqual(response.status_code, 500)
        content = response.content.decode()
        self.assertIn('حدث خطأ غير متوقع', content)
        self.assertIn('dir="rtl"', content)

    @override_settings(ROOT_URLCONF=__name__)
    def test_unhandled_error_shows_500_page_and_is_logged(self):
        self.client.raise_request_exception = False
        with self.assertLogs('django.request', 'ERROR') as logs:
            response = self.client.get('/boom/')
        self.assertEqual(response.status_code, 500)
        self.assertContains(response, 'حدث خطأ غير متوقع', status_code=500)
        self.assertNotContains(response, 'عطل تجريبي', status_code=500)   # التفاصيل في السجل لا في الصفحة
        self.assertIn('عطل تجريبي للاختبار', '\n'.join(logs.output))


class LoggingConfigTests(SimpleTestCase):
    def test_file_handler_rotates_daily_and_keeps_60_days(self):
        handler = settings.LOGGING['handlers']['file']
        self.assertEqual(handler['class'], 'logging.handlers.TimedRotatingFileHandler')
        self.assertEqual(handler['when'], 'midnight')
        self.assertEqual(handler['backupCount'], 60)
        self.assertEqual(handler['encoding'], 'utf-8')
        self.assertTrue(str(handler['filename']).endswith('ocean_wood.log'))

    def test_file_handler_is_active_on_django_loggers(self):
        handlers = [h for h in logging.getLogger('django.request').handlers
                    if isinstance(h, logging.handlers.TimedRotatingFileHandler)]
        self.assertEqual(len(handlers), 1)

    def test_only_errors_from_requests_not_403_404(self):
        self.assertEqual(settings.LOGGING['loggers']['django.request']['level'], 'ERROR')
        self.assertEqual(settings.LOGGING['loggers']['django.security']['level'], 'WARNING')


class StaticFilesTests(SimpleTestCase):
    def test_static_root_and_whitenoise(self):
        self.assertEqual(settings.STATIC_ROOT, BASE / 'staticfiles')
        middleware = settings.MIDDLEWARE
        self.assertEqual(middleware.index('whitenoise.middleware.WhiteNoiseMiddleware'),
                         middleware.index('django.middleware.security.SecurityMiddleware') + 1)

    def test_gitignore_has_runtime_folders(self):
        lines = (BASE / '.gitignore').read_text(encoding='utf-8').splitlines()
        for folder in ('staticfiles/', 'logs/', 'backups/', '.env'):
            self.assertIn(folder, lines)


class RequirementsTests(SimpleTestCase):
    @staticmethod
    def packages(filename):
        names = {}
        for line in (BASE / filename).read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith(('#', '-r')):
                continue
            name, sep, version = line.partition('==')
            names[name.lower()] = (sep, version)
        return names

    def test_runtime_requirements_are_pinned_and_have_server(self):
        packages = self.packages('requirements.txt')
        for name, (sep, version) in packages.items():
            self.assertEqual(sep, '==', f'{name} بلا إصدار محدد')
            self.assertTrue(version, name)
        self.assertIn('waitress', packages)
        self.assertIn('whitenoise', packages)
        self.assertIn('django', packages)

    def test_test_tools_only_in_dev_requirements(self):
        runtime = self.packages('requirements.txt')
        dev = self.packages('requirements-dev.txt')
        for tool in ('playwright', 'greenlet'):
            self.assertNotIn(tool, runtime)
            self.assertIn(tool, dev)
        self.assertIn('-r requirements.txt', (BASE / 'requirements-dev.txt').read_text(encoding='utf-8'))


class BackupScriptTests(SimpleTestCase):
    script = BASE / 'scripts' / 'backup.ps1'

    def test_script_rules(self):
        raw = self.script.read_bytes()
        # PowerShell 5.1 يقرأ الملف بلا BOM كـ ANSI فتتشوّه الرسائل العربية
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'), 'السكربت يجب أن يُحفظ UTF-8 مع BOM')
        text = raw.decode('utf-8-sig')
        self.assertNotIn('%date%', text.lower())
        self.assertIn('Get-Date -Format', text)
        self.assertIn('PGPASSFILE', text)
        self.assertIn('pgpass.conf', text)
        self.assertRegex(text, r'\[int\]\$KeepDays = 30')
        self.assertIn('--no-password', text)
        self.assertNotRegex(text, re.compile(r'DB_PASSWORD|PGPASSWORD', re.I))

    def test_script_parses_in_windows_powershell(self):
        powershell = shutil.which('powershell')
        if powershell is None:
            self.skipTest('Windows PowerShell غير موجود على هذا الجهاز')
        command = ('$errors = $null; [System.Management.Automation.Language.Parser]::ParseFile('
                   f"'{self.script}', [ref]$null, [ref]$errors) | Out-Null; $errors.Count")
        result = subprocess.run([powershell, '-NoProfile', '-Command', command], capture_output=True, text=True,
                                timeout=60, check=False)
        self.assertEqual(result.stdout.strip(), '0', result.stdout + result.stderr)

    def test_readme_documents_schedule_and_restore(self):
        readme = (BASE / 'README.md').read_text(encoding='utf-8')
        # الخادم waitress يُشغَّل بـ manage.py serve (المنفذ من PORT في .env، core/tests/test_serve.py)
        for text in ('pgpass.conf', 'Register-ScheduledTask', 'pg_restore', 'manage.py serve', 'collectstatic'):
            self.assertIn(text, readme)


class RepoHygieneTests(SimpleTestCase):
    """M5 و L2 في تقرير الفحص: لا قواعد بيانات أو سكربتات مراجعة محلية في git، ولا أخطاء ruff،
    ولا مرجع لإعدادات الشركة القديمة (COMPANY_INFO) بعد نقلها إلى CompanySettings."""

    def tracked_files(self):
        git = shutil.which('git')
        if git is None:
            self.skipTest('git غير مثبت')
        result = subprocess.run([git, 'ls-files'], cwd=BASE, capture_output=True, text=True, check=True)
        return result.stdout.splitlines()

    def test_no_local_databases_or_review_scripts_in_git(self):
        tracked = self.tracked_files()
        bad = [f for f in tracked if f.endswith(('.sqlite3', '.sqlite3-journal')) or f in ('review_seed.py', '.env')]
        self.assertEqual(bad, [])

    def test_gitignore_covers_them(self):
        ignore = (BASE / '.gitignore').read_text(encoding='utf-8').splitlines()
        for pattern in ('*.sqlite3', 'review_seed.py', '.env', 'logs/', 'staticfiles/'):
            self.assertIn(pattern, ignore)

    def test_no_company_info_left(self):
        for rel in ('config/settings.py', 'sales/views.py', 'docs/request-flow/build_flow.py'):
            self.assertNotIn('COMPANY_INFO', (BASE / rel).read_text(encoding='utf-8'), rel)

    def test_ruff_finds_no_errors(self):
        import importlib.util
        if importlib.util.find_spec('ruff') is None:
            self.skipTest('ruff غير مثبت (requirements-dev.txt)')
        import sys
        result = subprocess.run([sys.executable, '-m', 'ruff', 'check', '.', '--no-cache'], cwd=BASE,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
