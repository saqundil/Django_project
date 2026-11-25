from django.db import models


class Branch(models.Model):
    class Kind(models.TextChoices):
        WAREHOUSE = 'warehouse', 'مستودع'
        SHOP = 'shop', 'فرع'

    name = models.CharField('الاسم', max_length=100, unique=True)
    kind = models.CharField('النوع', max_length=20, choices=Kind.choices, default=Kind.SHOP)
    is_active = models.BooleanField('فعّال', default=True)

    class Meta:
        verbose_name = 'فرع'
        verbose_name_plural = 'الفروع'
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField('اسم الصنف', max_length=150, unique=True)
    category = models.CharField('الفئة', max_length=100, blank=True)
    unit = models.CharField('الوحدة', max_length=30, default='لوح')
    default_price = models.DecimalField('السعر الافتراضي', max_digits=12, decimal_places=3, default=0)
    is_active = models.BooleanField('فعّال', default=True)
    notes = models.TextField('ملاحظات', blank=True)

    class Meta:
        verbose_name = 'صنف'
        verbose_name_plural = 'الأصناف'
        ordering = ['name']

    def __str__(self):
        return self.name


class Customer(models.Model):
    name = models.CharField('اسم الزبون', max_length=150)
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

    def __str__(self):
        return self.name