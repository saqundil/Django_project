"""نماذج شاشة البيع. التحقق نفسه من الموديلات: ModelForm يستدعي full_clean للفاتورة وللبند.
قواعد المبالغ (الخصم والمدفوع) في sales/services.py: validate_sale_amounts، لأنها تحتاج مجموع البنود."""
from datetime import timedelta

from django import forms
from django.conf import settings
from django.utils import timezone

from catalog.models import Branch, Customer, Product

from .models import Sale, SaleItem

BACKDATE_PERM = 'sales.backdate_sale'


def sale_date_limits(user, today=None):
    """أقدم وأحدث تاريخ يحق للمستخدم إدخال فاتورة به: (min, max). min=None = بلا حد.
    المستقبل ممنوع على الجميع. الرجوع للخلف settings.SALES_BACKDATE_DAYS أيام، إلا لمن يملك sales.backdate_sale.
    تستخدمها PosSaleForm للتحقق، وشاشة البيع لتقييد حقل التاريخ في المتصفح (عرض فقط)."""
    today = today or timezone.localdate()
    if user is not None and user.has_perm(BACKDATE_PERM):
        return None, today
    return today - timedelta(days=settings.SALES_BACKDATE_DAYS), today


class PosSaleForm(forms.ModelForm):
    """رأس الفاتورة. الإجمالي لا يُستقبل من المتصفح أصلًا: يحسبه post_sale.
    user: الموظف الذي يحفظ، لقاعدة التاريخ (sale_date_limits). بلا user تُطبَّق القاعدة الأشد."""

    class Meta:
        model = Sale
        fields = ['branch', 'kind', 'customer', 'date', 'discount', 'paid_at_sale']
        error_messages = {
            'branch': {'required': 'اختر الفرع.', 'invalid_choice': 'اختر فرعًا من القائمة.'},
            'customer': {'invalid_choice': 'اختر الزبون من نتائج البحث.'},
            'date': {'required': 'التاريخ مطلوب.', 'invalid': 'التاريخ غير صحيح.'},
            'discount': {'invalid': 'أدخل رقمًا صحيحًا.'},
            'paid_at_sale': {'invalid': 'أدخل رقمًا صحيحًا.'},
        }

    def __init__(self, data=None, *args, user=None, **kwargs):
        self.user = user
        if data is not None:
            # الخصم والمدفوع الفارغان يعنيان صفرًا
            data = data.copy()
            for name in ('discount', 'paid_at_sale'):
                if not (data.get(name) or '').strip():
                    data[name] = '0'
        super().__init__(data, *args, **kwargs)
        self.fields['branch'].queryset = Branch.objects.filter(is_active=True)
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True)

    def clean_date(self):
        date = self.cleaned_data['date']
        earliest, latest = sale_date_limits(self.user)
        if date > latest:
            raise forms.ValidationError('لا يمكن أن يكون تاريخ الفاتورة في المستقبل.')
        if earliest is not None and date < earliest:
            days = settings.SALES_BACKDATE_DAYS
            raise forms.ValidationError(
                f'لا يمكنك إدخال فاتورة بتاريخ أقدم من {days} أيام (أقدم تاريخ مسموح: {earliest.isoformat()}). '
                'اطلب من المدير إدخالها.')
        return date


class PosItemForm(forms.ModelForm):
    class Meta:
        model = SaleItem
        fields = ['product', 'qty', 'unit_price']
        error_messages = {
            'product': {'required': 'اختر الصنف.', 'invalid_choice': 'اختر الصنف من نتائج البحث.'},
            'qty': {'required': 'أدخل الكمية.', 'invalid': 'أدخل رقمًا صحيحًا.'},
            'unit_price': {'required': 'أدخل السعر.', 'invalid': 'أدخل رقمًا صحيحًا.'},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True)


class QuickCustomerForm(forms.ModelForm):
    """إضافة زبون من شاشة البيع: الاسم والهاتف فقط. Customer.clean يوحّد الهاتف ويمنع التكرار."""

    class Meta:
        model = Customer
        fields = ['name', 'phone']
        error_messages = {'name': {'required': 'اسم الزبون مطلوب.'}}
