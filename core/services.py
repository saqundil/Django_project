from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from catalog.models import Branch, Product
from inventory.models import StockMovement
from inventory.services import reverse_movements, stock_balance

from . import audit
from .models import AuditLog

CANCEL_FIELDS = ['status', 'cancelled_at', 'cancelled_by', 'cancel_reason']


def preview_cancel_stock_effect(document):
    """أثر إلغاء المستند على المخزون، قبل الإلغاء.
    ترجع لكل صنف وفرع متأثر: branch, product, current (الرصيد الآن), expected (بعد الإلغاء), negative.
    المستند بلا حركات مخزون، أو الملغى أصلًا، يرجع قائمة فارغة."""
    if not document.has_stock_movements or document.is_cancelled:
        return []
    totals = (StockMovement.objects
              .filter(content_type=ContentType.objects.get_for_model(document), object_id=document.pk)
              .values('branch', 'product').annotate(qty=Sum('qty')).order_by('branch', 'product'))
    if not totals:
        return []
    branches = Branch.objects.in_bulk({row['branch'] for row in totals})
    products = Product.objects.in_bulk({row['product'] for row in totals})
    effects = []
    for row in totals:
        branch, product = branches[row['branch']], products[row['product']]
        current = stock_balance(branch, product)
        expected = current - row['qty']
        effects.append({'branch': branch, 'product': product, 'current': current,
                        'expected': expected, 'negative': expected < 0})
    return effects


@transaction.atomic
def cancel_document(document, user, reason):
    """يلغي مستندًا: يضبط حقول الإلغاء، ويسجّل لكل حركة مخزون له حركة عكسية بتاريخ اليوم (K-01)، ويسجّل العملية.
    لا يُحذف شيء: المستند وحركاته الأصلية تبقى. كل ذلك في transaction واحدة: إن فشل جزء لا يبقى شيء منه.
    الإلغاء المكرر مرفوض (القفل select_for_update ثم فحص الحالة)."""
    reason = (reason or '').strip()
    if not reason:
        raise ValidationError('سبب الإلغاء مطلوب.')

    doc = type(document)._default_manager.select_for_update().get(pk=document.pk)
    if doc.is_cancelled:
        raise ValidationError('هذا المستند ملغى أصلًا.')
    blocker = doc.cancel_blocker()
    if blocker:
        raise ValidationError(blocker)

    doc.status = doc.Status.CANCELLED
    doc.cancelled_at = timezone.now()
    doc.cancelled_by = user
    doc.cancel_reason = reason
    doc.save(update_fields=CANCEL_FIELDS)

    details = {'reason': reason}
    if doc.has_stock_movements:
        details['reversals'] = reverse_movements(doc, timezone.localdate())
    audit.record(user, AuditLog.Action.CANCEL, doc, details)

    for name in CANCEL_FIELDS:
        setattr(document, name, getattr(doc, name))
    return document
