from django.contrib import admin

# Register your models here.
from django.contrib import admin

from inventory.admin import DocumentAdmin

from .models import Sale, SaleItem
from .services import post_sale


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 3
    min_num = 1
    autocomplete_fields = ['product']
    fields = ['product', 'qty', 'unit_price', 'line_total']
    readonly_fields = ['line_total']


@admin.register(Sale)
class SaleAdmin(DocumentAdmin):
    post_function = post_sale
    inlines = [SaleItemInline]
    fields = ['branch', 'kind', 'customer', 'date', 'discount', 'paid_at_sale', 'total', 'note']
    readonly_fields = ['total']
    autocomplete_fields = ['customer']
    list_display = ['id', 'date', 'branch', 'kind', 'customer', 'total', 'paid_at_sale', 'created_by']
    list_filter = ['kind', 'branch', 'date']
    search_fields = ['customer__name', 'note']