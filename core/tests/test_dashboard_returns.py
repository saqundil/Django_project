"""قرار المرحلة الثانية (2): الرئيسية تعرض المبيعات والمرتجعات والصافي.
  - المرتجع يُحتسب بتاريخه هو (يوم الإرجاع)، لا بتاريخ الفاتورة.
  - المرتجع الملغى لا يُحتسب، ونطاق الفرع يطبَّق على المرتجعات كما على المبيعات.
  - رسم 30 يومًا يحمل المرتجعات قيمًا سالبة (تحت الصفر)، والجدول فيه المبيعات والمرتجعات والصافي."""
import json
from datetime import timedelta
from decimal import Decimal

from django.urls import reverse

from core import kpis
from core.services import cancel_document
from sales.models import Sale
from sales.tests.test_returns import ReturnBase

D = Decimal
ALL = kpis.BranchScope(True, None)


class SalesTodayNetTests(ReturnBase):
    def test_no_returns_net_equals_sales(self):
        self.make_sale()                                              # 150 كاش
        data = kpis.sales_today(ALL, self.today)
        self.assertEqual((data['total'], data['returns'], data['net']), (D('150'), D('0'), D('150')))

    def test_cash_and_credit_returns_are_subtracted(self):
        cash = self.make_sale()                                       # 150
        credit = self.make_sale(kind=Sale.Kind.CREDIT)                # 150
        self.ret(cash, [(self.pine, '2')])                            # 10
        self.ret(credit, [(self.mdf, '1')])                           # 25
        data = kpis.sales_today(ALL, self.today)
        self.assertEqual(data['total'], D('300'))
        self.assertEqual((data['returns_cash'], data['returns_credit'], data['returns']), (D('10'), D('25'), D('35')))
        self.assertEqual(data['net'], D('265'))

    def test_return_counts_on_its_own_date(self):
        old = self.make_sale(date=self.today - timedelta(days=2))
        self.ret(old, [(self.pine, '4')])                             # مرتجع اليوم لفاتورة قديمة: 20
        data = kpis.sales_today(ALL, self.today)
        self.assertEqual((data['total'], data['returns'], data['net']), (D('0'), D('20'), D('-20')))

    def test_cancelled_return_is_ignored(self):
        ret = self.ret(self.make_sale(), [(self.pine, '2')])
        cancel_document(ret, self.admin, 'خطأ')
        self.assertEqual(kpis.sales_today(ALL, self.today)['returns'], D('0'))

    def test_branch_scope_applies_to_returns(self):
        self.ret(self.make_sale(), [(self.pine, '2')])                # فرع الوسط
        other = kpis.sales_today(kpis.BranchScope(False, [self.other.pk]), self.today)
        self.assertEqual((other['returns'], other['net']), (D('0'), D('0')))
        shop = kpis.sales_today(kpis.BranchScope(False, [self.shop.pk]), self.today)
        self.assertEqual(shop['returns'], D('10'))


class LastDaysNetTests(ReturnBase):
    def test_each_day_has_returns_and_net_by_return_date(self):
        two_days_ago = self.today - timedelta(days=2)
        sale = self.make_sale(date=two_days_ago)                      # 150 قبل يومين
        self.ret(sale, [(self.pine, '2')], date=self.today)           # 10 اليوم
        days = {d['date']: d for d in kpis.sales_last_days(ALL, self.today)}
        self.assertEqual((days[two_days_ago]['returns'], days[two_days_ago]['net']), (D('0'), D('150')))
        self.assertEqual((days[self.today]['total'], days[self.today]['returns'], days[self.today]['net']),
                         (D('0'), D('10'), D('-10')))


class DashboardPageTests(ReturnBase):
    def setUp(self):
        self.client.force_login(self.admin)

    def test_card_shows_sales_returns_and_net(self):
        self.ret(self.make_sale(), [(self.pine, '2')])                # 150 − 10
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.context['kpi']['sales']['net'], D('140'))
        self.assertContains(response, 'صافي مبيعات اليوم')
        self.assertContains(response, 'id="kpi-sales-net"')
        self.assertContains(response, 'id="kpi-sales-returns"')
        self.assertContains(response, '<th class="num">الصافي</th>', html=True)
        self.assertEqual(response.context['kpi']['cash_in_drawer'], D('140'))

    def test_chart_data_has_negative_returns(self):
        self.ret(self.make_sale(), [(self.pine, '2')])
        response = self.client.get(reverse('admin:index'))
        chart = response.context['kpi']['chart']
        self.assertEqual(len(chart['returns']), len(chart['labels']))
        self.assertEqual(chart['returns'][-1], -10.0)
        self.assertTrue(all(value <= 0 for value in chart['returns']))
        self.assertIn('"returns"', response.content.decode())
        json.dumps(chart)                                             # قابل للتحويل إلى JSON
