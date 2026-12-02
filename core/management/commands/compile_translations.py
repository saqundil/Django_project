"""تحويل ملفات الترجمة .po في locale/ إلى .mo بلا أدوات GNU gettext (غير مثبّتة على أجهزة ويندوز عادةً).

    python manage.py compile_translations

يكفي لملفات المشروع (مثل locale/ar/LC_MESSAGES/django.po: ترجمة نصوص unfold). إن توفّرت gettext فـ
`python manage.py compilemessages` يعطي نفس النتيجة.
"""
import ast
import struct
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


def parse_po(text):
    """يرجع {msgid أو 'context\\x04msgid' (والجمع مفصول بـ \\x00): msgstr}. يتجاهل المدخلات غير المترجمة."""
    entries, current, field = {}, {}, None

    def flush():
        if 'msgid' in current:
            key = current['msgid']
            if 'msgid_plural' in current:
                key += '\x00' + current['msgid_plural']
                forms = [current[k] for k in sorted(k for k in current if k.startswith('msgstr['))]
                value = '\x00'.join(forms)
            else:
                value = current.get('msgstr', '')
            if 'msgctxt' in current:
                key = current['msgctxt'] + '\x04' + key
            if value.replace('\x00', '') or key == '':
                entries[key] = value
        current.clear()

    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            if not line:
                flush()
                field = None
            continue
        if line.startswith('"'):
            if field is None:
                raise CommandError(f'سطر {number}: نص بلا حقل قبله')
            current[field] += ast.literal_eval(line)
            continue
        keyword, _, rest = line.partition(' ')
        if keyword == 'msgid' and 'msgid' in current and field != 'msgctxt':
            flush()
        field = keyword
        current[field] = ast.literal_eval(rest)
    flush()
    return entries


def write_mo(entries, path):
    """صيغة GNU .mo: رأس، ثم جدولا المواقع، ثم النصوص (مرتّبة بالمفتاح كما يشترط gettext)."""
    keys = sorted(entries)
    ids = [k.encode('utf-8') for k in keys]
    strs = [entries[k].encode('utf-8') for k in keys]
    count = len(keys)
    header_size = 7 * 4
    ids_table = header_size
    strs_table = ids_table + count * 8
    data_start = strs_table + count * 8
    id_offsets, str_offsets, blob = [], [], b''
    for value in ids:
        id_offsets.append((len(value), data_start + len(blob)))
        blob += value + b'\x00'
    for value in strs:
        str_offsets.append((len(value), data_start + len(blob)))
        blob += value + b'\x00'
    output = struct.pack('<7I', 0x950412DE, 0, count, ids_table, strs_table, 0, 0)
    output += b''.join(struct.pack('<2I', *pair) for pair in id_offsets)
    output += b''.join(struct.pack('<2I', *pair) for pair in str_offsets)
    path.write_bytes(output + blob)


class Command(BaseCommand):
    help = 'يحوّل ملفات .po في LOCALE_PATHS إلى .mo (بلا gettext).'

    def handle(self, *args, **options):
        done = 0
        for folder in settings.LOCALE_PATHS:
            for po in sorted(Path(folder).glob('*/LC_MESSAGES/*.po')):
                entries = parse_po(po.read_text(encoding='utf-8'))
                write_mo(entries, po.with_suffix('.mo'))
                self.stdout.write(f'{po} → {po.with_suffix(".mo").name} ({len(entries) - 1} نصًا)')
                done += 1
        if not done:
            raise CommandError('لا ملفات .po في LOCALE_PATHS')
