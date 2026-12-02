from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class Cancellable(models.Model):
    """مستند يمكن إلغاؤه بدل حذفه: يبقى في السجلات، ويُلغى أثره على المخزون والأرصدة."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        CANCELLED = 'cancelled', 'ملغى'

    status = models.CharField('الحالة', max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False, db_index=True)
    cancelled_at = models.DateTimeField('وقت الإلغاء', null=True, blank=True, editable=False)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                                     editable=False, related_name='+', verbose_name='ألغاه')
    cancel_reason = models.TextField('سبب الإلغاء', blank=True, editable=False)

    # المستندات التي تولّد حركات مخزون تضبطه True، فيحذف الإلغاءُ حركاتها.
    has_stock_movements = False

    class Meta:
        abstract = True

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED


def item_label(item):
    """نص بند المستند: اسم الصنف والكمية بلا أصفار زائدة، مثل "خشب زان × 5"."""
    qty = '' if item.qty is None else format(item.qty.normalize(), 'f')
    return f'{item.product} × {qty}' if item.product_id else f'× {qty}'


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = 'create', 'إنشاء'
        UPDATE = 'update', 'تعديل'
        CANCEL = 'cancel', 'إلغاء'
        DELETE = 'delete', 'حذف'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                             related_name='+', verbose_name='المستخدم')
    action = models.CharField('العملية', max_length=10, choices=Action.choices)
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT, verbose_name='نوع المستند')
    object_id = models.PositiveBigIntegerField('رقم المستند')
    object_repr = models.CharField('المستند', max_length=255)
    changes = models.JSONField('التغييرات', default=dict, blank=True, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField('الوقت', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'سجل تعديل'
        verbose_name_plural = 'سجل التعديلات'
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['content_type', 'object_id'])]

    def __str__(self):
        return f'{self.get_action_display()} - {self.object_repr}'
