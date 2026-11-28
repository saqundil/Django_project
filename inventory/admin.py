from django.contrib import admin, messages
from django.contrib.admin.options import IS_POPUP_VAR
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from django.http import HttpResponseRedirect
from django.urls import NoReverseMatch, reverse
from django.utils.formats import localize
from django.utils.html import format_html

from core.admin_mixins import (AuditAdminMixin, BranchScopedAdminMixin, CancellableAdminMixin,
                               LockedWhenCancelledInlineMixin)
from core.permissions import is_warehouse_viewer

from .models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from .services import post_receipt, post_transfer


class RelatedIconsMixin:
    """يزيل أيقونات التعديل والحذف والعرض بجانب حقول الربط في المستندات،
    حتى لا يعدّل الموظف أو يحذف فرعًا أو صنفًا من داخل فاتورة.
    أيقونة الإضافة + تبقى فقط للحقول المذكورة في related_add_fields."""
    related_add_fields = ()

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, request, **kwargs)
        if formfield is not None and isinstance(formfield.widget, RelatedFieldWidgetWrapper):
            widget = formfield.widget
            widget.can_change_related = False
            widget.can_delete_related = False
            widget.can_view_related = False
            widget.can_add_related = widget.can_add_related and db_field.name in self.related_add_fields
        return formfield


@admin.register(StockMovement)
class StockMovementAdmin(BranchScopedAdminMixin, admin.ModelAdmin):
    list_display = ['date', 'branch', 'product', 'kind', 'qty_display', 'document', 'note']
    list_filter = ['branch', 'kind', 'date']
    search_fields = ['product__name', 'note']
    date_hierarchy = 'date'

    def get_queryset(self, request):
        return (super().get_queryset(request)
                .select_related('branch', 'product', 'content_type')
                .prefetch_related('source'))

    @admin.display(description='الكمية', ordering='qty')
    def qty_display(self, obj):
        # dir=ltr حتى تظهر الإشارة قبل الرقم (-37) داخل صفحة RTL
        color = '#2e7d32' if obj.qty > 0 else '#ba2121' if obj.qty < 0 else 'inherit'
        return format_html('<span dir="ltr" style="color: {};">{}</span>', color, localize(obj.qty))

    @admin.display(description='المستند')
    def document(self, obj):
        if obj.content_type_id is None or obj.source is None:
            return ''
        ct = obj.content_type
        try:
            url = reverse(f'admin:{ct.app_label}_{ct.model}_change', args=[obj.object_id],
                          current_app=self.admin_site.name)
        except NoReverseMatch:
            return str(obj.source)
        return format_html('<a href="{}">{}</a>', url, obj.source)

    @admin.display(description='المستند')
    def document_for_viewer(self, obj):
        """عمود المستند لـ "مشاهد المخزن": رابط لمستندات المخزن فقط، والفاتورة نص بلا رابط لأنها خارج صلاحيته."""
        if obj.content_type_id is not None and obj.content_type.app_label != self.opts.app_label:
            return '' if obj.source is None else str(obj.source)
        return self.document(obj)

    def get_list_display(self, request):
        fields = list(super().get_list_display(request))
        if is_warehouse_viewer(request.user):
            fields = ['document_for_viewer' if f == 'document' else f for f in fields]
        return fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class DocumentAdmin(BranchScopedAdminMixin, CancellableAdminMixin, AuditAdminMixin, RelatedIconsMixin,
                    admin.ModelAdmin):
    """سلوك مشترك للمستندات: تسجيل من أدخلها، وتسجيل حركاتها بعد حفظ البنود،
    وسجل التعديلات، والإلغاء."""
    post_function = None
    audit_items_attr = 'items'
    list_display_links = ['number']

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def after_related_saved(self, request, form, change):
        warnings = type(self).post_function(form.instance) or []
        for warning in warnings:
            self.message_user(request, warning, messages.WARNING)

    def response_add(self, request, obj, post_url_continue=None):
        """بعد "حفظ" مستند جديد يبقى الموظف في صفحته ليرى الإجمالي والتحذيرات.
        "حفظ وإضافة آخر" و "حفظ ومتابعة التعديل" والنوافذ المنبثقة بلا تغيير."""
        response = super().response_add(request, obj, post_url_continue)
        if any(key in request.POST for key in ('_addanother', '_continue', '_saveasnew', IS_POPUP_VAR)):
            return response
        opts = obj._meta
        return HttpResponseRedirect(reverse(
            f'admin:{opts.app_label}_{opts.model_name}_change', args=[obj.pk],
            current_app=self.admin_site.name,
        ))

    def has_delete_permission(self, request, obj=None):
        return False  # الإلغاء سيأتي في خطوة لاحقة، والحذف يترك حركات يتيمة


class ReceiptItemInline(LockedWhenCancelledInlineMixin, RelatedIconsMixin, admin.TabularInline):
    model = ReceiptItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']


@admin.register(Receipt)
class ReceiptAdmin(DocumentAdmin):
    post_function = post_receipt
    inlines = [ReceiptItemInline]
    list_display = ['number', 'date', 'branch', 'source_note', 'status_badge', 'created_by']
    list_filter = ['status', 'branch', 'date']


class TransferItemInline(LockedWhenCancelledInlineMixin, RelatedIconsMixin, admin.TabularInline):
    model = TransferItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']


@admin.register(Transfer)
class TransferAdmin(DocumentAdmin):
    post_function = post_transfer
    branch_fields = ('from_branch', 'to_branch')
    inlines = [TransferItemInline]
    list_display = ['number', 'date', 'from_branch', 'to_branch', 'note', 'status_badge', 'created_by']
    list_filter = ['status', 'from_branch', 'to_branch', 'date']
