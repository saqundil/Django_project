from django.db import models

# Create your models here.
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from core.models import Cancellable, item_label

ZERO = Decimal('0')
positive = MinValueValidator(Decimal('0.001'), 'القيمة يجب أن تكون أكبر من صفر.')
not_negative = MinValueValidator(ZERO, 'القيمة لا يمكن أن تكون سالبة.')


class Sale(Cancellable):
    has_stock_movements = True

    class Kind(models.TextChoices):
        CASH = 'cash', 'كاش'
        CREDIT = 'credit', 'على الحساب'

    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, verbose_name='الفرع')
    kind = models.CharField('نوع البيع', max_length=10, choices=Kind.choices, default=Kind.CASH)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True,
                                 related_name='sales', verbose_name='الزبون')
    date = models.DateField('التاريخ', default=timezone.localdate)
    discount = models.DecimalField('الخصم', max_digits=12, decimal_places=3, default=0,
                                   validators=[not_negative])
    paid_at_sale = models.DecimalField(
        'المدفوع عند البيع', max_digits=12, decimal_places=3, default=0, validators=[not_negative],
        help_text='لبيع الحساب فقط: ما دفعه الزبون وقت استلام البضاعة',
    )
    total = models.DecimalField('الإجمالي', max_digits=12, decimal_places=3, default=0, editable=False)
    note = models.CharField('ملاحظة', max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, editable=False, verbose_name='أدخله')
    created_at = models.DateTimeField('وقت الإدخال', auto_now_add=True)

    class Meta:
        verbose_name = 'فاتورة بيع'
        verbose_name_plural = 'فواتير البيع'
        ordering = ['-date', '-id']
        permissions = [
            ('cancel_sale', 'يمكنه إلغاء فاتورة البيع'),
            # بدونها: تاريخ الفاتورة بين اليوم و settings.SALES_BACKDATE_DAYS يومًا قبله (sales/forms.py)
            ('backdate_sale', 'يمكنه إدخال فاتورة بتاريخ قديم بلا حد'),
            # بدونها: لا بيع بأكثر من رصيد الفرع (sales/services.py: post_sale، H2 في تقرير الفحص)
            ('allow_negative_stock', 'يمكنه البيع بكمية أكبر من رصيد الفرع'),
        ]
        indexes = [models.Index(fields=['date'], name='sale_date_idx')]   # مؤشرات الرئيسية بالتاريخ
        # حزام أمان في قاعدة البيانات نفسها، خلف التحقق في sales/services.py: validate_sale_amounts.
        # "المدفوع ≤ الإجمالي" ليس هنا عمدًا: الفاتورة تُحفظ أولًا بإجمالي 0 ثم تُضاف بنودها ثم يُحسب الإجمالي،
        # فالقيد كان سيرفض كل فاتورة حساب فيها مدفوع. هذه القاعدة في validate_sale_amounts وحدها.
        constraints = [
            models.CheckConstraint(condition=models.Q(discount__gte=0), name='sale_discount_not_negative',
                                   violation_error_message='الخصم لا يمكن أن يكون سالبًا.'),
            models.CheckConstraint(condition=models.Q(paid_at_sale__gte=0), name='sale_paid_not_negative',
                                   violation_error_message='المدفوع عند البيع لا يمكن أن يكون سالبًا.'),
            models.CheckConstraint(condition=models.Q(total__gte=0), name='sale_total_not_negative',
                                   violation_error_message='إجمالي الفاتورة لا يمكن أن يكون سالبًا.'),
            models.CheckConstraint(condition=models.Q(kind='credit') | models.Q(paid_at_sale=0),
                                   name='sale_cash_has_no_paid_at_sale',
                                   violation_error_message='المدفوع عند البيع لبيع الحساب فقط.'),
        ]

    def __str__(self):
        return f'فاتورة #{self.pk}'

    def get_absolute_url(self):
        """صفحة الفاتورة في شاشة البيع (مع الطباعة)، لا صفحتها في لوحة الإدارة."""
        return reverse('sales:detail', args=[self.pk])

    def cancel_blocker(self):
        """الفاتورة التي لها مرتجع نشط لا تُلغى: إلغاؤها كان سيُبقي المرتجع يُعيد بضاعة ومالًا لفاتورة لا أثر لها."""
        numbers = list(self.returns.filter(status=self.Status.ACTIVE).values_list('pk', flat=True))
        if numbers:
            listed = '، '.join(f'#{n}' for n in numbers)
            return f'لا يمكن إلغاء هذه الفاتورة: لها مرتجعات نشطة ({listed}). ألغِ المرتجعات أولًا.'
        return None

    def clean(self):
        if self.kind == self.Kind.CREDIT and not self.customer_id:
            raise ValidationError({'customer': 'بيع الحساب يحتاج زبونًا.'})
        if self.kind == self.Kind.CASH and self.paid_at_sale:
            raise ValidationError({'paid_at_sale': 'هذا الحقل لبيع الحساب فقط، فالبيع الكاش مدفوع كاملًا.'})


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='الصنف')
    qty = models.DecimalField('الكمية', max_digits=12, decimal_places=3, validators=[positive])
    unit_price = models.DecimalField('سعر الوحدة', max_digits=12, decimal_places=3,
                                     validators=[not_negative])
    line_total = models.DecimalField('المجموع', max_digits=12, decimal_places=3, default=0,
                                     editable=False)

    class Meta:
        verbose_name = 'بند'
        verbose_name_plural = 'البنود'
        constraints = [
            models.CheckConstraint(condition=models.Q(qty__gt=0), name='saleitem_qty_positive',
                                   violation_error_message='الكمية يجب أن تكون أكبر من صفر.'),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name='saleitem_price_not_negative',
                                   violation_error_message='السعر لا يمكن أن يكون سالبًا.'),
            models.CheckConstraint(condition=models.Q(line_total__gte=0), name='saleitem_total_not_negative',
                                   violation_error_message='مجموع البند لا يمكن أن يكون سالبًا.'),
        ]

    def __str__(self):
        return item_label(self)

    def save(self, *args, **kwargs):
        qty = Decimal(str(self.qty))
        unit_price = Decimal(str(self.unit_price))
        self.line_total = (qty * unit_price).quantize(Decimal('0.001'), rounding=ROUND_HALF_UP)
        super().save(*args, **kwargs)

class Payment(Cancellable):
    class Method(models.TextChoices):
        CASH = 'cash', 'نقدًا'
        CHEQUE = 'cheque', 'شيك'
        TRANSFER = 'transfer', 'تحويل بنكي'

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='payments', verbose_name='الزبون')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, verbose_name='الفرع المستلِم')
    date = models.DateField('التاريخ', default=timezone.localdate)
    amount = models.DecimalField('المبلغ', max_digits=12, decimal_places=3, validators=[positive])
    method = models.CharField('طريقة الدفع', max_length=10, choices=Method.choices, default=Method.CASH)
    note = models.CharField('ملاحظة', max_length=255, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, editable=False, verbose_name='أدخله')
    created_at = models.DateTimeField('وقت الإدخال', auto_now_add=True)

    class Meta:
        verbose_name = 'دفعة'
        verbose_name_plural = 'الدفعات'
        ordering = ['-date', '-id']
        permissions = [('cancel_payment', 'يمكنه إلغاء الدفعة')]
        indexes = [models.Index(fields=['date'], name='payment_date_idx')]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name='payment_amount_positive',
                                   violation_error_message='مبلغ الدفعة يجب أن يكون أكبر من صفر.'),
        ]

    def __str__(self):
        return f'دفعة #{self.pk} - {self.customer} - {self.amount}'


class SaleReturn(Cancellable):
    """مرتجع مبيعات جزئي أو كامل من فاتورة واحدة (H5 في تقرير الفحص). يُنشأ من صفحة الفاتورة فقط
    (sales/views.py: new_return) عبر sales/services.py: create_sale_return، ويُلغى ولا يُحذف.
      - البضاعة تعود لفرع الفاتورة نفسه (حركة مخزون موجبة).
      - فاتورة الحساب: قيمة المرتجع تُنقص رصيد الزبون. الفاتورة الكاش: قيمته نقد يُعاد للزبون.
      - القيمة بسعر البيع بعد حصة البند من خصم الفاتورة، ولا يتجاوز مجموع المرتجعات إجمالي الفاتورة."""
    has_stock_movements = True

    sale = models.ForeignKey(Sale, on_delete=models.PROTECT, related_name='returns', verbose_name='الفاتورة')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, editable=False, verbose_name='الفرع')
    date = models.DateField('تاريخ الإرجاع', default=timezone.localdate)
    reason = models.CharField('سبب الإرجاع', max_length=255)
    total = models.DecimalField('قيمة المرتجع', max_digits=12, decimal_places=3, default=0, editable=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, editable=False, verbose_name='أدخله')
    created_at = models.DateTimeField('وقت الإدخال', auto_now_add=True)

    class Meta:
        verbose_name = 'مرتجع مبيعات'
        verbose_name_plural = 'مرتجعات المبيعات'
        ordering = ['-date', '-id']
        permissions = [('cancel_salereturn', 'يمكنه إلغاء مرتجع المبيعات')]
        indexes = [models.Index(fields=['date'], name='salereturn_date_idx')]
        constraints = [
            models.CheckConstraint(condition=models.Q(total__gte=0), name='salereturn_total_not_negative',
                                   violation_error_message='قيمة المرتجع لا يمكن أن تكون سالبة.'),
        ]

    def __str__(self):
        return f'مرتجع #{self.pk}'

    @property
    def is_credit(self):
        return self.sale.kind == Sale.Kind.CREDIT

    @property
    def refund_label(self):
        return 'يُخصم من رصيد الزبون' if self.is_credit else 'نقدًا للزبون'


class SaleReturnItem(models.Model):
    sale_return = models.ForeignKey(SaleReturn, on_delete=models.CASCADE, related_name='items')
    sale_item = models.ForeignKey(SaleItem, on_delete=models.PROTECT, related_name='return_items',
                                  verbose_name='بند الفاتورة')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, editable=False, verbose_name='الصنف')
    qty = models.DecimalField('الكمية المرتجعة', max_digits=12, decimal_places=3, validators=[positive])
    unit_price = models.DecimalField('سعر البيع', max_digits=12, decimal_places=3, editable=False)
    line_total = models.DecimalField('القيمة بعد الخصم', max_digits=12, decimal_places=3, default=0,
                                     editable=False)

    class Meta:
        verbose_name = 'بند مرتجع'
        verbose_name_plural = 'بنود المرتجع'
        constraints = [
            models.CheckConstraint(condition=models.Q(qty__gt=0), name='salereturnitem_qty_positive',
                                   violation_error_message='الكمية يجب أن تكون أكبر من صفر.'),
            models.CheckConstraint(condition=models.Q(line_total__gte=0), name='salereturnitem_total_not_negative',
                                   violation_error_message='قيمة البند لا يمكن أن تكون سالبة.'),
            models.UniqueConstraint(fields=['sale_return', 'sale_item'], name='salereturn_item_once'),
        ]

    def __str__(self):
        return item_label(self)


class PosSubmission(models.Model):
    """رمز فريد لكل نموذج فاتورة في شاشة البيع، يمنع إنشاء فاتورتين من نفس النموذج
    (ضغطتان سريعتان أو إعادة إرسال). جدول مستقل حتى لا يدخل الرمز في سجل التعديلات."""
    token = models.UUIDField('رمز النموذج', unique=True)
    sale = models.OneToOneField(Sale, on_delete=models.CASCADE, null=True, related_name='pos_submission')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'إرسال من شاشة البيع'
        verbose_name_plural = 'إرسالات شاشة البيع'

    def __str__(self):
        return str(self.token)
