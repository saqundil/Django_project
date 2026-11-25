from django.contrib import admin, messages

from .models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from .services import post_receipt, post_transfer

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['date', 'branch', 'product', 'kind', 'qty', 'source', 'note']
    list_filter = ['branch', 'kind', 'date']
    search_fields = ['product__name', 'note']
    date_hierarchy = 'date'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class DocumentAdmin(admin.ModelAdmin):
    """سلوك مشترك للمستندات: تسجيل من أدخلها، وتسجيل حركاتها بعد حفظ البنود."""
    post_function = None

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        warnings = type(self).post_function(form.instance) or []
        for warning in warnings:
            self.message_user(request, warning, messages.WARNING)

    def has_delete_permission(self, request, obj=None):
        return False  # الإلغاء سيأتي في خطوة لاحقة، والحذف يترك حركات يتيمة


class ReceiptItemInline(admin.TabularInline):
    model = ReceiptItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']


@admin.register(Receipt)
class ReceiptAdmin(DocumentAdmin):
    post_function = post_receipt
    inlines = [ReceiptItemInline]
    list_display = ['id', 'date', 'branch', 'source_note', 'created_by']
    list_filter = ['branch', 'date']


class TransferItemInline(admin.TabularInline):
    model = TransferItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']


@admin.register(Transfer)
class TransferAdmin(DocumentAdmin):
    post_function = post_transfer
    inlines = [TransferItemInline]
    list_display = ['id', 'date', 'from_branch', 'to_branch', 'note', 'created_by']
    list_filter = ['from_branch', 'to_branch', 'date']