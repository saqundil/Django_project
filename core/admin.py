from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.urls import NoReverseMatch, reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from . import audit
from catalog.models import Branch

from .admin_mixins import PlainReadonlyRelationsMixin
from .models import AuditLog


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
