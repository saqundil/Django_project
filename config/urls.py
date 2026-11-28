from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'عبر المحيط للأخشاب'
admin.site.site_title = 'عبر المحيط للأخشاب'
admin.site.index_title = 'لوحة الإدارة'
# الصفحة الرئيسية للوحة مع رابط شاشة البيع
admin.site.index_template = 'admin/sales/index_with_pos.html'

from inventory.views import admin_login

urlpatterns = [
    # قبل admin.site.urls حتى تحلّ محل صفحة الدخول: نفس الصفحة، مع تحويل "مشاهد المخزن" لصفحة الكميات
    path('admin/login/', admin_login),
    path('admin/', admin.site.urls),
    path('sales/', include('sales.urls')),
    path('inventory/', include('inventory.urls')),
]
