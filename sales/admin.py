from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin, TabularInline

from core.admin_mixins import (ActiveChoicesMixin, AuditAdminMixin, CancellableAdminMixin,
                               LockedAfterSaveInlineMixin, PlainReadonlyRelationsMixin)
from inventory.admin import DocumentAdmin, RelatedIconsMixin

from .models import Payment, Sale, SaleItem, SaleReturn, SaleReturnItem
from .services import post_sale


class SaleItemInline(PlainReadonlyRelationsMixin, LockedAfterSaveInlineMixin, RelatedIconsMixin,
                     TabularInline):
    model = SaleItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']
    fields = ['product', 'qty', 'unit_price', 'line_total']
    readonly_fields = ['line_total']


@admin.register(Sale)
class SaleAdmin(DocumentAdmin):
    post_function = post_sale
    related_add_fields = ('customer',)
    inlines = [SaleItemInline]
    fields = ['branch', 'kind', 'customer', 'date', 'discount', 'paid_at_sale', 'total', 'note']
    readonly_fields = ['total']
    autocomplete_fields = ['customer']
    list_display = ['number', 'date', 'branch', 'kind_badge', 'customer', 'total', 'paid_at_sale', 'status_badge',
                    'created_by']
    list_filter = ['status', 'kind', 'branch', 'date']
    search_fields = ['customer__name', 'note']
    # الفاتورة المحفوظة للقراءة فقط؛ التصحيح بالإلغاء ثم فاتورة جديدة من شاشة البيع (docs/FIXES.md البند 6)
    read_only_after_save = True
    # أزرار عرض الفاتورة وطباعتها (sales/templates/admin/sales/sale/change_form.html)
    change_form_template = 'admin/sales/sale/change_form.html'
    # Sale.get_absolute_url يُظهر زر Django "عرض على الموقع"؛ زر "عرض الفاتورة" في القالب يغني عنه
    view_on_site = False

    def has_add_permission(self, request):
        """الطريق الوحيد لإنشاء فاتورة هو شاشة البيع (sales:new): حماية الإرسال المزدوج، والأصناف والفروع
        الفعّالة فقط، واقتراح السعر. زر "فاتورة جديدة (شاشة البيع)" في القائمة بديل زر الإضافة."""
        return False

    @admin.display(description='نوع البيع', ordering='kind')
    def kind_badge(self, obj):
        # على الحساب كهرماني (دين على الزبون)، والكاش محايد
        variant = 'warning' if obj.kind == Sale.Kind.CREDIT else 'neutral'
        return format_html('<span class="dash-badge dash-badge-{}">{}</span>', variant, obj.get_kind_display())

    @admin.display(description='الفاتورة')
    def document_links(self, obj):
        """أزرار أيقونات مع تلميح (title) واسم مقروء لقارئ الشاشة (aria-label)."""
        button = ('<a href="{}" class="dash-icon-btn" title="{}" aria-label="{}"{}>'
                  '<span class="material-symbols-outlined" aria-hidden="true">{}</span></a>')
        new_tab = mark_safe(' target="_blank" rel="noopener"')
        return format_html(
            '<span class="dash-icon-group">' + button * 3 + '</span>',
            reverse('sales:detail', args=[obj.pk]), 'عرض الفاتورة', 'عرض الفاتورة', '', 'visibility',
            reverse('sales:print_a4', args=[obj.pk]), 'طباعة A4', 'طباعة A4', new_tab, 'print',
            reverse('sales:print_receipt', args=[obj.pk]), 'إيصال 80mm', 'إيصال 80mm', new_tab,
            'receipt',
        )

    def get_list_display(self, request):
        """عمود الروابط لمن يفتح صفحات sales/ فقط (تتطلب view_sale تحديدًا)."""
        fields = list(super().get_list_display(request))
        if request.user.has_perm('sales.view_sale'):
            fields.append('document_links')
        return fields


@admin.register(Payment)
class PaymentAdmin(ActiveChoicesMixin, PlainReadonlyRelationsMixin, CancellableAdminMixin, AuditAdminMixin,
                   RelatedIconsMixin, ModelAdmin):
    # الفرع المستلِم من الفروع الفعّالة فقط (ActiveChoicesMixin). الزبون غير المقيّد: زبون معطّل قد يسدّد دينًا قديمًا.
    # الدفعة المحفوظة للقراءة فقط؛ التصحيح بالإلغاء ثم دفعة جديدة (docs/FIXES.md البند 6)
    read_only_after_save = True
    related_add_fields = ('customer',)
    list_display_links = ['number']
    fields = ['customer', 'branch', 'date', 'amount', 'method', 'note']
    autocomplete_fields = ['customer']
    list_display = ['number', 'date', 'customer', 'branch', 'amount', 'method', 'status_badge', 'created_by']
    list_filter = ['status', 'method', 'branch', 'date']
    search_fields = ['customer__name', 'note']

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False


class SaleReturnItemInline(PlainReadonlyRelationsMixin, LockedAfterSaveInlineMixin, TabularInline):
    model = SaleReturnItem
    extra = 0
    fields = ['product', 'qty', 'unit_price', 'line_total']
    readonly_fields = ['product', 'unit_price', 'line_total']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(SaleReturn)
class SaleReturnAdmin(DocumentAdmin):
    """مرتجع المبيعات (H5): يُنشأ من صفحة الفاتورة فقط (زر "مرتجع")، وهنا للعرض والإلغاء والطباعة.
    للقراءة فقط بعد الحفظ؛ التصحيح بإلغاء المرتجع ثم مرتجع جديد."""
    read_only_after_save = True
    inlines = [SaleReturnItemInline]
    fields = ['sale', 'branch', 'date', 'reason', 'total', 'refund']
    readonly_fields = ['branch', 'total', 'refund']
    list_display = ['number', 'date', 'sale', 'branch', 'customer', 'total', 'refund', 'status_badge', 'created_by']
    list_filter = ['status', 'branch', 'date']
    search_fields = ['sale__customer__name', 'reason', 'sale__id']
    list_select_related = ['sale__customer', 'branch', 'created_by']
    change_form_template = 'admin/sales/salereturn/change_form.html'

    def has_add_permission(self, request):
        return False   # من صفحة الفاتورة (sales:new_return): البنود والكميات من الفاتورة نفسها

    @admin.display(description='الزبون')
    def customer(self, obj):
        return obj.sale.customer or '—'

    @admin.display(description='طريقة الإرجاع')
    def refund(self, obj):
        return obj.refund_label
