"""يعرض قيم حقل الوحدة النصي الحالي (Product.unit) وعدد الأصناف لكل قيمة. للقراءة فقط.

    python manage.py unit_values            # القيم وأعدادها
    python manage.py unit_values --names    # ومعه أسماء الأصناف لكل قيمة

الوحدة اليوم نص حر يكتبه المستخدم، فقد تتكرر القيمة نفسها بكتابات مختلفة ("متر" و"متر "). هذا الأمر هو
أساس جدول المطابقة بين النص الحالي وجدول الوحدات الجديد: شغّله على القاعدة الحقيقية قبل أي تحويل.

عمود "لها حركات" مهم: الصنف الذي له حركات مخزون لا يجوز تغيير وحدة رصيده بعد التحويل، لأن ذلك يعيد تفسير
كل كمياته السابقة. فالمطابقة لهذه الأصناف يجب أن تكون صحيحة من أول مرة.

الأمر لا يغيّر شيئًا: يعمل داخل transaction للقراءة فقط (READ ONLY في PostgreSQL)، فأي كتابة ترفضها القاعدة.
"""
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import Count, Exists, OuterRef, Q

from catalog.models import Product
from core.text import normalize_arabic
from inventory.models import StockMovement

EMPTY_LABEL = '(فارغة)'


def unit_values():
    """لكل قيمة وحدة: (القيمة، عدد الأصناف، عدد الفعّالة، عدد التي لها حركات)، بالأكثر عددًا أولًا."""
    movements = StockMovement.objects.filter(product=OuterRef('pk'))
    rows = (Product.objects.annotate(has_movements=Exists(movements))
            .values('unit')
            .annotate(total=Count('pk'),
                      active=Count('pk', filter=Q(is_active=True)),
                      moved=Count('pk', filter=Q(has_movements=True)))
            .order_by('-total', 'unit'))
    return [(row['unit'], row['total'], row['active'], row['moved']) for row in rows]


def ambiguous_spellings(rows):
    """القيم التي تختلف بالكتابة فقط: {النص الموحَّد: [القيم كما هي]}، حيث تزيد القيم عن واحدة."""
    groups = {}
    for unit, *_ in rows:
        groups.setdefault(normalize_arabic(unit), []).append(unit)
    return {key: values for key, values in groups.items() if len(values) > 1}


class Command(BaseCommand):
    help = 'يعرض قيم الوحدة النصية الحالية وعدد الأصناف لكل قيمة، أساسًا لجدول المطابقة. للقراءة فقط.'

    def add_arguments(self, parser):
        parser.add_argument('--names', action='store_true', help='اعرض أسماء الأصناف تحت كل قيمة أيضًا.')

    def handle(self, *args, **options):
        # READ ONLY يجب أن يسبق أي استعلام في الـ transaction، فلا يُضبط داخل transaction قائمة (الاختبارات)
        outermost = not connection.in_atomic_block
        with transaction.atomic():
            if outermost and connection.vendor == 'postgresql':
                with connection.cursor() as cursor:
                    cursor.execute('SET TRANSACTION READ ONLY')
            rows = unit_values()
            names = {}
            if options['names']:
                for unit, *_ in rows:
                    names[unit] = list(Product.objects.filter(unit=unit)
                                       .order_by('name').values_list('name', flat=True))

        self.stdout.write(f'القاعدة: {connection.settings_dict["NAME"]}')
        total = sum(row[1] for row in rows)
        self.stdout.write(f'الأصناف: {total}   قيم الوحدة المختلفة: {len(rows)}')
        if not rows:
            self.stdout.write(self.style.SUCCESS('لا أصناف. لم يُغيَّر شيء.'))
            return

        self.stdout.write('')
        self.stdout.write(f'{"القيمة":<20}{"الأصناف":>10}{"الفعّالة":>10}{"لها حركات":>12}')
        for unit, count, active, moved in rows:
            label = unit if unit.strip() else EMPTY_LABEL
            self.stdout.write(f'{label:<20}{count:>10}{active:>10}{moved:>12}')
            if options['names']:
                for name in names[unit]:
                    self.stdout.write(f'    - {name}')

        spellings = ambiguous_spellings(rows)
        if spellings:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING('قيم تختلف بالكتابة وحدها، ويُرجَّح أنها وحدة واحدة:'))
            for key, values in sorted(spellings.items()):
                shown = '، '.join(f'"{value}"' for value in values)
                self.stdout.write(f'  {shown}  ←  {key}')

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('لم يُغيَّر شيء. انسخ هذا الناتج لبناء جدول المطابقة.'))
