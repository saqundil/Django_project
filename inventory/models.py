from django.db import models
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
# Create your models here.
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone

from catalog.models import Branch, Product
from core.models import Cancellable, item_label


class StockMovement(models.Model):
    class Kind(models.TextChoices):
        OPENING = 'opening', 'رصيد افتتاحي'
        RECEIPT = 'receipt', 'تنزيل بضاعة'
        TRANSFER_IN = 'transfer_in', 'تحويل وارد'
        TRANSFER_OUT = 'transfer_out', 'تحويل صادر'
        SALE = 'sale', 'بيع'
        ADJUSTMENT = 'adjustment', 'تسوية جرد'

    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, verbose_name='الفرع')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='الصنف')
    date = models.DateField('التاريخ', default=timezone.localdate)
    qty = models.DecimalField('الكمية', max_digits=12, decimal_places=3)
    kind = models.CharField('نوع الحركة', max_length=20, choices=Kind.choices)

    # المستند الذي ولّد الحركة (فاتورة، سند تنزيل، تحويل...)
    content_type = models.ForeignKey(
        ContentType, on_delete=models.PROTECT, null=True, blank=True, verbose_name='نوع المستند'
    )
    object_id = models.PositiveBigIntegerField('رقم المستند', null=True, blank=True)
    source = GenericForeignKey('content_type', 'object_id')

    note = models.CharField('ملاحظة', max_length=255, blank=True)
    created_at = models.DateTimeField('وقت التسجيل', auto_now_add=True)

    class Meta:
        verbose_name = 'حركة مخزون'
        verbose_name_plural = 'حركات المخزون'
        ordering = ['-date', '-id']
        permissions = [('export_stock_report', 'يمكنه طباعة وتصدير تقرير المخزون')]
        indexes = [
            models.Index(fields=['branch', 'product', 'date']),
            models.Index(fields=['content_type', 'object_id']),
        ]

    def __str__(self):
        return f'{self.get_kind_display()} | {self.product} | {self.qty}'

positive_qty = MinValueValidator(Decimal('0.001'), 'الكمية يجب أن تكون أكبر من صفر.')


class Receipt(Cancellable):
    has_stock_movements = True

    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, verbose_name='الفرع المستلِم')
    date = models.DateField('التاريخ', default=timezone.localdate)
    source_note = models.CharField('المصدر', max_length=255, blank=True,
                                   help_text='من أين جاءت البضاعة: مورد، شحنة، رقم بوليصة...')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, editable=False, verbose_name='أدخله')
    created_at = models.DateTimeField('وقت الإدخال', auto_now_add=True)

    class Meta:
        verbose_name = 'سند تنزيل'
        verbose_name_plural = 'سندات التنزيل'
        ordering = ['-date', '-id']
        permissions = [('cancel_receipt', 'يمكنه إلغاء سند التنزيل')]

    def __str__(self):
        return f'سند تنزيل #{self.pk} - {self.branch}'


class ReceiptItem(models.Model):
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='الصنف')
    qty = models.DecimalField('الكمية', max_digits=12, decimal_places=3, validators=[positive_qty])

    class Meta:
        verbose_name = 'بند'
        verbose_name_plural = 'البنود'

    def __str__(self):
        return item_label(self)


class Transfer(Cancellable):
    has_stock_movements = True

    from_branch = models.ForeignKey(Branch, on_delete=models.PROTECT,
                                    related_name='transfers_out', verbose_name='من فرع')
    to_branch = models.ForeignKey(Branch, on_delete=models.PROTECT,
                                  related_name='transfers_in', verbose_name='إلى فرع')
    date = models.DateField('التاريخ', default=timezone.localdate)
    note = models.CharField('ملاحظة', max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, editable=False, verbose_name='أدخله')
    created_at = models.DateTimeField('وقت الإدخال', auto_now_add=True)

    class Meta:
        verbose_name = 'تحويل'
        verbose_name_plural = 'التحويلات بين الفروع'
        ordering = ['-date', '-id']
        permissions = [('cancel_transfer', 'يمكنه إلغاء التحويل')]

    def __str__(self):
        return f'تحويل #{self.pk}: {self.from_branch} ← {self.to_branch}'

    def clean(self):
        if self.from_branch_id and self.from_branch_id == self.to_branch_id:
            raise ValidationError('لا يمكن التحويل من الفرع إلى نفسه.')


class TransferItem(models.Model):
    transfer = models.ForeignKey(Transfer, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='الصنف')
    qty = models.DecimalField('الكمية', max_digits=12, decimal_places=3, validators=[positive_qty])

    class Meta:
        verbose_name = 'بند'
        verbose_name_plural = 'البنود'

    def __str__(self):
        return item_label(self)
