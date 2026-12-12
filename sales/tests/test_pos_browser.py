"""شاشة البيع في متصفح حقيقي (Playwright: Edge أو Chrome أو Chromium). يُتخطّى إن لم يتوفّر Playwright أو متصفح.

ما لا تغطيه اختبارات sales/tests/test_pos.py (تلك تختبر الخادم: نفس الرمز مرتين → فاتورة واحدة):
  - الضغط المتكرر على F9 يرسل النموذج مرة واحدة فقط من المتصفح، وتُنشأ فاتورة واحدة.
  - مفتاح [ (إظهار القائمة الجانبية) لا يعمل داخل حقول الإدخال، ومنها قائمة الفرع (select).
  - F1 تلغيه الصفحة (preventDefault) وتفتح قائمة الاختصارات.
    حدّ معروف: Playwright يرسل المفاتيح عبر DevTools فلا تصل لاختصارات المتصفح نفسه، فلا يمكن هنا إثبات أن صفحة
    مساعدة Edge/Chrome لم تُفتح؛ المثبت أن الصفحة ألغت الحدث، وهو ما يمنعها في متصفحات Chromium.
"""
import os
import re
from decimal import Decimal
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import Branch, Product
from inventory.services import add_opening_stock

from ..models import PosSubmission, Sale

SIDEBAR_SHOWN = "document.body.classList.contains('pos-sidebar-shown')"


class PosBrowserTests(StaticLiveServerTestCase):

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            cls.playwright = cls.browser = None
            super().setUpClass()
            return
        os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')   # Playwright sync يشغّل event loop
        super().setUpClass()
        cls.playwright = sync_playwright().start()
        cls.browser = None
        for channel in ('msedge', 'chrome', None):
            try:
                cls.browser = (cls.playwright.chromium.launch(channel=channel) if channel
                               else cls.playwright.chromium.launch())
                break
            except Exception:   # noqa: BLE001 — نجرّب المتصفح التالي
                continue

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, 'browser', None):
            cls.browser.close()
        if getattr(cls, 'playwright', None):
            cls.playwright.stop()
        super().tearDownClass()

    def setUp(self):
        if not self.playwright or not self.browser:
            self.skipTest('Playwright أو المتصفح غير متوفّر')
        self.branch = Branch.objects.create(name='فرع المتصفح')
        self.product = Product.objects.create(name='خشب اختبار المتصفح', default_price=Decimal('5'))
        add_opening_stock(self.branch, self.product, Decimal('50'), timezone.localdate())
        cashier = get_user_model().objects.create_user('browser_cashier', password='x', is_staff=True)
        cashier.user_permissions.set(Permission.objects.filter(codename__in=['add_sale', 'view_sale']))
        client = Client()
        client.force_login(cashier)
        # عرض واسع (> 1280): وضع التركيز يعمل بصنف على body
        self.context = self.browser.new_context(viewport={'width': 1366, 'height': 860}, locale='ar')
        self.context.add_cookies([{'name': settings.SESSION_COOKIE_NAME,
                                   'value': client.cookies[settings.SESSION_COOKIE_NAME].value,
                                   'domain': urlsplit(self.live_server_url).hostname, 'path': '/'}])
        self.page = self.context.new_page()
        self.page.goto(self.live_server_url + reverse('sales:new'))
        self.page.wait_for_load_state('networkidle')

    def tearDown(self):
        if getattr(self, 'context', None):
            self.context.close()

    def fill_one_line(self):
        page = self.page
        page.select_option('#branch', str(self.branch.pk))
        page.keyboard.press('F2')
        page.keyboard.type('اختبار')
        page.wait_for_selector('.combo-results:not([hidden]) li[role=option]')
        page.keyboard.press('Enter')         # اختيار الصنف → الكمية
        page.keyboard.type('2')
        page.keyboard.press('Enter')         # → السعر

    def test_repeated_f9_submits_once_and_creates_one_sale(self):
        posts = []
        self.page.on('request', lambda r: posts.append(r.url) if r.method == 'POST' else None)
        self.fill_one_line()
        self.page.keyboard.press('F9')       # نافذة التأكيد
        self.page.wait_for_timeout(500)      # بعد مهلة الضغط المزدوج (400ms)
        try:
            for _ in range(6):               # ضغطات متتالية سريعة
                self.page.keyboard.press('F9')
            self.page.keyboard.down('F9')    # ضغط مطوّل: أحداث repeat
            self.page.keyboard.down('F9')
            self.page.keyboard.up('F9')
        except Exception:   # noqa: BLE001 — الصفحة قد تنتقل أثناء الضغطات؛ الحكم على عدد الإرسالات أدناه
            pass
        self.page.wait_for_url(re.compile(r'/dashboard/sales/\d+/$'))
        self.page.wait_for_load_state('networkidle')
        submits = [u for u in posts if u.endswith(reverse('sales:new'))]
        self.assertEqual(len(submits), 1, f'أُرسل النموذج {len(submits)} مرات')
        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(PosSubmission.objects.count(), 1)
        sale = Sale.objects.get()
        self.assertTrue(self.page.url.endswith(reverse('sales:detail', args=[sale.pk])))
        self.assertEqual(sale.total, Decimal('10.000'))

    def test_save_and_print_receipt_button(self):
        """زر "حفظ وطباعة إيصال": يحفظ الفاتورة، ثم تحمّل صفحتها الإيصال 80mm في iframe مخفي، ويستدعي الإيصال
        نافذة الطباعة. يفشل إن رفض المتصفح عرض الإيصال داخل iframe (X-Frame-Options: DENY بدل SAMEORIGIN،
        أي إن ضاع xframe_options_sameorigin عن print_receipt في sales/views.py)."""
        page = self.page
        # window.print يُستبدل في كل إطار بعدّاد في الصفحة الأم، فلا تُفتح نافذة طباعة حقيقية
        self.context.add_init_script(
            'window.print = () => { window.top.__printCalls = (window.top.__printCalls || 0) + 1; };')
        page.reload()
        page.wait_for_load_state('networkidle')
        receipts = []
        page.on('response', lambda r: receipts.append(r) if '/print/receipt/' in r.url else None)

        self.fill_one_line()
        page.click('#save-print-btn')
        page.wait_for_selector('#confirm-dialog[open]')
        self.assertIn('الطباعة', page.inner_text('#cf-confirm'))
        page.click('#cf-confirm')
        page.wait_for_url(re.compile(r'/dashboard/sales/\d+/$'))

        sale = Sale.objects.get()
        frame = page.wait_for_selector('iframe[title="إيصال للطباعة"]', state='attached')
        self.assertTrue(frame.get_attribute('src').endswith(reverse('sales:print_receipt', args=[sale.pk])))
        page.wait_for_function('window.top.__printCalls >= 1', timeout=10000)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].status, 200)
        self.assertEqual(receipts[0].headers.get('x-frame-options'), 'SAMEORIGIN')
        receipt = frame.content_frame()
        self.assertIn('فاتورة رقم', receipt.inner_text('.paper'))
        self.assertIn(str(sale.pk), receipt.inner_text('.paper'))
        self.assertFalse(page.is_hidden('#print-notice'))
        # العلامة تُقرأ مرة واحدة: إعادة فتح الفاتورة لا تطبع من جديد
        page.reload()
        page.wait_for_load_state('networkidle')
        self.assertEqual(page.query_selector_all('iframe[title="إيصال للطباعة"]'), [])

    def test_bracket_key_does_nothing_inside_form_fields(self):
        page = self.page
        page.keyboard.press('F2')            # سطر بند فارغ، لحقل الصنف
        fields = ['#branch', '#customer-input', '#sale-date', '#discount', '.item-row .in-product',
                  '.item-row .in-qty', '.item-row .in-price']
        for selector in fields:
            with self.subTest(field=selector):
                page.focus(selector)
                before = page.evaluate(SIDEBAR_SHOWN)
                page.keyboard.press('[')
                page.wait_for_timeout(80)
                self.assertEqual(page.evaluate(SIDEBAR_SHOWN), before)
        self.assertIn('[', page.input_value('#customer-input'))   # الحرف كُتب في الحقل كالعادة
        # خارج الحقول يعمل المفتاح (ضبط للمقارنة)
        page.click('#items-title')
        before = page.evaluate(SIDEBAR_SHOWN)
        page.keyboard.press('[')
        page.wait_for_timeout(80)
        self.assertNotEqual(page.evaluate(SIDEBAR_SHOWN), before)

    def test_f1_is_cancelled_by_the_page_and_opens_shortcuts(self):
        page = self.page
        page.evaluate("""window.__f1 = [];
            window.addEventListener('keydown', (e) => { if (e.key === 'F1') window.__f1.push(e.defaultPrevented); });""")
        for selector in ('#customer-input', '#items-title'):
            with self.subTest(focus=selector):
                page.click(selector) if selector.startswith('#items') else page.focus(selector)
                page.keyboard.press('F1')
                page.wait_for_timeout(100)
                self.assertTrue(page.evaluate("document.getElementById('keys-dialog').open"))
                page.keyboard.press('Escape')
                page.wait_for_timeout(100)
        self.assertEqual(page.evaluate('window.__f1'), [True, True])
