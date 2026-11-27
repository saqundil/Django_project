from decimal import Decimal

from django import template
from django.utils.formats import number_format

register = template.Library()


@register.filter
def qty(value):
    """كمية بلا أصفار زائدة وبفاصل الآلاف: 1250.500 → 1,250.5 و 5.000 → 5."""
    if value in (None, ''):
        return ''
    text = format(Decimal(value).normalize(), 'f')
    return number_format(Decimal(text), use_l10n=True, force_grouping=True)


@register.filter
def money(value):
    """مبلغ بثلاث خانات وفاصل الآلاف: 3591.25 → 3,591.250."""
    if value in (None, ''):
        return ''
    return number_format(Decimal(value), decimal_pos=3, use_l10n=True, force_grouping=True)
