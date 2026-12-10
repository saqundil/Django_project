from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from inventory.models import StockMovement
from inventory.services import clear_movements, post_movements, stock_balance, stock_shortages

from .models import Payment, Sale, SaleItem, SaleReturn, SaleReturnItem

NEGATIVE_STOCK_PERM = 'sales.allow_negative_stock'
ZERO = Decimal('0')
THREE_PLACES = Decimal('0.001')

def _num_text(value):
    """مبلغ للرسائل بثلاث خانات: 10 → 10.000."""
    return f'{Decimal(value).quantize(THREE_PLACES)}'


def validate_sale_amounts(sale, subtotal):
    """المكان الوحيد لقواعد مبالغ الفاتورة (تستدعيه post_sale، ولا يُكرَّر في الـ view أو الـ form):
      - الخصم لا يتجاوز مجموع البنود، فلا إجمالي سالب.
      - المدفوع عند البيع (لبيع الحساب) لا يتجاوز الإجمالي. المبلغ الزائد يُسجَّل دفعةً مستقلة.
    يرفع ValidationError باسم الحقل، فتظهر الرسالة تحته في شاشة البيع."""
    discount = sale.discount or ZERO
    if discount > subtotal:
        raise ValidationError({'discount': (
            f'الخصم ({_num_text(discount)}) أكبر من مجموع البنود ({_num_text(subtotal)}). '
            'صحّح الخصم أو البنود.')})
    total = subtotal - discount
    if sale.kind == Sale.Kind.CREDIT and (sale.paid_at_sale or ZERO) > total:
        raise ValidationError({'paid_at_sale': (
            f'المدفوع ({_num_text(sale.paid_at_sale)}) أكبر من إجمالي الفاتورة ({_num_text(total)}). '
            'سجّل المبلغ الزائد دفعةً مستقلة من صفحة الدفعات.')})
    return total


def may_sell_without_stock(user):
    """من أدخل الفاتورة يملك sales.allow_negative_stock (المدير في setup_roles). فاتورة بلا مُدخِل لا تملكها."""
    return user is not None and user.is_active and user.has_perm(NEGATIVE_STOCK_PERM)


@transaction.atomic
def post_sale(sale):
    """يتحقق من المبالغ (validate_sale_amounts) ومن الرصيد، ويحسب إجمالي الفاتورة، ويسجّل خروج البضاعة من الفرع،
    ويرجع قائمة تحذيرات. إن رُفض شيء يُرفع ValidationError، وتُلغى العملية كلها (transaction):
    لا فاتورة ولا بنود ولا حركات. الفاتورة الملغاة لا حركات لها ولا تحذيرات.

    الرصيد (H2): لا بيع بأكثر من المتوفر في الفرع إلا لمن أدخل الفاتورة وله sales.allow_negative_stock،
    وعندها يُرجع تحذير بالرصيد السالب. stock_shortages تقفل سجل الفرع حتى نهاية الـ transaction، فبيعان
    متزامنان من نفس الفرع يُفحصان واحدًا بعد الآخر ولا يبيعان نفس الكمية مرتين."""
    if sale.is_cancelled:
        clear_movements(sale)
        return []

    items = list(sale.items.select_related('product'))

    subtotal = sum((item.line_total for item in items), Decimal('0'))
    sale.total = validate_sale_amounts(sale, subtotal)
    sale.save(update_fields=['total'])

    clear_movements(sale)
    shortages = stock_shortages(sale.branch, [(item.product, item.qty) for item in items], 'بيع')
    if shortages and not may_sell_without_stock(sale.created_by):
        raise ValidationError(shortages)
    post_movements(sale, [
        {
            'branch': sale.branch,
            'product': item.product,
            'qty': -item.qty,
            'kind': StockMovement.Kind.SALE,
            'date': sale.date,
        }
        for item in items
    ])

    warnings = []
    for product in {item.product for item in items}:
        balance = stock_balance(sale.branch, product)
        if balance < 0:
            warnings.append(f'تنبيه: رصيد "{product}" في {sale.branch} أصبح {balance} بعد هذه الفاتورة.')
    return warnings


def customer_balance(customer):
    """الرصيد المستحق على الزبون = افتتاحي + فواتير الحساب − المدفوع عند البيع − الدفعات − مرتجعات الحساب.
    الفواتير والدفعات والمرتجعات الملغاة لا تدخل في الرصيد. (نفس المعادلة في core/kpis.py: customers_with_balance.)"""
    credit_sales = Sale.objects.filter(customer=customer, kind=Sale.Kind.CREDIT,
                                       status=Sale.Status.ACTIVE).aggregate(
        total=Sum('total'), paid=Sum('paid_at_sale'),
    )
    payments = Payment.objects.filter(customer=customer, status=Payment.Status.ACTIVE).aggregate(
        total=Sum('amount'))
    returns = credit_returns(customer).aggregate(total=Sum('total'))
    balance = (
        customer.opening_balance
        + (credit_sales['total'] or ZERO)
        - (credit_sales['paid'] or ZERO)
        - (payments['total'] or ZERO)
        - (returns['total'] or ZERO)
    )
    return Decimal(balance).quantize(THREE_PLACES)

def _num(value):
    """يعرض الرقم بلا أصفار زائدة: 5.000 → 5 و 2.500 → 2.5."""
    return format(value.normalize(), 'f')


def customer_statement(customer):
    """كشف حساب الزبون: قائمة صفوف date, description, debit, credit, balance."""
    # (مفتاح الترتيب, date, description, debit, credit, extra)
    # extra لصف الفاتورة: title و items (اسم الصنف، الكمية، السعر) لعرض كل بند في سطر.
    entries = []

    sales = (Sale.objects.filter(customer=customer, kind=Sale.Kind.CREDIT)
             .select_related('branch').prefetch_related('items__product'))
    for sale in sales:
        lines = [(str(item.product), _num(item.qty), _num(item.unit_price)) for item in sale.items.all()]
        title = f'فاتورة #{sale.pk} من {sale.branch}'
        if sale.is_cancelled:
            title += ' (ملغاة)'
        items = '، '.join(f'{name} × {qty} بسعر {price}' for name, qty, price in lines)
        # الفاتورة الملغاة تظهر بلا أثر: عليه وله صفر، فلا يتغير الرصيد
        debit = ZERO if sale.is_cancelled else sale.total
        entries.append(((sale.date, sale.created_at, 0), sale.date,
                        f'{title}: {items}', debit, ZERO, {'title': title, 'items': lines}))
        if sale.paid_at_sale and not sale.is_cancelled:
            entries.append(((sale.date, sale.created_at, 1), sale.date,
                            f'مدفوع عند استلام فاتورة #{sale.pk}', ZERO, sale.paid_at_sale, {}))

    for payment in Payment.objects.filter(customer=customer):
        description = f'دفعة #{payment.pk} ({payment.get_method_display()})'
        if payment.note:
            description += f' - {payment.note}'
        if payment.is_cancelled:
            description += ' (ملغاة)'
        credit = ZERO if payment.is_cancelled else payment.amount
        entries.append(((payment.date, payment.created_at, 0), payment.date,
                        description, ZERO, credit, {}))

    returns = (SaleReturn.objects.filter(sale__customer=customer, sale__kind=Sale.Kind.CREDIT)
               .prefetch_related('items__product'))
    for ret in returns:
        lines = [(str(item.product), _num(item.qty), _num(item.unit_price)) for item in ret.items.all()]
        description = f'مرتجع #{ret.pk} من فاتورة #{ret.sale_id}: ' + '، '.join(
            f'{name} × {qty}' for name, qty, _ in lines)
        if ret.is_cancelled:
            description += ' (ملغى)'
        credit = ZERO if ret.is_cancelled else ret.total
        entries.append(((ret.date, ret.created_at, 2), ret.date, description, ZERO, credit, {}))

    entries.sort(key=lambda entry: entry[0])

    balance = customer.opening_balance
    rows = [{'date': None, 'description': 'رصيد افتتاحي',
             'debit': ZERO, 'credit': ZERO, 'balance': balance}]
    for _, date, description, debit, credit, extra in entries:
        balance = balance + debit - credit
        rows.append({'date': date, 'description': description,
                     'debit': debit, 'credit': credit, 'balance': balance, **extra})
    return rows


def suggest_price(customer, product):
    """آخر سعر بيع به الصنف لنفس الزبون، وإلا السعر الافتراضي للصنف."""
    if customer is None:
        return product.default_price
    last_price = (SaleItem.objects.filter(sale__customer=customer, product=product,
                                          sale__status=Sale.Status.ACTIVE)
                  .order_by('-sale__date', '-id')
                  .values_list('unit_price', flat=True).first())
    return product.default_price if last_price is None else last_price


# ---------------------------------------------------------------- مرتجع المبيعات (H5)

def credit_returns(customer):
    """مرتجعات فواتير الحساب النشطة للزبون: كل منها يُنقص رصيده بقيمته."""
    return SaleReturn.objects.filter(sale__customer=customer, sale__kind=Sale.Kind.CREDIT,
                                     status=SaleReturn.Status.ACTIVE)


def returnable_lines(sale):
    """بنود الفاتورة مع: الكمية المباعة، والمرتجع منها في مرتجعات نشطة، والمتبقي القابل للإرجاع."""
    items = list(sale.items.select_related('product').order_by('id'))
    returned = dict(SaleReturnItem.objects
                    .filter(sale_item__sale=sale, sale_return__status=SaleReturn.Status.ACTIVE)
                    .values('sale_item').annotate(q=Sum('qty')).values_list('sale_item', 'q'))
    return [{'item': item, 'sold': item.qty, 'returned': returned.get(item.pk, ZERO),
             'available': item.qty - returned.get(item.pk, ZERO)} for item in items]


def returned_total(sale):
    """مجموع قيم المرتجعات النشطة للفاتورة."""
    return sale.returns.filter(status=SaleReturn.Status.ACTIVE).aggregate(t=Sum('total'))['t'] or ZERO


def _refund_value(qty, unit_price, sale_total, subtotal):
    """قيمة إرجاع كمية من بند: سعر البيع × الكمية، بعد حصة البند من خصم الفاتورة (إجمالي ÷ مجموع البنود)."""
    if not subtotal:
        return ZERO
    return (qty * unit_price * sale_total / subtotal).quantize(THREE_PLACES, rounding=ROUND_HALF_UP)


def price_sale_return(sale, quantities, date, reason):
    """يتحقق من مرتجع ويحسب قيمته دون حفظ شيء. يرجع (البنود المختارة [(بند, كمية)]، قيمها، السبب بعد التنظيف).
    أي خطأ يرفع ValidationError بمفاتيح: date و reason و qty_<رقم البند> و __all__.
    القيود: الفاتورة نشطة، والتاريخ بين تاريخ الفاتورة واليوم، والسبب مطلوب، وكمية واحدة على الأقل،
    ولا تتجاوز كمية أي بند المتبقي منه بعد المرتجعات السابقة.
    تستعمله شاشة المرتجع لتحذير "مرتجع أكبر من دين الزبون" قبل الحفظ، و create_sale_return للحفظ."""
    errors = {}
    if sale.is_cancelled:
        raise ValidationError('هذه الفاتورة ملغاة، فلا يمكن الإرجاع منها.')
    today = timezone.localdate()
    if date is None:
        errors['date'] = 'تاريخ الإرجاع مطلوب.'
    elif date > today:
        errors['date'] = 'لا يمكن أن يكون تاريخ الإرجاع في المستقبل.'
    elif date < sale.date:
        errors['date'] = f'تاريخ الإرجاع قبل تاريخ الفاتورة ({sale.date}).'
    reason = (reason or '').strip()
    if not reason:
        errors['reason'] = 'سبب الإرجاع مطلوب.'

    lines = returnable_lines(sale)
    subtotal = sum((line['item'].line_total for line in lines), ZERO)
    chosen = []
    for line in lines:
        item = line['item']
        qty = quantities.get(item.pk) or ZERO
        if qty < 0:
            errors[f'qty_{item.pk}'] = 'الكمية لا يمكن أن تكون سالبة.'
        elif qty > line['available']:
            errors[f'qty_{item.pk}'] = (
                f'لا يمكن إرجاع {_num(qty)} {item.product.unit} من "{item.product}": بيع منه {_num(line["sold"])}'
                + (f' وأُرجع {_num(line["returned"])}' if line['returned'] else '')
                + f'، فالمتبقي {_num(line["available"])}.')
        elif qty > 0:
            chosen.append((item, qty))
    unknown = set(quantities) - {line['item'].pk for line in lines}
    if unknown:
        errors['__all__'] = 'بند لا ينتمي لهذه الفاتورة.'
    elif not chosen and not errors:
        errors['__all__'] = 'اكتب كمية مرتجعة لبند واحد على الأقل.'
    if errors:
        raise ValidationError(errors)

    values = [_refund_value(qty, item.unit_price, sale.total, subtotal) for item, qty in chosen]
    # فروق التقريب: مجموع المرتجعات لا يتجاوز إجمالي الفاتورة، والمرتجع الذي يُكمل إرجاع كل البضاعة
    # يأخذ الباقي بالضبط، فيستعيد الزبون إجمالي الفاتورة كاملًا لا ناقصًا 0.001. الفرق يُضبط في آخر بند.
    remaining = sale.total - returned_total(sale)
    chosen_qty = {item.pk: qty for item, qty in chosen}
    completes_sale = all(line['available'] == chosen_qty.get(line['item'].pk, ZERO) for line in lines)
    difference = sum(values, ZERO) - remaining
    if difference > 0 or (completes_sale and difference):
        values[-1] = max(values[-1] - difference, ZERO)
    return chosen, values, reason


@transaction.atomic
def create_sale_return(sale, quantities, user, date, reason):
    """ينشئ مرتجعًا من الفاتورة ويرجع المرتجع. quantities: {رقم بند الفاتورة: الكمية المرتجعة}.
    يقفل سطر الفاتورة أولًا (select_for_update)، فمرتجعان متزامنان لنفس الفاتورة يُفحصان واحدًا بعد الآخر،
    ولا يتجاوز مجموعهما المباع. التحقق والقيمة في price_sale_return (ValidationError بنفس المفاتيح)."""
    sale = Sale.objects.select_for_update().select_related('branch').get(pk=sale.pk)
    chosen, values, reason = price_sale_return(sale, quantities, date, reason)

    sale_return = SaleReturn.objects.create(sale=sale, branch=sale.branch, date=date, reason=reason,
                                            total=sum(values, ZERO), created_by=user)
    SaleReturnItem.objects.bulk_create([
        SaleReturnItem(sale_return=sale_return, sale_item=item, product=item.product, qty=qty,
                       unit_price=item.unit_price, line_total=value)
        for (item, qty), value in zip(chosen, values)])
    post_movements(sale_return, [
        {'branch': sale.branch, 'product': item.product, 'qty': qty,
         'kind': StockMovement.Kind.SALE_RETURN, 'date': date}
        for item, qty in chosen])

    from core import audit
    from core.models import AuditLog
    audit.record(user, AuditLog.Action.CREATE, sale_return,
                 audit.diff(sale_return, None, audit.snapshot(sale_return, 'items')))
    return sale_return
