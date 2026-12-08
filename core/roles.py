"""الأدوار الثلاثة (مجموعات Django) وصلاحياتها: المصدر الوحيد لها.
يستعملها الأمر setup_roles (للتشغيل الحقيقي) والبيانات التجريبية (core/seeders/auth.py).

M7 في تقرير الفحص: كانت المجموعات تُنشأ بالبيانات التجريبية فقط، فلا طريقة لإعدادها على جهاز الإنتاج.

صلاحيات المدير بالتطبيق كاملًا، فأي صلاحية جديدة في المبيعات أو الأصناف أو المخزون (مثل allow_negative_stock
لاحقًا) تصله بإعادة تشغيل setup_roles. المحاسب والبائع بقائمة صريحة: لا يأخذان صلاحية جديدة إلا بقرار.
إدارة المستخدمين (auth) ليست في أي دور: للمدير العام (superuser) وحده.
"""
from django.conf import settings
from django.contrib.auth.models import Group, Permission
from django.db.models import Q

MANAGER = 'مدير'
ACCOUNTANT = 'محاسب'
SELLER = 'بائع'

MANAGER_APPS = ('sales', 'catalog', 'inventory')

ROLES = {
    MANAGER: {
        'description': 'كل المبيعات والأصناف والمخزون، والإلغاء، والمرتجعات، والفاتورة بتاريخ قديم، '
                       'والبيع بلا رصيد (مع تحذير)، وأرقام كل الفروع، وبيانات الشركة، وسجل التعديلات للقراءة.',
        'apps': MANAGER_APPS,
        'permissions': (
            ('core', 'view_auditlog'),
            ('core', 'view_companysettings'), ('core', 'change_companysettings'),
            ('core', 'view_loginlock'), ('core', 'delete_loginlock'),   # فك قفل الدخول (H7)
        ),
    },
    ACCOUNTANT: {
        'description': 'يرى الفواتير والمخزون في كل الفروع، ويسجّل الدفعات ويلغيها، ويدير بيانات العملاء. '
                       'لا يبيع ولا يلغي فاتورة ولا يغيّر الأسعار.',
        'apps': (),
        'permissions': (
            ('sales', 'view_sale'), ('sales', 'view_saleitem'),
            ('sales', 'view_payment'), ('sales', 'add_payment'), ('sales', 'cancel_payment'),
            ('sales', 'view_salereturn'), ('sales', 'view_salereturnitem'),   # يرى المرتجعات ولا ينشئها
            ('catalog', 'view_customer'), ('catalog', 'add_customer'), ('catalog', 'change_customer'),
            ('catalog', 'view_product'), ('catalog', 'view_branch'), ('catalog', 'view_all_branches'),
            ('inventory', 'view_stockmovement'), ('inventory', 'export_stock_report'),
            ('inventory', 'view_receipt'), ('inventory', 'view_receiptitem'),
            ('inventory', 'view_transfer'), ('inventory', 'view_transferitem'),
            ('inventory', 'view_stockcount'), ('inventory', 'view_stockcountitem'),
            ('core', 'view_auditlog'), ('core', 'view_companysettings'),
        ),
    },
    SELLER: {
        'description': 'شاشة البيع وفواتيره، وقبض الدفعات، وإضافة عميل. '
                       f'التاريخ حتى {settings.SALES_BACKDATE_DAYS} أيام للخلف فقط، ولا إلغاء.',
        'apps': (),
        'permissions': (
            ('sales', 'view_sale'), ('sales', 'add_sale'), ('sales', 'view_payment'), ('sales', 'add_payment'),
            ('catalog', 'view_customer'), ('catalog', 'add_customer'), ('catalog', 'view_product'),
        ),
    },
}


class MissingPermissions(Exception):
    """صلاحيات في ROLES غير موجودة في القاعدة (لم يُشغَّل migrate بعد)."""

    def __init__(self, missing):
        self.missing = sorted(missing)
        super().__init__(', '.join(f'{app}.{code}' for app, code in self.missing))


def role_permissions(name):
    """صلاحيات الدور كما هي في القاعدة. ترفع MissingPermissions إن نقص شيء من القائمة الصريحة."""
    role = ROLES[name]
    wanted = set(role['permissions'])
    query = Q(content_type__app_label__in=role['apps'])
    for app, code in wanted:
        query |= Q(content_type__app_label=app, codename=code)
    found = list(Permission.objects.filter(query).select_related('content_type'))
    missing = wanted - {(p.content_type.app_label, p.codename) for p in found}
    if missing:
        raise MissingPermissions(missing)
    return found


def apply_role(name, reset=False):
    """ينشئ المجموعة إن لم تكن، ويضيف صلاحياتها. reset=True: يحذف أيضًا ما ليس في الدور.
    يرجع (المجموعة، أُنشئت؟، المضافة، المحذوفة) والأخيرتان قوائم Permission."""
    wanted = role_permissions(name)
    group, created = Group.objects.get_or_create(name=name)
    current = set(group.permissions.all())
    added = [p for p in wanted if p not in current]
    removed = [p for p in current if p not in set(wanted)] if reset else []
    group.permissions.add(*added)
    group.permissions.remove(*removed)
    return group, created, added, removed
