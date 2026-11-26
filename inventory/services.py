from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models import Sum

from .models import StockMovement

THREE_PLACES = Decimal('0.001')

def stock_balance(branch, product, until=None):
    """رصيد صنف في فرع، حتى تاريخ معيّن أو حتى الآن."""
    movements = StockMovement.objects.filter(branch=branch, product=product)
    if until is not None:
        movements = movements.filter(date__lte=until)
    total = movements.aggregate(total=Sum('qty'))['total'] or Decimal('0')
    return Decimal(total).quantize(THREE_PLACES)


def post_movements(source, lines):
    """يسجّل حركات مستند. كل سطر: branch, product, qty, kind, date."""
    content_type = ContentType.objects.get_for_model(source)
    StockMovement.objects.bulk_create([
        StockMovement(content_type=content_type, object_id=source.pk, **line)
        for line in lines
    ])


def clear_movements(source):
    """يحذف كل حركات مستند، تمهيدًا لإعادة تسجيلها بعد التعديل أو عكسها عند الإلغاء."""
    content_type = ContentType.objects.get_for_model(source)
    StockMovement.objects.filter(content_type=content_type, object_id=source.pk).delete()


@transaction.atomic
def add_opening_stock(branch, product, qty, date, note=''):
    """رصيد افتتاحي لصنف في فرع، يُستخدم مرة عند بدء العمل على النظام."""
    return StockMovement.objects.create(
        branch=branch, product=product, qty=qty, date=date,
        kind=StockMovement.Kind.OPENING, note=note,
    )

@transaction.atomic
def post_receipt(receipt):
    """يسجّل حركات سند التنزيل: موجبة في الفرع المستلِم. السند الملغى لا حركات له."""
    clear_movements(receipt)
    if receipt.is_cancelled:
        return
    post_movements(receipt, [
        {
            'branch': receipt.branch,
            'product': item.product,
            'qty': item.qty,
            'kind': StockMovement.Kind.RECEIPT,
            'date': receipt.date,
        }
        for item in receipt.items.all()
    ])


@transaction.atomic
def post_transfer(transfer):
    """يسجّل حركتين لكل بند: سالبة في الفرع المرسِل، وموجبة في المستقبِل. التحويل الملغى لا حركات له."""
    clear_movements(transfer)
    if transfer.is_cancelled:
        return
    lines = []
    for item in transfer.items.all():
        lines.append({
            'branch': transfer.from_branch,
            'product': item.product,
            'qty': -item.qty,
            'kind': StockMovement.Kind.TRANSFER_OUT,
            'date': transfer.date,
        })
        lines.append({
            'branch': transfer.to_branch,
            'product': item.product,
            'qty': item.qty,
            'kind': StockMovement.Kind.TRANSFER_IN,
            'date': transfer.date,
        })
    post_movements(transfer, lines)