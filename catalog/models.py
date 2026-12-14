import re
from decimal import Decimal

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


class Product(models.Model):
    name = models.CharField('اسم الصنف', max_length=150, unique=True)
    search_name = models.CharField('الاسم للبحث', max_length=150, blank=True, editable=False, db_index=True,
                                   help_text='الاسم بعد توحيد الحروف العربية، يُملأ تلقائيًا')
    category = models.CharField('الفئة', max_length=100, blank=True)
    unit = models.CharField('الوحدة', max_length=30, default='لوح')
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