from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from inventory.models import StockMovement
from inventory.services import clear_movements, post_movements, stock_balance

from .models import Payment, Sale, SaleItem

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


@transaction.atomic
def post_sale(sale):
    """يتحقق من المبالغ (validate_sale_amounts)، ويحسب إجمالي الفاتورة، ويسجّل خروج البضاعة من الفرع،
    ويرجع قائمة تحذيرات. إن رُفضت المبالغ يُرفع ValidationError، وتُلغى العملية كلها (transaction):
    لا فاتورة ولا بنود ولا حركات. الفاتورة الملغاة لا حركات لها ولا تحذيرات."""
    if sale.is_cancelled:
        clear_movements(sale)
        return []

    items = list(sale.items.select_related('product'))

    subtotal = sum((item.line_total for item in items), Decimal('0'))
    sale.total = validate_sale_amounts(sale, subtotal)
    sale.save(update_fields=['total'])

    clear_movements(sale)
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
    """الرصيد المستحق على الزبون = افتتاحي + فواتير الحساب − المدفوع عند البيع − الدفعات.
    الفواتير والدفعات الملغاة لا تدخل في الرصيد."""
    credit_sales = Sale.objects.filter(customer=customer, kind=Sale.Kind.CREDIT,
                                       status=Sale.Status.ACTIVE).aggregate(
        total=Sum('total'), paid=Sum('paid_at_sale'),
    )
    payments = Payment.objects.filter(customer=customer, status=Payment.Status.ACTIVE).aggregate(
        total=Sum('amount'))
    balance = (
        customer.opening_balance
        + (credit_sales['total'] or ZERO)
        - (credit_sales['paid'] or ZERO)
        - (payments['total'] or ZERO)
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
