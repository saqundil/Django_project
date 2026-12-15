"""هيكل اللوحة (django-unfold): القائمة الجانبية وصلاحيات كل عنصر فيها.

settings.UNFOLD['SIDEBAR']['navigation'] يشير إلى sidebar_navigation، فتُبنى القائمة لكل طلب.
كل عنصر يظهر فقط لمن يستطيع فتح صفحته (نفس شروط الصفحة نفسها)، فلا روابط تنتهي بـ 403.
الأيقونات أسماء Material Symbols: https://fonts.google.com/icons
"""
from django.urls import reverse, reverse_lazy


def _can_open_model(app_label, model_name):
    """نفس شرط Django لفتح قائمة نموذج في اللوحة: صلاحية عرض أو تعديل."""
    def check(request):
        user = request.user
        return user.is_active and user.is_staff and (
            user.has_perm(f'{app_label}.view_{model_name}') or user.has_perm(f'{app_label}.change_{model_name}'))
    return check


def _has_perm(*perms):
    def check(request):
        return request.user.is_active and request.user.is_staff and request.user.has_perms(perms)
    return check


def _model_item(title, icon, app_label, model_name, **extra):
    return {
        'title': title,
        'icon': icon,
        'link': reverse_lazy(f'admin:{app_label}_{model_name}_changelist'),
        'permission': _can_open_model(app_label, model_name),
        **extra,
    }


def _sales_active(request):
    """"فواتير البيع" مميّزة في قائمتها وفي صفحة الفاتورة المخصّصة وطباعتها (/dashboard/sales/<id>/)."""
    match = request.resolver_match
    if match and match.namespace == 'sales' and match.url_name in ('detail', 'print_a4', 'print_receipt'):
        return True
    return request.path.startswith(reverse('admin:sales_sale_changelist'))


def sidebar_navigation(request):
    return [
        {
            'items': [
                {'title': 'الرئيسية', 'icon': 'space_dashboard', 'link': reverse_lazy('admin:index')},
            ],
        },
        {
            'title': 'المبيعات والحسابات',
            'collapsible': True,
            'items': [
                {'title': 'شاشة البيع', 'icon': 'point_of_sale', 'link': reverse_lazy('sales:new'),
                 'permission': _has_perm('sales.add_sale')},
                _model_item('فواتير البيع', 'receipt_long', 'sales', 'sale', active=_sales_active),
                _model_item('الدفعات', 'payments', 'sales', 'payment'),
                _model_item('مرتجعات المبيعات', 'assignment_return', 'sales', 'salereturn'),
                _model_item('الزبائن', 'group', 'catalog', 'customer'),
            ],
        },
        {
            'title': 'المخزون',
            'collapsible': True,
            'items': [
                {'title': 'الكميات المتوفرة', 'icon': 'warehouse', 'link': reverse_lazy('inventory:stock'),
                 'permission': _has_perm('inventory.view_stockmovement')},
                _model_item('الأصناف', 'inventory_2', 'catalog', 'product'),
                _model_item('الوحدات', 'straighten', 'catalog', 'unit'),
                _model_item('سندات التنزيل', 'move_to_inbox', 'inventory', 'receipt'),
                _model_item('التحويلات بين الفروع', 'swap_horiz', 'inventory', 'transfer'),
                _model_item('الجرد والرصيد الافتتاحي', 'fact_check', 'inventory', 'stockcount'),
                _model_item('حركات المخزون', 'sync_alt', 'inventory', 'stockmovement'),
            ],
        },
        {
            'title': 'الإعدادات والنظام',
            'collapsible': True,
            'items': [
                _model_item('بيانات الشركة', 'business', 'core', 'companysettings'),
                _model_item('الفروع', 'store', 'catalog', 'branch'),
                _model_item('المستخدمون', 'person', 'auth', 'user'),
                _model_item('المجموعات والأدوار', 'shield_person', 'auth', 'group'),
                _model_item('سجل التعديلات', 'history', 'core', 'auditlog'),
                _model_item('الحسابات المقفولة', 'lock_person', 'core', 'loginlock'),
            ],
        },
    ]


# ---------------------------------------------------------------- البحث السريع (Ctrl+K)

# أيقونة كل نموذج في نتائج البحث، كما في القائمة الجانبية
MODEL_ICONS = {
    'sales.sale': 'receipt_long', 'sales.payment': 'payments', 'sales.salereturn': 'assignment_return', 'catalog.customer': 'group',
    'catalog.product': 'inventory_2', 'catalog.unit': 'straighten', 'catalog.branch': 'store',
    'inventory.receipt': 'move_to_inbox',
    'inventory.transfer': 'swap_horiz', 'inventory.stockcount': 'fact_check', 'inventory.stockmovement': 'sync_alt', 'auth.user': 'person',
    'auth.group': 'shield_person', 'core.auditlog': 'history', 'core.companysettings': 'business', 'core.loginlock': 'lock_person',
}
PER_MODEL = 10


def command_search(request, search_term):
    """نتائج Ctrl+K من السجلات (settings.UNFOLD['COMMAND']['search_callback']) بدل search_models في unfold:
    نفس البحث (get_search_results في كل ModelAdmin، أي البحث العربي الموحّد)، لكن الوصف عربي
    ("المبيعات والحسابات - فاتورة بيع" لا "Sales - فاتورة بيع")، ولكل نموذج 10 نتائج على الأكثر،
    وفقط في النماذج التي يفتحها المستخدم. وتُضاف الصفحتان المخصّصتان إن طابق اسمهما."""
    from django.contrib import admin
    from unfold.dataclasses import SearchResult

    results = []
    pages = [('شاشة البيع', 'فاتورة جديدة', 'sales:new', 'point_of_sale', _has_perm('sales.add_sale')),
             ('الكميات المتوفرة', 'المخزون', 'inventory:stock', 'warehouse',
              _has_perm('inventory.view_stockmovement'))]
    for title, description, url_name, icon, allowed in pages:
        if search_term in title and allowed(request):
            results.append(SearchResult(title=title, description=description, link=reverse(url_name), icon=icon))

    for app in admin.site.get_app_list(request):
        for model_info in app['models']:
            model = model_info['model']
            model_admin = admin.site._registry.get(model)
            if (model_admin is None or not model_admin.get_search_fields(request)
                    or not model_admin.has_view_or_change_permission(request)):
                continue
            queryset, _ = model_admin.get_search_results(request, model_admin.get_queryset(request), search_term)
            label = model._meta.label_lower
            for obj in queryset[:PER_MODEL]:
                results.append(SearchResult(
                    title=str(obj),
                    description=f'{app["name"]} - {model._meta.verbose_name}',
                    link=reverse(f'admin:{model._meta.app_label}_{model._meta.model_name}_change', args=[obj.pk]),
                    icon=MODEL_ICONS.get(label, 'data_object'),
                ))
    return results


# ---------------------------------------------------------------- الرئيسية: المؤشرات (KPI)

def dashboard_callback(request, context):
    """settings.UNFOLD['DASHBOARD_CALLBACK']: يضيف للرئيسية (sales/templates/admin/sales/index_with_pos.html)
    المؤشرات التي يحقّ للمستخدم رؤيتها فقط. الحساب في core/kpis.py.

      مبيعات اليوم، الرسم، آخر الفواتير   ← sales.view_sale، ضمن نطاق فروعه
      المقبوضات                          ← أجزاء المبيعات بـ view_sale، والدفعات بـ sales.view_payment
      الذمم وأعلى 5                      ← كل الفروع (view_all_branches) و catalog.view_customer
      الأصناف النافدة وقاربت النفاد      ← inventory.view_stockmovement، ضمن نطاق فروعه
    """
    from core import kpis

    user = request.user
    scope = kpis.branch_scope(user, request.GET.get('branch'))
    can = {
        'sales': user.has_perm('sales.view_sale'),
        'payments': user.has_perm('sales.view_payment'),
        'receivables': scope.sees_all and (user.has_perm('catalog.view_customer')
                                           or user.has_perm('catalog.change_customer')),
        'stock': user.has_perm('inventory.view_stockmovement'),
        'customers': user.has_perm('catalog.view_customer') or user.has_perm('catalog.change_customer'),
    }
    # كل المفاتيح صريحة (None افتراضيًا): المتغير الناقص في القالب نص فارغ، و'' is not None صحيح
    data = {'scope': scope, 'can': can, 'today': None, 'sales': None, 'chart': None, 'chart_days': None,
            'latest': None, 'payments': None, 'cash_in_drawer': None, 'stock': None, 'receivables': None}
    if not scope.empty:
        from django.utils import timezone
        today = timezone.localdate()
        data['today'] = today
        if can['sales']:
            data['sales'] = kpis.sales_today(scope, today)
            days = kpis.sales_last_days(scope, today)
            data['chart_days'] = days
            data['chart'] = {   # للرسم عبر json_script (core/static/core/dashboard-chart.js)
                'labels': [d['date'].isoformat() for d in days],
                'cash': [float(d['cash']) for d in days],
                'credit': [float(d['credit']) for d in days],
                'returns': [-float(d['returns']) for d in days],   # سالبة: أعمدة تحت الصفر
            }
            data['latest'] = kpis.latest_sales(scope)
        if can['payments']:
            data['payments'] = kpis.payments_today(scope, today)
        if can['sales'] or can['payments']:
            # "نقدًا في الصندوق": كاش المبيعات + المدفوع عند البيع (لا طريقة دفع له في الفاتورة، فيُحتسب نقدًا)
            # + الدفعات النقدية. الشيكات والتحويلات بنود منفصلة. كل جزء فقط لمن يملك صلاحيته.
            # − نقد مرتجعات الفواتير الكاش اليوم (يظهر لمن يرى المبيعات).
            sales, payments = data.get('sales'), data.get('payments')
            data['cash_in_drawer'] = ((sales['cash'] + sales['paid_at_sale'] - sales['returns_cash'])
                                      if sales else 0) + (payments['cash'] if payments else 0)
        if can['stock']:
            data['stock'] = kpis.stock_alerts(scope)
    if can['receivables']:
        data['receivables'] = kpis.receivables()
    context['kpi'] = data
    return context
