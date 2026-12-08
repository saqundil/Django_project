"""لقطات المستندات وحساب الفرق بينها وتسجيله في AuditLog.

القيم المالية والكميات تُحفظ نصًا (str(Decimal)) لا float، والتواريخ بصيغة ISO.
"""
import datetime
from decimal import Decimal

from django.contrib.contenttypes.models import ContentType

from .models import AuditLog

# حقول لا تدخل في المقارنة: المعرّف، ومن أدخل ومتى، وحقول الإلغاء (للإلغاء سجل خاص به)،
# ومجموع البند لأنه محسوب من الكمية والسعر، والاسم الموحَّد للبحث لأنه مشتق من الاسم،
# والشعار (بيانات ثنائية؛ اسم ملفه logo_name يُسجَّل)، ووقت آخر تعديل لأنه يتغيّر مع كل حفظ.
SKIP_FIELDS = {'id', 'created_at', 'created_by', 'status', 'cancelled_at', 'cancelled_by',
               'cancel_reason', 'line_total', 'search_name', 'logo', 'logo_type', 'updated_at'}


def _value(obj, field):
    if field.is_relation:
        related = getattr(obj, field.name)
        return None if related is None else f'{related} (#{related.pk})'
    value = getattr(obj, field.attname)
    if value is None:
        return None
    if field.choices:
        return str(dict(field.flatchoices).get(value, value))
    if isinstance(value, bool):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value if isinstance(value, int) else str(value)


def _fields(model):
    return [f for f in model._meta.concrete_fields if not f.primary_key and f.name not in SKIP_FIELDS]


def _items(obj, items_attr):
    items = []
    for item in getattr(obj, items_attr).select_related('product').order_by('id'):
        row = {'product': f'{item.product} (#{item.product_id})', 'qty': str(item.qty)}
        if hasattr(item, 'unit_price'):
            row['price'] = str(item.unit_price)
        items.append(row)
    return items


def snapshot(obj, items_attr=None):
    """لقطة المستند كما هو في قاعدة البيانات الآن (لا كما هو في الذاكرة)."""
    obj = type(obj)._default_manager.get(pk=obj.pk)
    return {
        'fields': {f.name: _value(obj, f) for f in _fields(type(obj))},
        'items': _items(obj, items_attr) if items_attr else None,
    }


def describe(obj, items_attr=None):
    """ملخص للعرض: [(العنوان، القيمة)] للحقول، وقائمة البنود."""
    labels = [(str(f.verbose_name), _shown(_value(obj, f))) for f in _fields(type(obj))]
    return {'fields': labels, 'items': _items(obj, items_attr) if items_attr else []}


def deletion(obj, items_attr=None):
    """نسخة كاملة من الكائن قبل حذفه لسجل الحذف: كل الحقول (حتى من أدخله ومتى) بعناوينها، والبنود.
    المعرّف والنوع والنص (__str__) والمستخدم في أعمدة AuditLog نفسها."""
    obj = type(obj)._default_manager.get(pk=obj.pk)
    fields = {f.name: {'label': str(f.verbose_name), 'value': _value(obj, f)}
              for f in type(obj)._meta.concrete_fields if not f.primary_key}
    return {'deleted': {'fields': fields, 'items': _items(obj, items_attr) if items_attr else None}}


def diff(obj, before, after):
    """الفرق بين لقطتين. before=None يعني إنشاءً: تُسجَّل القيم غير الفارغة."""
    labels = {f.name: str(f.verbose_name) for f in _fields(type(obj))}
    fields = {}
    for name, new in after['fields'].items():
        if before is None:
            if new not in (None, ''):
                fields[name] = {'label': labels[name], 'old': None, 'new': new}
        elif before['fields'].get(name) != new:
            fields[name] = {'label': labels[name], 'old': before['fields'].get(name), 'new': new}
    changes = {}
    if fields:
        changes['fields'] = fields
    if after['items'] is not None:
        old_items = before['items'] if before else []
        if old_items != after['items']:
            changes['items'] = {'old': old_items, 'new': after['items']}
    return changes


def record(user, action, obj, changes):
    return AuditLog.objects.create(
        user=user if user is not None and user.is_authenticated else None,
        action=action,
        content_type=ContentType.objects.get_for_model(obj),
        object_id=obj.pk,
        object_repr=str(obj)[:255],
        changes=changes,
    )


def _items_text(items):
    if not items:
        return 'لا بنود'
    parts = []
    for item in items:
        text = f"{item['product']} × {item['qty']}"
        if 'price' in item:
            text += f" بسعر {item['price']}"
        parts.append(text)
    return '، '.join(parts)


def _shown(value):
    """قيمة محفوظة كما تُعرض: الصح/الخطأ بالعربية (المحفوظ في السجل لا يتغيّر)."""
    if isinstance(value, bool):
        return 'نعم' if value else 'لا'
    return value


def summarize(log):
    """ملخص نصي لسجل واحد، للعرض في اللوحة."""
    changes = log.changes or {}
    if log.action == AuditLog.Action.CANCEL:
        return f"السبب: {changes.get('reason', '')}"
    if log.action == AuditLog.Action.DELETE:
        deleted = changes.get('deleted') or {}
        parts = [f"{f['label']}: {_shown(f['value'])}" for f in (deleted.get('fields') or {}).values()
                 if f['value'] not in (None, '')]
        if deleted.get('items'):
            parts.append(f"البنود: {_items_text(deleted['items'])}")
        return 'حُذف — ' + ('؛ '.join(parts) or '—')
    parts = []
    for change in changes.get('fields', {}).values():
        if log.action == AuditLog.Action.CREATE:
            parts.append(f"{change['label']}: {_shown(change['new'])}")
        else:
            old = '—' if change['old'] in (None, '') else _shown(change['old'])
            new = '—' if change['new'] in (None, '') else _shown(change['new'])
            parts.append(f"{change['label']}: {old} ← {new}")
    if 'items' in changes:
        if log.action == AuditLog.Action.CREATE:
            parts.append(f"البنود: {_items_text(changes['items']['new'])}")
        else:
            parts.append(f"البنود قبل: {_items_text(changes['items']['old'])}"
                         f" / بعد: {_items_text(changes['items']['new'])}")
    if changes.get('note'):
        parts.append(f"({changes['note']})")
    return '؛ '.join(parts) or '—'
