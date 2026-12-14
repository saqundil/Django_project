from django.contrib import admin, messages
from django.contrib.admin.widgets import RelatedFieldWidgetWrapper
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet
from django.urls import NoReverseMatch, reverse
from django.utils.formats import localize
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from core.admin_mixins import (ActiveChoicesMixin, AuditAdminMixin, BranchScopedAdminMixin, CancellableAdminMixin,
                               LockedAfterSaveInlineMixin, PlainReadonlyRelationsMixin)

from .models import Receipt, ReceiptItem, StockCount, StockCountItem, StockMovement, Transfer, TransferItem
from .services import post_receipt, post_stock_count, post_transfer, transfer_shortages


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
class StockMovementAdmin(PlainReadonlyRelationsMixin, BranchScopedAdminMixin, ModelAdmin):
    list_display = ['date', 'branch', 'product', 'kind', 'qty_display', 'document', 'reverses_display', 'note']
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
        sign = 'pos' if obj.qty > 0 else 'neg' if obj.qty < 0 else 'zero'
        return format_html('<span dir="ltr" class="num dash-qty-{}">{}</span>', sign, localize(obj.qty))

    @admin.display(description='يعكس الحركة')
    def reverses_display(self, obj):
        # K-01: الحركة العكسية تشير لرقم الحركة الأصلية التي عكستها عند إلغاء المستند
        return f'#{obj.reverses_id}' if obj.reverses_id else ''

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

    def get_list_display(self, request):
        """عمود "المستند" رابط فقط لمن يستطيع فتح المستند، وإلا نص (مثل أمين المخزن أمام فاتورة بيع).
        يُبنى لكل طلب كدالة (callable) فلا يُخزَّن الطلب على الـ ModelAdmin المشترك بين الطلبات.
        يشمل مشاهد المخزن: مستندات المخزن يفتحها، والفاتورة لا."""
        def document(obj):
            if obj.content_type_id is None or obj.source is None:
                return ''
            source_admin = self.admin_site._registry.get(obj.content_type.model_class())
            if source_admin is None or not source_admin.has_view_or_change_permission(request, obj.source):
                return str(obj.source)
            return self.document(obj)
        document.short_description = 'المستند'
        return [document if f == 'document' else f for f in super().get_list_display(request)]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class DocumentAdmin(ActiveChoicesMixin, PlainReadonlyRelationsMixin, BranchScopedAdminMixin, CancellableAdminMixin,
                    AuditAdminMixin, RelatedIconsMixin, ModelAdmin):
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

    def has_delete_permission(self, request, obj=None):
        # المستند لا يُحذف أبدًا: التصحيح بالإلغاء (زر "إلغاء المستند"، core/services.py: cancel_document)،
        # الذي يُبقي المستند وحركاته ويسجّل لها حركات عكسية (K-01). الحذف كان سيترك حركات يتيمة.
        return False


class ReceiptItemInline(ActiveChoicesMixin, PlainReadonlyRelationsMixin, LockedAfterSaveInlineMixin,
                        RelatedIconsMixin, TabularInline):
    model = ReceiptItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']


@admin.register(Receipt)
class ReceiptAdmin(DocumentAdmin):
    post_function = post_receipt
    # السند المحفوظ للقراءة فقط، كالفاتورة: تعديله كان يغيّر تاريخ المخزون كله بأثر رجعي.
    # التصحيح بإلغاء السند (فتُعكس حركاته) ثم إدخال سند جديد صحيح.
    read_only_after_save = True
    inlines = [ReceiptItemInline]
    list_display = ['number', 'date', 'branch', 'source_note', 'status_badge', 'created_by']
    list_filter = ['status', 'branch', 'date']


class TransferItemFormSet(BaseInlineFormSet):
    """بنود التحويل: الكمية لا تتجاوز المتوفر في الفرع المرسِل. القاعدة نفسها في transfer_shortages،
    وهنا تُعرض رسالتها فوق البنود بدل خطأ عند الحفظ. post_transfer يفحص من جديد (حزام أمان)."""

    def clean(self):
        super().clean()
        if any(self.errors) or not self.instance.from_branch_id:
            return   # أخطاء البنود أو الفرع تظهر أولًا
        lines = [(form.cleaned_data['product'], form.cleaned_data['qty']) for form in self.forms
                 if form.cleaned_data and not form.cleaned_data.get('DELETE')
                 and form.cleaned_data.get('product') and form.cleaned_data.get('qty')]
        shortages = transfer_shortages(self.instance.from_branch, lines)
        if shortages:
            raise ValidationError(shortages)


class TransferItemInline(ActiveChoicesMixin, PlainReadonlyRelationsMixin, LockedAfterSaveInlineMixin,
                         RelatedIconsMixin, TabularInline):
    model = TransferItem
    formset = TransferItemFormSet
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']


@admin.register(Transfer)
class TransferAdmin(DocumentAdmin):
    post_function = post_transfer
    # التحويل المحفوظ للقراءة فقط؛ التصحيح بالإلغاء ثم تحويل جديد (كسند التنزيل والفاتورة)
    read_only_after_save = True
    branch_fields = ('from_branch', 'to_branch')
    inlines = [TransferItemInline]
    list_display = ['number', 'date', 'from_branch', 'to_branch', 'note', 'status_badge', 'created_by']
    list_filter = ['status', 'from_branch', 'to_branch', 'date']


class StockCountItemFormSet(BaseInlineFormSet):
    """الصنف مرة واحدة في السند: سطران لنفس الصنف كانا سيسجّلان الفرق مرتين.
    (قيد stockcount_product_once في القاعدة خلفه.)"""

    def clean(self):
        # قبل super().clean(): فحص Django للتكرار (validate_unique) يرفع رسالة عامة باسم الحقل بالإنجليزية،
        # وهنا الرسالة بالعربية تحت السطر المكرر نفسه. إن وُجد تكرار لا داعي لفحص Django.
        seen, duplicated = set(), False
        for form in self.forms:
            data = getattr(form, 'cleaned_data', None) or {}
            product = data.get('product')
            if not product or data.get('DELETE'):
                continue
            if product.pk in seen:
                form.add_error('product', f'"{product}" مكرر في هذا السند. اكتب كميته في سطر واحد.')
                duplicated = True
            seen.add(product.pk)
        if not duplicated:
            super().clean()


class StockCountItemInline(ActiveChoicesMixin, PlainReadonlyRelationsMixin, LockedAfterSaveInlineMixin,
                           RelatedIconsMixin, TabularInline):
    model = StockCountItem
    formset = StockCountItemFormSet
    extra = 5
    min_num = 1
    autocomplete_fields = ['product']
    fields = ['product', 'counted_qty', 'system_qty', 'difference']
    readonly_fields = ['system_qty', 'difference']


@admin.register(StockCount)
class StockCountAdmin(DocumentAdmin):
    """الرصيد الافتتاحي وتسوية الجرد (inventory/models.py: StockCount). للقراءة فقط بعد الحفظ،
    والتصحيح بالإلغاء ثم سند جديد، كبقية المستندات."""
    post_function = post_stock_count
    read_only_after_save = True
    inlines = [StockCountItemInline]
    fields = ['kind', 'branch', 'date', 'note']
    list_display = ['number', 'date', 'kind', 'branch', 'note', 'status_badge', 'created_by']
    list_filter = ['status', 'kind', 'branch', 'date']
    search_fields = ['note']
