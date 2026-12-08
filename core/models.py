import base64

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models
from django.utils import timezone

from axes.models import AccessAttempt


class Cancellable(models.Model):
    """مستند يمكن إلغاؤه بدل حذفه: يبقى في السجلات، ويُلغى أثره على المخزون والأرصدة."""

    class Status(models.TextChoices):
        ACTIVE = 'active', 'نشط'
        CANCELLED = 'cancelled', 'ملغى'

    status = models.CharField('الحالة', max_length=10, choices=Status.choices, default=Status.ACTIVE,
                              editable=False, db_index=True)
    cancelled_at = models.DateTimeField('وقت الإلغاء', null=True, blank=True, editable=False)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                                     editable=False, related_name='+', verbose_name='ألغاه')
    cancel_reason = models.TextField('سبب الإلغاء', blank=True, editable=False)

    # المستندات التي تولّد حركات مخزون تضبطه True، فيحذف الإلغاءُ حركاتها.
    has_stock_movements = False

    class Meta:
        abstract = True

    @property
    def is_cancelled(self):
        return self.status == self.Status.CANCELLED

    def cancel_blocker(self):
        """سبب يمنع إلغاء المستند الآن، أو None. cancel_document يفحصه بعد قفل السطر.
        مثال: فاتورة لها مرتجعات نشطة (sales.models.Sale)."""
        return None


def item_label(item):
    """نص بند المستند: اسم الصنف والكمية بلا أصفار زائدة، مثل "خشب زان × 5"."""
    qty = '' if item.qty is None else format(item.qty.normalize(), 'f')
    return f'{item.product} × {qty}' if item.product_id else f'× {qty}'


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = 'create', 'إنشاء'
        UPDATE = 'update', 'تعديل'
        CANCEL = 'cancel', 'إلغاء'
        DELETE = 'delete', 'حذف'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                             related_name='+', verbose_name='المستخدم')
    action = models.CharField('العملية', max_length=10, choices=Action.choices)
    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT, verbose_name='نوع المستند')
    object_id = models.PositiveBigIntegerField('رقم المستند')
    object_repr = models.CharField('المستند', max_length=255)
    changes = models.JSONField('التغييرات', default=dict, blank=True, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField('الوقت', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'سجل تعديل'
        verbose_name_plural = 'سجل التعديلات'
        ordering = ['-created_at', '-id']
        indexes = [models.Index(fields=['content_type', 'object_id'])]

    def __str__(self):
        return f'{self.get_action_display()} - {self.object_repr}'


# صيغ الشعار المقبولة: (بداية الملف، النوع). يُعرف النوع من محتوى الملف لا من اسمه.
# SVG مرفوض عمدًا: قد يحتوي سكربتات.
LOGO_SIGNATURES = (
    (b'\x89PNG\r\n\x1a\n', 'image/png'),
    (b'\xff\xd8\xff', 'image/jpeg'),
    (b'GIF87a', 'image/gif'),
    (b'GIF89a', 'image/gif'),
)
LOGO_MAX_BYTES = 300 * 1024


def detect_logo_type(data):
    """نوع الصورة من أول بايتات الملف، أو None إن لم تكن PNG أو JPEG أو GIF أو WebP."""
    for signature, content_type in LOGO_SIGNATURES:
        if data.startswith(signature):
            return content_type
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None


class CompanySettings(models.Model):
    """بيانات الشركة في رأس الفواتير المطبوعة (A4 والإيصال 80mm): سجل واحد فقط، يُعدَّل من اللوحة.
    H4 في تقرير الفحص: كانت قيمًا مؤقتة مكتوبة في config/settings.py.

    الشعار يُحفظ في قاعدة البيانات نفسها (لا ملفًا على القرص): يدخل في النسخة الاحتياطية تلقائيًا، ولا يحتاج
    إعداد خدمة ملفات مع waitress، ويُطبع داخل iframe الإيصال بلا طلب إضافي (data URI)."""
    SINGLETON_PK = 1

    name = models.CharField('اسم الشركة', max_length=150)
    phone = models.CharField('الهاتف', max_length=100, blank=True)
    address = models.CharField('العنوان', max_length=255, blank=True)
    tax_number = models.CharField('الرقم الضريبي', max_length=50, blank=True)
    invoice_footer = models.TextField('نص أسفل الفاتورة', blank=True, default='شكرًا لتعاملكم معنا',
                                      help_text='يظهر أسفل الفاتورة A4 والإيصال، مثل شروط الإرجاع أو عبارة شكر.')
    logo = models.BinaryField('الشعار', null=True, blank=True, editable=False)
    logo_type = models.CharField('نوع الشعار', max_length=20, blank=True, editable=False)
    logo_name = models.CharField('ملف الشعار', max_length=255, blank=True, editable=False)
    updated_at = models.DateTimeField('آخر تعديل', auto_now=True)

    class Meta:
        verbose_name = 'بيانات الشركة'
        verbose_name_plural = 'بيانات الشركة'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.pk = self.SINGLETON_PK   # سجل واحد دائمًا
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        """السجل الوحيد؛ يُنشأ أول مرة باسم settings.COMPANY_DEFAULT_NAME."""
        obj, _ = cls.objects.get_or_create(pk=cls.SINGLETON_PK, defaults={'name': settings.COMPANY_DEFAULT_NAME})
        return obj

    @property
    def logo_data_uri(self):
        """الشعار كـ data:image/...;base64 للقوالب، أو '' بلا شعار. النوع من detect_logo_type فقط."""
        if not self.logo or self.logo_type not in {t for _, t in LOGO_SIGNATURES} | {'image/webp'}:
            return ''
        return f'data:{self.logo_type};base64,{base64.b64encode(bytes(self.logo)).decode("ascii")}'


class LoginLock(AccessAttempt):
    """محاولات الدخول الخاطئة (جدول django-axes نفسه، بلا جدول جديد) باسم وصلاحيات عربية للوحة:
    "الحسابات المقفولة". حذف السجل = فك القفل. الصلاحيات core.view_loginlock و core.delete_loginlock للمدير
    (core/roles.py). H7 في تقرير الفحص."""

    class Meta:
        proxy = True
        verbose_name = 'حساب مقفول'
        verbose_name_plural = 'الحسابات المقفولة'

    def __str__(self):
        return f'{self.username or "-"} من {self.ip_address or "-"}'

    @property
    def locked_until(self):
        """وقت انتهاء القفل إن كان الحساب مقفولًا الآن، وإلا None."""
        if self.failures_since_start < settings.AXES_FAILURE_LIMIT:
            return None
        until = self.attempt_time + settings.AXES_COOLOFF_TIME
        return until if until > timezone.now() else None
