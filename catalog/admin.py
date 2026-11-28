from django.contrib import admin
from django.utils.formats import localize
from django.utils.html import format_html, format_html_join

from core.admin_mixins import ArabicSearchMixin, AuditAdminMixin
from sales.services import customer_balance, customer_statement

from .models import Branch, Customer, Product


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ['name', 'kind', 'is_active']
    list_filter = ['kind', 'is_active']


@admin.register(Product)
class ProductAdmin(ArabicSearchMixin, AuditAdminMixin, admin.ModelAdmin):
    list_display = ['name', 'category', 'unit', 'default_price', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['search_name']   # البحث الفعلي في ArabicSearchMixin
    list_editable = ['default_price']


@admin.register(Customer)
class CustomerAdmin(ArabicSearchMixin, AuditAdminMixin, admin.ModelAdmin):
    list_display = ['name', 'phone', 'current_balance', 'is_active']
    list_filter = ['is_active']
    search_fields = ['search_name', 'phone']   # البحث الفعلي في ArabicSearchMixin
    search_raw_fields = ('phone',)
    readonly_fields = ['current_balance', 'statement']

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None and obj.pk:
            # الرصيد الافتتاحي يُدخل عند إنشاء الزبون فقط، فتعديله لاحقًا يغيّر كشفه كله بأثر رجعي.
            fields.insert(0, 'opening_balance')
        return fields

    @admin.display(description='الرصيد الحالي')
    def current_balance(self, obj):
        if obj is None or obj.pk is None:
            return '-'
        # localize صراحةً: صفحة التعديل تعرض الحقول المحسوبة كنص خام بلا تنسيق، بخلاف القائمة.
        return localize(customer_balance(obj))

    @staticmethod
    def _statement_description(row):
        """وصف الصف. للفاتورة: العنوان ثم كل بند في سطر، واسم الصنف داخل <bdi>."""
        if 'items' not in row:
            return row['description']
        lines = format_html_join(
            '', '<br><bdi>{}</bdi> × {} بسعر {}', row['items'],
        )
        return format_html('<bdi>{}</bdi>:{}', row['title'], lines)

    @admin.display(description='كشف الحساب')
    def statement(self, obj):
        if obj is None or obj.pk is None:
            return '-'
        rows = format_html_join(
            '', '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>',
            (
                (
                    localize(row['date']) if row['date'] else '',
                    self._statement_description(row),
                    localize(row['debit']) if row['debit'] else '',
                    localize(row['credit']) if row['credit'] else '',
                    localize(row['balance']),
                )
                for row in customer_statement(obj)
            ),
        )
        return format_html(
            '<table><thead><tr><th>{}</th><th>{}</th><th>{}</th><th>{}</th><th>{}</th></tr></thead>'
            '<tbody>{}</tbody></table>',
            'التاريخ', 'البيان', 'عليه', 'له', 'الرصيد', rows,
        )