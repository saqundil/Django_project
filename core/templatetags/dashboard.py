"""أدوات قوالب اللوحة."""
from urllib.parse import urlparse

from django import template
from django.contrib import admin
from django.urls import Resolver404, resolve

register = template.Library()


@register.filter
def can_open(link, request):
    """هل يفتح المستخدم هذا الرابط الداخلي في اللوحة؟ للروابط التي يبنيها unfold بلا فحص صلاحية
    (مسار العنوان في الرأس: التطبيق › النموذج). روابط غير معروفة تُعتبر مفتوحة.

    - صفحة التطبيق (admin:app_list): له صلاحية ما في التطبيق (كما يفحص Django قبل عرضها).
    - قائمة نموذج أو صفحة سجل: has_view_or_change_permission في ModelAdmin نفسه."""
    if not link or request is None:
        return bool(link)
    try:
        match = resolve(urlparse(str(link)).path)
    except Resolver404:
        return False
    if match.namespace != admin.site.name:
        return True
    if match.url_name == 'app_list':
        return request.user.has_module_perms(match.kwargs.get('app_label'))
    for model, model_admin in admin.site._registry.items():
        prefix = f'{model._meta.app_label}_{model._meta.model_name}_'
        if match.url_name and match.url_name.startswith(prefix):
            return model_admin.has_view_or_change_permission(request)
    return True


@register.inclusion_tag('admin/includes/dashboard_action.html')
def dashboard_action(title, link, icon='', variant='default', css_class='', blank=False, html_id='', click='',
                     hint=''):
    """زر في شريط أزرار الصفحة (أعلى يسار الرأس) بنفس شكل أزرار unfold (unfold/helpers/tab_action.html)،
    مع صنف CSS خاص به (css_class) للاختبارات والتمييز. variant: default / primary / danger.
    بلا link يصبح <button>، و click تعبير Alpine يُنفَّذ عند النقر (مثل "sidebarToggle()"). hint: تلميح (title)."""
    from unfold.templatetags.unfold import action_item_classes
    return {
        'title': title, 'link': link, 'icon': icon, 'css_class': css_class, 'blank': blank, 'html_id': html_id,
        'click': click, 'hint': hint,
        'li_classes': action_item_classes({}, {'variant': variant}),
    }
