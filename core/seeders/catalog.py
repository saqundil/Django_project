from catalog.models import Branch, Customer, Product, Unit

from .auth import seed_users
from .base import D, Seeder

WAREHOUSE = 'مستودع سحاب'
SHOP = 'فرع الزرقاء'
MDF = 'لوح MDF أبيض 18 ملم'
SWEDISH = 'خشب سويدي 5×10 سم'
NOOR_PHONE = '0796123450'
BAYT_PHONE = '0787456120'


def seed_branches():
    return Branch.objects.get(name=WAREHOUSE), Branch.objects.get(name=SHOP)


def seed_products():
    return Product.objects.get(name=MDF), Product.objects.get(name=SWEDISH)


def seed_customers():
    return Customer.objects.get(phone=NOOR_PHONE), Customer.objects.get(phone=BAYT_PHONE)


class BranchSeeder(Seeder):
    def run(self):
        Branch.objects.get_or_create(name=WAREHOUSE, defaults={'kind': Branch.Kind.WAREHOUSE})
        Branch.objects.get_or_create(name=SHOP, defaults={'kind': Branch.Kind.SHOP})


class ProductSeeder(Seeder):
    """الصنفان يغطيان حالتي الوحدات: لوح بأبعاده الثلاثة (وحدة رصيده "لوح")، وخشب يُباع بالمتر الطولي
    بمقطع 100×50 مم (وحدة رصيده "متر طولي"). في الحالتين تحسب الأبعاد المساحة والحجم للبيع والشراء."""

    def run(self):
        board = Unit.objects.get(name='لوح')
        metre = Unit.objects.get(name='متر طولي')
        Product.objects.get_or_create(name=MDF, defaults={
            'category': 'ألواح مصنّعة', 'unit': 'لوح', 'stock_unit': board, 'default_price': D('15.250'),
            'length_mm': D('2440'), 'width_mm': D('1220'), 'thickness_mm': D('18'),
            'notes': 'مقاس 122×244 سم، مناسب للخزائن والمطابخ'})
        Product.objects.get_or_create(name=SWEDISH, defaults={
            'category': 'خشب طبيعي', 'unit': 'متر', 'stock_unit': metre, 'default_price': D('3.600'),
            'width_mm': D('100'), 'thickness_mm': D('50'),
            'notes': 'خشب سويدي مجفف، للهياكل والأسقف'})


class CustomerSeeder(Seeder):
    """الهاتف فريد (قيد unique_customer_phone)، فهو الحقل المميز للبحث."""

    def run(self):
        Customer.objects.get_or_create(phone=NOOR_PHONE, defaults={
            'name': 'منجرة النور - أبو أحمد', 'opening_balance': D('320.000'),
            'notes': 'منجرة في الزرقاء الجديدة، يشتري ألواح MDF بانتظام'})
        Customer.objects.get_or_create(phone=BAYT_PHONE, defaults={
            'name': 'شركة البيت الحديث للمطابخ', 'opening_balance': D('0'),
            'notes': 'الدفع بشيكات شهرية'})


class BranchUsersSeeder(Seeder):
    """catalog_branch_users: محمود (مشاهد المخزن) يرى المستودع فقط، وخالد مسند لفرع الزرقاء."""

    def run(self):
        khaled, mahmoud = seed_users()
        warehouse, shop = seed_branches()
        warehouse.users.add(mahmoud)
        shop.users.add(khaled)
