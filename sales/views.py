"""شاشة البيع: إدخال الفواتير خارج لوحة الإدارة، وصفحة الفاتورة، وطباعتها.

الخادم لا يثق بأي رقم محسوب في المتصفح: يستقبل الفرع والنوع والزبون والتاريخ والخصم والمدفوع
والبنود (صنف وكمية وسعر) فقط، ثم يحسب كل شيء بنفسه عبر SaleItem.save و post_sale.
"""
import datetime
import uuid
from decimal import Decimal
from functools import wraps

from django.contrib import admin, messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_GET, require_POST

from catalog.models import Branch, Customer, Product, normalize_phone
from core import audit
from core.models import AuditLog, CompanySettings
from core.text import search_words_q
from inventory.services import stock_balance

from .forms import PosItemForm, PosSaleForm, QuickCustomerForm, sale_date_limits
from .models import PosSubmission, Sale, SaleReturn
from .services import (create_sale_return, customer_balance, customer_statement, post_sale, price_sale_return,
                       returnable_lines, returned_total, suggest_price)

SEARCH_LIMIT = 15
MAX_ITEMS = 200
SESSION_BRANCH_KEY = 'pos_branch_id'
LOGIN_URL = reverse_lazy('admin:login')


def pos_permission(*perms):
    """غير المسجّل يُحوَّل إلى صفحة دخول لوحة الإدارة (302)، والمسجّل بلا صلاحية يأخذ 403."""
    def decorator(view):
        @wraps(view)
        @login_required(login_url=LOGIN_URL)
        @permission_required(perms, raise_exception=True)
        def wrapped(request, *args, **kwargs):
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


SESSION_EXPIRED = 'انتهت الجلسة، سجّل الدخول'
API_FORBIDDEN = 'لا تملك صلاحية هذه العملية.'


def api_permission(*perms):
    """L1: مثل pos_permission لكن لروابط api/ وحدها، وكل رفض JSON لا صفحة ولا تحويل:
    غير المسجّل (أو المعطّل) 401 مع رابط الدخول، والمسجّل غير الموظف أو بلا الصلاحية 403.
    sales/urls.py يلفّها بـ api() بدل admin_view (الذي يحوّل لصفحة الدخول)."""
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                login_url = f"{reverse('admin:login')}?next={reverse('sales:new')}"
                return JsonResponse({'error': SESSION_EXPIRED, 'login_url': login_url}, status=401)
            if not (user.is_active and user.is_staff and user.has_perms(perms)):
                return JsonResponse({'error': API_FORBIDDEN}, status=403)
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def _dec(value):
    """Decimal كنص بثلاث خانات، للـ JSON."""
    return None if value is None else str(Decimal(value).quantize(Decimal('0.001')))


def _int_or_none(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _ids(values):
    ids = []
    for value in values:
        for part in str(value).split(','):
            number = _int_or_none(part)
            if number is not None:
                ids.append(number)
    return ids[:MAX_ITEMS]


def _active_branch(branch_id):
    if branch_id is None:
        return None
    return Branch.objects.filter(pk=branch_id, is_active=True).first()


def _product_json(product, branch):
    return {
        'id': product.pk,
        'name': product.name,
        'unit': product.unit_label,
        'default_price': _dec(product.default_price),
        'available': _dec(stock_balance(branch, product)) if branch else None,
    }


def _customer_json(customer):
    return {
        'id': customer.pk,
        'name': customer.name,
        'phone': customer.phone,
        'balance': _dec(customer_balance(customer)),
    }


# ---------------------------------------------------------------- JSON endpoints

@require_GET
@api_permission('sales.add_sale')
def api_products(request):
    """?q=نص للبحث، أو ?ids=1,2 لأصناف بعينها. و branch لعرض المتوفر فيه. الفعّالة فقط."""
    branch = _active_branch(_int_or_none(request.GET.get('branch')))
    products = Product.objects.filter(is_active=True)
    ids = _ids(request.GET.getlist('ids'))
    if ids:
        products = products.filter(pk__in=ids)
    else:
        query = request.GET.get('q', '').strip()
        if not query:
            return JsonResponse({'results': []})
        # الاسم بعد توحيد الحروف العربية؛ والفئة كما هي (كما كان البحث سابقًا)
        products = products.filter(search_words_q(query, raw_fields=('category',)))[:SEARCH_LIMIT]
    return JsonResponse({'results': [_product_json(p, branch) for p in products]})


@require_GET
@api_permission('sales.add_sale')
def api_customers(request):
    """?q= بالاسم أو الهاتف (بأي صيغة). الفعّالون فقط، مع الرصيد الحالي."""
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'results': []})
    condition = search_words_q(query, raw_fields=('phone',))
    phone = normalize_phone(query)
    if phone and phone != query:
        condition |= Q(phone__icontains=phone)
    customers = Customer.objects.filter(is_active=True).filter(condition)[:SEARCH_LIMIT]
    return JsonResponse({'results': [_customer_json(c) for c in customers]})


@require_GET
@api_permission('sales.add_sale')
def api_prices(request):
    """السعر المقترح (suggest_price) لزبون وصنف أو أكثر: ?customer=5&product=1&product=2.
    بلا زبون: السعر الافتراضي."""
    customer_id = _int_or_none(request.GET.get('customer'))
    customer = None
    if customer_id is not None:
        customer = Customer.objects.filter(pk=customer_id).first()
        if customer is None:
            return JsonResponse({'error': 'الزبون غير موجود.'}, status=404)
    products = Product.objects.filter(pk__in=_ids(request.GET.getlist('product')))
    return JsonResponse({'prices': {str(p.pk): _dec(suggest_price(customer, p)) for p in products}})


@require_POST
@api_permission('sales.add_sale', 'catalog.add_customer')
def api_add_customer(request):
    """إضافة زبون بالاسم والهاتف. التوحيد ومنع التكرار من Customer.clean، والتسجيل في AuditLog
    بنفس شكل سجل لوحة الإدارة."""
    form = QuickCustomerForm(request.POST)
    if form.is_valid():
        try:
            with transaction.atomic():
                customer = form.save()
                audit.record(request.user, AuditLog.Action.CREATE, customer,
                             audit.diff(customer, None, audit.snapshot(customer)))
        except IntegrityError:
            # إضافة متزامنة بنفس الهاتف بين التحقق والحفظ
            form.add_error('phone', Customer._meta.constraints[0].violation_error_message)
        else:
            return JsonResponse({'customer': _customer_json(customer)}, status=201)
    errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
    return JsonResponse({'errors': errors}, status=400)


# ---------------------------------------------------------------- new sale screen

def _parse_items(post):
    """البنود من POST كقوائم متوازية. السطر الفارغ تمامًا يُتجاهل."""
    products = post.getlist('item_product')
    qtys = post.getlist('item_qty')
    prices = post.getlist('item_price')
    edited = post.getlist('item_price_edited')
    rows = []
    for i in range(min(max(len(products), len(qtys), len(prices)), MAX_ITEMS)):
        row = {
            'product': (products[i] if i < len(products) else '').strip(),
            'qty': (qtys[i] if i < len(qtys) else '').strip(),
            'unit_price': (prices[i] if i < len(prices) else '').strip(),
            'price_edited': (edited[i] if i < len(edited) else '') == '1',
        }
        if row['product'] or row['qty']:
            rows.append(row)
    return rows


def _errors(form):
    return {field: [str(e) for e in errs] for field, errs in form.errors.items()}


def _state_from_post(post, sale_form, item_forms, rows, non_field_errors):
    """حالة الشاشة بعد خطأ: كل ما أدخله الموظف، مع الرسائل تحت الحقول المعنية."""
    branch = _active_branch(_int_or_none(post.get('branch')))
    customer_id = _int_or_none(post.get('customer'))
    customer = Customer.objects.filter(pk=customer_id, is_active=True).first() if customer_id else None
    product_ids = [_int_or_none(row['product']) for row in rows]
    products = Product.objects.filter(is_active=True).in_bulk([p for p in product_ids if p])
    items = []
    for row, product_id, form in zip(rows, product_ids, item_forms):
        product = products.get(product_id)
        items.append({
            'product': _product_json(product, branch) if product else None,
            'qty': row['qty'],
            'unit_price': row['unit_price'],
            'price_edited': row['price_edited'],
            'errors': _errors(form),
        })
    errors = _errors(sale_form)
    form_non_field = errors.pop('__all__', [])
    return {
        'branch': branch.pk if branch else None,
        'kind': post.get('kind') if post.get('kind') in Sale.Kind.values else Sale.Kind.CASH,
        'customer': _customer_json(customer) if customer else None,
        'date': post.get('date', ''),
        'discount': post.get('discount', ''),
        'paid': post.get('paid_at_sale', ''),
        'items': items,
        'errors': errors,
        'non_field_errors': form_non_field + non_field_errors,
    }


def _initial_branch(request):
    """الفرع من ?branch= (زر "فاتورة جديدة بنفس الفرع")، وإلا آخر فرع في الجلسة. لا فرع افتراضي غير ذلك:
    الموظف يختاره صراحة أول مرة، حتى لا تُسجَّل فاتورة على فرع خاطئ دون انتباه."""
    branch = _active_branch(_int_or_none(request.GET.get('branch')))
    if branch is None:
        branch = _active_branch(request.session.get(SESSION_BRANCH_KEY))
    if branch is not None:
        request.session[SESSION_BRANCH_KEY] = branch.pk
    return branch


def _render_new(request, state, token, status=200):
    # each_context: الشاشة داخل هيكل اللوحة (الرأس والقائمة والثيم)؛ عرض فقط، لا أثر على الحفظ
    date_min, date_max = sale_date_limits(request.user)
    context = {
        **admin.site.each_context(request),
        # حدود حقل التاريخ في المتصفح للعرض فقط؛ التحقق الفعلي في PosSaleForm.clean_date
        'date_min': date_min.isoformat() if date_min else '',
        'date_max': date_max.isoformat(),
        'title': 'شاشة البيع',
        'branches': Branch.objects.filter(is_active=True),
        'state': state,
        'form_token': token,
        'can_add_customer': request.user.has_perm('catalog.add_customer'),
        'urls': {
            'products': reverse('sales:api_products'),
            'customers': reverse('sales:api_customers'),
            'prices': reverse('sales:api_prices'),
            'add_customer': reverse('sales:api_add_customer'),
        },
    }
    return render(request, 'sales/new.html', context, status=status)


def _existing_submission(token):
    return PosSubmission.objects.filter(token=token, sale__isnull=False).select_related('sale').first()


@pos_permission('sales.add_sale')
def new_sale(request):
    if request.method != 'POST':
        branch = _initial_branch(request)
        state = {
            'branch': branch.pk if branch else None,
            'kind': Sale.Kind.CASH,
            'customer': None,
            'date': timezone.localdate().isoformat(),
            'discount': '',
            'paid': '',
            'items': [],
            'errors': {},
            'non_field_errors': [],
        }
        return _render_new(request, state, uuid.uuid4())

    try:
        token = uuid.UUID(request.POST.get('form_token', ''))
    except ValueError:
        token = None

    # نفس النموذج أُرسل من قبل وحُفظ: لا فاتورة ثانية، نعرض الأولى
    if token is not None:
        existing = _existing_submission(token)
        if existing:
            messages.info(request, f'{existing.sale} محفوظة من قبل، ولم تُنشأ فاتورة ثانية.')
            return redirect('sales:detail', pk=existing.sale_id)

    sale_form = PosSaleForm(request.POST, user=request.user)
    rows = _parse_items(request.POST)
    item_forms = [PosItemForm({'product': r['product'], 'qty': r['qty'], 'unit_price': r['unit_price']})
                  for r in rows]
    non_field_errors = []
    if token is None:
        non_field_errors.append('النموذج غير صالح. أعد تحميل الصفحة وأدخل الفاتورة من جديد.')
    if not rows:
        non_field_errors.append('أضف بندًا واحدًا على الأقل.')

    forms_valid = sale_form.is_valid() & all([f.is_valid() for f in item_forms])
    if non_field_errors or not forms_valid:
        state = _state_from_post(request.POST, sale_form, item_forms, rows, non_field_errors)
        return _render_new(request, state, token or uuid.uuid4(), status=400)

    try:
        with transaction.atomic():
            # الرمز أولًا: الإرسال الثاني المتزامن يصطدم بقيد التفرد ويُلغى كاملًا
            submission = PosSubmission.objects.create(token=token)
            sale = sale_form.save(commit=False)
            sale.created_by = request.user
            sale.save()
            for form in item_forms:
                item = form.save(commit=False)
                item.sale = sale
                item.save()
            warnings = post_sale_and_audit(request.user, sale)
            submission.sale = sale
            submission.save(update_fields=['sale'])
    except ValidationError as error:
        # رفض post_sale المبالغ (الخصم أو المدفوع، تحت الحقل المعني) أو الرصيد (H2، رسالة فوق الفاتورة بلا حقل):
        # أُلغي الحفظ كله، فتعود الشاشة بما أدخله الموظف. الرمز نفسه صالح لإعادة المحاولة لأن الرمز المحفوظ
        # أُلغي مع الفاتورة.
        errors = error.message_dict if hasattr(error, 'error_dict') else {None: error.messages}
        for field, field_messages in errors.items():
            sale_form.add_error(field if field in sale_form.fields else None, field_messages)
        state = _state_from_post(request.POST, sale_form, item_forms, rows, [])
        return _render_new(request, state, token, status=400)
    except IntegrityError:
        existing = _existing_submission(token)
        if existing is None:
            raise
        messages.info(request, f'{existing.sale} محفوظة من قبل، ولم تُنشأ فاتورة ثانية.')
        return redirect('sales:detail', pk=existing.sale_id)

    request.session[SESSION_BRANCH_KEY] = sale.branch_id
    messages.success(request, f'تم حفظ {sale}.')
    for warning in warnings:
        messages.warning(request, warning)
    return redirect('sales:detail', pk=sale.pk)


def post_sale_and_audit(user, sale):
    """نفس ترتيب لوحة الإدارة: حركات المخزون والإجمالي بعد البنود، ثم سجل "إنشاء" بلقطة الفاتورة كاملة."""
    warnings = post_sale(sale) or []
    audit.record(user, AuditLog.Action.CREATE, sale, audit.diff(sale, None, audit.snapshot(sale, 'items')))
    return warnings


# ---------------------------------------------------------------- invoice page and printing

def balance_after_sale(sale):
    """رصيد الزبون بعد هذه الفاتورة كما في كشف حسابه (customer_statement)،
    أي بعد سطر الفاتورة وسطر المدفوع عند استلامها. لبيع الحساب النشط فقط."""
    if sale.kind != Sale.Kind.CREDIT or sale.is_cancelled or sale.customer_id is None:
        return None
    rows = customer_statement(sale.customer)
    prefix = f'فاتورة #{sale.pk} '
    for index, row in enumerate(rows):
        if row.get('title', '').startswith(prefix):
            if sale.paid_at_sale and index + 1 < len(rows):
                return rows[index + 1]['balance']
            return row['balance']
    return None


def _admin_url(user, pk):
    """رابط نموذج الفاتورة في اللوحة (زر "تعديل": الإلغاء والتاريخ) لمن يستطيع فتحه (موظف بصلاحية عرض أو تعديل)،
    وإلا None."""
    if user.is_staff and (user.has_perm('sales.change_sale') or user.has_perm('sales.view_sale')):
        return reverse('admin:sales_sale_change', args=[pk])
    return None


def _sale_context(request, pk):
    sale = get_object_or_404(
        Sale.objects.select_related('branch', 'customer', 'created_by', 'cancelled_by'), pk=pk)
    items = list(sale.items.select_related('product').order_by('id'))
    subtotal = sum((item.line_total for item in items), Decimal('0'))
    credit = sale.kind == Sale.Kind.CREDIT
    return {
        'sale': sale,
        'items': items,
        'subtotal': subtotal,
        'is_credit': credit,
        'remaining': sale.total - sale.paid_at_sale if credit else None,
        'balance_after': balance_after_sale(sale),
        'company': CompanySettings.load(),
        'admin_url': _admin_url(request.user, sale.pk),
    }


@pos_permission('sales.view_sale')
def sale_detail(request, pk):
    """صفحة الفاتورة داخل هيكل اللوحة: each_context يعطي القائمة الجانبية والرأس كبقية صفحات /dashboard/."""
    context = {**admin.site.each_context(request), **_sale_context(request, pk)}
    sale = context['sale']
    context.update({
        'title': f'فاتورة رقم {sale.pk}',
        'opts': Sale._meta,
        'can_add_sale': request.user.has_perm('sales.add_sale'),
        'can_change_sale': request.user.has_perm('sales.change_sale'),
        'statement_url': _statement_url(request.user, sale.customer),
        'returns': list(sale.returns.select_related('created_by').order_by('id')),
        'can_view_returns': request.user.has_perm('sales.view_salereturn'),
        'can_add_return': (request.user.has_perm('sales.add_salereturn') and not sale.is_cancelled
                           and any(line['available'] > 0 for line in returnable_lines(sale))),
    })
    # مسار العنوان في الرأس (templates/unfold/helpers/header_title.html): الرئيسية › المبيعات والحسابات › فواتير البيع › فاتورة رقم N
    request.dashboard_breadcrumbs = [
        (Sale._meta.app_config.verbose_name, reverse('admin:app_list', args=[Sale._meta.app_label])),
        (Sale._meta.verbose_name_plural, reverse('admin:sales_sale_changelist')),
        (context['title'], None),
    ]
    return render(request, 'sales/detail.html', context)


def _statement_url(user, customer):
    """رابط صفحة الزبون في اللوحة (فيها كشف حسابه) لمن يستطيع فتحها، وإلا None."""
    if customer is None or not user.is_staff:
        return None
    if user.has_perm('catalog.view_customer') or user.has_perm('catalog.change_customer'):
        return reverse('admin:catalog_customer_change', args=[customer.pk])
    return None


@pos_permission('sales.view_sale')
def print_a4(request, pk):
    return render(request, 'sales/print_a4.html', _sale_context(request, pk))


@xframe_options_sameorigin
@pos_permission('sales.view_sale')
def print_receipt(request, pk):
    """sameorigin: صفحة الفاتورة تطبع الإيصال داخل iframe مخفي بعد "حفظ وطباعة إيصال" (sales/static/sales/detail.js).
    من نفس الموقع فقط؛ بقية الصفحات تبقى DENY (XFrameOptionsMiddleware)."""
    return render(request, 'sales/print_receipt.html', _sale_context(request, pk))



# ---------------------------------------------------------------- مرتجع المبيعات (H5)

def _parse_qty(value):
    """نص الكمية من النموذج → Decimal، أو None إن لم يكن رقمًا. الفارغ صفر."""
    value = (value or '').strip()
    if not value:
        return Decimal('0')
    try:
        number = Decimal(value)
    except ArithmeticError:
        return None
    return number if number.is_finite() else None


@pos_permission('sales.view_sale', 'sales.add_salereturn')
def new_return(request, pk):
    """إرجاع بضاعة من فاتورة: لكل بند المباع والمرتجع سابقًا والمتبقي، وحقل الكمية المرتجعة.
    الحساب والتحقق كله في create_sale_return (الخادم لا يثق بأي رقم من المتصفح)."""
    sale = get_object_or_404(Sale.objects.select_related('branch', 'customer'), pk=pk)
    if sale.is_cancelled:
        messages.error(request, 'هذه الفاتورة ملغاة، فلا يمكن الإرجاع منها.')
        return redirect('sales:detail', pk=sale.pk)
    errors, values = {}, {'date': timezone.localdate().isoformat(), 'reason': ''}
    overpay = None   # تحذير: مرتجع آجل أكبر من دين الزبون (مسموح بعد التأكيد)
    if request.method == 'POST':
        values = {'date': request.POST.get('date', ''), 'reason': request.POST.get('reason', '')}
        quantities = {}
        for key, raw in request.POST.items():
            if key.startswith('qty_') and _int_or_none(key[4:]) is not None:
                qty = _parse_qty(raw)
                values[key] = raw
                if qty is None:
                    errors[key] = ['أدخل رقمًا صحيحًا.']
                else:
                    quantities[int(key[4:])] = qty
        try:
            date = datetime.date.fromisoformat(values['date'])
        except ValueError:
            date = None
        if not errors and sale.kind == Sale.Kind.CREDIT and sale.customer_id:
            # قبل الحفظ: إن كانت قيمة المرتجع أكبر من رصيد الزبون الحالي يصير رصيده سالبًا (له لا عليه).
            # مسموح، لكن بعد تحذير يعرض الرصيد الناتج. التأكيد مربوط بالقيمة نفسها: إن تغيّرت الكميات يعود التحذير.
            try:
                _chosen, refund_values, _reason = price_sale_return(sale, quantities, date, values['reason'])
            except ValidationError as error:
                errors = error.message_dict if hasattr(error, 'error_dict') else {'__all__': error.messages}
            else:
                total = sum(refund_values, Decimal('0'))
                balance = customer_balance(sale.customer)
                if total > balance and request.POST.get('confirm_overpay') != f'{total:.3f}':
                    overpay = {'total': total, 'balance': balance, 'after': balance - total,
                               'token': f'{total:.3f}'}
        if not errors and overpay is None:
            try:
                sale_return = create_sale_return(sale, quantities, request.user, date, values['reason'])
            except ValidationError as error:
                errors = error.message_dict if hasattr(error, 'error_dict') else {'__all__': error.messages}
            else:
                messages.success(request, f'تم حفظ {sale_return} من {sale}: {sale_return.refund_label} '
                                          f'بقيمة {sale_return.total:.3f}.')
                return redirect('admin:sales_salereturn_change', sale_return.pk)

    lines = returnable_lines(sale)
    for line in lines:
        key = f'qty_{line["item"].pk}'
        line.update(key=key, value=values.get(key, ''), errors=errors.get(key, []))
    context = {
        **admin.site.each_context(request),
        'title': f'مرتجع من فاتورة رقم {sale.pk}',
        'opts': SaleReturn._meta,
        'sale': sale,
        'lines': lines,
        'values': values,
        'errors': errors,
        'general_errors': errors.get('__all__', []),
        'date_max': timezone.localdate().isoformat(),
        'returned_total': returned_total(sale),
        'is_credit': sale.kind == Sale.Kind.CREDIT,
        'overpay': overpay,
    }
    request.dashboard_breadcrumbs = [
        (Sale._meta.verbose_name_plural, reverse('admin:sales_sale_changelist')),
        (f'فاتورة رقم {sale.pk}', reverse('sales:detail', args=[sale.pk])),
        ('مرتجع', None),
    ]
    return render(request, 'sales/return_new.html', context, status=400 if errors else 200)


def _return_context(pk):
    sale_return = get_object_or_404(
        SaleReturn.objects.select_related('sale__customer', 'branch', 'created_by'), pk=pk)
    return {
        'ret': sale_return,
        'sale': sale_return.sale,
        'items': list(sale_return.items.select_related('product').order_by('id')),
        'company': CompanySettings.load(),
        'balance_after': (customer_balance(sale_return.sale.customer)
                          if sale_return.is_credit and sale_return.sale.customer_id else None),
    }


@pos_permission('sales.view_salereturn')
def print_return_a4(request, pk):
    return render(request, 'sales/print_return_a4.html', _return_context(pk))


@xframe_options_sameorigin
@pos_permission('sales.view_salereturn')
def print_return_receipt(request, pk):
    return render(request, 'sales/print_return_receipt.html', _return_context(pk))
