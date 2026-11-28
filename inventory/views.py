"""صفحة "الكميات المتوفرة" وطباعتها وتصديرها، وتحويل "مشاهد المخزن" بعد الدخول إليها.

الصفحات تُغلَّف في urls.py بـ admin.site.admin_view: غير المسجّل أو غير الموظف يُحوَّل لصفحة الدخول.
ثم permission_required: المسجّل بلا صلاحية يأخذ 403. وقيد الفرع من core.permissions.
"""
import csv
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth.decorators import permission_required
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET

from catalog.models import Branch, Product
from core.permissions import EXPORT_STOCK_PERM, allowed_branch_ids, is_warehouse_viewer
from core.text import search_words_q

from .models import StockMovement

VIEW_STOCK_PERM = 'inventory.view_stockmovement'
ZERO = Decimal('0')


def _visible_branches(user):
    branches = Branch.objects.filter(is_active=True)
    ids = allowed_branch_ids(user)
    return branches if ids is None else branches.filter(pk__in=ids)


def _int_or_none(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def stock_table(request):
    """أعمدة الفروع وصفوف الأصناف مع أرصدتها، حسب فلاتر الطلب: ?branch= و ?q= و ?nonzero=1.
    فرع خارج فروع المستخدم في ?branch= يُتجاهل، فلا يُفتح فرع آخر بتغيير الرابط."""
    branches = _visible_branches(request.user)
    selected = _int_or_none(request.GET.get('branch'))
    if selected is not None and branches.filter(pk=selected).exists():
        branches = branches.filter(pk=selected)
    else:
        selected = None
    branches = list(branches)

    products = Product.objects.filter(is_active=True)
    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(search_words_q(query, raw_fields=('category',)))
    products = list(products.order_by('name'))

    totals = (StockMovement.objects
              .filter(branch__in=branches, product__in=products)
              .values('product_id', 'branch_id')
              .annotate(total=Sum('qty')))
    balance = {(row['product_id'], row['branch_id']): row['total'] for row in totals}

    nonzero = request.GET.get('nonzero') == '1'
    rows = []
    for product in products:
        values = [balance.get((product.pk, branch.pk)) or ZERO for branch in branches]
        total = sum(values, ZERO)
        if nonzero and not any(values):
            continue
        rows.append({'product': product, 'balances': values, 'total': total})
    return {
        'branches': branches,
        'rows': rows,
        'filters': {'branch': selected, 'q': query, 'nonzero': nonzero},
        'all_branches': list(_visible_branches(request.user)),
    }


def product_stock_by_branch(user, product):
    """رصيد صنف في كل فرع من فروع المستخدم، لصفحة تفاصيل الصنف."""
    branches = list(_visible_branches(user))
    totals = dict(StockMovement.objects.filter(product=product, branch__in=branches)
                  .values('branch_id').annotate(total=Sum('qty')).values_list('branch_id', 'total'))
    return [{'branch': b, 'qty': totals.get(b.pk) or ZERO} for b in branches]


def _context(request, **extra):
    return {**admin.site.each_context(request), **stock_table(request), **extra}


@require_GET
@permission_required(VIEW_STOCK_PERM, raise_exception=True)
def stock_report(request):
    return render(request, 'inventory/stock.html', _context(request, title='الكميات المتوفرة'))


@require_GET
@permission_required([VIEW_STOCK_PERM, EXPORT_STOCK_PERM], raise_exception=True)
def stock_print(request):
    return render(request, 'inventory/stock_print.html',
                  _context(request, title='تقرير المخزون', printed_at=timezone.localtime()))


@require_GET
@permission_required([VIEW_STOCK_PERM, EXPORT_STOCK_PERM], raise_exception=True)
def stock_export(request):
    """CSV بترميز utf-8-sig حتى يفتحه Excel بالعربية مباشرة."""
    table = stock_table(request)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    filename = f'stock-{timezone.localdate():%Y-%m-%d}.csv'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('﻿')
    writer = csv.writer(response)
    writer.writerow(['الصنف', 'الفئة', 'الوحدة', *[b.name for b in table['branches']], 'المجموع'])
    for row in table['rows']:
        product = row['product']
        writer.writerow([product.name, product.category, product.unit,
                         *[f'{v:.3f}' for v in row['balances']], f'{row["total"]:.3f}'])
    return response


def admin_login(request, extra_context=None):
    """صفحة دخول لوحة الإدارة نفسها، مع فرق واحد: "مشاهد المخزن" يذهب بعد الدخول إلى صفحة الكميات
    بدل الصفحة الرئيسية. إن طلب صفحة محددة (?next=) داخل الموقع يُحترم طلبه. بقية الأدوار بلا تغيير.

    هذه الدالة لا تحوّل إلى next بنفسها أبدًا: إما صفحة الكميات، وإما ردّ LoginView كما هو (وهو يفحص next
    بـ url_has_allowed_host_and_scheme). ونفحصه هنا أيضًا حتى يذهب المشاهد مع next خارجي إلى صفحة الكميات،
    لا إلى LOGIN_REDIRECT_URL (لوحة الإدارة) كبقية الأدوار."""
    response = admin.site.login(request, extra_context)
    if request.method == 'POST' and response.status_code == 302 and is_warehouse_viewer(request.user):
        next_url = request.POST.get('next') or request.GET.get('next')
        is_safe = url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure())
        if not next_url or not is_safe or next_url == reverse('admin:index'):
            return redirect('inventory:stock')
    return response
