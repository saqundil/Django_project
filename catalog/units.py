"""قواعد التحويل بين الوحدات. هذا هو المصدر الوحيد لأي تحويل في النظام.

القاعدة الأساسية: لا تُجمع ولا تُحوَّل كمية بين وحدتين دون قاعدة صريحة. الكمية التي لا قاعدة لها تبقى
ظاهرة كـ "غير قابلة للتحويل" (الدوال هنا تعيد None)، ولا تُعدّ صفرًا ولا تُحذف.

ترتيب القواعد في measure_per_stock_unit:
  1. الوحدة نفسها هي وحدة الرصيد ← 1.
  2. أبعاد الصنف تحسبها (الطول والمساحة والحجم من مقاسات القطعة) ← الحساب من الأبعاد.
  3. معامل صريح أدخله المستخدم في ProductUnit ← المعامل.
  4. غير ذلك ← None، أي "غير قابلة للتحويل".
القاعدتان 2 و3 لا تتعارضان: ProductUnit.clean يرفض إدخال معامل لوحدة تحسبها الأبعاد.

الأبعاد بالمليمتر، والتحويل إلى المتر عند الحساب فقط. والحساب كله بـ Decimal بدقة كاملة: التقريب لثلاث
خانات يقع عند تخزين كمية رصيد وحده (quantize_qty)، لا داخل التحويل.
"""
from decimal import ROUND_HALF_UP, Decimal

from .models import ProductUnit, Unit

QTY_PLACES = Decimal('0.001')          # الكميات محفوظة بثلاث خانات في كل الجداول
MM_PER_M = Decimal('1000')
# أقصى نسبة فقدان مسموحة حين تُخزَّن القطعة بوحدة رصيد غير "عدد" (المتر المكعب مثلًا) بثلاث خانات
MAX_STOCK_UNIT_LOSS = Decimal('0.001')   # 0.1%


def _metres(value):
    return Decimal(value) / MM_PER_M if value else None


def _dimension_measure(product, dimension):
    """مقدار القطعة الواحدة بالوحدة المترية لهذا النوع، من الأبعاد وحدها. None إن نقص بعد لازم.

    "القطعة" هنا هي الصنف ذو الأبعاد الثلاثة: لوح 2000×95×18 مم طوله 2 م، ومساحته 0.19 م²، وحجمه 0.00342 م³.
    """
    length, width, thickness = _metres(product.length_mm), _metres(product.width_mm), _metres(product.thickness_mm)
    if dimension == Unit.Dimension.LENGTH and length:
        return length
    if dimension == Unit.Dimension.AREA and length and width:
        return length * width
    if dimension == Unit.Dimension.VOLUME and length and width and thickness:
        return length * width * thickness
    return None


def derived_per_stock_unit(product, unit):
    """المقدار بهذه الوحدة في وحدة رصيد واحدة، محسوبًا من الأبعاد. None إن تعذّر.

    الاشتقاق يختلف بنوع وحدة الرصيد، لأن "وحدة الرصيد الواحدة" شيء مختلف في كل حالة:
      - عدد (قطعة أو لوح): القطعة بأبعادها الثلاثة.   لوح 2000×95×18 ← 2 م، 0.19 م²، 0.00342 م³
      - طول (متر طولي): متر واحد من المقطع نفسه.      خشب 100×50 ← 0.1 م²، 0.005 م³ لكل متر طولي
      - مساحة (متر مربع): متر مربع واحد بالسماكة.      لوح سماكته 18 مم ← 0.018 م³ لكل متر مربع
      - حجم (متر مكعب): لا شيء يُشتق منه.
    ووحدة من نوع "عدد" لا تُشتق أبدًا (قطعة ↔ لوح يحتاج معاملًا صريحًا)، لأن الأبعاد لا تقول كم قطعة في اللوح.
    """
    if not product.stock_unit_id or unit.dimension == Unit.Dimension.COUNT:
        return None
    stock_dimension = product.stock_unit.dimension
    if stock_dimension == Unit.Dimension.COUNT:
        return _dimension_measure(product, unit.dimension)
    width, thickness = _metres(product.width_mm), _metres(product.thickness_mm)
    if stock_dimension == Unit.Dimension.LENGTH:
        if unit.dimension == Unit.Dimension.AREA and width:
            return width
        if unit.dimension == Unit.Dimension.VOLUME and width and thickness:
            return width * thickness
    elif stock_dimension == Unit.Dimension.AREA:
        if unit.dimension == Unit.Dimension.VOLUME and thickness:
            return thickness
    return None


def measure_per_stock_unit(product, unit):
    """كم من `unit` في وحدة رصيد واحدة من `product`. None = غير قابلة للتحويل."""
    if not product.stock_unit_id:
        return None
    if product.stock_unit_id == unit.pk:
        return Decimal('1')
    derived = derived_per_stock_unit(product, unit)
    if derived is not None:
        return derived
    row = ProductUnit.objects.filter(product=product, unit=unit).first()
    return row.per_stock_unit if row else None


def quantize_qty(value):
    """تقريب كمية لثلاث خانات، كما تُخزَّن في الجداول. يُستدعى عند التخزين وحده.

    دوال التحويل تعيد الرقم بدقته الكاملة عمدًا: قطعة 2000×95×18 مم حجمها 0.003420 م³، وتقريبه إلى
    0.003 يضيّع 12% من سعرها لو سُعِّرت بالمتر المكعب. فالتقريب في آخر خطوة وحدها، عند كتابة كمية رصيد.
    """
    return Decimal(value).quantize(QTY_PLACES, rounding=ROUND_HALF_UP)


def to_stock_qty(product, qty, unit):
    """كمية بوحدة `unit` ← كمية بوحدة الرصيد، بدقة كاملة. None = غير قابلة للتحويل."""
    measure = measure_per_stock_unit(product, unit)
    if measure is None or measure == 0:
        return None
    return Decimal(qty) / measure


def from_stock_qty(product, qty, unit):
    """كمية بوحدة الرصيد ← كمية بوحدة `unit`، بدقة كاملة. None = غير قابلة للتحويل."""
    measure = measure_per_stock_unit(product, unit)
    if measure is None:
        return None
    return Decimal(qty) * measure


def convert(product, qty, from_unit, to_unit):
    """تحويل كمية بين أي وحدتين لهذا الصنف، مرورًا بوحدة الرصيد. None = غير قابلة للتحويل."""
    if from_unit.pk == to_unit.pk:
        return Decimal(qty)
    source = measure_per_stock_unit(product, from_unit)
    target = measure_per_stock_unit(product, to_unit)
    if source is None or target is None or source == 0:
        return None
    return Decimal(qty) / source * target


def stock_unit_loss(product, unit):
    """نسبة ما يضيع من القطعة الواحدة لو صارت `unit` وحدة الرصيد وخُزِّنت بثلاث خانات. None إن لا أبعاد.

    مثال: قطعة 2000×95×18 مم حجمها 0.003420 م³، وتُخزَّن 0.003 م³، فالضائع 12.28% ← المتر المكعب
    لا يصلح وحدة رصيد لها. وبوحدة "قطعة" لا ضياع أصلًا، والحجم يبقى متاحًا للبيع والشراء بالتحويل.
    """
    if unit.dimension == Unit.Dimension.COUNT:
        return Decimal('0')
    measure = _dimension_measure(product, unit.dimension)
    if measure is None or measure == 0:
        return None
    stored = measure.quantize(QTY_PLACES, rounding=ROUND_HALF_UP)
    return abs(measure - stored) / measure


def check_stock_unit(product):
    """رسالة الخطأ إن كانت وحدة الرصيد المختارة تفقد دقة أكثر من المسموح، وإلا None."""
    if not product.stock_unit_id:
        return None
    loss = stock_unit_loss(product, product.stock_unit)
    if loss is None or loss <= MAX_STOCK_UNIT_LOSS:
        return None
    measure = _dimension_measure(product, product.stock_unit.dimension)
    stored = measure.quantize(QTY_PLACES, rounding=ROUND_HALF_UP)
    percent = (loss * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return (
        f'وحدة الرصيد "{product.stock_unit}" تفقد دقة الكميات: القطعة بأبعادها تساوي {measure:f} '
        f'{product.stock_unit}، وتُخزَّن {stored:f}، أي فرق {percent:f}%. '
        f'اجعل وحدة الرصيد من نوع "عدد" (قطعة أو لوح)، واستعمل "{product.stock_unit}" '
        f'وحدة بيع وشراء بالتحويل من الأبعاد.'
    )
