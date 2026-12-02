from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from core.admin_mixins import (AuditAdminMixin, CancellableAdminMixin, LockedAfterSaveInlineMixin,
                               PlainReadonlyRelationsMixin)
from inventory.admin import DocumentAdmin, RelatedIconsMixin

from .models import Payment, Sale, SaleItem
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
    list_display = ['number', 'date', 'branch', 'kind', 'customer', 'total', 'paid_at_sale', 'status_badge',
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

    @admin.display(description='الفاتورة')
    def document_links(self, obj):
        return format_html(
            '<a href="{}">عرض</a> · <a href="{}" target="_blank" rel="noopener">A4</a> · '
            '<a href="{}" target="_blank" rel="noopener">80mm</a>',
            reverse('sales:detail', args=[obj.pk]), reverse('sales:print_a4', args=[obj.pk]),
            reverse('sales:print_receipt', args=[obj.pk]),
        )

    def get_list_display(self, request):
        """عمود الروابط لمن يفتح صفحات sales/ فقط (تتطلب view_sale تحديدًا)."""
        fields = list(super().get_list_display(request))
        if request.user.has_perm('sales.view_sale'):
            fields.append('document_links')
        return fields


@admin.register(Payment)
class PaymentAdmin(PlainReadonlyRelationsMixin, CancellableAdminMixin, AuditAdminMixin, RelatedIconsMixin,
                   ModelAdmin):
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
