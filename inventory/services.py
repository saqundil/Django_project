from collections import defaultdict
from decimal import Decimal

from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum

from catalog.models import Branch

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


def _movements_of(source):
    content_type = ContentType.objects.get_for_model(source)
    return StockMovement.objects.filter(content_type=content_type, object_id=source.pk)


def clear_movements(source):
    """يحذف حركات مستند فعّال تمهيدًا لإعادة تسجيلها (post_* قبل التسجيل الأول).
    K-01: لا يُستخدم للإلغاء؛ الإلغاء يعكس الحركات (reverse_movements). لذلك يرفض الحذف إن كان المستند ملغى،
    أو كان بين حركاته حركة عكسية أو حركة لها عكس: ما سُجّل عند الإلغاء لا يُحذف أبدًا."""
    if getattr(source, 'is_cancelled', False):
        raise ValidationError('لا تُحذف حركات مستند ملغى؛ إلغاؤه سجّل لها حركات عكسية.')
    movements = _movements_of(source)
    if movements.filter(Q(kind=StockMovement.Kind.REVERSAL) | Q(reversed_by__isnull=False)).exists():
        raise ValidationError('لا تُحذف الحركات العكسية ولا الحركات التي عُكست.')
    movements.delete()


def reverse_movements(source, date):
    """K-01: عند إلغاء مستند تُسجَّل لكل حركة من حركاته حركة عكسية (نفس الفرع والصنف، الكمية بالسالب، النوع
    reversal، reverses = الحركة الأصلية)، ولا يُحذف شيء. تاريخ العكس = تاريخ الإلغاء، أو تاريخ الحركة إن
    كان أحدث، فأرصدة الأيام السابقة للإلغاء لا تتغير (ومنها فروقات الجرد القديمة).
    الحركة التي عُكست سابقًا لا تُعكس ثانية (وقيد OneToOne على reverses يمنع ذلك في القاعدة أيضًا).
    يرجع عدد الحركات العكسية المسجّلة. يُستدعى داخل transaction الإلغاء."""
    originals = list(_movements_of(source).exclude(kind=StockMovement.Kind.REVERSAL)
                     .filter(reversed_by__isnull=True).order_by('id'))
    StockMovement.objects.bulk_create([
        StockMovement(branch_id=m.branch_id, product_id=m.product_id, qty=-m.qty,
                      kind=StockMovement.Kind.REVERSAL, date=max(date, m.date), reverses=m,
                      content_type_id=m.content_type_id, object_id=m.object_id,
                      note=f'عكس الحركة {m.pk}')
        for m in originals
    ])
    return len(originals)


@transaction.atomic
def add_opening_stock(branch, product, qty, date, note=''):
    """رصيد افتتاحي لصنف في فرع، يُستخدم مرة عند بدء العمل على النظام."""
    return StockMovement.objects.create(
        branch=branch, product=product, qty=qty, date=date,
        kind=StockMovement.Kind.OPENING, note=note,
    )

@transaction.atomic
def post_receipt(receipt):
    """يسجّل حركات سند التنزيل: موجبة في الفرع المستلِم. السند الملغى لا يُمسّ (حركاته وعكسها باقية)."""
    if receipt.is_cancelled:
        return
    clear_movements(receipt)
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


def _qty_text(value):
    """كمية للرسائل بلا أصفار زائدة: 4.000 → 4 و 2.500 → 2.5."""
    return format(Decimal(value).normalize(), 'f')


def stock_shortages(branch, lines, action):
    """المكان الوحيد لقاعدة "لا إخراج بأكثر من المتوفر في الفرع": التحويل (H1) والبيع (H2 في تقرير الفحص).
    lines: أزواج (صنف، كمية). الصنف المكرر في أكثر من سطر تُجمع كمياته. action: "تحويل" أو "بيع" للرسالة.
    يرجع قائمة رسائل، فارغة = العملية ممكنة.

    يقفل سجل الفرع (select_for_update) حتى نهاية الـ transaction: عمليتان متزامنتان من نفس الفرع (بيعان،
    أو بيع وتحويل) تنتظر إحداهما الأخرى، فلا تمرّان معًا على نفس الكمية. لذلك تُستدعى داخل transaction."""
    from_branch = branch
    Branch.objects.select_for_update().filter(pk=from_branch.pk).exists()
    needed = defaultdict(lambda: Decimal('0'))
    products = {}
    for product, qty in lines:
        needed[product.pk] += qty
        products[product.pk] = product
    messages = []
    for product_id, qty in needed.items():
        product = products[product_id]
        available = stock_balance(from_branch, product)
        if qty > available:
            messages.append(
                f'لا يمكن {action} {_qty_text(qty)} {product.unit_label} من "{product}": المتوفر في {from_branch} '
                f'{_qty_text(available)} فقط.')
    return messages


def transfer_shortages(from_branch, lines):
    """H1: لا تحويل بأكثر من المتوفر في الفرع المرسِل (نموذج الإدارة و post_transfer)."""
    return stock_shortages(from_branch, lines, 'تحويل')


@transaction.atomic
def post_transfer(transfer):
    """يسجّل حركتين لكل بند: سالبة في الفرع المرسِل، وموجبة في المستقبِل. التحويل الملغى لا يُمسّ.
    يرفع ValidationError إن كانت الكمية أكبر من المتوفر في الفرع المرسِل (transfer_shortages)، فلا تُسجَّل حركة.
    حركات التحويل نفسه تُحذف قبل الفحص، فلا تُحسب عليه."""
    if transfer.is_cancelled:
        return
    clear_movements(transfer)
    items = list(transfer.items.select_related('product'))
    shortages = transfer_shortages(transfer.from_branch, [(item.product, item.qty) for item in items])
    if shortages:
        raise ValidationError(shortages)
    lines = []
    for item in items:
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

@transaction.atomic
def post_stock_count(count):
    """يسجّل حركات سند الجرد: لكل صنف الفرق بين الكمية المعدودة ورصيد النظام في تاريخ السند.
    الرصيد الافتتاحي حركاته من نوع OPENING، وتسوية الجرد من نوع ADJUSTMENT. الصنف بلا فرق لا حركة له.
    يحفظ في كل بند رصيد النظام والفرق كما كانا لحظة الحفظ. السند الملغى لا يُمسّ.

    رصيد النظام = كل حركات الفرع والصنف حتى تاريخ السند (شاملًا)، بعد حذف حركات السند نفسه (قبل تسجيلها أول مرة).
    يقفل سجل الفرع كما في transfer_shortages، فلا يدخل بيع أو تحويل متزامن بين الحساب والتسجيل."""
    if count.is_cancelled:
        return []
    clear_movements(count)
    Branch.objects.select_for_update().filter(pk=count.branch_id).exists()
    kind = (StockMovement.Kind.OPENING if count.kind == count.Kind.OPENING
            else StockMovement.Kind.ADJUSTMENT)
    lines = []
    for item in count.items.select_related('product'):
        item.system_qty = stock_balance(count.branch, item.product, until=count.date)
        item.difference = item.counted_qty - item.system_qty
        item.save(update_fields=['system_qty', 'difference'])
        if item.difference:
            lines.append({'branch': count.branch, 'product': item.product, 'qty': item.difference,
                          'kind': kind, 'date': count.date})
    post_movements(count, lines)
    return []
