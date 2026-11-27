from django.urls import path

from . import views

app_name = 'sales'

urlpatterns = [
    path('new/', views.new_sale, name='new'),
    path('<int:pk>/', views.sale_detail, name='detail'),
    path('<int:pk>/print/a4/', views.print_a4, name='print_a4'),
    path('<int:pk>/print/receipt/', views.print_receipt, name='print_receipt'),
    path('api/products/', views.api_products, name='api_products'),
    path('api/customers/', views.api_customers, name='api_customers'),
    path('api/customers/add/', views.api_add_customer, name='api_add_customer'),
    path('api/prices/', views.api_prices, name='api_prices'),
]
