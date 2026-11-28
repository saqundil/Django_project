"""توحيد النص العربي للبحث: "احمد" يجد "أحمد"، و"مكتبه" يجد "مكتبة".

يُستخدم للبحث فقط: الاسم الأصلي يبقى كما أدخله المستخدم، والنسخة الموحّدة تُحفظ في search_name.
"""
import re

from django.db.models import Q

_CHAR_MAP = str.maketrans({
    'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا',
    'ة': 'ه',
    'ى': 'ي',
    'ؤ': 'و',
    'ئ': 'ي',
})
# التنوين بأنواعه، والفتحة والضمة والكسرة، والشدة والسكون (U+064B..U+0652)، والتطويل (ـ)
_STRIP = re.compile('[ً-ْـ]')


def normalize_arabic(text):
    """يوحّد الهمزات والتاء المربوطة والألف المقصورة، ويحذف التشكيل والتطويل، ويوحّد المسافات."""
    text = _STRIP.sub('', str(text or ''))
    return ' '.join(text.translate(_CHAR_MAP).split())


def search_words_q(term, normalized_field='search_name', raw_fields=()):
    """شرط بحث: كل كلمة يجب أن تظهر في الحقل الموحَّد (بعد توحيدها) أو في أحد الحقول الخام (كما هي).
    الحقول الخام مثل الهاتف لا تُوحَّد. الكلمة التي لا يبقى منها شيء بعد التوحيد (تشكيل فقط) تُتجاهل."""
    condition = Q()
    for word in str(term or '').split():
        normalized = normalize_arabic(word)
        if not normalized:
            continue
        word_q = Q(**{f'{normalized_field}__icontains': normalized})
        for field in raw_fields:
            word_q |= Q(**{f'{field}__icontains': word})
        condition &= word_q
    return condition
