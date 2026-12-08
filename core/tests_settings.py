"""إعدادات التشغيل من .env (config/env.py و config/settings.py).

اختبارات الإعدادات الكاملة تشغّل Python منفصلًا بمتغيرات بيئة محددة، لأن settings.py يُقرأ مرة واحدة عند البدء.
متغيرات البيئة الممرَّرة تتقدّم على .env (load_dotenv لا يستبدل الموجود)، فالنتيجة لا تعتمد على .env هذا الجهاز.
"""
import json
import os
import subprocess
import sys

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import env_bool, env_list, env_required

PRINT_SETTINGS = (
    'import json, django; django.setup(); from django.conf import settings as s; '
    'print(json.dumps({k: getattr(s, k, None) for k in ('
    '"DEBUG", "ALLOWED_HOSTS", "USE_HTTPS", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE", '
    '"SECURE_SSL_REDIRECT", "SECURE_HSTS_SECONDS")}))'
)


def run_django(args, **env):
    full_env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'config.settings',
                'SECRET_KEY': 'k' * 20 + '-test-only-not-a-real-key-0123456789', **env}
    # اختبارات المتصفح (playwright) تضبطه داخل عملية الاختبار؛ لا يوجد في التشغيل الحقيقي، و check --deploy يرفضه
    full_env.pop('DJANGO_ALLOW_ASYNC_UNSAFE', None)
    return subprocess.run([sys.executable, *args], cwd=settings.BASE_DIR, env=full_env,
                          capture_output=True, text=True, encoding='utf-8', timeout=120, check=False)


class EnvHelpersTests(SimpleTestCase):
    def test_env_bool(self):
        for value in ('1', 'true', 'TRUE', ' yes ', 'on'):
            self.assertTrue(env_bool('X', environ={'X': value}), value)
        for value in ('0', 'false', 'no', 'off', 'كلام'):
            self.assertFalse(env_bool('X', environ={'X': value}), value)

    def test_env_bool_missing_or_empty_uses_default(self):
        self.assertFalse(env_bool('X', environ={}))
        self.assertTrue(env_bool('X', default=True, environ={}))
        self.assertTrue(env_bool('X', default=True, environ={'X': '  '}))

    def test_env_list_ignores_empty_values(self):
        self.assertEqual(env_list('H', environ={'H': ' 192.168.1.10, ,localhost,,'}), ['192.168.1.10', 'localhost'])
        self.assertEqual(env_list('H', environ={'H': ''}), [])
        self.assertEqual(env_list('H', environ={}), [])

    def test_env_required(self):
        self.assertEqual(env_required('K', environ={'K': ' abc '}), 'abc')
        for environ in ({}, {'K': ''}, {'K': '   '}):
            with self.assertRaisesMessage(ImproperlyConfigured, 'K'):
                env_required('K', environ=environ)


class SettingsFromEnvTests(SimpleTestCase):
    def settings_with(self, **env):
        result = run_django(['-c', PRINT_SETTINGS], **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout.strip().splitlines()[-1])

    def test_secret_key_not_in_code(self):
        source = (settings.BASE_DIR / 'config' / 'settings.py').read_text(encoding='utf-8')
        self.assertNotIn('django-insecure', source)
        self.assertFalse(settings.SECRET_KEY.startswith('django-insecure'))

    def test_missing_secret_key_stops_startup(self):
        result = run_django(['-c', PRINT_SETTINGS], SECRET_KEY='')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('SECRET_KEY', result.stderr)

    def test_production_defaults_http_lan(self):
        values = self.settings_with(DEBUG='0', ALLOWED_HOSTS='192.168.1.10, ,localhost', USE_HTTPS='0')
        self.assertEqual(values, {
            'DEBUG': False, 'ALLOWED_HOSTS': ['192.168.1.10', 'localhost'], 'USE_HTTPS': False,
            'SESSION_COOKIE_SECURE': False, 'CSRF_COOKIE_SECURE': False, 'SECURE_SSL_REDIRECT': False,
            'SECURE_HSTS_SECONDS': 0,
        })

    def test_debug_defaults_to_off(self):
        values = self.settings_with(DEBUG='', USE_HTTPS='')
        self.assertFalse(values['DEBUG'])
        self.assertFalse(values['USE_HTTPS'])

    def test_use_https_turns_on_secure_settings(self):
        values = self.settings_with(DEBUG='0', ALLOWED_HOSTS='example.local', USE_HTTPS='1')
        self.assertTrue(values['SESSION_COOKIE_SECURE'])
        self.assertTrue(values['CSRF_COOKIE_SECURE'])
        self.assertTrue(values['SECURE_SSL_REDIRECT'])
        self.assertGreater(values['SECURE_HSTS_SECONDS'], 0)

    def test_check_deploy_is_clean_on_http_lan(self):
        """check --deploy بلا أخطاء ولا تحذيرات بإعدادات الإنتاج على شبكة محلية عبر http."""
        result = run_django(['manage.py', 'check', '--deploy', '--fail-level', 'WARNING'],
                            DEBUG='0', ALLOWED_HOSTS='192.168.1.10', USE_HTTPS='0')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('no issues', result.stdout)
