"""منفذ الخادم من .env (PORT، الافتراضي 8080) وأمر manage.py serve الذي تشغّله المهمة المجدولة.
المنفذ 8000 قد يكون لبرنامج آخر على نفس الجهاز، فالمنفذ إعداد لا رقم مكتوب في الأوامر."""
import json
from io import StringIO
from unittest import mock

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, override_settings

from config.env import env_port

from .tests_settings import run_django

PRINT_PORT = ('import json, django; django.setup(); from django.conf import settings as s; '
              'print(json.dumps(s.PORT))')


class EnvPortTests(SimpleTestCase):
    def test_missing_or_empty_uses_default(self):
        for environ in ({}, {'PORT': ''}, {'PORT': '  '}):
            self.assertEqual(env_port('PORT', 8080, environ=environ), 8080)

    def test_valid_port(self):
        self.assertEqual(env_port('PORT', 8080, environ={'PORT': ' 8081 '}), 8081)
        self.assertEqual(env_port('PORT', 8080, environ={'PORT': '65535'}), 65535)

    def test_invalid_port_stops_with_clear_message(self):
        for value in ('abc', '0', '70000', '80.5', '-1', '8080x'):
            with self.subTest(value=value), self.assertRaisesMessage(ImproperlyConfigured, 'PORT'):
                env_port('PORT', 8080, environ={'PORT': value})


class PortSettingTests(SimpleTestCase):
    def port_with(self, value):
        return run_django(['-c', PRINT_PORT], PORT=value)

    def test_default_is_8080(self):
        result = self.port_with('')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout.strip().splitlines()[-1]), 8080)

    def test_port_from_env(self):
        result = self.port_with('9090')
        self.assertEqual(json.loads(result.stdout.strip().splitlines()[-1]), 9090)

    def test_bad_port_stops_startup(self):
        result = self.port_with('abc')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('PORT', result.stderr)


@mock.patch('waitress.serve')
class ServeCommandTests(SimpleTestCase):
    @override_settings(PORT=8080, SERVER_THREADS=8)
    def test_uses_port_from_settings(self, serve):
        out = StringIO()
        call_command('serve', stdout=out)
        (application,), kwargs = serve.call_args
        self.assertEqual(kwargs, {'listen': '0.0.0.0:8080', 'threads': 8})
        self.assertTrue(callable(application))
        self.assertIn('8080', out.getvalue())

    @override_settings(PORT=8085)
    def test_port_option_overrides_for_a_manual_try(self, serve):
        call_command('serve', '--port', '9001', '--host', '127.0.0.1', stdout=StringIO())
        self.assertEqual(serve.call_args.kwargs['listen'], '127.0.0.1:9001')
        call_command('serve', stdout=StringIO())
        self.assertEqual(serve.call_args.kwargs['listen'], '0.0.0.0:8085')

    def test_busy_port_gives_arabic_hint(self, serve):
        serve.side_effect = OSError(10048, 'Only one usage of each socket address is normally permitted')
        with self.assertRaisesMessage(CommandError, 'اختر منفذًا آخر في ملف .env'):
            call_command('serve', stdout=StringIO())

    def test_invalid_port_option(self, serve):
        with self.assertRaises(CommandError):
            call_command('serve', '--port', '70000', stdout=StringIO())
        serve.assert_not_called()


class PortDocumentedTests(SimpleTestCase):
    def read(self, name):
        return (settings.BASE_DIR / name).read_text(encoding='utf-8')

    def test_env_example_has_port(self):
        self.assertIn('PORT=8080', self.read('.env.example'))

    def test_docs_use_serve_command_not_a_fixed_port(self):
        for name in ('README.md', 'docs/GO_LIVE.md'):
            with self.subTest(doc=name):
                text = self.read(name)
                self.assertIn('manage.py serve', text)
                self.assertIn('PORT', text)
                self.assertNotIn('0.0.0.0:8000', text)
                self.assertNotIn('LocalPort 8000', text)
