"""ينشئ الوحدات الأساسية: قطعة، لوح، متر طولي، متر مربع، متر مكعب.

migration بيانات منفصل عن migration تغيير الجدول (0007)، ولا يمسّ الأصناف: ربط الأصناف بوحداتها يتم
بأمر convert_units وحده، بجدول مطابقة يراجعه المستخدم، وبوضع تجربة قبل التنفيذ.

التشغيل أكثر من مرة آمن (get_or_create بالاسم). والرجوع يحذف الوحدات التي لم يستعملها أحد فقط:
الوحدة المربوطة بصنف محميّة بـ PROTECT، فلا تُحذف ولا يُفقد ربط.
"""
from django.db import migrations

BASE_UNITS = [
    ('قطعة', 'count'),
    ('لوح', 'count'),
    ('متر طولي', 'length'),
    ('متر مربع', 'area'),
    ('متر مكعب', 'volume'),
]


def create_units(apps, schema_editor):
    Unit = apps.get_model('catalog', 'Unit')
    for name, dimension in BASE_UNITS:
        Unit.objects.get_or_create(name=name, defaults={'dimension': dimension})


def remove_unused_units(apps, schema_editor):
    Unit = apps.get_model('catalog', 'Unit')
    (Unit.objects.filter(name__in=[name for name, _ in BASE_UNITS], products__isnull=True,
                         product_units__isnull=True).delete())


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0007_units_and_dimensions'),
    ]

    operations = [
        migrations.RunPython(create_units, remove_unused_units),
    ]
