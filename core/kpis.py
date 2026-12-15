"""مؤشرات الرئيسية (KPI). كل دالة استعلام واحد (aggregate أو قائمة بـ values/select_related)، بلا N+1.

قواعد ثابتة:
  - الملغى (status=cancelled) خارج كل المجاميع. "آخر الفواتير" وحدها تعرض الملغاة بشارة، ولا تجمعها.
  - "اليوم" = timezone.localdate() (Asia/Amman)، ويُقارن بتاريخ المستند (date) لا وقت إدخاله.
  - نطاق الفروع (BranchScope): None = كل الفروع. من لا يملك catalog.view_all_branches يرى فروعه المسندة فقط.
  - الأرقام هنا للعرض؛ لا تكتب شيئًا ولا تغيّر منطق الحساب (الرصيد بنفس معادلة sales.services.customer_balance).
"""
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, F, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from catalog.models import Branch, Customer
from inventory.models import StockMovement
from sales.models import Payment, Sale, SaleReturn

ALL_BRANCHES_PERM = 'catalog.view_all_branches'
CHART_DAYS = 30
LATEST_SALES = 8
TOP_DEBTORS = 5

MONEY = DecimalField(max_digits=14, decimal_places=3)
ZERO = Value(Decimal('0'), output_field=MONEY)


def _sum(field_name, **filters):
    expression = Sum(field_name, filter=Q(**filters)) if filters else Sum(field_name)
    return Coalesce(expression, ZERO, output_field=MONEY)


# ---------------------------------------------------------------- نطاق الفروع

def sees_all_branches(user):
    return user.is_active and (user.is_superuser or user.has_perm(ALL_BRANCHES_PERM))


@dataclass
class BranchScope:
    """ids=None: كل الفروع. sees_all: يملك view_all_branches (فيظهر له فلتر الفرع)."""
    sees_all: bool
    ids: list | None
    branches: list = field(default_factory=list)   # المدير: كل الفروع الفعّالة للفلتر؛ البائع: فروعه
    selected: Branch | None = None

    @property
    def empty(self):
        return self.ids is not None and not self.ids

    def q(self, field_name='branch'):
        return Q() if self.ids is None else Q(**{f'{field_name}__in': self.ids})


def branch_scope(user, requested=None):
    """استعلام واحد: الفروع الفعّالة (للمدير، مع اختيار ?branch=) أو الفروع المسندة (للبائع)."""
    if sees_all_branches(user):
        branches = list(Branch.objects.filter(is_active=True))
        selected = next((b for b in branches if str(b.pk) == str(requested)), None) if requested else None
        return BranchScope(True, [selected.pk] if selected else None, branches, selected)
    branches = list(user.assigned_branches.filter(is_active=True))
    return BranchScope(False, [b.pk for b in branches], branches)


# ---------------------------------------------------------------- المؤشرات

def _returns_by_kind(queryset):
    """مجموع المرتجعات النشطة: كاش (نقد أُعيد) وعلى الحساب (خُصم من الأرصدة) والمجموع."""
    return queryset.filter(status=SaleReturn.Status.ACTIVE).aggregate(
        cash=_sum('total', sale__kind=Sale.Kind.CASH), credit=_sum('total', sale__kind=Sale.Kind.CREDIT))


def sales_today(scope, today=None):
    """مبيعات اليوم: كاش وعلى الحساب وعدد الفواتير، والمدفوع عند البيع في فواتير الحساب،
    ومرتجعات اليوم (بتاريخ المرتجع، في فرع الفاتورة) والصافي = المبيعات − المرتجعات."""
    today = today or timezone.localdate()
    data = Sale.objects.filter(scope.q(), status=Sale.Status.ACTIVE, date=today).aggregate(
        cash=_sum('total', kind=Sale.Kind.CASH),
        credit=_sum('total', kind=Sale.Kind.CREDIT),
        paid_at_sale=_sum('paid_at_sale', kind=Sale.Kind.CREDIT),
        count=Count('id'),
    )
    data['total'] = data['cash'] + data['credit']
    returns = _returns_by_kind(SaleReturn.objects.filter(scope.q(), date=today))
    data['returns_cash'], data['returns_credit'] = returns['cash'], returns['credit']
    data['returns'] = returns['cash'] + returns['credit']
    data['net'] = data['total'] - data['returns']
    data['average'] = (data['total'] / data['count']).quantize(Decimal('0.001')) if data['count'] else None
    return data


def payments_today(scope, today=None):
    """دفعات الزبائن اليوم حسب طريقة الدفع (Payment.branch = الفرع المستلِم)."""
    today = today or timezone.localdate()
    method = Payment.Method
    return Payment.objects.filter(scope.q(), status=Payment.Status.ACTIVE, date=today).aggregate(
        cash=_sum('amount', method=method.CASH),
        cheque=_sum('amount', method=method.CHEQUE),
        transfer=_sum('amount', method=method.TRANSFER),
        total=_sum('amount'),
        count=Count('id'),
    )


def _customer_sum(queryset, field_name, group_by='customer'):
    totals = queryset.values(group_by).annotate(s=Sum(field_name)).values('s')[:1]
    return Coalesce(Subquery(totals, output_field=MONEY), ZERO, output_field=MONEY)


def balance_expression():
    """رصيد الزبون كتعبير SQL داخل نفس الاستعلام، بمعادلة customer_balance: افتتاحي + فواتير الحساب النشطة
    − المدفوع عند البيع − الدفعات النشطة − مرتجعات فواتير الحساب النشطة. يُستعمل في annotate(balance=...)."""
    credit = Sale.objects.filter(customer=OuterRef('pk'), kind=Sale.Kind.CREDIT, status=Sale.Status.ACTIVE)
    payments = Payment.objects.filter(customer=OuterRef('pk'), status=Payment.Status.ACTIVE)
    returns = SaleReturn.objects.filter(sale__customer=OuterRef('pk'), sale__kind=Sale.Kind.CREDIT,
                                        status=SaleReturn.Status.ACTIVE)
    return (F('opening_balance') + _customer_sum(credit, 'total') - _customer_sum(credit, 'paid_at_sale')
            - _customer_sum(payments, 'amount') - _customer_sum(returns, 'total', group_by='sale__customer'))


def customers_with_balance(queryset=None):
    """الزبائن (أو queryset معطى) مع رصيد كل منهم في استعلام واحد، بلا استعلام لكل زبون."""
    return (Customer.objects.all() if queryset is None else queryset).annotate(balance=balance_expression())


def cash_returns_today(scope, today=None):
    """النقد المُعاد للزبائن اليوم: مرتجعات الفواتير الكاش النشطة بتاريخ اليوم، في فرع الفاتورة."""
    today = today or timezone.localdate()
    return _returns_by_kind(SaleReturn.objects.filter(scope.q(), date=today))['cash']


def receivables():
    """ذمم الزبائن للشركة كلها (الدين للزبون لا للفرع): مجموع الأرصدة الموجبة فقط وعدد المدينين (استعلام)،
    وأعلى 5 مديونية (استعلام)."""
    debtors = customers_with_balance().filter(balance__gt=0)
    summary = debtors.aggregate(total=Coalesce(Sum('balance'), ZERO, output_field=MONEY), count=Count('id'))
    summary['top'] = list(debtors.order_by('-balance', 'name').values('pk', 'name', 'phone', 'balance')[:TOP_DEBTORS])
    return summary


def stock_alerts(scope):
    """أرصدة الأصناف الفعّالة في الفروع الفعّالة: "نافد" (≤ 0) و"قارب النفاد" (0 < الرصيد ≤ حد إعادة الطلب).
    استعلام واحد مجمّع بالفرع والصنف. صنف لم يدخل فرعًا أبدًا لا رصيد له فيه فلا يظهر."""
    rows = (StockMovement.objects
            .filter(scope.q(), branch__is_active=True, product__is_active=True)
            .values('branch_id', 'branch__name', 'product_id', 'product__name', 'product__unit',
                    'product__stock_unit__name', 'product__reorder_level')
            .annotate(qty=Sum('qty'))
            .filter(Q(qty__lte=0) | Q(qty__lte=F('product__reorder_level')))
            .order_by('qty', 'product__name'))
    out, low = [], []
    for row in rows:
        # نفس قاعدة Product.unit_label: وحدة الرصيد إن وُجدت، وإلا النص القديم
        row['unit_label'] = row['product__stock_unit__name'] or row['product__unit']
        (out if row['qty'] <= 0 else low).append(row)
    return {'out': out, 'low': low}


def sales_last_days(scope, today=None, days=CHART_DAYS):
    """مبيعات آخر 30 يومًا (كاش / على الحساب) يومًا بيوم، ومرتجعات كل يوم (بتاريخ المرتجع) والصافي؛
    الأيام بلا حركة صفر. استعلامان: الفواتير والمرتجعات."""
    today = today or timezone.localdate()
    start = today - timedelta(days=days - 1)
    rows = {row['date']: row for row in (
        Sale.objects.filter(scope.q(), status=Sale.Status.ACTIVE, date__gte=start, date__lte=today)
        .values('date').annotate(cash=_sum('total', kind=Sale.Kind.CASH),
                                 credit=_sum('total', kind=Sale.Kind.CREDIT)).order_by())}
    returns = dict(SaleReturn.objects.filter(scope.q(), status=SaleReturn.Status.ACTIVE,
                                             date__gte=start, date__lte=today)
                   .values('date').annotate(t=_sum('total')).order_by().values_list('date', 't'))
    result = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        row = rows.get(day, {})
        cash, credit = row.get('cash', Decimal('0')), row.get('credit', Decimal('0'))
        returned = returns.get(day, Decimal('0'))
        result.append({'date': day, 'cash': cash, 'credit': credit, 'total': cash + credit,
                       'returns': returned, 'net': cash + credit - returned})
    return result


def latest_sales(scope, limit=LATEST_SALES):
    """آخر الفواتير المدخلة، ومنها الملغاة (تُعرض بشارة حمراء ولا تدخل أي مجموع). استعلام واحد."""
    return list(Sale.objects.filter(scope.q()).select_related('branch', 'customer', 'created_by')
                .order_by('-created_at', '-id')[:limit])
