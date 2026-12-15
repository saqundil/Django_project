"""الأمر convert_units: تجربة لا تغيّر شيئًا، ثم تنفيذ يربط الأصناف بوحدات الرصيد."""
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from catalog.models import Branch, Product, Unit
from inventory.services import add_opening_stock

D = Decimal


class ConvertUnitsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.store = Branch.objects.create(name='مستودع', kind=Branch.Kind.WAREHOUSE)
        cls.board = Unit.objects.get(name='لوح')
        cls.metre = Unit.objects.get(name='متر طولي')
        cls.mdf = Product.objects.create(name='MDF', unit='لوح')
        cls.plywood = Product.objects.create(name='أبلكاش', unit='لوح')
        cls.pine = Product.objects.create(name='سويدي', unit='متر')
        cls.nameless = Product.objects.create(name='بلا وحدة', unit='')

    def mapping_file(self, lines):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'mapping.csv'
        path.write_text('\n'.join(lines), encoding='utf-8')
        return str(path)

    def run_command(self, lines, *args):
        out = StringIO()
        call_command('convert_units', '--mapping', self.mapping_file(lines), *args, stdout=out)
        return out.getvalue()

    def test_dry_run_changes_nothing(self):
        text = self.run_command(['# النص الحالي,وحدة الرصيد', 'لوح,لوح', 'متر,متر طولي'])
        self.assertIn('تجربة: لم يُغيَّر شيء', text)
        self.assertIn('التنفيذ سيربط 3 صنفًا', text)
        self.assertEqual(Product.objects.filter(stock_unit__isnull=True).count(), 4)

    def test_dry_run_warns_about_unmapped_values(self):
        text = self.run_command(['لوح,لوح'])
        self.assertIn('ستبقى بلا وحدة رصيد', text)
        self.assertIn('"متر"', text)
        self.assertIn('"(فارغة)"', text)

    def test_apply_links_products(self):
        text = self.run_command(['لوح,لوح', 'متر,متر طولي', '(فارغة),قطعة'], '--apply')
        self.assertIn('رُبط 4 صنفًا', text)
        self.mdf.refresh_from_db()
        self.pine.refresh_from_db()
        self.nameless.refresh_from_db()
        self.assertEqual(self.mdf.stock_unit, self.board)
        self.assertEqual(self.pine.stock_unit, self.metre)
        self.assertEqual(self.nameless.stock_unit.name, 'قطعة')
        self.assertFalse(Product.objects.filter(stock_unit__isnull=True).exists())

    def test_apply_keeps_an_existing_link(self):
        """الوحدة لا تتغيّر بعد أول حركة، فالصنف المربوط أصلًا يبقى كما هو."""
        self.mdf.stock_unit = self.metre
        self.mdf.save()
        add_opening_stock(self.store, self.mdf, D('5'), timezone.localdate())
        text = self.run_command(['لوح,لوح'], '--apply')
        self.assertIn('رُبط 1 صنفًا', text)
        self.mdf.refresh_from_db()
        self.assertEqual(self.mdf.stock_unit, self.metre)
        self.assertEqual(Product.objects.get(pk=self.plywood.pk).stock_unit, self.board)

    def test_remaining_products_are_reported(self):
        text = self.run_command(['لوح,لوح'], '--apply')
        self.assertIn('بقي 2 صنفًا بلا وحدة رصيد', text)

    def test_unknown_unit_name_stops_everything(self):
        with self.assertRaises(CommandError) as error:
            self.run_command(['لوح,متر مربّع خطأ'], '--apply')
        self.assertIn('وحدات غير موجودة', str(error.exception))
        self.assertEqual(Product.objects.filter(stock_unit__isnull=True).count(), 4)

    def test_precision_guard_refuses_and_rolls_back(self):
        """صنف بأبعاد ثابتة لا تصلح له وحدة رصيد حجمية: يُرفض، ولا يُربط أي صنف آخر."""
        Product.objects.filter(pk=self.mdf.pk).update(length_mm=D('2000'), width_mm=D('95'),
                                                      thickness_mm=D('18'))
        out, err = StringIO(), StringIO()
        with self.assertRaises(CommandError) as error:
            call_command('convert_units', '--mapping', self.mapping_file(['لوح,متر مكعب', 'متر,متر طولي']),
                         '--apply', stdout=out, stderr=err)
        self.assertIn('لم يُغيَّر شيء', str(error.exception))
        self.assertIn('تفقد دقة الكميات', err.getvalue())
        self.assertEqual(Product.objects.filter(stock_unit__isnull=True).count(), 4)

    def test_missing_file(self):
        with self.assertRaises(CommandError) as error:
            call_command('convert_units', '--mapping', 'لا-يوجد.csv', stdout=StringIO())
        self.assertIn('غير موجود', str(error.exception))

    def test_bad_row(self):
        with self.assertRaises(CommandError) as error:
            self.run_command(['لوح'])
        self.assertIn('يلزم عمودان', str(error.exception))

    def test_duplicate_source(self):
        with self.assertRaises(CommandError) as error:
            self.run_command(['لوح,لوح', 'لوح,قطعة'])
        self.assertIn('مكرّر', str(error.exception))

    def test_empty_file(self):
        with self.assertRaises(CommandError) as error:
            self.run_command(['# تعليق فقط', ''])
        self.assertIn('فارغ', str(error.exception))

    def test_header_row_is_skipped(self):
        text = self.run_command(['النص الحالي,وحدة الرصيد', 'لوح,لوح'])
        self.assertIn('التنفيذ سيربط 2 صنفًا', text)
