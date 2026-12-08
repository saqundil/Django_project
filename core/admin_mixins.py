"""سلوك مشترك للوحة الإدارة: سجل التعديلات، وإلغاء المستندات."""
from django import forms
from django.contrib import admin, messages
from django.contrib.admin.options import IS_POPUP_VAR
from django.contrib.admin.utils import unquote
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.formats import localize, number_format
from django.utils.html import format_html, format_html_join
from unfold.widgets import UnfoldAdminTextareaWidget

from . import audit
from .models import AuditLog
from .permissions import filter_by_branch, is_warehouse_viewer
from .services import cancel_document, preview_cancel_stock_effect
from .text import search_words_q


def _qty(value):
    """كمية بثلاث خانات كبقية اللوحة؛ مجموع SQLite قد يرجع -25 بدل -25.000."""
    return number_format(value, decimal_pos=3)


class AuditAdminMixin:
    """يسجّل الإنشاء والتعديل في AuditLog داخل نفس transaction الحفظ.
    لقطة قبل الحفظ من قاعدة البيانات، ولقطة بعد حفظ البنود، ثم سجل واحد بالفرق.
    يعمل أيضًا مع list_editable، لأن Django يستدعي save_model و save_related لكل صف تغيّر."""
    audit_items_attr = None

    def save_model(self, request, obj, form, change):
        form._audit_before = audit.snapshot(obj, self.audit_items_attr) if change else None
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        self.after_related_saved(request, form, change)
        obj = form.instance
        before = getattr(form, '_audit_before', None) if change else None
        changes = audit.diff(obj, before, audit.snapshot(obj, self.audit_items_attr))
        if change and not changes:
            return
        audit.record(request.user, AuditLog.Action.UPDATE if change else AuditLog.Action.CREATE, obj, changes)

    def delete_model(self, request, obj):
        """سجل "حذف" بنسخة كاملة قبل الحذف، في نفس transaction الحذف: إن فشل أحدهما لا يبقى الآخر."""
        with transaction.atomic():
            self._record_delete(request, obj)
            super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        """الحذف الجماعي (إجراء "حذف المحدد"): سجل لكل كائن قبل الحذف، والكل في transaction واحدة."""
        with transaction.atomic():
            for obj in queryset:
                self._record_delete(request, obj)
            super().delete_queryset(request, queryset)

    def _record_delete(self, request, obj):
        audit.record(request.user, AuditLog.Action.DELETE, obj, audit.deletion(obj, self.audit_items_attr))

    def after_related_saved(self, request, form, change):
        """نقطة تُستدعى بعد حفظ البنود وقبل لقطة "بعد"، مثل تسجيل حركات المخزون."""

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None and obj.pk and 'audit_history' not in fields:
            fields.append('audit_history')
        return fields

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if obj is not None and obj.pk and 'audit_history' not in fields:
            fields.append('audit_history')
        return fields

    @admin.display(description='سجل التعديلات')
    def audit_history(self, obj):
        if obj is None or obj.pk is None:
            return '-'
        logs = (AuditLog.objects.filter(content_type=ContentType.objects.get_for_model(obj), object_id=obj.pk)
                .select_related('user'))
        if not logs:
            return 'لا توجد سجلات بعد.'
        rows = format_html_join(
            '', '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>',
            ((localize(timezone.localtime(log.created_at)), log.user or '-', log.get_action_display(),
              audit.summarize(log)) for log in logs),
        )
        return format_html(
            '<table><thead><tr><th>{}</th><th>{}</th><th>{}</th><th>{}</th></tr></thead><tbody>{}</tbody></table>',
            'الوقت', 'المستخدم', 'العملية', 'التغيير', rows,
        )


class ArabicSearchMixin:
    """بحث يتجاهل الفروق الإملائية العربية: نص البحث يُوحَّد ويُبحث في search_name،
    وكل كلمة تُبحث وحدها. الحقول في search_raw_fields (مثل الهاتف) تُبحث كما هي.
    يعمل أيضًا في autocomplete، لأن Django يستدعي get_search_results هناك."""
    search_raw_fields = ()

    def get_search_results(self, request, queryset, search_term):
        if not search_term.strip():
            return queryset, False
        return queryset.filter(search_words_q(search_term, raw_fields=self.search_raw_fields)), False


class NoHistoryForWarehouseViewerMixin:
    """صفحة "التاريخ" الافتراضية في Django ممنوعة عن "مشاهد المخزن فقط" (403)، وزرها مخفي عنه.
    السبب: تعرض أسماء الحقول التي تغيّرت ومن غيّرها (مثل "تم تغيير السعر الافتراضي")، وهذا خارج ما يراه.
    إخفاء الزر عبر hide_history في admin/<app>/change_form_object_tools.html. بقية الأدوار بلا تغيير."""

    def history_view(self, request, object_id, extra_context=None):
        if is_warehouse_viewer(request.user):
            raise PermissionDenied
        return super().history_view(request, object_id, extra_context)

    def change_view(self, request, object_id, form_url='', extra_context=None):
        if is_warehouse_viewer(request.user):
            extra_context = {**(extra_context or {}), 'hide_history': True}
        return super().change_view(request, object_id, form_url, extra_context)


class ActiveChoicesMixin:
    """في نماذج الإدخال (السندات والتحويلات والجرد والدفعات): الفروع والأصناف الفعّالة فقط في القوائم المنسدلة،
    والمرسَل منها غير الفعّال يُرفض ("انتق خياراً صحيحاً"). M6 في تقرير الفحص.
    في الإدارة لا في النموذج (limit_choices_to): ذاك كان سيُخفي الفرع المغلق من فلاتر القوائم أيضًا، فلا تُفلتر
    سنداته القديمة. بحث الأصناف (autocomplete) يُقصر في catalog/admin.py: ProductAdmin.get_search_results."""
    active_only_models = ('catalog.Branch', 'catalog.Product')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        model = db_field.related_model
        if model._meta.label in self.active_only_models and 'queryset' not in kwargs:
            kwargs['queryset'] = model._default_manager.filter(is_active=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class BranchScopedAdminMixin(NoHistoryForWarehouseViewerMixin):
    """يقصر القائمة وصفحات التفاصيل على فروع المستخدم إن كان "مشاهد المخزن فقط"، وبقية الأدوار بلا تغيير.
    صفحة تفاصيل سجل من فرع آخر لا تُفتح، لأن Django يجلب السجل عبر get_queryset.
    وفي فلتر الفرع الجانبي لا تظهر للمشاهد إلا الفروع الموجودة في سجلاته، لا كل الفروع.
    ويمنع عنه صفحة "التاريخ" (NoHistoryForWarehouseViewerMixin)."""
    branch_fields = ('branch',)

    def get_queryset(self, request):
        return filter_by_branch(super().get_queryset(request), request.user, *self.branch_fields)

    def get_list_filter(self, request):
        filters = list(super().get_list_filter(request))
        if not is_warehouse_viewer(request.user):
            return filters
        return [(f, admin.RelatedOnlyFieldListFilter) if f in self.branch_fields else f for f in filters]


class PlainReadonlyRelationsMixin:
    """حقل الربط (FK) في صفحة للقراءة فقط: رابط لمن يستطيع فتح الكائن المرتبط، ونص عادي لغيره.

    Django يحوّل كل FK للقراءة إلى رابط لصفحة الكائن المرتبط دون فحص صلاحية المشاهد عليه
    (django/contrib/admin/helpers.py: AdminReadonlyField.get_admin_url)، فيصل الكاشير مثلًا إلى 403
    حين ينقر اسم الفرع في فاتورة. لا يمكن تعديل ذلك الكائن (يُنشأ من جديد في كل مرور على الحقول)،
    فالحل هنا: في وضع القراءة فقط يُستبدل اسم الحقل في get_fields بدالة عرض نصية "<name>_as_text"
    تُنشأ مرة واحدة لكل ModelAdmin في __init__. لا يُخزَّن الطلب على الـ ModelAdmin (مشترك بين الطلبات).
    يعمل للـ ModelAdmin وللبنود (InlineModelAdmin)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._relation_text = {}
        for field in self.model._meta.get_fields():
            if getattr(field, 'concrete', False) and (field.many_to_one or field.one_to_one):
                name = f'{field.name}_as_text'
                setattr(self, name, self._text_display(field))
                self._relation_text[field.name] = name

    @staticmethod
    def _text_display(field):
        def display(obj):
            value = getattr(obj, field.name, None)
            return '-' if value is None else str(value)
        display.short_description = field.verbose_name
        return display

    def _all_read_only(self, request, obj):
        if isinstance(self, admin.options.InlineModelAdmin):
            return not self.has_change_permission(request, obj) and not self.has_add_permission(request, obj)
        return obj is not None and not self.has_change_permission(request, obj)

    def _hidden_relations(self, request, obj):
        """الحقول التي تُعرض نصًا لهذا الطلب: صفحة للقراءة فقط، والمشاهد لا يفتح الكائن المرتبط."""
        if not request or not self._all_read_only(request, obj):
            return {}
        hidden = {}
        for name, text_name in self._relation_text.items():
            target = self.admin_site._registry.get(self.model._meta.get_field(name).related_model)
            if target is not None and not target.has_view_or_change_permission(request):
                hidden[name] = text_name
        return hidden

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        return fields + [t for t in self._hidden_relations(request, obj).values() if t not in fields]

    def get_fields(self, request, obj=None):
        hidden = self._hidden_relations(request, obj)
        text_names = set(self._relation_text.values())
        # get_fields الافتراضي يضيف get_readonly_fields إلى آخر القائمة: تُحذف من هناك وتوضع مكان حقولها
        fields = [f for f in super().get_fields(request, obj) if f not in text_names]
        return [hidden.get(f, f) for f in fields]


class CancelForm(forms.Form):
    # ويدجت unfold: نفس حقل النص، بتنسيق الثيم
    reason = forms.CharField(
        label='سبب الإلغاء', widget=UnfoldAdminTextareaWidget(attrs={'rows': 3}),
        error_messages={'required': 'سبب الإلغاء مطلوب.'},
    )


class CancellableAdminMixin:
    """زر "إلغاء المستند" وصفحة تأكيده، وقفل المستند الملغى، وعمودا الرقم والحالة.
    الصلاحية: <app>.cancel_<model> (المدير يملكها تلقائيًا)."""
    change_form_template = 'admin/core/document_change_form.html'

    def _cancel_perm(self):
        return f'{self.opts.app_label}.cancel_{self.opts.model_name}'

    def has_cancel_permission(self, request, obj=None):
        return request.user.has_perm(self._cancel_perm())

    # True: المستند المحفوظ للقراءة فقط (الفاتورة والدفعة). التصحيح بالإلغاء ثم مستند جديد.
    read_only_after_save = False

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.is_cancelled:
            return False   # المستند الملغى للعرض فقط: كل حقوله للقراءة، بلا زر حفظ، و POST يرجع 403
        if obj is not None and obj.pk is not None and self.read_only_after_save:
            return False   # نفس الأثر للمستند المحفوظ. صلاحية العرض (view/change) تبقى، وزر الإلغاء يفحص صلاحيته بنفسه
        return super().has_change_permission(request, obj)

    def _url(self, name, obj):
        return reverse(f'admin:{self.opts.app_label}_{self.opts.model_name}_{name}', args=[obj.pk],
                       current_app=self.admin_site.name)

    def get_urls(self):
        name = f'{self.opts.app_label}_{self.opts.model_name}_cancel'
        return [
            path('<path:object_id>/cancel/', self.admin_site.admin_view(self.cancel_view), name=name),
        ] + super().get_urls()

    def response_add(self, request, obj, post_url_continue=None):
        """بعد "حفظ" مستند جديد (فاتورة، سند، تحويل، دفعة) يبقى الموظف في صفحته ليرى ما حفظه والتحذيرات.
        "حفظ وإضافة آخر" و "حفظ ومتابعة التعديل" والنوافذ المنبثقة بلا تغيير، ومن لا يستطيع عرض المستند
        يأخذ سلوك Django الافتراضي بدل 403. (كان في DocumentAdmin وحده، فكانت الدفعة تعود للقائمة.)"""
        response = super().response_add(request, obj, post_url_continue)
        if any(key in request.POST for key in ('_addanother', '_continue', '_saveasnew', IS_POPUP_VAR)):
            return response
        if not self.has_view_or_change_permission(request, obj):
            return response
        return HttpResponseRedirect(self._url('change', obj))

    @admin.display(description='الرقم', ordering='id')
    def number(self, obj):
        return str(obj.pk)   # نص، فلا يُطبَّق عليه فاصل الآلاف

    @admin.display(description='الحالة', ordering='status')
    def status_badge(self, obj):
        # الشارات من core/static/core/dashboard.css: أخضر للنشط وأحمر للملغى، في الوضعين الفاتح والداكن
        variant = 'danger' if obj.is_cancelled else 'success'
        return format_html('<span class="dash-badge dash-badge-{}">{}</span>', variant, obj.get_status_display())

    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = dict(extra_context or {})
        obj = self.get_object(request, unquote(object_id))
        if obj is not None:
            if obj.is_cancelled:
                extra_context['cancelled_info'] = {
                    'reason': obj.cancel_reason,
                    'by': obj.cancelled_by or '-',
                    'at': localize(timezone.localtime(obj.cancelled_at)) if obj.cancelled_at else '-',
                }
            elif self.has_cancel_permission(request, obj):
                extra_context['cancel_url'] = self._url('cancel', obj)
        return super().change_view(request, object_id, form_url, extra_context)

    def cancel_view(self, request, object_id):
        obj = self.get_object(request, unquote(object_id))
        if obj is None:
            return self._get_obj_does_not_exist_redirect(request, self.opts, object_id)
        if not self.has_cancel_permission(request, obj):
            raise PermissionDenied
        change_url = self._url('change', obj)
        if obj.is_cancelled:
            self.message_user(request, f'{obj} ملغى أصلًا.', messages.WARNING)
            return redirect(change_url)

        # الأرصدة التي ستصبح سالبة بعد الإلغاء: تحذير فقط، لا يمنع الإلغاء
        stock_warnings = [e for e in preview_cancel_stock_effect(obj) if e['negative']]

        form = CancelForm(request.POST or None)
        if request.method == 'POST' and form.is_valid():
            try:
                cancel_document(obj, request.user, form.cleaned_data['reason'])
            except ValidationError as error:
                form.add_error('reason', error)
            else:
                self.message_user(request, f'تم إلغاء {obj}.', messages.SUCCESS)
                for effect in stock_warnings:
                    self.message_user(
                        request,
                        f'تنبيه: رصيد "{effect["product"]}" في {effect["branch"]} أصبح '
                        f'{_qty(effect["expected"])} بعد الإلغاء.',
                        messages.WARNING,
                    )
                return redirect(change_url)

        context = {
            **self.admin_site.each_context(request),
            'title': f'إلغاء {self.opts.verbose_name}',
            'opts': self.opts,
            'object': obj,
            'summary': audit.describe(obj, getattr(self, 'audit_items_attr', None)),
            'form': form,
            'change_url': change_url,
            'stock_warnings': [
                {**effect, 'expected_display': _qty(effect['expected']),
                 'current_display': _qty(effect['current'])}
                for effect in stock_warnings
            ],
        }
        return TemplateResponse(request, 'admin/core/cancel_confirmation.html', context)


class LockedWhenCancelledInlineMixin:
    """بنود المستند الملغى للقراءة فقط: لا إضافة ولا تعديل ولا حذف."""

    @staticmethod
    def _locked(obj):
        return obj is not None and getattr(obj, 'is_cancelled', False)

    def has_add_permission(self, request, obj=None):
        return not self._locked(obj) and super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return not self._locked(obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not self._locked(obj) and super().has_delete_permission(request, obj)


class LockedAfterSaveInlineMixin(LockedWhenCancelledInlineMixin):
    """بنود المستند المحفوظ للقراءة فقط، ملغى أو لا (مع read_only_after_save في المستند)."""

    @staticmethod
    def _locked(obj):
        return obj is not None and obj.pk is not None
