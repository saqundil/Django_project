"""أدوات مشتركة لسكربتات التوثيق (scripts/document_*.py). للقراءة فقط: لا اتصال بقاعدة البيانات ولا تعديل.

offline_django() يحمّل إعدادات Django بقيم وهمية لمتغيرات البيئة قبل أن يقرأ settings.py ملف .env،
فلا تُقرأ أي قيمة سرية ولا يُفتح اتصال بـ PostgreSQL (django.setup() لا يتصل بالقاعدة).
"""
import difflib
import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECT_APPS = ('core', 'catalog', 'inventory', 'sales')

# python-dotenv لا يكتب فوق متغير موجود، فهذه القيم تمنع قراءة القيم الحقيقية من .env
OFFLINE_ENV = {
    'SECRET_KEY': 'offline-documentation-only',
    'DB_NAME': 'offline_docs', 'DB_USER': 'offline_docs', 'DB_PASSWORD': 'offline_docs',
    'DB_HOST': 'offline.invalid', 'DB_PORT': '5432',
    'DEBUG': '0', 'ALLOWED_HOSTS': 'localhost', 'USE_HTTPS': '0', 'PORT': '8080',
}


def offline_django():
    for name, value in OFFLINE_ENV.items():
        os.environ[name] = value
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import django
    django.setup()


def rel(path):
    """مسار نسبي من جذر المشروع بشرطات أمامية، أو None إن كان خارج المشروع."""
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


def fingerprint(paths):
    """SHA-256 لمحتوى الملفات (مرتبة بمسارها النسبي)، مع المسار نفسه."""
    digest = hashlib.sha256()
    for path in sorted(paths, key=lambda p: rel(p)):
        digest.update(rel(path).encode())
        digest.update(b'\0')
        digest.update(Path(path).read_bytes().replace(b'\r\n', b'\n'))
        digest.update(b'\0')
    return digest.hexdigest()


def md_escape(text):
    return str(text).replace('|', '\\|').replace('\n', ' ')


def write_outputs(files, out_dir, check):
    """files: {مسار نسبي داخل out_dir: نص}. check=True: يكتب في مجلد مؤقت ويقارن بالمخزّن، ويرجع رمز الخروج."""
    out_dir = Path(out_dir)
    if not check:
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            target = out_dir / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding='utf-8', newline='\n')
        print(f'wrote {len(files)} files to {rel(out_dir)}')
        return 0
    tmp = Path(tempfile.mkdtemp(prefix='docs-check-'))
    try:
        failures = []
        for name, text in files.items():
            (tmp / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp / name).write_text(text, encoding='utf-8', newline='\n')
            stored = out_dir / name
            if not stored.exists():
                failures.append(f'missing: {rel(stored)}')
                continue
            old = stored.read_text(encoding='utf-8')
            if old != text:
                diff = list(difflib.unified_diff(old.splitlines(), text.splitlines(), lineterm='', n=0))[:12]
                failures.append(f'differs: {rel(stored)}\n    ' + '\n    '.join(diff))
        if out_dir.exists():
            extra = {p.relative_to(out_dir).as_posix() for p in out_dir.rglob('*') if p.is_file()} - set(files)
            failures += [f'unexpected file: {rel(out_dir / name)}' for name in sorted(extra)]
        if failures:
            print('CHECK FAILED (regenerate without --check):')
            print('\n'.join('  ' + f for f in failures))
            return 1
        print(f'check OK: {len(files)} files in {rel(out_dir)} are up to date')
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
