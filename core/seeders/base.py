from datetime import timedelta
from decimal import Decimal

from django.utils import timezone

# وسم يميّز المستندات التجريبية، ويُبحث به عنها عند إعادة التشغيل.
MARK = '[بيانات تجريبية]'

D = Decimal


def days_ago(days):
    return timezone.localdate() - timedelta(days=days)


class Seeder:
    def run(self):
        raise NotImplementedError
