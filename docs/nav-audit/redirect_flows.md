# وجهات التحويل بعد العمليات

مولّدة آليًا من `NavFlowTests.test_redirect_flows` على قاعدة الاختبار (تغيّر بياناتها عمدًا).

| العملية | الحالة | الوجهة | المتوقَّع منطقيًا | ملاحظة |
|---|---|---|---|---|
| حفظ فاتورة من شاشة البيع (كاشير) | 302 | `/dashboard/sales/9/` | صفحة الفاتورة /dashboard/sales/<pk>/ |  |
| ↳ روابط صفحة الفاتورة بعد الحفظ | 200 | `` |  | الانتقال إلى المحتوى الرئيسي → #content-start؛ عبر المحيط للأخشاب → /dashboard/؛ شاشة البيع → /dashboard/sales/new/؛ غيّر كلمة المرور → /dashboard/password_change/؛ الرئيسية → /dashboard/؛ المبيعات والحسابات → /dashboard/sales/؛ فواتير البيع → /dashboard/sales/sale/؛ البيانات الأساسية → /dashboard/catalog/؛ أضف → /dashboard/catalog/customer/add/؛ المبيعات والحسابات → /dashboard/sales/؛ فواتير البيع → /dashboard/sales/sale/؛ طباعة A4 → /dashboard/sales/9/print/a4/؛ طباعة إيصال → /dashboard/sales/9/print/receipt/؛ فاتورة جديدة (فرع القويسمة) → /dashboard/sales/new/?branch=3؛ التفاصيل والسجل → /dashboard/sales/sale/9/change/ |
| تأكيد إلغاء فاتورة (superuser) | 302 | `/dashboard/sales/sale/5/change/` | صفحة الفاتورة في الأدمن |  |
| حفظ دفعة جديدة من الأدمن (زر "حفظ") | 302 | `/dashboard/sales/payment/5/change/` | ؟ | PaymentAdmin لا يغيّر response_add، فيطبّق Django الافتراضي |
| حفظ تعديل دفعة (زر "حفظ") | 403 | `` | ؟ |  |
| حفظ فاتورة جديدة من الأدمن (زر "حفظ") | 403 | `` | DocumentAdmin.response_add: صفحة الفاتورة |  |
| زائر يفتح شاشة البيع | 302 | `/dashboard/login/?next=/dashboard/sales/new/` | صفحة الدخول مع ?next= |  |
| دخول كاشير مع next=/dashboard/sales/new/ | 302 | `/dashboard/sales/new/` | /dashboard/sales/new/ |  |
| دخول كاشير بلا next | 302 | `/dashboard/sales/new/` | ؟ (الكاشير عمله في شاشة البيع) |  |
| دخول أمين مخزن بلا next | 302 | `/dashboard/` | ؟ |  |
| دخول مع next خارجي | 302 | `/dashboard/sales/new/` | يُتجاهل next |  |
| خروج من شاشة البيع (زر "خروج" في sales/base.html) | 200 | `` | ؟ | العنوان: تم الخروج \| عبر المحيط للأخشاب — الروابط: الانتقال إلى المحتوى الرئيسي → #content-start؛ عبر المحيط للأخشاب → /dashboard/؛ الرئيسية → /dashboard/؛ ادخل مجدداً → /dashboard/ |
| رقم الفاتورة في القائمة (كاشير) | 200 | `/dashboard/sales/sale/9/change/` | عرض الفاتورة | h1: عرض فاتورة بيع — زر حفظ: لا |
| رقم الفاتورة في القائمة (مدير) | 200 | `/dashboard/sales/sale/9/change/` | عرض الفاتورة | h1: عرض فاتورة بيع — زر حفظ: لا |
| روابط رأس الأدمن | 200 | `` |  | شاشة البيع → /dashboard/sales/new/؛ الكميات المتوفرة → /dashboard/inventory/stock/؛ غيّر كلمة المرور → /dashboard/password_change/؛ [form POST] تسجيل الخروج → /dashboard/logout/ |
| "عرض الموقع" → / | 302 | `/dashboard/` | صفحة موجودة |  |
