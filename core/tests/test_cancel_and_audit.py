from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Customer, Product
from inventory.models import Receipt, ReceiptItem, StockMovement, Transfer, TransferItem
from inventory.services import add_opening_stock, post_receipt, post_transfer, stock_balance
from sales.models import Payment, Sale, SaleItem
from sales.services import customer_balance, customer_statement, post_sale, suggest_price

from ..models import AuditLog
from ..services import cancel_document, preview_cancel_stock_effect


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'pass12345')
        cls.shop = Branch.objects.create(name='فرع القويسمة', kind=Branch.Kind.SHOP)
        cls.store = Branch.objects.create(name='مستودع ماركا', kind=Branch.Kind.WAREHOUSE)
        cls.pine = Product.objects.create(name='خشب صنوبر', default_price=Decimal('12.500'))
        cls.mdf = Product.objects.create(name='لوح MDF', default_price=Decimal('8'))
        cls.customer = Customer.objects.create(name='أبو أحمد', opening_balance=Decimal('50'))
        cls.today = timezone.localdate()

    def movements_of(self, doc):
        ct = ContentType.objects.get_for_model(doc)
        return StockMovement.objects.filter(content_type=ct, object_id=doc.pk)

    def assertReversed(self, doc, originals):
        """K-01: الإلغاء لا يحذف: الحركات الأصلية باقية كما هي، ولكل منها حركة عكسية واحدة، والمجموع صفر."""
        movements = self.movements_of(doc)
        kept = movements.exclude(kind=StockMovement.Kind.REVERSAL)
        self.assertEqual(kept.count(), originals)
        self.assertEqual(movements.filter(kind=StockMovement.Kind.REVERSAL).count(), originals)
        for movement in kept:
            self.assertEqual(movement.reversed_by.qty, -movement.qty)
            self.assertEqual(movement.reversed_by.branch_id, movement.branch_id)
            self.assertEqual(movement.reversed_by.product_id, movement.product_id)
        self.assertFalse(sum(m.qty for m in movements))

    def logs_of(self, doc, action=None):
        logs = AuditLog.objects.filter(content_type=ContentType.objects.get_for_model(doc), object_id=doc.pk)
        return logs.filter(action=action) if action else logs

    def credit_sale(self, items, paid='0', date=None):
        sale = Sale.objects.create(branch=self.shop, kind=Sale.Kind.CREDIT, customer=self.customer,
                                   date=date or self.today, paid_at_sale=Decimal(paid),
                                   created_by=self.admin_user)   # المدير: يبيع بلا رصيد (H2)
        for product, qty, price in items:
            SaleItem.objects.create(sale=sale, product=product, qty=Decimal(qty), unit_price=Decimal(price))
        post_sale(sale)
        sale.refresh_from_db()
        return sale


# ---------------------------------------------------------------- cancellation: services

class CancelServiceTests(Base):

    def test_cancel_sale_reverses_stock_balance_and_statement(self):
        add_opening_stock(self.shop, self.pine, Decimal('20'), self.today)
        sale = self.credit_sale([(self.pine, '5', '10')], paid='15')
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('15'))
        self.assertEqual(customer_balance(self.customer), Decimal('85'))   # 50 + 50 − 15

        cancel_document(sale, self.admin_user, 'أُدخلت بالخطأ')

        sale.refresh_from_db()
        self.assertTrue(sale.is_cancelled)
        self.assertEqual(sale.cancelled_by, self.admin_user)
        self.assertEqual(sale.cancel_reason, 'أُدخلت بالخطأ')
        self.assertIsNotNone(sale.cancelled_at)
        self.assertReversed(sale, 1)
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('20'))
        self.assertEqual(customer_balance(self.customer), Decimal('50'))

        rows = customer_statement(self.customer)
        self.assertEqual(len(rows), 2)   # الافتتاحي + الفاتورة الملغاة، بلا صف "مدفوع عند الاستلام"
        self.assertIn('(ملغاة)', rows[1]['description'])
        self.assertEqual(rows[1]['debit'], Decimal('0'))
        self.assertEqual(rows[1]['credit'], Decimal('0'))
        self.assertEqual(rows[1]['balance'], Decimal('50'))
        self.assertFalse(any('مدفوع عند استلام' in r['description'] for r in rows))
        self.assertEqual(self.logs_of(sale, AuditLog.Action.CANCEL).get().changes,
                         {'reason': 'أُدخلت بالخطأ', 'reversals': 1})

    def test_cancel_receipt_removes_its_stock(self):
        add_opening_stock(self.store, self.pine, Decimal('5'), self.today)
        receipt = Receipt.objects.create(branch=self.store, date=self.today)
        ReceiptItem.objects.create(receipt=receipt, product=self.pine, qty=Decimal('40'))
        post_receipt(receipt)
        self.assertEqual(stock_balance(self.store, self.pine), Decimal('45'))

        cancel_document(receipt, self.admin_user, 'شحنة مكررة')
        self.assertReversed(receipt, 1)
        self.assertEqual(stock_balance(self.store, self.pine), Decimal('5'))

    def test_cancel_transfer_restores_both_branches(self):
        add_opening_stock(self.store, self.pine, Decimal('30'), self.today)
        transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.today)
        TransferItem.objects.create(transfer=transfer, product=self.pine, qty=Decimal('12'))
        post_transfer(transfer)
        self.assertEqual(stock_balance(self.store, self.pine), Decimal('18'))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('12'))

        cancel_document(transfer, self.admin_user, 'لم يُنفّذ')
        self.assertReversed(transfer, 2)
        self.assertEqual(stock_balance(self.store, self.pine), Decimal('30'))
        self.assertEqual(stock_balance(self.shop, self.pine), Decimal('0'))

    def test_cancel_payment_restores_customer_balance(self):
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('20'))
        self.assertEqual(customer_balance(self.customer), Decimal('30'))

        cancel_document(payment, self.admin_user, 'شيك مرتجع')
        self.assertEqual(customer_balance(self.customer), Decimal('50'))
        row = customer_statement(self.customer)[1]
        self.assertIn('(ملغاة)', row['description'])
        self.assertEqual(row['credit'], Decimal('0'))
        self.assertEqual(row['balance'], Decimal('50'))

    def test_cancel_requires_reason(self):
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('20'))
        for reason in ('', '   ', None):
            with self.assertRaises(ValidationError):
                cancel_document(payment, self.admin_user, reason)
        payment.refresh_from_db()
        self.assertFalse(payment.is_cancelled)
        self.assertFalse(self.logs_of(payment).exists())

    def test_cannot_cancel_twice(self):
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('20'))
        cancel_document(payment, self.admin_user, 'أول')
        with self.assertRaises(ValidationError):
            cancel_document(Payment.objects.get(pk=payment.pk), self.admin_user, 'ثانٍ')
        payment.refresh_from_db()
        self.assertEqual(payment.cancel_reason, 'أول')
        self.assertEqual(self.logs_of(payment, AuditLog.Action.CANCEL).count(), 1)

    def test_post_sale_on_cancelled_sale_records_nothing(self):
        """إعادة التسجيل على فاتورة ملغاة لا تحذف حركاتها ولا عكسها، ولا تضيف شيئًا."""
        sale = self.credit_sale([(self.pine, '5', '10')])
        cancel_document(sale, self.admin_user, 'خطأ')
        before = sorted(self.movements_of(sale).values_list('pk', flat=True))
        self.assertEqual(post_sale(sale), [])
        self.assertEqual(sorted(self.movements_of(sale).values_list('pk', flat=True)), before)
        self.assertReversed(sale, 1)

    def test_post_receipt_and_transfer_on_cancelled_record_nothing(self):
        receipt = Receipt.objects.create(branch=self.store, date=self.today)
        ReceiptItem.objects.create(receipt=receipt, product=self.pine, qty=Decimal('4'))
        cancel_document(receipt, self.admin_user, 'خطأ')
        post_receipt(receipt)
        self.assertFalse(self.movements_of(receipt).exists())

        transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.today)
        TransferItem.objects.create(transfer=transfer, product=self.pine, qty=Decimal('4'))
        cancel_document(transfer, self.admin_user, 'خطأ')
        post_transfer(transfer)
        self.assertFalse(self.movements_of(transfer).exists())

    def test_suggest_price_ignores_cancelled_sales(self):
        self.credit_sale([(self.pine, '1', '11')], date=self.today - timedelta(days=3))
        newer = self.credit_sale([(self.pine, '1', '99')], date=self.today)
        self.assertEqual(suggest_price(self.customer, self.pine), Decimal('99'))
        cancel_document(newer, self.admin_user, 'سعر خاطئ')
        self.assertEqual(suggest_price(self.customer, self.pine), Decimal('11'))


# ---------------------------------------------------------------- cancellation: admin

class CancelAdminTests(Base):

    def setUp(self):
        self.client.force_login(self.admin_user)

    def test_cancel_confirmation_page_and_flow(self):
        sale = self.credit_sale([(self.pine, '2', '10')])
        change_url = reverse('admin:sales_sale_change', args=[sale.pk])
        cancel_url = reverse('admin:sales_sale_cancel', args=[sale.pk])

        page = self.client.get(change_url)
        self.assertContains(page, f'href="{cancel_url}"')
        self.assertContains(page, 'إلغاء المستند')

        confirm = self.client.get(cancel_url)
        self.assertEqual(confirm.status_code, 200)
        self.assertContains(confirm, 'name="reason"')
        self.assertContains(confirm, self.pine.name)   # ملخص البنود
        self.assertContains(confirm, 'تأكيد الإلغاء')

        empty = self.client.post(cancel_url, {'reason': '  '})
        self.assertEqual(empty.status_code, 200)
        self.assertContains(empty, 'سبب الإلغاء مطلوب.')
        sale.refresh_from_db()
        self.assertFalse(sale.is_cancelled)

        done = self.client.post(cancel_url, {'reason': 'الزبون تراجع'})
        self.assertRedirects(done, change_url)
        sale.refresh_from_db()
        self.assertTrue(sale.is_cancelled)
        self.assertEqual(sale.cancelled_by, self.admin_user)

    def test_cancelled_document_is_read_only(self):
        sale = self.credit_sale([(self.pine, '2', '10')])
        cancel_document(sale, self.admin_user, 'الزبون تراجع')
        change_url = reverse('admin:sales_sale_change', args=[sale.pk])

        page = self.client.get(change_url)
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'name="_save"')
        self.assertNotContains(page, 'name="_continue"')
        self.assertNotContains(page, 'name="branch"')          # حقول للقراءة فقط
        self.assertNotContains(page, 'name="items-0-qty"')
        self.assertNotContains(page, 'إلغاء المستند')
        self.assertContains(page, 'هذا المستند ملغى')
        self.assertContains(page, 'الزبون تراجع')
        self.assertContains(page, str(self.admin_user))

        item = sale.items.get()
        response = self.client.post(change_url, {
            'branch': self.store.pk, 'kind': Sale.Kind.CREDIT, 'customer': self.customer.pk,
            'date': self.today.isoformat(), 'discount': '0', 'paid_at_sale': '0', 'note': 'تعديل',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '1', 'items-MIN_NUM_FORMS': '1',
            'items-MAX_NUM_FORMS': '1000', 'items-0-id': item.pk, 'items-0-sale': sale.pk,
            'items-0-product': self.pine.pk, 'items-0-qty': '50', 'items-0-unit_price': '10',
        })
        self.assertEqual(response.status_code, 403)
        sale.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(sale.branch, self.shop)
        self.assertEqual(sale.note, '')
        self.assertEqual(item.qty, Decimal('2'))
        self.assertReversed(sale, 1)

    def test_cancel_url_on_cancelled_document_does_nothing(self):
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('5'))
        cancel_document(payment, self.admin_user, 'أول')
        response = self.client.post(reverse('admin:sales_payment_cancel', args=[payment.pk]), {'reason': 'ثانٍ'})
        self.assertRedirects(response, reverse('admin:sales_payment_change', args=[payment.pk]))
        payment.refresh_from_db()
        self.assertEqual(payment.cancel_reason, 'أول')

    def test_status_column_and_filter(self):
        active = self.credit_sale([(self.pine, '1', '10')])
        cancelled = self.credit_sale([(self.pine, '1', '10')])
        cancel_document(cancelled, self.admin_user, 'خطأ')

        response = self.client.get(reverse('admin:sales_sale_changelist'))
        self.assertContains(response, 'الحالة')
        self.assertContains(response, '<span class="dash-badge dash-badge-danger">ملغى</span>', html=True)
        self.assertContains(response, '<span class="dash-badge dash-badge-success">نشط</span>', html=True)
        response = self.client.get(reverse('admin:sales_sale_changelist') + '?status__exact=cancelled')
        self.assertEqual(list(response.context['cl'].result_list), [cancelled])
        response = self.client.get(reverse('admin:sales_sale_changelist') + '?status__exact=active')
        self.assertEqual(list(response.context['cl'].result_list), [active])


class CancelPermissionTests(Base):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.clerk = get_user_model().objects.create_user('clerk', password='pass12345', is_staff=True)
        cls.clerk.user_permissions.add(*Permission.objects.filter(
            codename__in=['view_sale', 'change_sale', 'add_sale', 'view_payment', 'change_payment',
                          'view_receipt', 'change_receipt', 'view_transfer', 'change_transfer']))

    def test_staff_without_permission_sees_no_button_and_gets_403(self):
        self.client.force_login(self.clerk)
        sale = self.credit_sale([(self.pine, '1', '10')])
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('5'))
        receipt = Receipt.objects.create(branch=self.store, date=self.today)
        transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.today)

        for doc, name in [(sale, 'sales_sale'), (payment, 'sales_payment'),
                          (receipt, 'inventory_receipt'), (transfer, 'inventory_transfer')]:
            page = self.client.get(reverse(f'admin:{name}_change', args=[doc.pk]))
            self.assertEqual(page.status_code, 200)
            self.assertNotContains(page, 'إلغاء المستند')
            cancel_url = reverse(f'admin:{name}_cancel', args=[doc.pk])
            self.assertEqual(self.client.get(cancel_url).status_code, 403)
            self.assertEqual(self.client.post(cancel_url, {'reason': 'محاولة'}).status_code, 403)
            doc.refresh_from_db()
            self.assertFalse(doc.is_cancelled)

    def test_staff_with_permission_can_cancel(self):
        self.clerk.user_permissions.add(Permission.objects.get(codename='cancel_sale'))
        clerk = get_user_model().objects.get(pk=self.clerk.pk)   # تفريغ ذاكرة الصلاحيات
        self.client.force_login(clerk)
        sale = self.credit_sale([(self.pine, '1', '10')])
        self.assertContains(self.client.get(reverse('admin:sales_sale_change', args=[sale.pk])), 'إلغاء المستند')
        response = self.client.post(reverse('admin:sales_sale_cancel', args=[sale.pk]), {'reason': 'خطأ'})
        self.assertEqual(response.status_code, 302)
        sale.refresh_from_db()
        self.assertTrue(sale.is_cancelled)


# ---------------------------------------------------------------- audit log

class AuditAdminTests(Base):

    def setUp(self):
        self.client.force_login(self.admin_user)

    def receipt_data(self, receipt=None, items=(), **overrides):
        data = {
            'branch': self.shop.pk, 'date': self.today.isoformat(), 'source_note': '',
            'items-TOTAL_FORMS': str(len(items)), 'items-INITIAL_FORMS': str(len([i for i in items if i[0]])),
            'items-MIN_NUM_FORMS': '1', 'items-MAX_NUM_FORMS': '1000',
        }
        for n, (item_id, product, qty) in enumerate(items):
            data.update({f'items-{n}-product': product.pk, f'items-{n}-qty': qty})
            if item_id:
                data.update({f'items-{n}-id': item_id, f'items-{n}-receipt': receipt.pk})
        data.update(overrides)
        return data

    def test_admin_create_and_edit_document_logs_once_with_old_and_new_qty(self):
        """كان على الفاتورة؛ الفاتورة لا تُنشأ ولا تُعدَّل من الأدمن بعد docs/FIXES.md (البندان 5 و6)،
        فالسلوك نفسه (AuditAdminMixin مع البنود) يُختبر على سند التنزيل."""
        response = self.client.post(reverse('admin:inventory_receipt_add'),
                                    self.receipt_data(items=[(None, self.pine, '2')]))
        self.assertEqual(response.status_code, 302)
        receipt = Receipt.objects.get()
        create = self.logs_of(receipt).get()
        self.assertEqual(create.action, AuditLog.Action.CREATE)
        self.assertEqual(create.user, self.admin_user)
        self.assertEqual(create.changes['items']['new'][0]['qty'], '2.000')

        self.assertIsInstance(create.changes['items']['new'][0]['qty'], str)   # نص لا float

        # منذ H6 السند المحفوظ للقراءة فقط: محاولة التعديل 403، فلا سجل "تعديل" ولا تغيير
        item = receipt.items.get()
        change_url = reverse('admin:inventory_receipt_change', args=[receipt.pk])
        response = self.client.post(change_url, self.receipt_data(receipt, [(item.pk, self.pine, '5')]))
        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.logs_of(receipt, AuditLog.Action.UPDATE).exists())
        item.refresh_from_db()
        self.assertEqual(item.qty, Decimal('2'))

        page = self.client.get(change_url)
        self.assertContains(page, 'سجل التعديلات')
        self.assertContains(page, '2.000')

    def test_saved_payment_cannot_be_edited_and_nothing_is_logged(self):
        """كان: تعديل مبلغ الدفعة يُسجَّل بالقيمتين. الدفعة المحفوظة للقراءة فقط منذ docs/FIXES.md (البند 6)،
        فالمطلوب الآن أن يُرفض التعديل ولا يُسجَّل شيء. تسجيل تعديل الحقول بالقيمتين يغطيه اختبارا الزبون والصنف أدناه."""
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('20'))
        data = {'customer': self.customer.pk, 'branch': self.shop.pk, 'date': self.today.isoformat(),
                'amount': '35.5', 'method': Payment.Method.CASH, 'note': ''}
        response = self.client.post(reverse('admin:sales_payment_change', args=[payment.pk]), data)
        self.assertEqual(response.status_code, 403)
        payment.refresh_from_db()
        self.assertEqual(payment.amount, Decimal('20'))
        self.assertFalse(self.logs_of(payment, AuditLog.Action.UPDATE).exists())

    def test_product_price_change_from_list_is_logged(self):
        url = reverse('admin:catalog_product_changelist')
        products = list(Product.objects.order_by('name'))
        data = {'form-TOTAL_FORMS': str(len(products)), 'form-INITIAL_FORMS': str(len(products)),
                'form-MIN_NUM_FORMS': '0', 'form-MAX_NUM_FORMS': '1000', '_save': 'حفظ'}
        for n, product in enumerate(products):
            data[f'form-{n}-id'] = product.pk
            data[f'form-{n}-default_price'] = '13.250' if product == self.pine else str(product.default_price)
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)

        self.assertEqual(AuditLog.objects.filter(action=AuditLog.Action.UPDATE).count(), 1)
        log = self.logs_of(self.pine, AuditLog.Action.UPDATE).get()
        self.assertEqual(log.changes['fields']['default_price']['old'], '12.500')
        self.assertEqual(log.changes['fields']['default_price']['new'], '13.250')

    def test_customer_create_and_update_logged(self):
        self.client.post(reverse('admin:catalog_customer_add'),
                         {'name': 'زبون جديد', 'phone': '0790000001', 'opening_balance': '0', 'notes': ''})
        customer = Customer.objects.get(name='زبون جديد')
        self.assertEqual(self.logs_of(customer, AuditLog.Action.CREATE).count(), 1)
        self.client.post(reverse('admin:catalog_customer_change', args=[customer.pk]),
                         {'name': 'زبون جديد', 'phone': '0790000002', 'is_active': 'on', 'notes': ''})
        log = self.logs_of(customer, AuditLog.Action.UPDATE).get()
        self.assertEqual(log.changes['fields']['phone']['old'], '0790000001')
        self.assertEqual(log.changes['fields']['phone']['new'], '0790000002')

    def test_audit_log_admin_is_read_only(self):
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('5'))
        cancel_document(payment, self.admin_user, 'خطأ')
        log = AuditLog.objects.get()

        changelist = self.client.get(reverse('admin:core_auditlog_changelist'))
        self.assertEqual(changelist.status_code, 200)
        self.assertFalse(changelist.context['has_add_permission'])
        self.assertContains(changelist, reverse('admin:sales_payment_change', args=[payment.pk]))
        self.assertContains(changelist, 'السبب: خطأ')

        self.assertEqual(self.client.get(reverse('admin:core_auditlog_add')).status_code, 403)
        detail = self.client.get(reverse('admin:core_auditlog_change', args=[log.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertNotContains(detail, 'name="_save"')
        self.assertEqual(self.client.post(reverse('admin:core_auditlog_change', args=[log.pk]), {}).status_code, 403)
        self.assertEqual(self.client.post(reverse('admin:core_auditlog_delete', args=[log.pk]),
                                          {'post': 'yes'}).status_code, 403)
        self.assertTrue(AuditLog.objects.filter(pk=log.pk).exists())


# ---------------------------------------------------------------- negative stock warning on cancel

class CancelStockWarningTests(Base):

    def setUp(self):
        self.client.force_login(self.admin_user)

    def receipt(self, branch, product, qty):
        receipt = Receipt.objects.create(branch=branch, date=self.today)
        ReceiptItem.objects.create(receipt=receipt, product=product, qty=Decimal(qty))
        post_receipt(receipt)
        return receipt

    def sell(self, branch, product, qty):
        sale = Sale.objects.create(branch=branch, date=self.today, created_by=self.admin_user)
        SaleItem.objects.create(sale=sale, product=product, qty=Decimal(qty), unit_price=Decimal('10'))
        post_sale(sale)
        return sale

    def test_preview_reports_expected_balance_per_branch_and_product(self):
        add_opening_stock(self.store, self.pine, Decimal('5'), self.today)
        receipt = self.receipt(self.store, self.pine, '40')
        self.sell(self.store, self.pine, '30')

        effects = preview_cancel_stock_effect(receipt)
        self.assertEqual(len(effects), 1)
        self.assertEqual(effects[0]['branch'], self.store)
        self.assertEqual(effects[0]['product'], self.pine)
        self.assertEqual(effects[0]['current'], Decimal('15'))
        self.assertEqual(effects[0]['expected'], Decimal('-25'))
        self.assertTrue(effects[0]['negative'])

        # التحويل يؤثر في الفرعين، والسالب في المستقبِل فقط لأن البضاعة بيعت منه
        transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.today)
        TransferItem.objects.create(transfer=transfer, product=self.pine, qty=Decimal('10'))
        post_transfer(transfer)
        shop_sale = self.sell(self.shop, self.pine, '8')
        effects = {e['branch']: e for e in preview_cancel_stock_effect(transfer)}
        self.assertEqual(effects[self.store]['expected'], Decimal('15'))   # الـ 10 تعود للمرسِل
        self.assertFalse(effects[self.store]['negative'])
        self.assertEqual(effects[self.shop]['expected'], Decimal('-8'))
        self.assertTrue(effects[self.shop]['negative'])

        # بلا حركات مخزون، أو ملغى أصلًا: لا أثر
        payment = Payment.objects.create(customer=self.customer, branch=self.shop, amount=Decimal('1'))
        self.assertEqual(preview_cancel_stock_effect(payment), [])
        cancel_document(shop_sale, self.admin_user, 'خطأ')
        self.assertEqual(preview_cancel_stock_effect(shop_sale), [])

    def test_confirmation_warns_when_sold_receipt_is_cancelled_and_cancel_still_works(self):
        add_opening_stock(self.store, self.pine, Decimal('5'), self.today)
        receipt = self.receipt(self.store, self.pine, '40')
        self.sell(self.store, self.pine, '30')
        cancel_url = reverse('admin:inventory_receipt_cancel', args=[receipt.pk])

        page = self.client.get(cancel_url)
        self.assertContains(page, 'stock-warnings')
        self.assertContains(page, f'<bdi>{self.pine.name}</bdi>')
        self.assertContains(page, self.store.name)
        self.assertContains(page, '<span dir="ltr">-25.000</span>', html=True)
        self.assertContains(page, 'سيصبح')

        response = self.client.post(cancel_url, {'reason': 'الشحنة لم تصل'}, follow=True)
        self.assertRedirects(response, reverse('admin:inventory_receipt_change', args=[receipt.pk]))
        receipt.refresh_from_db()
        self.assertTrue(receipt.is_cancelled)
        self.assertEqual(stock_balance(self.store, self.pine), Decimal('-25'))
        warnings = [str(m) for m in response.context['messages'] if m.level_tag == 'warning']
        self.assertEqual(len(warnings), 1)
        self.assertIn(self.pine.name, warnings[0])
        self.assertIn(self.store.name, warnings[0])
        self.assertIn('-25.000', warnings[0])

    def test_confirmation_without_negative_effect_shows_no_warning(self):
        receipt = self.receipt(self.store, self.pine, '40')
        cancel_url = reverse('admin:inventory_receipt_cancel', args=[receipt.pk])
        page = self.client.get(cancel_url)
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, 'stock-warnings')
        self.assertNotContains(page, 'سيصبح')

        response = self.client.post(cancel_url, {'reason': 'خطأ'}, follow=True)
        self.assertFalse([m for m in response.context['messages'] if m.level_tag == 'warning'])


# ---------------------------------------------------------------- normalize_phones command

class NormalizePhonesCommandTests(Base):

    def run_command(self, *args):
        out = StringIO()
        call_command('normalize_phones', *args, stdout=out)
        return out.getvalue()

    def raw_customer(self, name, phone):
        """زبون بهاتف غير موحّد كما قد يكون في البيانات القديمة (update يتجاوز save)."""
        customer = Customer.objects.create(name=name)
        Customer.objects.filter(pk=customer.pk).update(phone=phone)
        return customer

    def test_dry_run_changes_nothing(self):
        a = self.raw_customer('أ', '+962 79 111 2233')
        b = self.raw_customer('ب', '(078) 555-1234')
        out = self.run_command()

        self.assertIn('"+962 79 111 2233" ← "0791112233"', out)
        self.assertIn('"(078) 555-1234" ← "0785551234"', out)
        self.assertIn('للقراءة فقط', out)
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertEqual(a.phone, '+962 79 111 2233')
        self.assertEqual(b.phone, '(078) 555-1234')
        self.assertFalse(AuditLog.objects.exists())

    def test_apply_normalizes_and_logs(self):
        a = self.raw_customer('أ', '00962-79-111-2233')
        out = self.run_command('--apply')

        a.refresh_from_db()
        self.assertEqual(a.phone, '0791112233')
        self.assertIn('تم توحيد 1', out)
        log = self.logs_of(a, AuditLog.Action.UPDATE).get()
        self.assertIsNone(log.user)
        self.assertEqual(log.changes['fields']['phone'],
                         {'label': 'الهاتف', 'old': '00962-79-111-2233', 'new': '0791112233'})
        self.assertIn('normalize_phones', log.changes['note'])

    def test_apply_refuses_everything_on_conflict(self):
        Customer.objects.create(name='أ', phone='0791112233')
        b = self.raw_customer('ب', '+962791112233')
        c = self.raw_customer('ج', '078 555 1234')   # تغيير سليم بمفرده، لكنه يُرفض مع الباقي

        dry = self.run_command()
        self.assertIn('تعارضات', dry)
        self.assertIn('0791112233', dry)

        with self.assertRaises(CommandError):
            self.run_command('--apply')
        b.refresh_from_db()
        c.refresh_from_db()
        self.assertEqual(b.phone, '+962791112233')
        self.assertEqual(c.phone, '078 555 1234')
        self.assertFalse(AuditLog.objects.exists())

    def test_nothing_to_do(self):
        Customer.objects.create(name='أ', phone='0791112233')
        self.assertIn('موحّدة الصيغة أصلًا', self.run_command('--apply'))


class ItemStrTests(Base):

    def test_item_str_is_product_and_qty(self):
        receipt = Receipt.objects.create(branch=self.store, date=self.today)
        transfer = Transfer.objects.create(from_branch=self.store, to_branch=self.shop, date=self.today)
        sale = Sale.objects.create(branch=self.shop, date=self.today)
        receipt_item = ReceiptItem.objects.create(receipt=receipt, product=self.pine, qty=Decimal('5'))
        transfer_item = TransferItem.objects.create(transfer=transfer, product=self.pine, qty=Decimal('2.500'))
        sale_item = SaleItem.objects.create(sale=sale, product=self.mdf, qty=Decimal('10'), unit_price=Decimal('8'))
        sale_item.refresh_from_db()   # من قاعدة البيانات تأتي 10.000
        self.assertEqual(str(receipt_item), 'خشب صنوبر × 5')
        self.assertEqual(str(transfer_item), 'خشب صنوبر × 2.5')
        self.assertEqual(str(sale_item), 'لوح MDF × 10')

    def test_cancelled_sale_page_shows_item_labels(self):
        self.client.force_login(self.admin_user)
        sale = self.credit_sale([(self.pine, '3', '10')])
        cancel_document(sale, self.admin_user, 'خطأ')
        page = self.client.get(reverse('admin:sales_sale_change', args=[sale.pk]))
        self.assertContains(page, 'خشب صنوبر × 3')
        self.assertNotContains(page, 'SaleItem object')
