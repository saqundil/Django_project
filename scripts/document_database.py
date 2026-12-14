"""يولّد قاموس البيانات وجرد الـ migrations من الكود، بلا اتصال بقاعدة البيانات.

    venv\\Scripts\\python.exe scripts\\document_database.py          # يكتب docs/database/generated/
    venv\\Scripts\\python.exe scripts\\document_database.py --check  # يفشل (رمز 1) إن اختلف المخزّن عن الكود

المخرجات في docs/database/generated/:
  <app>.md            جدول لكل نموذج: الأعمدة وأنواع PostgreSQL المستنتجة والمفاتيح والعلاقات والقيود والفهارس
  migrations.md       جرد تاريخي للـ migrations (مرتب بالاسم، ليس ترتيب التنفيذ ولا المخطط النهائي)
  schema.json         البيانات الوصفية كاملة، ومنها نص كل RunSQL
  relationships.csv   كل علاقة FK / OneToOne: الجدول والعمود والهدف و on_delete
الأنواع مستنتجة من field.db_type() لمحرك PostgreSQL في Django، لا من قاعدة حية.
"""
import argparse
import csv
import inspect
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _docs_common import PROJECT_APPS, ROOT, fingerprint, md_escape, offline_django, rel, write_outputs  # noqa: E402

OUT_DIR = ROOT / 'docs' / 'database' / 'generated'
SQL_OBJECT_RE = re.compile(
    r'CREATE\s+(?:OR\s+REPLACE\s+)?(FUNCTION|TRIGGER|VIEW|MATERIALIZED\s+VIEW|INDEX|SEQUENCE|EXTENSION)\s+'
    r'(?:IF\s+NOT\s+EXISTS\s+)?([\w."]+)', re.IGNORECASE)


def _callable_name(value):
    return f'{getattr(value, "__module__", "?")}.{getattr(value, "__qualname__", repr(value))}'


def _python_default(field):
    from django.db.models import NOT_PROVIDED
    if getattr(field, 'auto_now_add', False):
        return 'وقت الإنشاء (auto_now_add)'
    if getattr(field, 'auto_now', False):
        return 'وقت كل حفظ (auto_now)'
    if field.default is NOT_PROVIDED:
        return ''
    value = field.default
    if callable(value):
        return f'`{_callable_name(value)}()`'
    if hasattr(value, 'value') and hasattr(value, 'label'):   # عنصر TextChoices
        value = value.value
    return f'`{value!r}`'


def _db_default(field):
    from django.db.models import NOT_PROVIDED
    db_default = getattr(field, 'db_default', NOT_PROVIDED)
    return '' if db_default is NOT_PROVIDED else f'`{db_default!r}`'


def _on_delete(field):
    on_delete = getattr(field.remote_field, 'on_delete', None)
    return getattr(on_delete, '__name__', repr(on_delete)) if on_delete else ''


def _source(model):
    meta = model._meta
    if meta.auto_created:
        owner = meta.auto_created
        return _source(owner)
    try:
        path = rel(inspect.getsourcefile(model))
    except TypeError:
        path = None
    return path or model.__module__


def _docstring(model):
    doc = inspect.getdoc(model) or ''
    if not doc or doc.startswith(f'{model.__name__}('):   # docstring يولّده Django تلقائيًا
        return ''
    return ' '.join(doc.split())


def _choices(field):
    if not field.choices:
        return []
    return [{'value': value, 'label': str(label)} for value, label in field.flatchoices]


def _keys(field):
    keys = []
    if field.primary_key:
        keys.append('PK')
    elif field.unique:
        keys.append('UNIQUE')
    if field.is_relation:
        keys.append('FK')
    if field.db_index and not field.primary_key and not field.unique:
        keys.append('INDEX')
    return keys


def _condition_text(condition):
    return None if condition is None else str(condition)


def model_info(model, connection):
    meta = model._meta
    columns = []
    for field in meta.concrete_fields:
        db_type = field.db_type(connection)
        info = {
            'column': field.column,
            'field': field.name,
            'django_type': type(field).__name__,
            'db_type': db_type,
            'null': field.null,
            'blank': field.blank,
            'keys': _keys(field),
            'python_default': _python_default(field),
            'db_default': _db_default(field),
            'choices': _choices(field),
            'verbose_name': str(field.verbose_name),
            'editable': field.editable,
        }
        if field.is_relation:
            target = field.target_field
            info['relation'] = {
                'kind': 'OneToOne' if field.one_to_one else 'ForeignKey',
                'target_table': field.related_model._meta.db_table,
                'target_column': target.column,
                'on_delete': _on_delete(field),
            }
        columns.append(info)

    constraints = []
    for constraint in meta.constraints:
        entry = {'name': constraint.name, 'type': type(constraint).__name__}
        if hasattr(constraint, 'fields') and constraint.fields:
            entry['fields'] = list(constraint.fields)
        cond = getattr(constraint, 'condition', None)
        if cond is not None:
            entry['condition'] = _condition_text(cond)
        constraints.append(entry)
    for group in meta.unique_together:
        constraints.append({'name': '(unique_together)', 'type': 'unique_together', 'fields': list(group)})

    indexes = [{'name': index.name, 'fields': list(index.fields)} for index in meta.indexes]
    generic = [{'name': f.name, 'ct_field': f.ct_field, 'fk_field': f.fk_field}
               for f in meta.private_fields if type(f).__name__ == 'GenericForeignKey']
    return {
        'table': meta.db_table,
        'model': f'{meta.app_label}.{model.__name__}',
        'app_label': meta.app_label,
        'verbose_name': str(meta.verbose_name),
        'auto_created_through': bool(meta.auto_created),
        'source': _source(model),
        'doc': _docstring(model),
        'ordering': [str(o) for o in meta.ordering],
        'columns': columns,
        'constraints': constraints,
        'indexes': indexes,
        'generic_relations': generic,
        'custom_permissions': [{'codename': c, 'name': str(n)} for c, n in meta.permissions],
    }


def collect_models(connection):
    from django.apps import apps
    order = [config.label for config in apps.get_app_configs()]
    tables, proxies = [], []
    for model in apps.get_models(include_auto_created=True):
        meta = model._meta
        if meta.proxy:
            proxies.append({'model': f'{meta.app_label}.{model.__name__}',
                            'concrete_table': meta.concrete_model._meta.db_table,
                            'source': _source(model), 'doc': _docstring(model)})
            continue
        if not meta.managed:
            continue
        tables.append(model_info(model, connection))
    tables.sort(key=lambda t: (order.index(t['app_label']), t['table']))
    proxies.sort(key=lambda p: p['model'])
    return order, tables, proxies


def collect_migrations():
    from django.db.migrations.loader import MigrationLoader
    loader = MigrationLoader(None, ignore_no_migrations=True)
    migrations = []
    for (app, name), migration in sorted(loader.disk_migrations.items()):
        operations = []
        for op in migration.operations:
            entry = {'type': type(op).__name__}
            try:
                entry['describe'] = op.describe()
            except Exception:   # noqa: BLE001 - وصف فقط
                entry['describe'] = ''
            if type(op).__name__ == 'RunSQL':
                entry['sql'] = op.sql if isinstance(op.sql, str) else [str(s) for s in op.sql]
                entry['reverse_sql'] = (op.reverse_sql if isinstance(op.reverse_sql, (str, type(None)))
                                        else [str(s) for s in op.reverse_sql])
            if type(op).__name__ == 'RunPython':
                entry['code'] = getattr(op.code, '__name__', repr(op.code))
                entry['reversible'] = op.reversible
                entry['reverse_code'] = getattr(op.reverse_code, '__name__', None) if op.reverse_code else None
            operations.append(entry)
        module = sys.modules[migration.__module__]
        migrations.append({
            'app': app, 'name': name,
            'file': rel(module.__file__) or migration.__module__,
            'initial': bool(getattr(migration, 'initial', False)),
            'dependencies': [f'{a}.{n}' for a, n in migration.dependencies],
            'operations': operations,
        })
    leaves = sorted(f'{a}.{n}' for a, n in loader.graph.leaf_nodes())
    return migrations, leaves


def sql_objects(migrations):
    found = []
    for migration in migrations:
        for op in migration['operations']:
            if op['type'] != 'RunSQL':
                continue
            texts = op['sql'] if isinstance(op['sql'], list) else [op['sql']]
            for text in texts:
                for kind, name in SQL_OBJECT_RE.findall(text):
                    found.append({'kind': kind.upper(), 'name': name,
                                  'migration': f'{migration["app"]}.{migration["name"]}'})
    return found


def counts(tables, migrations, scope=None):
    chosen = [t for t in tables if scope is None or t['app_label'] in scope]
    chosen_migrations = [m for m in migrations if scope is None or m['app'] in scope]
    return {
        'tables': len(chosen),
        'auto_through_tables': sum(t['auto_created_through'] for t in chosen),
        'columns': sum(len(t['columns']) for t in chosen),
        'foreign_keys': sum(1 for t in chosen for c in t['columns'] if 'relation' in c),
        'migrations': len(chosen_migrations),
    }


# ---------------------------------------------------------------- العرض

def _column_row(col):
    django = f'`{col["field"]}` {col["django_type"]}'
    if col['blank']:
        django += ' (blank)'
    if not col['editable']:
        django += ' (غير قابل للتعديل في النماذج)'
    rel_text = ''
    if 'relation' in col:
        r = col['relation']
        rel_text = f'{r["kind"]} → `{r["target_table"]}.{r["target_column"]}` ({r["on_delete"]})'
    defaults = []
    if col['python_default']:
        defaults.append(f'Python: {col["python_default"]}')
    if col['db_default']:
        defaults.append(f'DB: {col["db_default"]}')
    choices = ', '.join(f'`{c["value"]}`={c["label"]}' for c in col['choices'])
    cells = [f'`{col["column"]}`', django, f'`{col["db_type"]}`', 'NULL' if col['null'] else 'NOT NULL',
             ' '.join(col['keys']), '<br>'.join(defaults), rel_text, choices]
    return '| ' + ' | '.join(md_escape(c) if i not in (5,) else c.replace('|', '\\|') for i, c in enumerate(cells)) + ' |'


def render_app(label, tables, proxies):
    lines = [f'# قاموس البيانات: `{label}`', '',
             '> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.',
             '> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.',
             '']
    for table in tables:
        lines += [f'## `{table["table"]}`', '']
        lines.append(f'- **النموذج:** `{table["model"]}` ({table["verbose_name"]})')
        lines.append(f'- **المصدر:** `{table["source"]}`')
        if table['auto_created_through']:
            lines.append('- **جدول ربط ينشئه Django تلقائيًا** لحقل ManyToMany.')
        if table['doc']:
            lines.append(f'- **الوصف (docstring):** {md_escape(table["doc"])}')
        if table['ordering']:
            lines.append(f'- **الترتيب الافتراضي (ordering):** `{", ".join(table["ordering"])}`')
        if table['custom_permissions']:
            perms = ', '.join(f'`{p["codename"]}`' for p in table['custom_permissions'])
            lines.append(f'- **صلاحيات مخصّصة:** {perms}')
        lines += ['', '| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |',
                  '|---|---|---|---|---|---|---|---|']
        lines += [_column_row(c) for c in table['columns']]
        if table['generic_relations']:
            lines += ['', '**روابط عامة (GenericForeignKey، بلا مفتاح أجنبي حقيقي في القاعدة):**', '']
            lines += [f'- `{g["name"]}` = (`{g["ct_field"]}`, `{g["fk_field"]}`)' for g in table['generic_relations']]
        if table['constraints']:
            lines += ['', '**القيود المركّبة:**', '', '| الاسم | النوع | الحقول | الشرط |', '|---|---|---|---|']
            for c in table['constraints']:
                lines.append(f'| `{c["name"]}` | {c["type"]} | {", ".join(c.get("fields", []))} | '
                             f'{md_escape(c.get("condition", ""))} |')
        if table['indexes']:
            lines += ['', '**الفهارس (Meta.indexes):**', '']
            lines += [f'- `{i["name"]}`: {", ".join(i["fields"])}' for i in table['indexes']]
        lines.append('')
    if proxies:
        lines += ['## نماذج Proxy (بلا جدول خاص)', '', '| النموذج | الجدول الفعلي | المصدر |', '|---|---|---|']
        lines += [f'| `{p["model"]}` | `{p["concrete_table"]}` | `{p["source"]}` |' for p in proxies]
        lines.append('')
    return '\n'.join(lines)


def render_migrations(migrations, leaves, objects, app_order):
    lines = ['# جرد الـ migrations', '',
             '> مولَّد بـ `scripts/document_database.py`. **هذا جرد تاريخي مرتب بالاسم، وليس ترتيب التنفيذ ولا المخطط النهائي.**',
             '> المخطط النهائي في قاموس البيانات (`<app>.md`). ترتيب التنفيذ يحدده Django من الاعتماديات (dependencies).',
             '', '## الأوراق (leaf nodes)', '']
    lines += [f'- `{leaf}`' for leaf in leaves]
    lines += ['', '## فهرس كائنات SQL في RunSQL', '']
    if objects:
        lines += ['| النوع | الاسم | الـ migration |', '|---|---|---|']
        lines += [f'| {o["kind"]} | `{o["name"]}` | `{o["migration"]}` |' for o in objects]
    else:
        lines.append('لا توجد عمليات `RunSQL` في أي migration محمّلة، فلا دوال ولا triggers ولا views معرّفة بـ SQL.')
    apps_present = [a for a in app_order if any(m['app'] == a for m in migrations)]
    for app in apps_present:
        chosen = [m for m in migrations if m['app'] == app]
        lines += ['', f'## `{app}` ({len(chosen)})', '',
                  '| الـ migration | الملف | يعتمد على | العمليات |', '|---|---|---|---|']
        for m in chosen:
            ops = []
            for op in m['operations']:
                text = op['type']
                if op['type'] == 'RunPython':
                    text += f' `{op["code"]}`' + ('' if op.get('reverse_code') else ' (بلا عكس فعلي/noop)')
                elif op.get('describe'):
                    text += f': {op["describe"]}'
                ops.append(md_escape(text))
            deps = ', '.join(f'`{d}`' for d in m['dependencies']) or '—'
            lines.append(f'| `{m["name"]}`{" (initial)" if m["initial"] else ""} | `{m["file"]}` | {deps} | '
                         + '<br>'.join(ops) + ' |')
    lines.append('')
    return '\n'.join(lines)


def render_relationships(tables):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(['source_table', 'source_column', 'target_table', 'target_column', 'kind', 'on_delete',
                     'nullable', 'model', 'field'])
    for table in tables:
        for col in table['columns']:
            if 'relation' in col:
                r = col['relation']
                writer.writerow([table['table'], col['column'], r['target_table'], r['target_column'], r['kind'],
                                 r['on_delete'], 'yes' if col['null'] else 'no', table['model'], col['field']])
    return buffer.getvalue()


def build():
    offline_django()
    from django.apps import apps
    from django.db.backends.postgresql.base import DatabaseWrapper
    connection = DatabaseWrapper({'NAME': 'offline', 'USER': '', 'PASSWORD': '', 'HOST': '', 'PORT': '',
                                  'OPTIONS': {}, 'TIME_ZONE': None, 'CONN_MAX_AGE': 0, 'CONN_HEALTH_CHECKS': False,
                                  'AUTOCOMMIT': True, 'ATOMIC_REQUESTS': False, 'TEST': {}}, 'offline')
    app_order, tables, proxies = collect_models(connection)
    migrations, leaves = collect_migrations()
    objects = sql_objects(migrations)

    source_files = []
    for label in PROJECT_APPS:
        path = Path(apps.get_app_config(label).path)
        source_files.append(path / 'models.py')
        source_files += list((path / 'migrations').glob('*.py'))
    summary = {
        'all': counts(tables, migrations),
        'project': counts(tables, migrations, PROJECT_APPS),
        'proxy_models': len(proxies),
        'source_fingerprint_sha256': fingerprint(source_files),
        'fingerprint_files': len(source_files),
    }

    files = {}
    for label in app_order:
        app_tables = [t for t in tables if t['app_label'] == label]
        app_proxies = [p for p in proxies if p['model'].split('.')[0] == label]
        if app_tables or app_proxies:
            files[f'{label}.md'] = render_app(label, app_tables, app_proxies)
    files['migrations.md'] = render_migrations(migrations, leaves, objects, app_order)
    files['relationships.csv'] = render_relationships(tables)

    index = ['# قاموس البيانات المولَّد: الفهرس والأعداد', '',
             '> مولَّد بـ `scripts/document_database.py` (تحقق: `--check`). من الكود وحده، لا من قاعدة حية.', '',
             '| النطاق | الجداول (منها جداول ربط تلقائية) | الأعمدة | المفاتيح الأجنبية | الـ migrations المحمّلة |',
             '|---|---|---|---|---|']
    for name, key in (('تطبيقات المشروع (core, catalog, inventory, sales)', 'project'),
                      ('كل التطبيقات المثبتة (مع Django و django-axes)', 'all')):
        c = summary[key]
        index.append(f'| {name} | {c["tables"]} ({c["auto_through_tables"]}) | {c["columns"]} | '
                     f'{c["foreign_keys"]} | {c["migrations"]} |')
    index += ['', f'- نماذج Proxy بلا جدول: {summary["proxy_models"]}',
              f'- بصمة المصدر (SHA-256 لـ models.py و migrations/*.py في تطبيقات المشروع، '
              f'{summary["fingerprint_files"]} ملفًا): `{summary["source_fingerprint_sha256"]}`', '',
              '| التطبيق | الجداول | الملف |', '|---|---|---|']
    for label in app_order:
        n = sum(1 for t in tables if t['app_label'] == label)
        if f'{label}.md' in files:
            index.append(f'| `{label}` | {n} | [{label}.md]({label}.md) |')
    index += ['', '- [migrations.md](migrations.md): جرد الـ migrations وكائنات SQL',
              '- [relationships.csv](relationships.csv): كل علاقة FK', '- [schema.json](schema.json): البيانات الوصفية كاملة', '']
    files['README.md'] = '\n'.join(index)

    files['schema.json'] = json.dumps({
        'generator': 'scripts/document_database.py',
        'note': 'Inferred from Django models and migrations for the PostgreSQL backend; not read from a live database.',
        'summary': summary, 'tables': tables, 'proxy_models': proxies,
        'migrations': migrations, 'migration_leaves': leaves, 'sql_objects': objects,
    }, ensure_ascii=False, indent=1, sort_keys=False) + '\n'
    return files, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true', help='قارن بالمخزّن وافشل إن اختلف، بلا كتابة.')
    args = parser.parse_args()
    files, summary = build()
    print(json.dumps(summary, ensure_ascii=False))
    return write_outputs(files, OUT_DIR, args.check)


if __name__ == '__main__':
    sys.exit(main())
