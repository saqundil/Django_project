from django.db import transaction

from inventory.models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from inventory.services import add_opening_stock, post_receipt, post_transfer

from .auth import seed_users
from .base import MARK, D, Seeder, days_ago
from .catalog import seed_branches, seed_products


class StockMovementSeeder(Seeder):
    """رصيد افتتاحي للصنفين في المستودع. بقية الحركات تولّدها المستندات نفسها عبر الخدمات،
    فيبقى المخزون متسقًا مع السندات والتحويلات والفواتير."""

    def run(self):
        warehouse, _ = seed_branches()
        mdf, swedish = seed_products()
        for product, qty in [(mdf, '200'), (swedish, '500')]:
            exists = StockMovement.objects.filter(branch=warehouse, product=product,
                                                  kind=StockMovement.Kind.OPENING, note=MARK).exists()
            if not exists:
                add_opening_stock(warehouse, product, D(qty), days_ago(30), note=MARK)


class ReceiptSeeder(Seeder):
    """سندا تنزيل للمستودع، كل سند ببند واحد (فيصير في جدول البنود سطران)."""

    def run(self):
        warehouse, _ = seed_branches()
        mdf, swedish = seed_products()
        _, mahmoud = seed_users()
        for source, days, product, qty in [
            (f'شحنة العقبة - بوليصة 5532 {MARK}', 20, mdf, '100'),
            (f'مورد محلي - فاتورة 1187 {MARK}', 15, swedish, '300'),
        ]:
            with transaction.atomic():
                receipt, created = Receipt.objects.get_or_create(source_note=source, defaults={
                    'branch': warehouse, 'date': days_ago(days), 'created_by': mahmoud})
                if created:
                    ReceiptItem.objects.create(receipt=receipt, product=product, qty=D(qty))
                    post_receipt(receipt)


class ReceiptItemSeeder(Seeder):
    def run(self):
        assert ReceiptItem.objects.filter(receipt__source_note__contains=MARK).count() >= 2


class TransferSeeder(Seeder):
    """تحويلان من المستودع إلى فرع الزرقاء، كل تحويل ببند واحد."""

    def run(self):
        warehouse, shop = seed_branches()
        mdf, swedish = seed_products()
        _, mahmoud = seed_users()
        for note, days, product, qty in [
            (f'تزويد الفرع بألواح MDF {MARK}', 12, mdf, '40'),
            (f'تزويد الفرع بخشب سويدي {MARK}', 10, swedish, '150'),
        ]:
            with transaction.atomic():
                transfer, created = Transfer.objects.get_or_create(note=note, defaults={
                    'from_branch': warehouse, 'to_branch': shop, 'date': days_ago(days),
                    'created_by': mahmoud})
                if created:
                    TransferItem.objects.create(transfer=transfer, product=product, qty=D(qty))
                    post_transfer(transfer)


class TransferItemSeeder(Seeder):
    def run(self):
        assert TransferItem.objects.filter(transfer__note__contains=MARK).count() >= 2
