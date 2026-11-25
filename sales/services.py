from decimal import Decimal

from django.db import transaction

from inventory.models import StockMovement
from inventory.services import clear_movements, post_movements, stock_balance


@transaction.atomic
def post_sale(sale):
    """يحسب إجمالي الفاتورة، ويسجّل خروج البضاعة من الفرع، ويرجع قائمة تحذيرات."""
    items = list(sale.items.select_related('product'))

    subtotal = sum((item.line_total for item in items), Decimal('0'))
    sale.total = subtotal - sale.discount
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
    if sale.total < 0:
        warnings.append(f'تنبيه: الخصم أكبر من مجموع البنود، وإجمالي الفاتورة أصبح {sale.total}.')
    for product in {item.product for item in items}:
        balance = stock_balance(sale.branch, product)
        if balance < 0:
            warnings.append(f'تنبيه: رصيد "{product}" في {sale.branch} أصبح {balance} بعد هذه الفاتورة.')
    return warnings