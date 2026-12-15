"""يربط الأصناف الموجودة بوحدات الرصيد، حسب جدول مطابقة يراجعه المستخدم. تجربة أولًا، ثم تنفيذ.

    python manage.py unit_values                               # 1. القيم الحالية وأعدادها
    python manage.py convert_units --mapping mapping.csv        # 2. تجربة: ماذا سيتغيّر، بلا أي كتابة
    python manage.py convert_units --mapping mapping.csv --apply   # 3. التنفيذ

ملف المطابقة CSV بعمودين: النص الحالي، واسم وحدة الرصيد. السطر الذي يبدأ بـ # تعليق، والسطر الفارغ يُتجاهل،
وسطر العنوان يُتجاهل. النص الحالي الفارغ يُكتب "(فارغة)". مثال:

    # النص الحالي,وحدة الرصيد
    لوح,لوح
    متر,متر طولي
    (فارغة),قطعة

ليس migration عمدًا: تحويل بيانات موجودة يُشغَّل وحده، بعد مراجعة الجدول، وبوضع تجربة. و0007 (تغيير الجدول)
و0008 (إنشاء الوحدات) منفصلان عنه.

لا يلمس صنفًا له وحدة رصيد أصلًا: الوحدة لا تتغيّر بعد أول حركة مخزون، فالربط الموجود يبقى كما هو.
"""
import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from catalog.models import Product, Unit
from catalog.units import check_stock_unit

EMPTY_LABEL = '(فارغة)'
HEADERS = {'النص الحالي', 'الوحدة', 'unit', 'from'}


def read_mapping(path):
    """{النص الحالي: اسم الوحدة}. يرفع CommandError على صف غير صالح أو نص مكرّر."""
    file = Path(path)
    if not file.is_file():
        raise CommandError(f'ملف المطابقة غير موجود: {path}')
    mapping = {}
    with file.open(encoding='utf-8-sig', newline='') as handle:
        for number, row in enumerate(csv.reader(handle), start=1):
            cells = [cell.strip() for cell in row]
            if not any(cells) or cells[0].startswith('#'):
                continue
            if len(cells) < 2 or not cells[1]:
                raise CommandError(f'سطر {number}: يلزم عمودان، النص الحالي ثم اسم وحدة الرصيد.')
            source, target = cells[0], cells[1]
            if source in HEADERS:
                continue
            source = '' if source == EMPTY_LABEL else source
            if source in mapping:
                raise CommandError(f'سطر {number}: النص "{source or EMPTY_LABEL}" مكرّر في الملف.')
            mapping[source] = target
    if not mapping:
        raise CommandError('ملف المطابقة فارغ: لا سطر صالح فيه.')
    return mapping


def plan(mapping):
    """خطة التحويل: (الصفوف، القيم بلا مطابقة، الوحدات غير الموجودة).

    كل صف: (النص الحالي، الوحدة، عدد الأصناف التي ستُربط، عدد المربوطة أصلًا فتُترك).
    """
    units = {unit.name: unit for unit in Unit.objects.all()}
    missing_units = sorted({name for name in mapping.values() if name not in units})
    present = set(Product.objects.values_list('unit', flat=True).distinct())
    unmapped = sorted(value for value in present if value not in mapping)

    rows = []
    for source, target in mapping.items():
        products = Product.objects.filter(unit=source)
        rows.append((source, target,
                     products.filter(stock_unit__isnull=True).count(),
                     products.filter(stock_unit__isnull=False).count()))
    rows.sort(key=lambda row: (-row[2], row[0]))
    return rows, unmapped, missing_units


def apply_mapping(mapping):
    """يربط الأصناف بلا وحدة رصيد. يعيد (عدد المحوَّلة، رسائل الرفض). داخل transaction واحدة."""
    units = {unit.name: unit for unit in Unit.objects.all()}
    converted, refused = 0, []
    for source, target in mapping.items():
        unit = units[target]
        products = list(Product.objects.filter(unit=source, stock_unit__isnull=True))
        for product in products:
            product.stock_unit = unit
            error = check_stock_unit(product)
            if error:
                refused.append(f'{product.name}: {error}')
        # الرفض يُجمع كاملًا ليُعرض كله، والمستدعي يُرجع الـ transaction فلا يبقى أثر
        converted += Product.objects.filter(unit=source, stock_unit__isnull=True).update(stock_unit=unit)
    return converted, refused


class Command(BaseCommand):
    help = 'يربط الأصناف بوحدات الرصيد حسب جدول مطابقة. تجربة بلا كتابة ما لم يُذكر --apply.'

    def add_arguments(self, parser):
        parser.add_argument('--mapping', required=True, help='ملف CSV: النص الحالي، ثم اسم وحدة الرصيد.')
        parser.add_argument('--apply', action='store_true', help='نفّذ. بدونه تجربة تعرض ما سيتغيّر فقط.')

    def handle(self, *args, **options):
        mapping = read_mapping(options['mapping'])
        self.stdout.write(f'القاعدة: {connection.settings_dict["NAME"]}')

        with transaction.atomic():
            rows, unmapped, missing_units = plan(mapping)

            if missing_units:
                raise CommandError('وحدات غير موجودة في جدول الوحدات: ' + '، '.join(missing_units)
                                   + '. أضفها من شاشة "الوحدات" أولًا، أو صحّح الاسم في الملف.')

            self.stdout.write('')
            self.stdout.write(f'{"النص الحالي":<20}{"وحدة الرصيد":<20}{"ستُربط":>8}{"مربوطة أصلًا":>14}')
            for source, target, to_convert, already in rows:
                label = source if source else EMPTY_LABEL
                self.stdout.write(f'{label:<20}{target:<20}{to_convert:>8}{already:>14}')
            total = sum(row[2] for row in rows)

            if unmapped:
                self.stdout.write('')
                self.stdout.write(self.style.WARNING(
                    'قيم موجودة في الأصناف وليست في الملف، ستبقى بلا وحدة رصيد: '
                    + '، '.join(f'"{value or EMPTY_LABEL}"' for value in unmapped)))

            if not options['apply']:
                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS(
                    f'تجربة: لم يُغيَّر شيء. التنفيذ سيربط {total} صنفًا. أضف --apply للتنفيذ.'))
                return

            converted, refused = apply_mapping(mapping)
            if refused:
                for message in refused:
                    self.stderr.write(self.style.ERROR(message))
                raise CommandError('أصناف تُرفض وحدة رصيدها. لم يُغيَّر شيء.')

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'تم: رُبط {converted} صنفًا بوحدة رصيده.'))
        remaining = Product.objects.filter(stock_unit__isnull=True).count()
        if remaining:
            self.stdout.write(self.style.WARNING(f'بقي {remaining} صنفًا بلا وحدة رصيد.'))
