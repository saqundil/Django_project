from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm
from unfold.widgets import UnfoldAdminFileFieldWidget, UnfoldBooleanWidget

from . import audit
from catalog.models import Branch

from .admin_mixins import AuditAdminMixin, PlainReadonlyRelationsMixin
from .models import LOGO_MAX_BYTES, AuditLog, CompanySettings, LoginLock, detect_logo_type


@admin.register(AuditLog)
class AuditLogAdmin(PlainReadonlyRelationsMixin, ModelAdmin):
    """سجل التعديلات للقراءة فقط."""
    list_display = ['created_at', 'user', 'action', 'document', 'summary']
    list_filter = ['action', ('user', admin.RelatedOnlyFieldListFilter),
                   ('content_type', admin.RelatedOnlyFieldListFilter), 'created_at']
    list_select_related = ['user', 'content_type']
    search_fields = ['object_repr']
    date_hierarchy = 'created_at'
    fields = ['created_at', 'user', 'action', 'content_type', 'object_id', 'document', 'summary']
    readonly_fields = fields

    @admin.display(description='المستند')
    def document(self, obj):
        ct = obj.content_type
        try:
            url = reverse(f'admin:{ct.app_label}_{ct.model}_change', args=[obj.object_id],
                          current_app=self.admin_site.name)
        except NoReverseMatch:
            return obj.object_repr
        return format_html('<a href="{}">{}</a>', url, obj.object_repr)

    @admin.display(description='ملخص التغيير')
    def summary(self, obj):
        return audit.summarize(obj)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class AssignedBranchInline(TabularInline):
    """الفروع المسندة للمستخدم في صفحته. تحدّد ما يراه من لا يملك "كل الفروع" (catalog.view_all_branches):
    أرقام الرئيسية (core/kpis.py)، وكل ما يراه دور "مشاهد المخزن فقط" (core/permissions.py).
    تعديلها يتطلب صلاحية تعديل الفروع (catalog.change_branch)، كقاعدة Django لجداول الربط."""
    model = Branch.users.through
    extra = 1
    verbose_name = 'فرع مسند'
    verbose_name_plural = 'الفروع المسندة (ما يراه في الرئيسية والمخزون من لا يملك صلاحية كل الفروع)'

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # جدول الربط المولّد تلقائيًا يسمّي العمود باسم النموذج بالإنجليزية ("Branch")
        field = super().formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == 'branch':
            field.label = 'الفرع'
        return field


# أسماء الصلاحيات الافتراضية محفوظة في قاعدة البيانات بالإنجليزية ("Can add group")، ويولّدها Django عند migrate.
# تُعرض هنا بالعربية فقط (لا تعديل على البيانات): الإجراء من بداية codename، واسم النموذج من verbose_name.
PERMISSION_ACTIONS = {'add': 'إضافة', 'change': 'تعديل', 'delete': 'حذف', 'view': 'عرض'}


def permission_label(permission):
    content_type = permission.content_type
    model = content_type.model_class()
    if model is None:
        return str(permission)
    action, _, rest = permission.codename.partition('_')
    name = permission.name
    if action in PERMISSION_ACTIONS and rest == content_type.model and name.startswith('Can '):
        name = f'{PERMISSION_ACTIONS[action]} {model._meta.verbose_name}'
    return f'{model._meta.app_config.verbose_name} | {model._meta.verbose_name} | {name}'


class ArabicPermissionLabelsMixin:
    """قائمة الصلاحيات في صفحتي المستخدم والمجموعة بأسماء عربية."""

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        field = super().formfield_for_manytomany(db_field, request, **kwargs)
        if db_field.name in ('permissions', 'user_permissions') and field is not None:
            field.label_from_instance = permission_label
        return field


User = get_user_model()
# المستخدمون والمجموعات مسجّلة من django.contrib.auth بـ ModelAdmin العادي: تُعاد بفئات unfold لتطابق بقية اللوحة
admin.site.unregister(User)
admin.site.unregister(Group)


@admin.register(User)
class UserAdmin(ArabicPermissionLabelsMixin, BaseUserAdmin, ModelAdmin):
    """صفحة المستخدمين الافتراضية نفسها، مضافًا إليها الفروع المسندة. الـ Groups (ومنها warehouse_viewer)
    تُسند من حقل "المجموعات" في نفس الصفحة."""
    inlines = [*BaseUserAdmin.inlines, AssignedBranchInline]
    # نماذج unfold (نفس حقول Django ومنطقه، بتنسيق الثيم)
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


@admin.register(Group)
class GroupAdmin(ArabicPermissionLabelsMixin, BaseGroupAdmin, ModelAdmin):
    pass


class CompanySettingsForm(forms.ModelForm):
    """بيانات الشركة مع رفع الشعار: يُقبل PNG أو JPEG أو WebP أو GIF حتى 300KB، والنوع يُعرف من محتوى الملف."""
    logo_upload = forms.FileField(
        label='شعار جديد', required=False, widget=UnfoldAdminFileFieldWidget,
        help_text='PNG أو JPEG أو WebP أو GIF، حتى 300 كيلوبايت. يُفضَّل بخلفية بيضاء، فالإيصال الحراري يطبع بالأبيض والأسود.')
    remove_logo = forms.BooleanField(label='حذف الشعار الحالي', required=False, widget=UnfoldBooleanWidget)

    class Meta:
        model = CompanySettings
        fields = ['name', 'phone', 'address', 'tax_number', 'invoice_footer']

    def clean_logo_upload(self):
        upload = self.cleaned_data.get('logo_upload')
        if not upload:
            return None
        if upload.size > LOGO_MAX_BYTES:
            raise forms.ValidationError(f'حجم الشعار {upload.size // 1024} كيلوبايت، والحد 300 كيلوبايت. صغّر الصورة.')
        data = upload.read()
        content_type = detect_logo_type(data)
        if content_type is None:
            raise forms.ValidationError('الملف ليس صورة PNG أو JPEG أو WebP أو GIF.')
        return {'data': data, 'type': content_type, 'name': upload.name[:255]}

    def save(self, commit=True):
        obj = super().save(commit=False)
        logo = self.cleaned_data.get('logo_upload')
        if logo:
            obj.logo, obj.logo_type, obj.logo_name = logo['data'], logo['type'], logo['name']
        elif self.cleaned_data.get('remove_logo'):
            obj.logo, obj.logo_type, obj.logo_name = None, '', ''
        if commit:
            obj.save()
        return obj


@admin.register(CompanySettings)
class CompanySettingsAdmin(AuditAdminMixin, ModelAdmin):
    """سجل واحد: القائمة تفتح صفحته مباشرة، ولا إضافة ولا حذف. التعديلات في سجل التعديلات."""
    form = CompanySettingsForm
    fields = ['name', 'phone', 'address', 'tax_number', 'invoice_footer', 'logo_preview', 'logo_upload',
              'remove_logo']
    readonly_fields = ['logo_preview']

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied
        obj = CompanySettings.load()
        return redirect(reverse('admin:core_companysettings_change', args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='الشعار الحالي')
    def logo_preview(self, obj):
        if obj is None or not obj.logo_data_uri:
            return 'لا يوجد شعار.'
        # data URI من بايتات تحققنا من نوعها (detect_logo_type)، لا نص من المستخدم
        return format_html('<img src="{}" alt="الشعار" style="max-height:80px;max-width:240px;"> <div>{}</div>',
                           obj.logo_data_uri, obj.logo_name)


@admin.register(LoginLock)
class LoginLockAdmin(ModelAdmin):
    """الحسابات المقفولة بعد محاولات دخول خاطئة (django-axes، H7). المدير يفك القفل بتحديد السطر واختيار
    "فك القفل"، فيُحذف سجل المحاولات ويُسجَّل ذلك في سجل التعديلات. لا إضافة ولا تعديل."""
    list_display = ['username', 'ip_address', 'failures_since_start', 'attempt_time', 'lock_status']
    list_display_links = None
    search_fields = ['username', 'ip_address']
    ordering = ['-attempt_time']
    actions = ['unlock']

    def get_queryset(self, request):
        return super().get_queryset(request).only(
            'username', 'ip_address', 'failures_since_start', 'attempt_time')

    @admin.display(description='الحالة')
    def lock_status(self, obj):
        until = obj.locked_until
        if until:
            return format_html('<span class="dash-badge dash-badge-danger">مقفول حتى {}</span>',
                               timezone.localtime(until).strftime('%H:%M'))
        return format_html('<span class="dash-badge dash-badge-neutral">غير مقفول</span>')

    @admin.action(description='فك القفل عن الحسابات المحددة', permissions=['delete'])
    def unlock(self, request, queryset):
        count = 0
        for lock in queryset:
            audit.record(request.user, AuditLog.Action.DELETE, lock,
                         {'unlock': {'username': lock.username, 'ip': lock.ip_address,
                                     'failures': lock.failures_since_start}})
            lock.delete()
            count += 1
        self.message_user(request, f'فُكّ القفل عن {count} حساب.', messages.SUCCESS)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)   # "فك القفل" بدلها، مع سجل التعديلات
        return actions

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
