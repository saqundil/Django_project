"""بيانات تجريبية: سطران في كل جدول من جداول المشروع.

كل جدول له Seeder مستقل باسم {Model}Seeder، و DatabaseSeeder يشغّلها بترتيب المفاتيح الأجنبية.
التشغيل:  python manage.py seed
آمن للتكرار: كل سجل يُبحث عنه بحقل مميز (get_or_create)، والمستندات تُنشأ مع بنودها
وحركاتها مرة واحدة فقط. لا يحذف ولا يعدّل أي بيانات موجودة.

جداول لا تُزرع لأنها جداول نظام يملؤها Django نفسه: django_migrations و django_session
و django_content_type و auth_permission و django_admin_log.
"""
from .auth import GroupSeeder, UserGroupsSeeder, UserPermissionsSeeder, UserSeeder
from .catalog import BranchSeeder, BranchUsersSeeder, CustomerSeeder, ProductSeeder
from .core import AuditLogSeeder
from .inventory import (ReceiptItemSeeder, ReceiptSeeder, StockMovementSeeder, TransferItemSeeder,
                        TransferSeeder)
from .sales import PaymentSeeder, PosSubmissionSeeder, SaleItemSeeder, SaleSeeder


class DatabaseSeeder:
    # الترتيب: الجداول المستقلة، ثم ما يعتمد عليها، ثم الجداول الوسيطة (many-to-many) في الآخر.
    # بنود المستندات (ReceiptItem/TransferItem/SaleItem) تُنشأ مع مستندها، لأن الإجمالي وحركات
    # المخزون تُحسب بعد وجود البنود؛ و Seeder البند يتحقق من وجودها فقط.
    seeders = [
        GroupSeeder, UserSeeder, BranchSeeder, ProductSeeder, CustomerSeeder,
        StockMovementSeeder,
        ReceiptSeeder, ReceiptItemSeeder,
        TransferSeeder, TransferItemSeeder,
        SaleSeeder, SaleItemSeeder, PaymentSeeder, PosSubmissionSeeder,
        AuditLogSeeder,
        UserGroupsSeeder, UserPermissionsSeeder, BranchUsersSeeder,
    ]

    def run(self, log=print):
        for seeder in self.seeders:
            seeder().run()
            log(f'  OK {seeder.__name__}')


def clear_seed_data():
    """يحذف البيانات التجريبية وحدها، بترتيب عكسي للمفاتيح الأجنبية. يرجع [(الوصف، العدد)].

    يُحذف: المستندات الموسومة بـ MARK مع حركاتها وبنودها وسجلات تعديلها، والرصيد الافتتاحي
    الموسوم، والمستخدمان التجريبيان، ومجموعة "بائع".
    لا يُحذف: الفروع والأصناف والزبائن، لأن المستخدم قد يكون أضاف عليها بيانات حقيقية.
    إن أشار سجل حقيقي إلى سجل تجريبي (PROTECT) يُرفع ProtectedError، فيتراجع الحذف كله.
    """
    from django.contrib.auth import get_user_model
    from django.contrib.contenttypes.models import ContentType

    from core.models import AuditLog
    from inventory.models import Receipt, StockMovement, Transfer
    from sales.models import Payment, Sale

    from .auth import USERS
    from .base import MARK

    documents = [
        ('فواتير البيع', Sale.objects.filter(note__contains=MARK)),
        ('الدفعات', Payment.objects.filter(note__contains=MARK)),
        ('التحويلات', Transfer.objects.filter(note__contains=MARK)),
        ('سندات التنزيل', Receipt.objects.filter(source_note__contains=MARK)),
    ]
    deleted = []

    # 1) ما يشير إلى المستندات: حركات المخزون وسجلات التعديل (روابط عامة بلا CASCADE)
    movements = audit_logs = 0
    for _, queryset in documents:
        content_type = ContentType.objects.get_for_model(queryset.model)
        ids = list(queryset.values_list('pk', flat=True))
        of_documents = StockMovement.objects.filter(content_type=content_type, object_id__in=ids)
        # الحركات العكسية أولًا: الحركة الأصلية محمية (PROTECT) ما دام لها عكس
        movements += of_documents.filter(kind=StockMovement.Kind.REVERSAL).delete()[0]
        movements += of_documents.delete()[0]
        audit_logs += AuditLog.objects.filter(content_type=content_type, object_id__in=ids).delete()[0]
    movements += StockMovement.objects.filter(kind=StockMovement.Kind.OPENING, note=MARK).delete()[0]
    deleted += [('حركات المخزون', movements), ('سجلات التعديل', audit_logs)]

    # 2) المستندات نفسها؛ البنود وإرسالات شاشة البيع تُحذف معها (CASCADE)
    for label, queryset in documents:
        deleted.append((label, queryset.count()))
        queryset.delete()

    # 3) المستخدمون؛ عضوياتهم وصلاحياتهم وإسنادهم للفروع تُحذف معهم (CASCADE).
    # مجموعات الأدوار لا تُحذف: صارت أدوارًا حقيقية من setup_roles (core/roles.py)، وقد يكون فيها موظفون حقيقيون.
    users = get_user_model().objects.filter(username__in=[u[0] for u in USERS])
    deleted.append(('المستخدمون', users.count()))
    users.delete()
    return deleted
