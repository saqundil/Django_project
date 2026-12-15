import re
from decimal import Decimal

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from core.text import normalize_arabic


def normalize_phone(value):
    """صيغة موحّدة للهاتف: بلا مسافات أو شرطات أو أقواس، والبادئة +962 أو 00962 تصير 0.
    مثال: '+962 79 111-2233' → '0791112233'."""
    value = re.sub(r'[\s\-()]', '', value or '')
    for prefix in ('+962', '00962'):
        if value.startswith(prefix):
            return '0' + value[len(prefix):]
    return value


PHONE_TAKEN_MESSAGE = 'يوجد زبون آخر مسجّل بنفس رقم الهاتف. ابحث عنه في قائمة الزبائن بدل إضافته من جديد.'


class Branch(models.Model):
    class Kind(models.TextChoices):
        WAREHOUSE = 'warehouse', 'مستودع'
        SHOP = 'shop', 'فرع'

    name = models.CharField('الاسم', max_length=100, unique=True)
    kind = models.CharField('النوع', max_length=20, choices=Kind.choices, default=Kind.SHOP)
    is_active = models.BooleanField('فعّال', default=True)
    # المستخدمون المسندون للفرع. يُستعمل في موضعين:
    #   - دور "مشاهد المخزن فقط": يرى فروعه المسندة وحدها في كل شيء (core/permissions.py).
    #   - أرقام الرئيسية لمن لا يملك catalog.view_all_branches (مثل البائع): فروعه المسندة فقط (core/kpis.py).
    # لا يقيّد البيع ولا قوائم الفواتير: البائع يبيع من كل الفروع ويرى فواتيرها.
    users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='assigned_branches',
                                   verbose_name='المستخدمون المسندون')

    class Meta:
        verbose_name = 'فرع'
        verbose_name_plural = 'الفروع'
        ordering = ['name']
        # من لا يملكها يرى في الرئيسية أرقام فروعه المسندة فقط (users أعلاه). core/kpis.py: dashboard_branch_ids
        permissions = [('view_all_branches', 'يرى أرقام كل الفروع في الرئيسية')]

    def __str__(self):
        return self.name


class Unit(models.Model):
    """وحدة قياس مضبوطة، بدل النص الحر. النوع (عدد/طول/مساحة/حجم) هو ما يسمح بالتحويل من الأبعاد.

    لا يُجمع شيء بين وحدتين من نوعين مختلفين إلا عبر أبعاد الصنف أو معامل صريح له (catalog/units.py).
    """

    class Dimension(models.TextChoices):
        COUNT = 'count', 'عدد'
        LENGTH = 'length', 'طول'
        AREA = 'area', 'مساحة'
        VOLUME = 'volume', 'حجم'

    name = models.CharField('الاسم', max_length=30, unique=True)
    dimension = models.CharField('النوع', max_length=10, choices=Dimension.choices, default=Dimension.COUNT,
                                 help_text='عدد: قطعة أو لوح. طول: متر طولي. مساحة: متر مربع. حجم: متر مكعب.')
    is_active = models.BooleanField('فعّال', default=True)

    class Meta:
        verbose_name = 'وحدة'
        verbose_name_plural = 'الوحدات'
        ordering = ['dimension', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField('اسم الصنف', max_length=150, unique=True)
    search_name = models.CharField('الاسم للبحث', max_length=150, blank=True, editable=False, db_index=True,
                                   help_text='الاسم بعد توحيد الحروف العربية، يُملأ تلقائيًا')
    category = models.CharField('الفئة', max_length=100, blank=True)
    # الوحدة النصية القديمة: تبقى للقراءة وحدها حتى تُحوَّل كل الأصناف (أمر convert_units)، ثم تصير سجلًا
    # تاريخيًا لا غير. العرض يستعمل unit_label، فيُظهرها ما دامت وحدة الرصيد فارغة.
    unit = models.CharField('الوحدة (النص القديم)', max_length=30, default='لوح', editable=False)
    stock_unit = models.ForeignKey(
        Unit, verbose_name='وحدة الرصيد', on_delete=models.PROTECT, null=True, related_name='products',
        help_text='كل كميات هذا الصنف محفوظة بها: الرصيد والسندات والفواتير. '
                  'الوحدات الأخرى (متر طولي أو مربع أو مكعب) للبيع والشراء بالتحويل. '
                  'لا تتغيّر بعد أول حركة مخزون.',
    )
    length_mm = models.DecimalField('الطول (مم)', max_digits=10, decimal_places=2, null=True, blank=True,
                                    validators=[MinValueValidator(Decimal('0.01'), 'القياس يجب أن يكون أكبر من صفر.')])
    width_mm = models.DecimalField('العرض (مم)', max_digits=10, decimal_places=2, null=True, blank=True,
                                   validators=[MinValueValidator(Decimal('0.01'), 'القياس يجب أن يكون أكبر من صفر.')])
    thickness_mm = models.DecimalField('السماكة (مم)', max_digits=10, decimal_places=2, null=True, blank=True,
                                       validators=[MinValueValidator(Decimal('0.01'), 'القياس يجب أن يكون أكبر من صفر.')])
    default_price = models.DecimalField('السعر الافتراضي', max_digits=12, decimal_places=3, default=0)
    reorder_level = models.DecimalField(
        'حد إعادة الطلب', max_digits=12, decimal_places=3, default=0,
        validators=[MinValueValidator(Decimal('0'), 'القيمة لا يمكن أن تكون سالبة.')],
        help_text='حين يصل رصيد الصنف في فرع إلى هذا الحد أو أقل يظهر في الرئيسية "قارب النفاد". 0 = بلا تنبيه.',
    )
    is_active = models.BooleanField('فعّال', default=True)
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'صنف'
        verbose_name_plural = 'الأصناف'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.search_name = normalize_arabic(self.name)
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'name' in update_fields:
            kwargs['update_fields'] = {*update_fields, 'search_name'}
        super().save(*args, **kwargs)

    @property
    def unit_label(self):
        """اسم الوحدة للعرض: وحدة الرصيد إن وُجدت، وإلا النص القديم. تُستعمل في كل الشاشات والطباعة."""
        return self.stock_unit.name if self.stock_unit_id else self.unit

    def has_movements(self):
        movement = apps.get_model('inventory', 'StockMovement')
        return movement.objects.filter(product=self).exists()

    def clean(self):
        from .units import check_stock_unit   # تجنّب استيراد دائري: units يستورد النماذج

        if self.pk and self.stock_unit_id is not None:
            before = Product.objects.filter(pk=self.pk).values_list('stock_unit_id', flat=True).first()
            # تغيير وحدة الرصيد يعيد تفسير كل الكميات المحفوظة، فيُمنع بعد أول حركة.
            if before is not None and before != self.stock_unit_id and self.has_movements():
                raise ValidationError({'stock_unit': STOCK_UNIT_LOCKED_MESSAGE})
        error = check_stock_unit(self)
        if error:
            raise ValidationError({'stock_unit': error})


STOCK_UNIT_LOCKED_MESSAGE = (
    'لا يمكن تغيير وحدة الرصيد لصنف له حركات مخزون، لأن كل الكميات المحفوظة مسجّلة بها. '
    'أنشئ صنفًا جديدًا بالوحدة المطلوبة، أو أضف الوحدة الأخرى كوحدة بيع وشراء بالتحويل.'
)


class ProductUnit(models.Model):
    """وحدة بيع أو شراء إضافية لصنف، بمعامل صريح يُدخله المستخدم.

    تُستعمل حين لا تكفي الأبعاد: مثل "ربطة = 12 لوحًا". أما ما تحسبه الأبعاد (الطول والمساحة والحجم)
    فيُرفض إدخاله هنا، حتى لا يوجد مصدران للرقم نفسه.
    """

    product = models.ForeignKey(Product, verbose_name='الصنف', on_delete=models.CASCADE, related_name='alt_units')
    unit = models.ForeignKey(Unit, verbose_name='الوحدة', on_delete=models.PROTECT, related_name='product_units')
    per_stock_unit = models.DecimalField(
        'المقدار في وحدة رصيد واحدة', max_digits=18, decimal_places=9,
        validators=[MinValueValidator(Decimal('0.000000001'), 'المعامل يجب أن يكون أكبر من صفر.')],
        help_text='كم من هذه الوحدة في وحدة رصيد واحدة. مثال: وحدة الرصيد "لوح" والوحدة "ربطة" '
                  'والربطة 12 لوحًا ← المقدار 0.083333333 (ربطة واحدة لكل لوح).',
    )

    class Meta:
        verbose_name = 'وحدة بيع وشراء'
        verbose_name_plural = 'وحدات البيع والشراء'
        ordering = ['product', 'unit']
        constraints = [
            models.UniqueConstraint(fields=['product', 'unit'], name='unique_product_unit',
                                    violation_error_message='هذه الوحدة مضافة لهذا الصنف أصلًا.'),
        ]

    def __str__(self):
        return f'{self.product} / {self.unit}'

    def clean(self):
        from .units import derived_per_stock_unit

        if self.product_id and self.unit_id:
            if self.product.stock_unit_id == self.unit_id:
                raise ValidationError({'unit': 'هذه وحدة الرصيد نفسها، ولا تحتاج معاملًا.'})
            if derived_per_stock_unit(self.product, self.unit) is not None:
                raise ValidationError({'unit': 'أبعاد الصنف تحسب هذه الوحدة وحدها. عدّل الأبعاد بدل إدخال معامل.'})


class Customer(models.Model):
    name = models.CharField('اسم الزبون', max_length=150)
    search_name = models.CharField('الاسم للبحث', max_length=150, blank=True, editable=False, db_index=True,
                                   help_text='الاسم بعد توحيد الحروف العربية، يُملأ تلقائيًا')
    phone = models.CharField('الهاتف', max_length=30, blank=True)
    opening_balance = models.DecimalField(
        'الرصيد الافتتاحي', max_digits=12, decimal_places=3, default=0,
        help_text='المبلغ المستحق على الزبون قبل بدء العمل على النظام',
    )
    is_active = models.BooleanField('فعّال', default=True)
    notes = models.TextField('ملاحظات', blank=True)
    created_at = models.DateTimeField('تاريخ الإضافة', auto_now_add=True)

    class Meta:
        verbose_name = 'زبون'
        verbose_name_plural = 'الزبائن'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(
                fields=['phone'], condition=~models.Q(phone=''), name='unique_customer_phone',
                violation_error_message=PHONE_TAKEN_MESSAGE,
            ),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.phone = normalize_phone(self.phone)
        self.search_name = normalize_arabic(self.name)
        update_fields = kwargs.get('update_fields')
        if update_fields is not None and 'name' in update_fields:
            kwargs['update_fields'] = {*update_fields, 'search_name'}
        super().save(*args, **kwargs)

    def clean(self):
        # التوحيد قبل التحقق، حتى يعمل قيد عدم التكرار على الصيغة الموحّدة
        self.phone = normalize_phone(self.phone)
        # القيد المشروط يرفع خطأً عامًا أعلى النموذج، فنتحقق هنا لتظهر الرسالة تحت حقل الهاتف.
        # وحين يُرفع الخطأ هنا يتخطى Django فحص القيد نفسه، فلا تتكرر الرسالة.
        if self.phone:
            others = Customer.objects.filter(phone=self.phone).exclude(pk=self.pk)
            if others.exists():
                raise ValidationError({'phone': PHONE_TAKEN_MESSAGE})