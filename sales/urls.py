from django.contrib import admin
from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect

from . import views

app_name = 'sales'


def dashboard(view):
    """كل صفحات sales/ جزء من لوحة الإدارة (/dashboard/sales/...): admin_view يشترط موظفًا نشطًا ويحوّل غيره
    لصفحة دخول اللوحة، ويضيف never_cache و csrf_protect. ثم صلاحية كل view في views.py (pos_permission)."""
    return admin.site.admin_view(view)


def api(view):
    """روابط api/ (L1): بلا admin_view حتى لا يُحوَّل الطلب لصفحة الدخول؛ الرفض JSON من api_permission
    (401 لغير المسجّل، 403 لغير الموظف أو بلا صلاحية). نفس never_cache و csrf_protect كما في admin_view."""
    return csrf_protect(never_cache(view))


urlpatterns = [
    path('new/', dashboard(views.new_sale), name='new'),
    path('<int:pk>/', dashboard(views.sale_detail), name='detail'),
    path('<int:pk>/print/a4/', dashboard(views.print_a4), name='print_a4'),
    path('<int:pk>/print/receipt/', dashboard(views.print_receipt), name='print_receipt'),
    path('<int:pk>/return/', dashboard(views.new_return), name='new_return'),
    path('returns/<int:pk>/print/a4/', dashboard(views.print_return_a4), name='print_return_a4'),
    path('returns/<int:pk>/print/receipt/', dashboard(views.print_return_receipt), name='print_return_receipt'),
    path('api/products/', api(views.api_products), name='api_products'),
    path('api/customers/', api(views.api_customers), name='api_customers'),
    path('api/customers/add/', api(views.api_add_customer), name='api_add_customer'),
    path('api/prices/', api(views.api_prices), name='api_prices'),
]
