from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.urls import NoReverseMatch, reverse
from django.utils.html import format_html

from . import audit
from catalog.models import Branch

from .admin_mixins import PlainReadonlyRelationsMixin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(PlainReadonlyRelationsMixin, admin.ModelAdmin):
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


class AssignedBranchInline(admin.TabularInline):
    """الفروع المسندة للمستخدم في صفحته. تقيّد دور "مشاهد المخزن فقط" (Group: warehouse_viewer) فقط.
    تعديلها يتطلب صلاحية تعديل الفروع (catalog.change_branch)، كقاعدة Django لجداول الربط."""
    model = Branch.users.through
    extra = 1
    verbose_name = 'فرع مسند'
    verbose_name_plural = 'الفروع المسندة (لدور مشاهد المخزن)'


User = get_user_model()
admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """صفحة المستخدمين الافتراضية نفسها، مضافًا إليها الفروع المسندة. الـ Groups (ومنها warehouse_viewer)
    تُسند من حقل "المجموعات" في نفس الصفحة."""
    inlines = [*BaseUserAdmin.inlines, AssignedBranchInline]
