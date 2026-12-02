from django.urls import path

from . import views

app_name = 'inventory'

# لا حماية هنا: كل شروط الوصول (GET فقط، موظف نشط، الصلاحية) مكتوبة كـ decorators فوق كل view في views.py.
urlpatterns = [
    path('stock/', views.stock_report, name='stock'),
    path('stock/print/', views.stock_print, name='stock_print'),
    path('stock/export/', views.stock_export, name='stock_export'),
]
