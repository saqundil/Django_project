"""توحيد صيغة هواتف الزبائن الموجودة.

    python manage.py normalize_phones           # قراءة فقط: يعرض ما سيتغير والتعارضات
    python manage.py normalize_phones --apply   # يطبّق، ويرفض كل شيء إن وُجد تعارض
"""
from collections import defaultdict

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Customer, normalize_phone
from core import audit
from core.models import AuditLog

NOTE = 'من الأمر الإداري normalize_phones'


class Command(BaseCommand):
    help = 'يوحّد صيغة هواتف الزبائن. للقراءة فقط ما لم يُمرَّر --apply.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true',
                            help='طبّق التغييرات فعلًا (يرفض كل شيء إن وُجد أي تعارض).')

    def plan(self):
        customers = list(Customer.objects.order_by('id'))
        changes = [(c, c.phone, normalize_phone(c.phone)) for c in customers if normalize_phone(c.phone) != c.phone]
        by_phone = defaultdict(list)
        for customer in customers:
            final = normalize_phone(customer.phone)
            if final:
                by_phone[final].append(customer)
        conflicts = {phone: group for phone, group in sorted(by_phone.items()) if len(group) > 1}
        return changes, conflicts

    def handle(self, *args, apply=False, **options):
        changes, conflicts = self.plan()

        if not changes:
            self.stdout.write('كل الهواتف موحّدة الصيغة أصلًا. لا شيء لتغييره.')
        else:
            self.stdout.write(f'زبائن سيتغير هاتفهم: {len(changes)}')
            for customer, old, new in changes:
                self.stdout.write(f'  #{customer.pk} {customer.name}: "{old}" ← "{new}"')

        if conflicts:
            self.stdout.write(self.style.WARNING(f'تعارضات (زبائن سيصبح لهم نفس الرقم): {len(conflicts)}'))
            for phone, group in conflicts.items():
                names = '، '.join(f'#{c.pk} {c.name} ("{c.phone}")' for c in group)
                self.stdout.write(self.style.WARNING(f'  {phone}: {names}'))

        if not apply:
            if changes:
                self.stdout.write('للقراءة فقط: لم يُغيَّر شيء. أعد التشغيل مع --apply للتطبيق.')
            return

        if conflicts:
            raise CommandError('رُفض التطبيق كله بسبب التعارضات أعلاه. عدّل هواتف هؤلاء الزبائن يدويًا أولًا.')
        if not changes:
            return

        with transaction.atomic():
            for customer, old, new in changes:
                Customer.objects.filter(pk=customer.pk).update(phone=new)
                customer.phone = new
                audit.record(None, AuditLog.Action.UPDATE, customer, {
                    'fields': {'phone': {'label': 'الهاتف', 'old': old, 'new': new}},
                    'note': NOTE,
                })
        self.stdout.write(self.style.SUCCESS(f'تم توحيد {len(changes)} هاتفًا.'))
