"""يولّد جرد النظام من الكود: التطبيقات، والروابط (الشاشات ونقاط JSON) وشروط الوصول، وأوامر manage.py،
وأسماء متغيرات البيئة التي يقرؤها الكود (الأسماء فقط، بلا قيم). بلا اتصال بقاعدة البيانات.

    venv\\Scripts\\python.exe scripts\\document_system.py          # يكتب docs/system/generated/
    venv\\Scripts\\python.exe scripts\\document_system.py --check  # يفشل (رمز 1) إن اختلف المخزّن عن الكود

شروط الوصول تُستخرج من الـ decorators نفسها (closures): login_required و staff_member_required و
permission_required و require_GET/POST و admin_view، وصلاحيات ModelAdmin حسب نوع الصفحة. ما لا يمكن
استخراجه آليًا يُكتب "يُفحص داخل الـ view".
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docs_common import PROJECT_APPS, ROOT, md_escape, offline_django, rel, write_outputs  # noqa: E402

OUT_DIR = ROOT / 'docs' / 'system' / 'generated'
ENV_PATTERNS = [
    re.compile(r"os\.environ\[\s*'([A-Z0-9_]+)'\s*\]"),
    re.compile(r"os\.environ\.get\(\s*'([A-Z0-9_]+)'"),
    re.compile(r"os\.getenv\(\s*'([A-Z0-9_]+)'"),
    re.compile(r"env_(?:bool|list|required|port)\(\s*'([A-Z0-9_]+)'"),
]
PS_ENV_PATTERN = re.compile(r"\$env:([A-Za-z0-9_]+)|'(DB_[A-Z]+)'")
SCAN_DIRS = ('config', 'core', 'catalog', 'inventory', 'sales', 'scripts')

ADMIN_URL_ACTIONS = {
    'changelist': 'عرض أو تعديل (view/change)',
    'add': 'إضافة (add)',
    'change': 'عرض أو تعديل (view/change)',
    'delete': 'حذف (delete)',
    'history': 'عرض أو تعديل (view/change)',
    'cancel': 'إلغاء (cancel_<model>)',
}


# ---------------------------------------------------------------- تحليل الـ decorators

def _cells(func):
    code = getattr(func, '__code__', None)
    closure = getattr(func, '__closure__', None) or ()
    if code is None:
        return {}
    out = {}
    for name, cell in zip(code.co_freevars, closure):
        try:
            out[name] = cell.cell_contents
        except ValueError:
            continue
    return out


def analyze(func, seen=None, found=None):
    """يمشي في سلسلة الـ decorators ويجمع: الصلاحيات، والشروط، والطرق المسموحة، والـ view الأصلي."""
    seen = seen if seen is not None else set()
    found = found if found is not None else {'perms': [], 'checks': [], 'methods': None, 'model_admin': None,
                                              'target': None}
    if func is None or id(func) in seen:
        return found
    seen.add(id(func))
    qualname = getattr(func, '__qualname__', '')
    if qualname.startswith('AdminSite.admin_view'):
        found['checks'].append('admin_view: موظف نشط (is_active + is_staff)')
    bound_self = getattr(func, '__self__', None)
    if bound_self is not None and type(bound_self).__name__ != 'module':
        from django.contrib.admin import ModelAdmin
        from django.contrib.admin.sites import AdminSite
        if isinstance(bound_self, ModelAdmin):
            found['model_admin'] = bound_self
        elif isinstance(bound_self, AdminSite):
            found['site_view'] = func.__name__
    cells = _cells(func)
    from django.contrib.admin.sites import AdminSite as _Site
    if isinstance(cells.get('self'), _Site) and 'view' in cells:
        # AdminSite.get_urls / ModelAdmin.get_urls: wrap() يستدعي admin_view عند كل طلب
        found['checks'].append('admin_view: موظف نشط (is_active + is_staff)')
    if 'view' in cells and getattr(cells.get('self'), 'admin_site', None) is not None:
        found['checks'].append('admin_view: موظف نشط (is_active + is_staff)')
    for name, value in cells.items():
        if name in ('perm', 'perms'):
            perms = [value] if isinstance(value, str) else list(value)
            found['perms'] += [p for p in perms if p not in found['perms']]
        elif name == 'request_method_list':
            found['methods'] = list(value)
        elif name == 'test_func':
            test_name = getattr(value, '__qualname__', '')
            if 'staff_member_required' in test_name:
                found['checks'].append('staff_member_required: موظف نشط')
            elif 'login_required' in test_name:
                found['checks'].append('login_required: مسجّل دخول')
            elif 'permission_required' in test_name:
                analyze(value, seen, found)
        elif callable(value) and name in ('view_func', 'view', 'func', 'wrapped', 'f', 'test_func', 'check_perms'):
            analyze(value, seen, found)
    wrapped = getattr(func, '__wrapped__', None)
    if wrapped is not None:
        analyze(wrapped, seen, found)
    if found['target'] is None or getattr(func, '__wrapped__', None) is None:
        found['target'] = func
    return found


def view_name(func):
    inner = func
    while getattr(inner, '__wrapped__', None) is not None:
        inner = inner.__wrapped__
    view_class = getattr(func, 'view_class', None)
    if view_class is not None:
        return f'{view_class.__module__}.{view_class.__qualname__}'
    owner = getattr(inner, '__self__', None)
    if owner is not None and type(owner).__name__ != 'module':
        return f'{type(owner).__module__}.{type(owner).__qualname__}.{inner.__name__}'
    return f'{getattr(inner, "__module__", "?")}.{getattr(inner, "__qualname__", repr(inner))}'


def _cells_model_admin(func):
    """ModelAdmin.get_urls يغلّف كل صفحة في wrap() → wrapper يحمل view = طريقة مرتبطة بالـ ModelAdmin."""
    found = analyze(func)
    return found['model_admin'], found


def walk_urls(resolver, prefix='', namespace=''):
    from django.urls import URLPattern, URLResolver
    for entry in resolver.url_patterns:
        pattern = prefix + str(entry.pattern)
        if isinstance(entry, URLResolver):
            ns = entry.namespace
            full_ns = f'{namespace}:{ns}' if namespace and ns else (ns or namespace)
            yield from walk_urls(entry, pattern, full_ns)
        elif isinstance(entry, URLPattern):
            name = f'{namespace}:{entry.name}' if namespace and entry.name else (entry.name or '')
            yield pattern, name, entry.callback


def describe_access(pattern, name, callback):
    model_admin, found = _cells_model_admin(callback)
    checks = list(dict.fromkeys(found['checks']))
    perm_text = ', '.join(f'`{p}`' for p in found['perms'])
    if model_admin is not None:
        opts = model_admin.model._meta
        action = (name.rsplit('_', 1)[-1] if name else '')
        action_text = ADMIN_URL_ACTIONS.get(action, 'يُفحص داخل الـ ModelAdmin')
        perm_text = f'ModelAdmin `{opts.app_label}.{opts.model_name}`: {action_text}'
        overrides = [m for m in ('has_add_permission', 'has_change_permission', 'has_delete_permission',
                                 'has_view_permission')
                     if any(m in vars(k) for k in type(model_admin).__mro__
                            if k.__module__.split('.')[0] in PROJECT_APPS)]
        if overrides:
            perm_text += ' (قواعد إضافية في: ' + ', '.join(overrides) + ')'
    elif found.get('site_view'):
        if found['site_view'] in ('login', 'logout', 'password_change', 'password_change_done'):
            perm_text = 'صفحة AdminSite (الدخول/الخروج/كلمة المرور)'
        else:
            perm_text = 'AdminSite: موظف نشط، وما يعرضه حسب صلاحيات المستخدم'
    methods = ', '.join(found['methods']) if found['methods'] else 'كل الطرق'
    if not checks and not perm_text:
        perm_text = 'لا decorator وصول: يُفحص داخل الـ view أو صفحة عامة'
    return {
        'path': '/' + pattern.replace('^', '').replace('\\Z', '').replace('$', ''),
        'name': name,
        'view': view_name(found['model_admin'] and callback or callback) if model_admin is None
        else f'{type(model_admin).__module__}.{type(model_admin).__qualname__}',
        'checks': checks,
        'permission': perm_text,
        'methods': methods,
        'group': 'admin-model' if model_admin is not None else (
            'project' if view_name(callback).split('.')[0] in PROJECT_APPS or view_name(callback).startswith('config')
            else 'framework'),
    }


# ---------------------------------------------------------------- أوامر manage.py ومتغيرات البيئة

def collect_commands():
    from django.core.management import get_commands, load_command_class
    rows = []
    for command, app in sorted(get_commands().items()):
        if app not in PROJECT_APPS:
            continue
        cls = load_command_class(app, command)
        module = sys.modules[type(cls).__module__]
        options = []
        parser = cls.create_parser('manage.py', command)
        for action in parser._actions:
            if any(o.startswith('--') for o in action.option_strings):
                long = [o for o in action.option_strings if o.startswith('--')][0]
                if long in {'--version', '--verbosity', '--settings', '--pythonpath', '--traceback', '--no-color',
                            '--force-color', '--skip-checks', '--help'}:
                    continue
                options.append(long)
        rows.append({'command': command, 'app': app, 'file': rel(module.__file__), 'help': str(cls.help),
                     'options': options})
    third_party = sorted({app for app in get_commands().values() if app not in PROJECT_APPS})
    return rows, third_party


def collect_env_names():
    names = {}
    for folder in SCAN_DIRS:
        for path in sorted((ROOT / folder).rglob('*.py')):
            if '__pycache__' in path.parts or '/tests/' in path.as_posix() or path.name.startswith('_docs_common'):
                continue
            if path.parent.name == 'scripts' and path.name.startswith('document_'):
                continue
            for lineno, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                for pattern in ENV_PATTERNS:
                    for name in pattern.findall(line):
                        names.setdefault(name, []).append(f'{rel(path)}:{lineno}')
        for path in sorted((ROOT / folder).rglob('*.ps1')):
            for lineno, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
                for match in PS_ENV_PATTERN.findall(line):
                    name = match[0] or match[1]
                    if name.upper() in ('APPDATA',) or name.startswith('DB_'):
                        names.setdefault(name, []).append(f'{rel(path)}:{lineno}')
    return {name: sorted(set(places)) for name, places in sorted(names.items())}


def collect_apps():
    from django.apps import apps
    rows = []
    for config in apps.get_app_configs():
        path = Path(config.path)
        own = config.label in PROJECT_APPS
        entry = {'label': config.label, 'name': config.name, 'verbose_name': str(config.verbose_name),
                 'path': rel(path) or config.name, 'project': own,
                 'models': len([m for m in config.get_models() if not m._meta.proxy])}
        if own:
            entry['files'] = sorted(p.relative_to(path).as_posix() for p in path.glob('*.py'))
            entry['templates'] = len(list(path.glob('templates/**/*.html')))
            entry['static'] = len([p for p in path.glob('static/**/*') if p.is_file()])
            entry['tests'] = sum(len(re.findall(r'^\s+def test_', p.read_text(encoding='utf-8'), re.M))
                                 for p in path.glob('tests/test_*.py'))
            entry['test_files'] = len(list(path.glob('tests/test_*.py')))
            entry['migrations'] = len([p for p in path.glob('migrations/0*.py')])
        rows.append(entry)
    return rows


# ---------------------------------------------------------------- العرض

def render(apps_rows, urls, commands, third_party, env_names):
    project_urls = [u for u in urls if u['group'] == 'project']
    admin_urls = [u for u in urls if u['group'] == 'admin-model']
    framework_urls = [u for u in urls if u['group'] == 'framework']
    files = {}
    lines = ['# جرد النظام المولَّد', '',
             '> مولَّد بـ `scripts/document_system.py` (تحقق: `--check`). من الكود وحده؛ شروط الوصول مستخرجة من الـ decorators.', '',
             '| البند | العدد |', '|---|---|',
             f'| التطبيقات المثبتة (منها تطبيقات المشروع) | {len(apps_rows)} ({sum(a["project"] for a in apps_rows)}) |',
             f'| كل الروابط (URL patterns) | {len(urls)} |',
             f'| روابط المشروع المخصّصة (شاشات و JSON) | {len(project_urls)} |',
             f'| روابط صفحات النماذج في لوحة الإدارة | {len(admin_urls)} |',
             f'| روابط لوحة الإدارة العامة (دخول، خروج، فهرس...) | {len(framework_urls)} |',
             f'| أوامر manage.py الخاصة بالمشروع | {len(commands)} |',
             f'| أسماء متغيرات البيئة | {len(env_names)} |', '',
             '- [apps.md](apps.md) · [urls.md](urls.md) · [commands.md](commands.md) · [environment.md](environment.md) · [system.json](system.json)', '']
    files['README.md'] = '\n'.join(lines)

    lines = ['# التطبيقات', '', '| label | الاسم المعروض | المسار | جداول | migrations | قوالب | ملفات static | ملفات/دوال اختبار |',
             '|---|---|---|---|---|---|---|---|']
    for a in apps_rows:
        if a['project']:
            lines.append(f'| `{a["label"]}` | {a["verbose_name"]} | `{a["path"]}/` | {a["models"]} | {a["migrations"]} | '
                         f'{a["templates"]} | {a["static"]} | {a["test_files"]} / {a["tests"]} |')
        else:
            lines.append(f'| `{a["label"]}` | {a["verbose_name"]} | `{a["name"]}` (مكتبة) | {a["models"]} | — | — | — | — |')
    lines += ['', '## ملفات Python في كل تطبيق من المشروع', '']
    for a in apps_rows:
        if a['project']:
            lines.append(f'- `{a["label"]}`: ' + ', '.join(f'`{f}`' for f in a['files']))
    files['apps.md'] = '\n'.join(lines) + '\n'

    def table(rows):
        out = ['| المسار | الاسم | الـ view | الطرق | الدخول | الصلاحية |', '|---|---|---|---|---|---|']
        for u in rows:
            out.append(f'| `{md_escape(u["path"])}` | `{u["name"]}` | `{u["view"]}` | {u["methods"]} | '
                       f'{md_escape("؛ ".join(u["checks"]) or "—")} | {md_escape(u["permission"])} |')
        return out
    lines = ['# الروابط والشاشات ونقاط JSON', '',
             '> شروط الوصول من الـ decorators. صلاحيات ModelAdmin حسب نوع الصفحة، وقد تضيّقها دوال has_*_permission',
             '> المذكورة. قيد الفرع لدور "مشاهد المخزن" وإخفاء الأسعار عنه يُطبَّق داخل الـ ModelAdmin والـ view (core/permissions.py).', '',
             '## روابط المشروع المخصّصة', ''] + table(project_urls)
    lines += ['', '## لوحة الإدارة: الصفحات العامة', ''] + table(framework_urls)
    lines += ['', '## لوحة الإدارة: صفحات النماذج', ''] + table(admin_urls)
    files['urls.md'] = '\n'.join(lines) + '\n'

    lines = ['# أوامر manage.py الخاصة بالمشروع', '', '| الأمر | التطبيق | الملف | الخيارات | الوصف (help) |', '|---|---|---|---|---|']
    for c in commands:
        lines.append(f'| `{c["command"]}` | `{c["app"]}` | `{c["file"]}` | {", ".join(f"`{o}`" for o in c["options"]) or "—"} | '
                     f'{md_escape(c["help"])} |')
    lines += ['', 'أوامر من مكتبات أخرى متاحة أيضًا (django، axes، unfold، whitenoise...): ' + ', '.join(f'`{a}`' for a in third_party), '']
    files['commands.md'] = '\n'.join(lines)

    lines = ['# أسماء متغيرات البيئة التي يقرؤها الكود', '',
             '> الأسماء فقط. القيم في ملف `.env` على كل جهاز، وهو خارج git ولا يُنسخ إلى أي توثيق.', '',
             '| المتغير | أين يُقرأ |', '|---|---|']
    for name, places in env_names.items():
        lines.append(f'| `{name}` | {", ".join(f"`{p}`" for p in places)} |')
    files['environment.md'] = '\n'.join(lines) + '\n'

    files['system.json'] = json.dumps({
        'generator': 'scripts/document_system.py', 'apps': apps_rows,
        'urls': urls, 'commands': commands, 'third_party_command_apps': third_party,
        'environment_variables': env_names,
    }, ensure_ascii=False, indent=1) + '\n'
    return files


def build():
    offline_django()
    from django.urls import get_resolver
    urls = [describe_access(p, n, cb) for p, n, cb in walk_urls(get_resolver())]
    commands, third_party = collect_commands()
    return render(collect_apps(), urls, commands, third_party, collect_env_names())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true', help='قارن بالمخزّن وافشل إن اختلف، بلا كتابة.')
    args = parser.parse_args()
    return write_outputs(build(), OUT_DIR, args.check)


if __name__ == '__main__':
    sys.exit(main())
