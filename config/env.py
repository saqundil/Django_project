"""قراءة متغيرات البيئة (.env) للإعدادات. دوال صغيرة منفصلة عن settings.py حتى تُختبر (core/tests/test_settings.py)."""
import os

from django.core.exceptions import ImproperlyConfigured

TRUE_VALUES = {'1', 'true', 'yes', 'on'}


def env_bool(name, default=False, environ=None):
    """'1' أو 'true' أو 'yes' أو 'on' (بأي حالة أحرف) = True، وأي قيمة أخرى = False. المتغير غير الموجود = default."""
    environ = os.environ if environ is None else environ
    value = environ.get(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in TRUE_VALUES


def env_list(name, environ=None):
    """قائمة مفصولة بفواصل: 'a, b,,c ' → ['a', 'b', 'c']. القيم الفارغة تُتجاهل."""
    environ = os.environ if environ is None else environ
    return [part.strip() for part in environ.get(name, '').split(',') if part.strip()]


def env_required(name, environ=None):
    """قيمة إلزامية: إن غابت أو كانت فارغة يتوقف التشغيل برسالة تشرح ماذا يُضاف إلى .env."""
    environ = os.environ if environ is None else environ
    value = (environ.get(name) or '').strip()
    if not value:
        raise ImproperlyConfigured(
            f'المتغير {name} غير موجود في ملف .env (بجانب manage.py). انظر .env.example وREADME.md.')
    return value


def env_port(name, default, environ=None):
    """رقم منفذ بين 1 و 65535. غائب أو فارغ = default. قيمة غير صالحة توقف التشغيل برسالة واضحة،
    بدل أن يعمل الخادم على منفذ غير الذي قصدته."""
    environ = os.environ if environ is None else environ
    value = (environ.get(name) or '').strip()
    if not value:
        return default
    if not value.isdigit() or not 1 <= int(value) <= 65535:
        raise ImproperlyConfigured(
            f'قيمة {name} في ملف .env غير صالحة ("{value}"): اكتب رقم منفذ بين 1 و 65535، مثل {name}=8080.')
    return int(value)
