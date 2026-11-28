from django.contrib import admin
from django.urls import path

from . import views

app_name = 'inventory'

# admin_view: غير المسجّل أو غير الموظف يُحوَّل لصفحة دخول لوحة الإدارة، والصلاحية تُفحص داخل كل view.
urlpatterns = [
    path('stock/', admin.site.admin_view(views.stock_report), name='stock'),
    path('stock/print/', admin.site.admin_view(views.stock_print), name='stock_print'),
    path('stock/export/', admin.site.admin_view(views.stock_export), name='stock_export'),
]
