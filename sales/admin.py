from django.contrib import admin

from core.admin_mixins import AuditAdminMixin, CancellableAdminMixin, LockedWhenCancelledInlineMixin
from inventory.admin import DocumentAdmin, RelatedIconsMixin

from .models import Payment, Sale, SaleItem
from .services import post_sale


class SaleItemInline(LockedWhenCancelledInlineMixin, RelatedIconsMixin, admin.TabularInline):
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


@admin.register(Payment)
class PaymentAdmin(CancellableAdminMixin, AuditAdminMixin, RelatedIconsMixin, admin.ModelAdmin):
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
