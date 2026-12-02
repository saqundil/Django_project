"""الصفحة الرئيسية "/": تحويل كل دور إلى مكان عمله. وتحويل الروابط القديمة إلى /dashboard/.

home_url_for(user) هي المصدر الوحيد لهذا القرار: تستخدمها "/" وصفحة الدخول (inventory.views.admin_login)
حين لا يطلب المستخدم صفحة بعينها.
"""
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.core.handlers.wsgi import get_str_from_wsgi
from django.http import HttpResponsePermanentRedirect
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.encoding import escape_uri_path, iri_to_uri

from .permissions import is_warehouse_viewer


def home_url_for(user):
    """مكان عمل الدور. None لمسجّل ليس موظفًا (لا شيء له في النظام).

    مشاهد المخزن ← الكميات المتوفرة. الكاشير (يبيع ولا يعدّل الفواتير) ← شاشة البيع. بقية الموظفين ← لوحة الإدارة.
    """
    if is_warehouse_viewer(user):
        return reverse('inventory:stock')
    if user.is_staff and user.has_perm('sales.add_sale') and not user.has_perm('sales.change_sale'):
        return reverse('sales:new')
    if user.is_staff:
        return reverse('admin:index')
    return None


def home(request):
    if not request.user.is_authenticated:
        return redirect_to_login('/', login_url=reverse('admin:login'))
    url = home_url_for(request.user)
    if url is None:
        raise PermissionDenied
    return redirect(url)


class HttpResponsePermanentRedirectKeepMethod(HttpResponsePermanentRedirect):
    """308: مثل 301 لكن المتصفح يعيد الطلب بنفس الطريقة (POST يبقى POST مع بياناته)."""
    status_code = 308


def legacy_redirect(request, old_prefix, rest):
    """/admin/X → /dashboard/X ، و /sales/X → /dashboard/sales/X ، و /inventory/X → /dashboard/inventory/X.

    الهدف دائمًا داخل /dashboard/ (لا تحويل لموقع خارجي مهما كان rest)، مع الحفاظ على query string.
    GET و HEAD بـ 301 كما هو مطلوب؛ غيرهما بـ 308 لأن 301 يحوّل POST إلى GET فتضيع البيانات."""
    target = reverse('admin:index')
    if old_prefix != 'admin':
        target += f'{old_prefix}/'
    target = escape_uri_path(target + rest)
    # كما يقرؤه Django نفسه (bytes بترميز latin-1 من WSGI → نص UTF-8)، ثم يُرمَّز للرابط: "?q=خشب" لا يتشوّه
    query = iri_to_uri(get_str_from_wsgi(request.environ, 'QUERY_STRING', ''))
    if query:
        target += f'?{query}'
    if request.method in ('GET', 'HEAD'):
        return HttpResponsePermanentRedirect(target)
    return HttpResponsePermanentRedirectKeepMethod(target)
