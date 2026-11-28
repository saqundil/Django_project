"""سلوك مشترك للوحة الإدارة: سجل التعديلات، وإلغاء المستندات."""
from django import forms
from django.contrib import admin, messages
from django.contrib.admin.utils import unquote
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.formats import localize, number_format
from django.utils.html import format_html, format_html_join

from . import audit
from .models import AuditLog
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


class CancelForm(forms.Form):
    reason = forms.CharField(
        label='سبب الإلغاء', widget=forms.Textarea(attrs={'rows': 3, 'cols': 60}),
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

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.is_cancelled:
            return False   # المستند الملغى للعرض فقط: كل حقوله للقراءة، بلا زر حفظ، و POST يرجع 403
        return super().has_change_permission(request, obj)

    def _url(self, name, obj):
        return reverse(f'admin:{self.opts.app_label}_{self.opts.model_name}_{name}', args=[obj.pk],
                       current_app=self.admin_site.name)

    def get_urls(self):
        name = f'{self.opts.app_label}_{self.opts.model_name}_cancel'
        return [
            path('<path:object_id>/cancel/', self.admin_site.admin_view(self.cancel_view), name=name),
        ] + super().get_urls()

    @admin.display(description='الرقم', ordering='id')
    def number(self, obj):
        return str(obj.pk)   # نص، فلا يُطبَّق عليه فاصل الآلاف

    @admin.display(description='الحالة', ordering='status')
    def status_badge(self, obj):
        color = '#ba2121' if obj.is_cancelled else '#2e7d32'
        weight = 'bold' if obj.is_cancelled else 'normal'
        return format_html('<span style="color: {}; font-weight: {};">{}</span>',
                           color, weight, obj.get_status_display())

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
