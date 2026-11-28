"""دور "مشاهد المخزن فقط" (warehouse_viewer).

الصلاحيات نفسها صلاحيات Django العادية في Group باسم warehouse_viewer (تُنشأ في inventory/migrations/0005).
هذا الملف يضيف ما لا تعبّر عنه صلاحيات Django:
  - قيد الفرع: المشاهد يرى فروعه المسندة فقط (Branch.users).
  - إخفاء الأسعار عنه، لأن view_product وحدها تعرض السعر.
بقية الأدوار لا يمسّها شيء: allowed_branch_ids ترجع None لها، أي بلا قيد.
"""
from django.db.models import Q

WAREHOUSE_VIEWER_GROUP = 'warehouse_viewer'
EXPORT_STOCK_PERM = 'inventory.export_stock_report'

# الصلاحيات التي تُعطى للـ Group (app_label, codename). المصدر الوحيد لها: تستخدمه الـ migration والاختبارات.
WAREHOUSE_VIEWER_PERMISSIONS = (
    ('catalog', 'view_product'),
    ('inventory', 'view_stockmovement'),
    ('inventory', 'view_receipt'),
    ('inventory', 'view_receiptitem'),
    ('inventory', 'view_transfer'),
    ('inventory', 'view_transferitem'),
    ('inventory', 'export_stock_report'),
)


def is_warehouse_viewer(user):
    """عضو في Group المشاهد. المدير (superuser) ليس مشاهدًا حتى لو أُضيف للمجموعة."""
    if not getattr(user, 'is_authenticated', False) or user.is_superuser:
        return False
    cached = getattr(user, '_is_warehouse_viewer', None)
    if cached is None:
        cached = user.groups.filter(name=WAREHOUSE_VIEWER_GROUP).exists()
        user._is_warehouse_viewer = cached
    return cached


def allowed_branch_ids(user):
    """None = بلا قيد (كل الأدوار غير المشاهد).
    للمشاهد: أرقام فروعه المسندة، وقائمة فارغة إن لم يُسند له فرع، فلا يرى شيئًا بدل أن يرى كل شيء."""
    if not is_warehouse_viewer(user):
        return None
    cached = getattr(user, '_allowed_branch_ids', None)
    if cached is None:
        cached = list(user.assigned_branches.values_list('pk', flat=True))
        user._allowed_branch_ids = cached
    return cached


def filter_by_branch(queryset, user, *branch_fields):
    """يقصر queryset على فروع المستخدم. مع أكثر من حقل (التحويل: من/إلى) يكفي أن يطابق أحدها."""
    ids = allowed_branch_ids(user)
    if ids is None:
        return queryset
    condition = Q()
    for field in branch_fields:
        condition |= Q(**{f'{field}__in': ids})
    return queryset.filter(condition)
