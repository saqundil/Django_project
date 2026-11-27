from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'عبر المحيط للأخشاب'
admin.site.site_title = 'عبر المحيط للأخشاب'
admin.site.index_title = 'لوحة الإدارة'
# الصفحة الرئيسية للوحة مع رابط شاشة البيع
admin.site.index_template = 'admin/sales/index_with_pos.html'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('sales/', include('sales.urls')),
]
