from core import audit
from core.models import AuditLog

from .auth import seed_users
from .base import Seeder
from .sales import seed_sales


class AuditLogSeeder(Seeder):
    """سجل "إنشاء" لكل فاتورة تجريبية، بنفس لقطة شاشة البيع (sales.views.post_sale_and_audit)."""

    def run(self):
        khaled, _ = seed_users()
        for sale in seed_sales():
            exists = AuditLog.objects.filter(content_type__app_label='sales', content_type__model='sale',
                                             object_id=sale.pk, action=AuditLog.Action.CREATE).exists()
            if not exists:
                audit.record(khaled, AuditLog.Action.CREATE, sale,
                             audit.diff(sale, None, audit.snapshot(sale, 'items')))
