from decimal import Decimal

from django.contrib import admin
from django.contrib.admin.utils import unquote
from django.core.exceptions import PermissionDenied
from django.utils.formats import localize
from django.utils.html import format_html, format_html_join
from unfold.admin import ModelAdmin, TabularInline

from core.admin_mixins import ArabicSearchMixin, AuditAdminMixin, NoHistoryForWarehouseViewerMixin
from core.permissions import is_warehouse_viewer
from sales.services import customer_balance, customer_statement

from .units import derived_per_stock_unit, measure_per_stock_unit

from .models import Branch, Customer, Product, ProductUnit, Unit


@admin.register(Branch)
class BranchAdmin(ModelAdmin):
    list_display = ['name', 'kind', 'is_active']
    list_filter = ['kind', 'is_active']
    filter_horizontal = ['users']


@admin.register(Unit)
class UnitAdmin(ModelAdmin):
    list_display = ['name', 'dimension', 'products_count', 'is_active']
    list_filter = ['dimension', 'is_active']
    search_fields = ['name']

    @admin.display(description='الأصناف برصيدها')
    def products_count(self, obj):
        return obj.products.count()


def product_conversions(product):
    """ما تساويه وحدة رصيد واحدة بكل وحدة أخرى فعّالة، ومن أين جاء الرقم. للعرض في صفحة الصنف.

    الوحدة التي لا قاعدة لها لا تظهر أصلًا: لا يُعرض عنها صفر ولا رقم مخترع.
    """
    if not product.stock_unit_id:
        return []
    rows = []
    for unit in Unit.objects.filter(is_active=True).exclude(pk=product.stock_unit_id):
        measure = measure_per_stock_unit(product, unit)
        if measure is None:
            continue
        source = 'الأبعاد' if derived_per_stock_unit(product, unit) is not None else 'معامل صريح'
        rows.append({'unit': unit.name, 'measure': f'{measure.normalize():f}', 'source': source})
    return rows


class ProductUnitInline(TabularInline):
    """وحدات البيع والشراء الإضافية: ما لا تحسبه الأبعاد وحده (مثل "ربطة = 12 لوحًا")."""

    model = ProductUnit
    extra = 0
    fields = ['unit', 'per_stock_unit']
    verbose_name = 'وحدة بيع وشراء'
    verbose_name_plural = 'وحدات بيع وشراء إضافية (بمعامل صريح)'


@admin.register(Product)
class ProductAdmin(NoHistoryForWarehouseViewerMixin, ArabicSearchMixin, AuditAdminMixin, ModelAdmin):
    list_display = ['name', 'category', 'unit_column', 'dimensions_column', 'default_price', 'is_active']
    list_filter = ['category', 'stock_unit', 'is_active']
    search_fields = ['search_name']   # البحث الفعلي في ArabicSearchMixin
    list_editable = ['default_price']
    list_select_related = ['stock_unit']
    inlines = [ProductUnitInline]
    change_form_template = 'admin/catalog/product/change_form.html'

    @admin.display(description='الوحدة', ordering='stock_unit__name')
    def unit_column(self, obj):
        """وحدة الرصيد، أو النص القديم مع تنبيه ما دام الصنف لم يُربط بوحدة بعد (أمر convert_units)."""
        if obj.stock_unit_id:
            return obj.stock_unit.name
        return format_html('<span title="لم تُحدَّد وحدة رصيد بعد">{} ⚠</span>', obj.unit)

    @admin.display(description='الأبعاد (مم)')
    def dimensions_column(self, obj):
        values = [obj.length_mm, obj.width_mm, obj.thickness_mm]
        if not any(values):
            return '—'
        # normalize ثم :f تحذف الأصفار الزائدة بلا صيغة أسية: 2000.00 ← 2000، و0.50 ← 0.5
        return format_html('<span dir="ltr">{}</span>',
                           '×'.join(f'{v.normalize():f}' if v else '?' for v in values))
    # ما يُخفى عن "مشاهد المخزن فقط": السعر، وسجل التعديلات لأنه يعرض تغييرات السعر.
    # وصفحة "التاريخ" ممنوعة عنه للسبب نفسه (NoHistoryForWarehouseViewerMixin).
    hidden_from_warehouse_viewer = ('default_price', 'audit_history')

    def get_list_display(self, request):
        fields = list(super().get_list_display(request))
        if is_warehouse_viewer(request.user):
            fields = [f for f in fields if f not in self.hidden_from_warehouse_viewer]
        return fields

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if is_warehouse_viewer(request.user):
            fields = [f for f in fields if f not in self.hidden_from_warehouse_viewer]
        return fields

    # بحث الأصناف في بنود السندات والتحويلات والجرد: الفعّالة فقط (M6)، كالقوائم في core/admin_mixins.py:
    # ActiveChoicesMixin. (app_label, model_name) هو النموذج صاحب الحقل كما يرسله autocomplete.
    ACTIVE_ONLY_AUTOCOMPLETE = {('inventory', 'receiptitem'), ('inventory', 'transferitem'),
                                ('inventory', 'stockcountitem')}

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(request, queryset, search_term)
        match = getattr(request, 'resolver_match', None)
        source = (request.GET.get('app_label'), request.GET.get('model_name'))
        if match and match.url_name == 'autocomplete' and source in self.ACTIVE_ONLY_AUTOCOMPLETE:
            queryset = queryset.filter(is_active=True)
        return queryset, may_have_duplicates

    def change_view(self, request, object_id, form_url='', extra_context=None):
        """المشاهد يرى في صفحة الصنف رصيده في فروعه المسندة، والجميع يرى التحويلات المتاحة."""
        extra_context = dict(extra_context or {})
        product = self.get_object(request, unquote(object_id))
        if product is not None:
            extra_context['conversions'] = product_conversions(product)
        if product is not None and is_warehouse_viewer(request.user):
            from inventory.views import product_stock_by_branch   # تجنّب استيراد دائري catalog ↔ inventory
            extra_context['stock_by_branch'] = product_stock_by_branch(request.user, product)
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Customer)
class CustomerAdmin(ArabicSearchMixin, AuditAdminMixin, ModelAdmin):
    list_display = ['name', 'phone', 'current_balance', 'is_active']
    list_filter = ['is_active']
    search_fields = ['search_name', 'phone']   # البحث الفعلي في ArabicSearchMixin
    search_raw_fields = ('phone',)
    readonly_fields = ['current_balance', 'statement']

    # ---- الحذف: الزبون الذي له أثر مالي يُعطَّل (فعّال = لا) ولا يُحذف (docs/FIXES.md البند 11).
    # الفواتير والدفعات تحميه أصلًا (on_delete=PROTECT في sales/models.py)، والرصيد الافتتاحي لا يحميه شيء آخر.

    @staticmethod
    def delete_blockers(customer):
        """أسباب منع حذف الزبون؛ قائمة فارغة = يُحذف."""
        reasons = []
        if customer.opening_balance:
            reasons.append('رصيده الافتتاحي غير صفري')
        if customer.sales.exists():
            reasons.append('له فواتير')
        if customer.payments.exists():
            reasons.append('له دفعات')
        return reasons

    def has_delete_permission(self, request, obj=None):
        if obj is not None and self.delete_blockers(obj):
            return False
        return super().has_delete_permission(request, obj)

    def get_deleted_objects(self, objs, request):
        """الحذف الجماعي (delete_selected) لا يمر بـ has_delete_permission لكل زبون: الزبائن الممنوعون يُضافون
        إلى "المحميّة"، فتشرح صفحة التأكيد السبب ويرفض Django التنفيذ."""
        deleted, counts, perms_needed, protected = super().get_deleted_objects(objs, request)
        blocked = [f'{c} — لا يُحذف: {"، ".join(r)}. عطّله بدل حذفه.'
                   for c in objs if (r := self.delete_blockers(c))]
        if blocked:
            # Django يضع "زبون" في perms_needed لأن has_delete_permission(obj) أعلاه False، فتقول الصفحة
            # "ليس لحسابك صلاحية". السبب الحقيقي في blocked؛ ومن لا يملك صلاحية الحذف أصلًا لا يصل لهذا الإجراء.
            perms_needed = set(perms_needed) - {self.opts.verbose_name}
        return deleted, counts, perms_needed, list(protected) + blocked

    def delete_queryset(self, request, queryset):
        """حزام أمان أخير لأي طريق حذف جماعي آخر."""
        if any(self.delete_blockers(c) for c in queryset):
            raise PermissionDenied
        super().delete_queryset(request, queryset)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None and obj.pk:
            # الرصيد الافتتاحي يُدخل عند إنشاء الزبون فقط، فتعديله لاحقًا يغيّر كشفه كله بأثر رجعي.
            fields.insert(0, 'opening_balance')
        return fields

    def get_queryset(self, request):
        """الرصيد محسوب داخل استعلام القائمة نفسه (core/kpis.py: customers_with_balance)، لا استعلام لكل
        زبون (M2 في تقرير الفحص). ويصير عمود الرصيد قابلًا للترتيب."""
        from core.kpis import customers_with_balance   # تجنّب استيراد دائري catalog ↔ core
        return customers_with_balance(super().get_queryset(request))

    @admin.display(description='الرصيد الحالي', ordering='balance')
    def current_balance(self, obj):
        if obj is None or obj.pk is None:
            return '-'
        balance = getattr(obj, 'balance', None)
        if balance is None:   # كائن لم يأتِ من get_queryset
            balance = customer_balance(obj)
        # localize صراحةً: صفحة التعديل تعرض الحقول المحسوبة كنص خام بلا تنسيق، بخلاف القائمة.
        return localize(Decimal(balance).quantize(Decimal('0.001')))

    @staticmethod
    def _statement_description(row):
        """وصف الصف. للفاتورة: العنوان ثم كل بند في سطر، واسم الصنف داخل <bdi>."""
        if 'items' not in row:
            return row['description']
        lines = format_html_join(
            '', '<br><bdi>{}</bdi> × {} بسعر {}', row['items'],
        )
        return format_html('<bdi>{}</bdi>:{}', row['title'], lines)

    @admin.display(description='كشف الحساب')
    def statement(self, obj):
        if obj is None or obj.pk is None:
            return '-'
        rows = format_html_join(
            '', '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>',
            (
                (
                    localize(row['date']) if row['date'] else '',
                    self._statement_description(row),
                    localize(row['debit']) if row['debit'] else '',
                    localize(row['credit']) if row['credit'] else '',
                    localize(row['balance']),
                )
                for row in customer_statement(obj)
            ),
        )
        return format_html(
            '<table><thead><tr><th>{}</th><th>{}</th><th>{}</th><th>{}</th><th>{}</th></tr></thead>'
            '<tbody>{}</tbody></table>',
            'التاريخ', 'البيان', 'عليه', 'له', 'الرصيد', rows,
        )