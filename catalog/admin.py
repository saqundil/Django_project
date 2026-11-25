from django.contrib import admin

from .models import Branch, Customer, Product


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ['name', 'kind', 'is_active']
    list_filter = ['kind', 'is_active']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'unit', 'default_price', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['name']
    list_editable = ['default_price']


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'opening_balance', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'phone']