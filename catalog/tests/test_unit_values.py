"""الأمر unit_values: يعرض قيم الوحدة النصية وأعدادها، ولا يغيّر شيئًا."""
from decimal import Decimal
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.db import InternalError, connection
from django.db.utils import DatabaseError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from catalog.management.commands import unit_values as command
from catalog.management.commands.unit_values import ambiguous_spellings, unit_values
from catalog.models import Branch, Product
from inventory.services import add_opening_stock

D = Decimal


class UnitValuesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.store = Branch.objects.create(name='مستودع', kind=Branch.Kind.WAREHOUSE)
        cls.today = timezone.localdate()
        cls.pine = Product.objects.create(name='خشب صنوبر', unit='لوح')
        Product.objects.create(name='خشب زان', unit='لوح')
        Product.objects.create(name='خشب قديم', unit='لوح', is_active=False)
        Product.objects.create(name='حبل', unit='متر')
        Product.objects.create(name='صنف بلا وحدة', unit='')

    def test_counts_per_value(self):
        add_opening_stock(self.store, self.pine, D('5'), self.today)
        rows = unit_values()
        self.assertEqual(rows[0], ('لوح', 3, 2, 1))
        self.assertEqual(dict((unit, total) for unit, total, *_ in rows), {'لوح': 3, 'متر': 1, '': 1})

    def test_output_lists_values_and_changes_nothing(self):
        out = StringIO()
        call_command('unit_values', stdout=out)
        text = out.getvalue()
        self.assertIn('الأصناف: 5', text)
        self.assertIn('قيم الوحدة المختلفة: 3', text)
        self.assertIn('لوح', text)
        self.assertIn('(فارغة)', text)
        self.assertIn('لم يُغيَّر شيء', text)
        self.assertEqual(Product.objects.count(), 5)

    def test_names_option_lists_products(self):
        out = StringIO()
        call_command('unit_values', '--names', stdout=out)
        text = out.getvalue()
        self.assertIn('- خشب صنوبر', text)
        self.assertIn('- حبل', text)

    def test_spellings_that_differ_only_in_writing_are_flagged(self):
        Product.objects.create(name='حبل آخر', unit='متر ')
        rows = unit_values()
        self.assertEqual(ambiguous_spellings(rows), {'متر': ['متر', 'متر ']})
        out = StringIO()
        call_command('unit_values', stdout=out)
        self.assertIn('قيم تختلف بالكتابة وحدها', out.getvalue())

    def test_no_products(self):
        Product.objects.all().delete()
        out = StringIO()
        call_command('unit_values', stdout=out)
        self.assertIn('لا أصناف', out.getvalue())


class ReadOnlyTransactionTests(TransactionTestCase):
    """خارج transaction الاختبار: الأمر يفتح transaction للقراءة فقط، فأي كتابة ترفضها PostgreSQL."""

    def test_writes_are_refused_inside_the_command(self):
        def try_write():
            Product.objects.create(name='كتابة ممنوعة')
            return []

        with mock.patch.object(command, 'unit_values', side_effect=try_write):
            with self.assertRaises((InternalError, DatabaseError)):
                call_command('unit_values', stdout=StringIO())
        self.assertFalse(Product.objects.filter(name='كتابة ممنوعة').exists())
        self.assertFalse(connection.in_atomic_block)
