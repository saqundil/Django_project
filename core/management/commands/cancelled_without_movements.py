"""K-01: يعدّ المستندات الملغاة التي لا حركات مخزون لها.

    python manage.py cancelled_without_movements          # العدد لكل نوع مستند
    python manage.py cancelled_without_movements --ids    # ومعه أرقام المستندات

قبل K-01 كان الإلغاء يحذف حركات المستند، فالمستند الملغى قبل ذلك بلا حركات، ورصيد الأيام السابقة لإلغائه
تغيّر بأثر رجعي. بعد K-01 يبقى للمستند الملغى حركاته الأصلية وعكسها. الأمر لا يسترجع شيئًا ولا يغيّر شيئًا:
يعمل داخل transaction للقراءة فقط (READ ONLY في PostgreSQL)، فأي كتابة تُرفض من القاعدة نفسها.

"بلا أثر متوقع": مستند لم يكن ليسجّل حركة أصلًا، فغياب حركاته طبيعي ولا يدل على حذف:
جرد كل فروقاته صفر (أو لم يُحسب)، أو مستند بلا بنود. يُعرض منفصلًا ولا يدخل في العدد الأساسي.
"""
from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import Exists, OuterRef, Q

from core.models import Cancellable
from inventory.models import StockMovement


def stock_documents():
    """نماذج المستندات التي تسجّل حركات مخزون (has_stock_movements)، بترتيب ثابت."""
    models = [m for m in apps.get_models()
              if issubclass(m, Cancellable) and getattr(m, 'has_stock_movements', False)]
    return sorted(models, key=lambda m: m._meta.label)


def expected_effect(model):
    """شرط "كان المستند سيسجّل حركة": بند واحد على الأقل، وفي الجرد بند بفرق غير صفري."""
    if model._meta.label == 'inventory.StockCount':
        return Q(items__difference__isnull=False) & ~Q(items__difference=0)
    return Q(items__isnull=False)


def cancelled_without_movements():
    """لكل نوع مستند: (النموذج، أرقام الملغاة بلا حركات ولها أثر متوقع، أرقام الملغاة بلا حركات ولا أثر متوقع)."""
    result = []
    for model in stock_documents():
        content_type = ContentType.objects.get_for_model(model)
        movements = StockMovement.objects.filter(content_type=content_type, object_id=OuterRef('pk'))
        orphans = (model._default_manager.filter(status=model.Status.CANCELLED)
                   .filter(~Exists(movements)))
        with_effect = set(orphans.filter(expected_effect(model)).values_list('pk', flat=True).distinct())
        all_ids = set(orphans.values_list('pk', flat=True))
        result.append((model, sorted(with_effect), sorted(all_ids - with_effect)))
    return result


class Command(BaseCommand):
    help = 'يعدّ المستندات الملغاة التي لا حركات مخزون لها (حُذفت حركاتها قبل K-01). للقراءة فقط.'

    def add_arguments(self, parser):
        parser.add_argument('--ids', action='store_true', help='اعرض أرقام المستندات أيضًا.')

    def handle(self, *args, **options):
        # READ ONLY يجب أن يسبق أي استعلام في الـ transaction، فلا يُضبط داخل transaction قائمة (الاختبارات)
        outermost = not connection.in_atomic_block
        with transaction.atomic():
            if outermost and connection.vendor == 'postgresql':
                with connection.cursor() as cursor:
                    cursor.execute('SET TRANSACTION READ ONLY')
            rows = cancelled_without_movements()

        self.stdout.write(f'القاعدة: {connection.settings_dict["NAME"]}')
        total = 0
        for model, missing, harmless in rows:
            total += len(missing)
            line = f'  {model._meta.verbose_name_plural}: {len(missing)}'
            if harmless:
                line += f' (وبلا أثر متوقع: {len(harmless)})'
            self.stdout.write(line)
            if options['ids'] and missing:
                self.stdout.write('    ' + '، '.join(f'#{pk}' for pk in missing))
        if total:
            self.stdout.write(self.style.WARNING(
                f'المجموع: {total} مستند ملغى بلا حركات، حُذفت حركاته قبل K-01. '
                'رصيد الأيام السابقة لإلغائه تغيّر بأثر رجعي؛ الرصيد الحالي صحيح. لم يُغيَّر شيء.'))
        else:
            self.stdout.write(self.style.SUCCESS('المجموع: 0. لا مستند ملغى فقد حركاته. لم يُغيَّر شيء.'))
