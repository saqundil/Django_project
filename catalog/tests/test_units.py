"""الوحدات والأبعاد وقواعد التحويل (catalog/units.py)، وحماية وحدة الرصيد."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from catalog.models import Branch, Product, ProductUnit, Unit
from catalog.units import (MAX_STOCK_UNIT_LOSS, convert, derived_per_stock_unit, from_stock_qty,
                           measure_per_stock_unit, quantize_qty, stock_unit_loss, to_stock_qty)
from inventory.services import add_opening_stock

D = Decimal


class UnitsTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.piece = Unit.objects.get(name='قطعة')
        cls.board = Unit.objects.get(name='لوح')
        cls.metre = Unit.objects.get(name='متر طولي')
        cls.square = Unit.objects.get(name='متر مربع')
        cls.cubic = Unit.objects.get(name='متر مكعب')


class BaseUnitsTests(UnitsTestCase):
    def test_base_units_exist_with_dimensions(self):
        """الوحدات الأساسية ينشئها migration البيانات 0008."""
        self.assertEqual(self.piece.dimension, Unit.Dimension.COUNT)
        self.assertEqual(self.metre.dimension, Unit.Dimension.LENGTH)
        self.assertEqual(self.square.dimension, Unit.Dimension.AREA)
        self.assertEqual(self.cubic.dimension, Unit.Dimension.VOLUME)
        self.assertEqual(Unit.objects.count(), 5)


class DimensionConversionTests(UnitsTestCase):
    """لوح 2000×95×18 مم: الطول 2 م، المساحة 0.19 م²، الحجم 0.00342 م³."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.plank = Product.objects.create(name='لوح صنوبر 2000×95×18', stock_unit=cls.board,
                                           length_mm=D('2000'), width_mm=D('95'), thickness_mm=D('18'))

    def test_measures_of_one_board(self):
        self.assertEqual(measure_per_stock_unit(self.plank, self.board), D('1'))
        self.assertEqual(measure_per_stock_unit(self.plank, self.metre), D('2'))
        self.assertEqual(measure_per_stock_unit(self.plank, self.square), D('0.19'))
        self.assertEqual(measure_per_stock_unit(self.plank, self.cubic), D('0.00342'))

    def test_from_stock_qty_keeps_full_precision(self):
        """لوح واحد = 0.00342 م³ بالضبط، لا 0.003: التقريب عند التخزين وحده."""
        self.assertEqual(from_stock_qty(self.plank, D('1'), self.cubic), D('0.00342'))
        self.assertEqual(from_stock_qty(self.plank, D('100'), self.cubic), D('0.342'))
        self.assertEqual(from_stock_qty(self.plank, D('100'), self.metre), D('200'))
        self.assertEqual(quantize_qty(from_stock_qty(self.plank, D('100'), self.square)), D('19.000'))

    def test_to_stock_qty(self):
        self.assertEqual(to_stock_qty(self.plank, D('0.342'), self.cubic), D('100'))
        self.assertEqual(quantize_qty(to_stock_qty(self.plank, D('10'), self.metre)), D('5.000'))

    def test_convert_between_two_sale_units(self):
        """متر مربع ← متر مكعب يمرّ بوحدة الرصيد: 0.19 م² = لوح = 0.00342 م³."""
        self.assertEqual(convert(self.plank, D('0.19'), self.square, self.cubic), D('0.00342'))
        self.assertEqual(convert(self.plank, D('2'), self.metre, self.board), D('1'))
        self.assertEqual(convert(self.plank, D('7'), self.cubic, self.cubic), D('7'))

    def test_cubic_metre_is_refused_as_stock_unit_for_a_dimensioned_piece(self):
        """0.00342 م³ تُخزَّن 0.003، أي ضياع 12.28% > 0.1%: المتر المكعب لا يصلح وحدة رصيد لهذه القطعة."""
        loss = stock_unit_loss(self.plank, self.cubic)
        self.assertEqual(loss.quantize(D('0.0001')), D('0.1228'))
        self.assertGreater(loss, MAX_STOCK_UNIT_LOSS)

        product = Product(name='لوح آخر', stock_unit=self.cubic,
                          length_mm=D('2000'), width_mm=D('95'), thickness_mm=D('18'))
        with self.assertRaises(ValidationError) as error:
            product.full_clean()
        message = error.exception.message_dict['stock_unit'][0]
        self.assertIn('تفقد دقة الكميات', message)
        self.assertIn('12.28%', message)
        self.assertIn('قطعة', message)

    def test_units_without_precision_loss_are_accepted_as_stock_unit(self):
        """الطول 2.000 م والمساحة 0.190 م² يُخزَّنان بثلاث خانات بلا ضياع."""
        self.assertEqual(stock_unit_loss(self.plank, self.board), D('0'))
        self.assertEqual(stock_unit_loss(self.plank, self.metre), D('0'))
        self.assertEqual(stock_unit_loss(self.plank, self.square), D('0'))
        for unit in (self.board, self.piece, self.metre, self.square):
            product = Product(name=f'صنف {unit.name}', stock_unit=unit,
                              length_mm=D('2000'), width_mm=D('95'), thickness_mm=D('18'))
            product.full_clean()   # لا يرفع خطأ

    def test_bulk_product_without_dimensions_may_use_cubic_metre(self):
        """خشب يُشترى ويُباع بالحجم ولا قطع له: لا أبعاد، فلا ضياع تقريب، والمتر المكعب وحدة رصيده."""
        bulk = Product(name='خشب سائب', stock_unit=self.cubic)
        bulk.full_clean()
        self.assertIsNone(stock_unit_loss(bulk, self.cubic))


class LinearAndSheetStockUnitTests(UnitsTestCase):
    """وحدة الرصيد ليست "عددًا" دائمًا: خشب يُباع بالمتر الطولي، ولوح يُباع بالمتر المربع."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # خشب سويدي 100×50 مم يُباع بالمتر الطولي: لا طول ثابت له
        cls.linear = Product.objects.create(name='خشب سويدي 100×50', stock_unit=cls.metre,
                                            width_mm=D('100'), thickness_mm=D('50'))
        # لوح سماكته 18 مم يُباع بالمتر المربع
        cls.sheet = Product.objects.create(name='لوح بالمتر المربع', stock_unit=cls.square,
                                           thickness_mm=D('18'))

    def test_one_linear_metre_has_area_and_volume(self):
        self.assertEqual(measure_per_stock_unit(self.linear, self.square), D('0.1'))
        self.assertEqual(measure_per_stock_unit(self.linear, self.cubic), D('0.005'))
        self.assertEqual(from_stock_qty(self.linear, D('200'), self.cubic), D('1.000'))
        self.assertEqual(to_stock_qty(self.linear, D('1'), self.cubic), D('200'))

    def test_one_square_metre_has_volume(self):
        self.assertEqual(measure_per_stock_unit(self.sheet, self.cubic), D('0.018'))
        self.assertEqual(from_stock_qty(self.sheet, D('10'), self.cubic), D('0.18'))

    def test_count_units_are_never_derived(self):
        """لا شيء في الأبعاد يقول كم قطعة في متر طولي."""
        self.assertIsNone(measure_per_stock_unit(self.linear, self.piece))
        self.assertIsNone(measure_per_stock_unit(self.sheet, self.board))


class MissingRuleTests(UnitsTestCase):
    """ما لا قاعدة له يبقى "غير قابل للتحويل" (None)، ولا يصير صفرًا."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.no_dims = Product.objects.create(name='لوح بلا أبعاد', stock_unit=cls.board)
        cls.length_only = Product.objects.create(name='لوح بالطول فقط', stock_unit=cls.board,
                                                 length_mm=D('2000'))
        cls.legacy = Product.objects.create(name='صنف قديم', unit='لوح')

    def test_no_dimensions_means_no_conversion(self):
        self.assertIsNone(measure_per_stock_unit(self.no_dims, self.cubic))
        self.assertIsNone(from_stock_qty(self.no_dims, D('5'), self.cubic))
        self.assertIsNone(to_stock_qty(self.no_dims, D('5'), self.cubic))
        self.assertIsNone(convert(self.no_dims, D('5'), self.metre, self.cubic))

    def test_partial_dimensions_convert_only_what_they_cover(self):
        self.assertEqual(measure_per_stock_unit(self.length_only, self.metre), D('2'))
        self.assertIsNone(measure_per_stock_unit(self.length_only, self.square))
        self.assertIsNone(measure_per_stock_unit(self.length_only, self.cubic))

    def test_product_without_stock_unit_converts_nothing(self):
        self.assertIsNone(measure_per_stock_unit(self.legacy, self.board))
        self.assertEqual(self.legacy.unit_label, 'لوح')   # النص القديم يبقى ظاهرًا

    def test_count_to_count_needs_an_explicit_factor(self):
        """قطعة ↔ لوح لا تحسبها الأبعاد."""
        plank = Product.objects.create(name='لوح بأبعاد', stock_unit=self.board,
                                       length_mm=D('2000'), width_mm=D('95'), thickness_mm=D('18'))
        self.assertIsNone(derived_per_stock_unit(plank, self.piece))
        self.assertIsNone(measure_per_stock_unit(plank, self.piece))


class ExplicitFactorTests(UnitsTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.bundle = Unit.objects.create(name='ربطة', dimension=Unit.Dimension.COUNT)
        cls.plank = Product.objects.create(name='لوح للربطات', stock_unit=cls.board)

    def test_explicit_factor_is_used(self):
        """الربطة 12 لوحًا: في اللوح الواحد 1/12 ربطة."""
        ProductUnit.objects.create(product=self.plank, unit=self.bundle,
                                   per_stock_unit=D('0.083333333'))
        self.assertEqual(to_stock_qty(self.plank, D('2'), self.bundle).quantize(D('0.001')), D('24.000'))
        self.assertEqual(quantize_qty(from_stock_qty(self.plank, D('24'), self.bundle)), D('2.000'))

    def test_factor_for_the_stock_unit_itself_is_refused(self):
        row = ProductUnit(product=self.plank, unit=self.board, per_stock_unit=D('1'))
        with self.assertRaises(ValidationError) as error:
            row.full_clean()
        self.assertIn('وحدة الرصيد نفسها', error.exception.message_dict['unit'][0])

    def test_factor_for_a_unit_the_dimensions_cover_is_refused(self):
        """مصدران للرقم نفسه ممنوعان: عدّل الأبعاد بدل إدخال معامل."""
        sized = Product.objects.create(name='لوح مقاس', stock_unit=self.board,
                                       length_mm=D('2000'), width_mm=D('95'), thickness_mm=D('18'))
        row = ProductUnit(product=sized, unit=self.cubic, per_stock_unit=D('0.004'))
        with self.assertRaises(ValidationError) as error:
            row.full_clean()
        self.assertIn('أبعاد الصنف تحسب هذه الوحدة', error.exception.message_dict['unit'][0])

    def test_same_unit_twice_is_refused(self):
        ProductUnit.objects.create(product=self.plank, unit=self.bundle, per_stock_unit=D('0.083333333'))
        row = ProductUnit(product=self.plank, unit=self.bundle, per_stock_unit=D('0.1'))
        with self.assertRaises(ValidationError) as error:
            row.full_clean()
        self.assertIn('مضافة لهذا الصنف أصلًا', str(error.exception))


class StockUnitLockTests(UnitsTestCase):
    """تغيير وحدة الرصيد يعيد تفسير كل الكميات المحفوظة، فيُمنع بعد أول حركة."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.store = Branch.objects.create(name='مستودع', kind=Branch.Kind.WAREHOUSE)
        cls.plank = Product.objects.create(name='لوح متحرك', stock_unit=cls.board)

    def test_change_allowed_before_any_movement(self):
        self.plank.stock_unit = self.piece
        self.plank.full_clean()
        self.plank.save()
        self.plank.refresh_from_db()
        self.assertEqual(self.plank.stock_unit, self.piece)

    def test_change_refused_after_a_movement(self):
        add_opening_stock(self.store, self.plank, D('5'), timezone.localdate())
        self.plank.stock_unit = self.piece
        with self.assertRaises(ValidationError) as error:
            self.plank.full_clean()
        self.assertIn('لا يمكن تغيير وحدة الرصيد', error.exception.message_dict['stock_unit'][0])

    def test_other_fields_still_editable_after_a_movement(self):
        add_opening_stock(self.store, self.plank, D('5'), timezone.localdate())
        self.plank.default_price = D('20.000')
        self.plank.full_clean()
        self.plank.save()
        self.assertEqual(Product.objects.get(pk=self.plank.pk).default_price, D('20.000'))

    def test_setting_a_unit_for_the_first_time_is_allowed_even_with_movements(self):
        """صنف قديم بلا وحدة رصيد وله حركات: ربطه بوحدة ليس تغييرًا، بل أول تحديد لها."""
        legacy = Product.objects.create(name='صنف قديم بحركات', unit='لوح')
        add_opening_stock(self.store, legacy, D('5'), timezone.localdate())
        legacy.stock_unit = self.board
        legacy.full_clean()
        legacy.save()
        self.assertEqual(Product.objects.get(pk=legacy.pk).stock_unit, self.board)


class UnitLabelTests(UnitsTestCase):
    def test_label_prefers_the_stock_unit(self):
        product = Product.objects.create(name='صنف', unit='نص قديم', stock_unit=self.metre)
        self.assertEqual(product.unit_label, 'متر طولي')

    def test_label_falls_back_to_the_legacy_text(self):
        product = Product.objects.create(name='صنف آخر', unit='نص قديم')
        self.assertEqual(product.unit_label, 'نص قديم')
