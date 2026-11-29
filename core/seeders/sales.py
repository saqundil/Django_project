import uuid

from django.db import transaction

from sales.models import Payment, PosSubmission, Sale, SaleItem
from sales.services import post_sale

from .auth import seed_users
from .base import MARK, D, Seeder, days_ago
from .catalog import seed_branches, seed_customers, seed_products

CASH_NOTE = f'بيع كاش لمنجرة النور {MARK}'
CREDIT_NOTE = f'توريد خشب لمشروع مطبخ - عبدون {MARK}'


def seed_sales():
    return Sale.objects.get(note=CASH_NOTE), Sale.objects.get(note=CREDIT_NOTE)


class SaleSeeder(Seeder):
    """فاتورتان في فرع الزرقاء: كاش، وعلى الحساب بدفعة مقدمة وخصم. كل فاتورة ببند واحد."""

    def run(self):
        _, shop = seed_branches()
        mdf, swedish = seed_products()
        noor, bayt = seed_customers()
        khaled, _ = seed_users()
        for note, days, kind, customer, discount, paid, product, qty, price in [
            (CASH_NOTE, 5, Sale.Kind.CASH, noor, '0', '0', mdf, '6', '15.250'),
            (CREDIT_NOTE, 3, Sale.Kind.CREDIT, bayt, '3', '100', swedish, '80', '3.600'),
        ]:
            with transaction.atomic():
                sale, created = Sale.objects.get_or_create(note=note, defaults={
                    'branch': shop, 'kind': kind, 'customer': customer, 'date': days_ago(days),
                    'discount': D(discount), 'paid_at_sale': D(paid), 'created_by': khaled})
                if created:
                    SaleItem.objects.create(sale=sale, product=product, qty=D(qty), unit_price=D(price))
                    post_sale(sale)  # يحسب الإجمالي ويسجّل خروج البضاعة من الفرع


class SaleItemSeeder(Seeder):
    def run(self):
        assert SaleItem.objects.filter(sale__note__contains=MARK).count() >= 2


class PaymentSeeder(Seeder):
    def run(self):
        _, shop = seed_branches()
        noor, bayt = seed_customers()
        khaled, _ = seed_users()
        Payment.objects.get_or_create(note=f'دفعة من الرصيد السابق {MARK}', defaults={
            'customer': noor, 'branch': shop, 'date': days_ago(2), 'amount': D('150.000'),
            'method': Payment.Method.CASH, 'created_by': khaled})
        Payment.objects.get_or_create(note=f'شيك بنك الإسكان رقم 204417 {MARK}', defaults={
            'customer': bayt, 'branch': shop, 'date': days_ago(1), 'amount': D('180.000'),
            'method': Payment.Method.CHEQUE, 'created_by': khaled})


class PosSubmissionSeeder(Seeder):
    """رمز ثابت لكل فاتورة (uuid5 من ملاحظتها) حتى لا يتكرر عند إعادة التشغيل."""

    def run(self):
        for sale in seed_sales():
            token = uuid.uuid5(uuid.NAMESPACE_URL, f'ocean-wood-seed/{sale.note}')
            PosSubmission.objects.get_or_create(token=token, defaults={'sale': sale})
