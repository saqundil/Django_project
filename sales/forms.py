"""نماذج شاشة البيع. التحقق نفسه من الموديلات: ModelForm يستدعي full_clean للفاتورة وللبند."""
from django import forms

from catalog.models import Branch, Customer, Product

from .models import Sale, SaleItem


class PosSaleForm(forms.ModelForm):
    """رأس الفاتورة. الإجمالي لا يُستقبل من المتصفح أصلًا: يحسبه post_sale."""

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

    def __init__(self, data=None, *args, **kwargs):
        if data is not None:
            # الخصم والمدفوع الفارغان يعنيان صفرًا
            data = data.copy()
            for name in ('discount', 'paid_at_sale'):
                if not (data.get(name) or '').strip():
                    data[name] = '0'
        super().__init__(data, *args, **kwargs)
        self.fields['branch'].queryset = Branch.objects.filter(is_active=True)
        self.fields['customer'].queryset = Customer.objects.filter(is_active=True)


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
