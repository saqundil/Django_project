from django.contrib import admin
from django.urls import include, path, re_path

from core.views import home, legacy_redirect
from inventory.views import admin_login

admin.site.site_header = 'عبر المحيط للأخشاب'
admin.site.site_title = 'عبر المحيط للأخشاب'
admin.site.index_title = 'لوحة الإدارة'
# لا موقع عام: "عرض الموقع" يُخفى، ومكانه رابطا "شاشة البيع" و"الكميات المتوفرة"
# (templates/unfold/helpers/userlinks.html، رأس كل صفحات اللوحة)
admin.site.site_url = None
# الصفحة الرئيسية للوحة مع رابط شاشة البيع
admin.site.index_template = 'admin/sales/index_with_pos.html'

# النظام كله تحت بادئة واحدة /dashboard/:
#   /dashboard/            لوحة الإدارة (admin.site)
#   /dashboard/sales/...   شاشة البيع وصفحة الفاتورة وطباعتها (sales/urls.py)، والمسار /dashboard/sales/ نفسه
#                          صفحة تطبيق المبيعات في اللوحة
#   /dashboard/inventory/stock/...  الكميات المتوفرة (inventory/urls.py)
# صفحات sales/ و inventory/ قبل admin.site.urls، وكل view فيها مغلّف بـ admin.site.admin_view
# (sales/urls.py) أو staff_member_required (inventory/views.py)، فترث شروط دخول اللوحة.
urlpatterns = [
    # "/" تحوّل كل دور إلى مكان عمله (core/views.py: home_url_for)
    path('', home, name='home'),
    # قبل admin.site.urls حتى تحلّ محل صفحة الدخول: نفس الصفحة، مع تحويل "مشاهد المخزن" لصفحة الكميات
    path('dashboard/login/', admin_login),
    path('dashboard/sales/', include('sales.urls')),
    path('dashboard/inventory/', include('inventory.urls')),
    path('dashboard/', admin.site.urls),
    # الروابط القديمة (/admin/... و /sales/... و /inventory/...) تُحوَّل دائمًا للجديدة (core/views.py)
    re_path(r'^(?P<old_prefix>admin|sales|inventory)/(?P<rest>.*)$', legacy_redirect),
]
