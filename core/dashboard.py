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
                _model_item('سندات التنزيل', 'move_to_inbox', 'inventory', 'receipt'),
                _model_item('التحويلات بين الفروع', 'swap_horiz', 'inventory', 'transfer'),
                _model_item('حركات المخزون', 'sync_alt', 'inventory', 'stockmovement'),
            ],
        },
        {
            'title': 'الإعدادات والنظام',
            'collapsible': True,
            'items': [
                _model_item('الفروع', 'store', 'catalog', 'branch'),
                _model_item('المستخدمون', 'person', 'auth', 'user'),
                _model_item('المجموعات والأدوار', 'shield_person', 'auth', 'group'),
                _model_item('سجل التعديلات', 'history', 'core', 'auditlog'),
            ],
        },
    ]


# ---------------------------------------------------------------- البحث السريع (Ctrl+K)

# أيقونة كل نموذج في نتائج البحث، كما في القائمة الجانبية
MODEL_ICONS = {
    'sales.sale': 'receipt_long', 'sales.payment': 'payments', 'catalog.customer': 'group',
    'catalog.product': 'inventory_2', 'catalog.branch': 'store', 'inventory.receipt': 'move_to_inbox',
    'inventory.transfer': 'swap_horiz', 'inventory.stockmovement': 'sync_alt', 'auth.user': 'person',
    'auth.group': 'shield_person', 'core.auditlog': 'history',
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
