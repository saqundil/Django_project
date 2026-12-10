# دليل التشغيل: التنصيب واليوم الأول

قائمة مرتبة لما يُعمل مرة واحدة قبل أن يبدأ الموظفون. التفاصيل الكاملة لكل أمر في `README.md`.
علّم كل خطوة عند انتهائها. لا تنتقل للخطوة التالية إن فشلت السابقة.

- جهاز تشغيل **جديد** لم يُنصَّب عليه النظام: ابدأ من القسم 1.
- جهاز عليه النظام وتريد **تحديثه** لنسخة أحدث: القسم 2.
- ثم الأقسام 3 إلى 8 مرة واحدة قبل أول يوم عمل.

الأوامر في PowerShell. المسارات تفترض أن المشروع في `C:\Django_projects\ocean_wood`.

---

## 1. التنصيب على جهاز تشغيل جديد

### 1.1 البرامج
- **Python 3.15** من python.org. فعّل "Add python.exe to PATH" أثناء التثبيت.
- **PostgreSQL 16 أو أحدث** من postgresql.org. احفظ كلمة مرور المستخدم `postgres` التي تختارها.
- يُفضَّل أن يكون للجهاز **عنوان IP ثابت** في الشبكة (من إعدادات الراوتر)، حتى لا يتغير عنوان النظام على أجهزة الفروع.

### 1.2 قاعدة البيانات
افتح "SQL Shell (psql)" من قائمة ابدأ، وادخل بالمستخدم `postgres`، ثم (بكلمة مرور قوية: 12 حرفًا على الأقل):
```sql
CREATE USER ocean_wood WITH PASSWORD 'كلمة-مرور-قوية';
CREATE DATABASE ocean_wood OWNER ocean_wood;
```

### 1.3 ملفات النظام والمكتبات
ضع مجلد المشروع في `C:\Django_projects\ocean_wood`، ثم:
```powershell
cd C:\Django_projects\ocean_wood
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```
(`requirements.txt` وحده، لا `requirements-dev.txt`: أدوات الاختبار لا تلزم جهاز التشغيل.)

### 1.4 ملف الإعدادات `.env` (إعدادات الإنتاج)
انسخ `.env.example` باسم `.env` في نفس المجلد، واملأه:

| المتغير | القيمة على جهاز التشغيل |
|---|---|
| `DB_PASSWORD` | كلمة مرور `ocean_wood` من الخطوة 1.2 |
| `SECRET_KEY` | مفتاح جديد لهذا الجهاز (الأمر تحت الجدول) |
| `DEBUG` | **`0`** دائمًا |
| `ALLOWED_HOSTS` | عنوان الجهاز واسمه، مثل `192.168.1.10,ocean-server,localhost,127.0.0.1` (العنوان من `ipconfig`، سطر IPv4) |
| `USE_HTTPS` | `0` (الشبكة المحلية عبر http) |
| `PORT` | `8080`، إلا إن كان مشغولًا (الفحص تحت الجدول) |

```powershell
# مفتاح سري جديد: الصق الناتج بعد SECRET_KEY= كما هو
venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
# هل المنفذ 8080 مشغول ببرنامج آخر؟ لا شيء يظهر = متاح. إن ظهر سطر فاختر منفذًا آخر مثل 8081
Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue
```
ملف `.env` فيه أسرار: لا ترسله لأحد، ولا تضعه في git.

### 1.5 ملف كلمة المرور للنسخ الاحتياطي `pgpass.conf`
بحساب Windows الذي ستعمل به مهمة النسخ:
1. أنشئ المجلد `%APPDATA%\postgresql`.
2. فيه ملف نصي اسمه `pgpass.conf` (ليس `.txt`) بسطر واحد:
   `localhost:5432:ocean_wood:ocean_wood:كلمة-مرور-ocean_wood`
3. تحقّق: `Test-Path "$env:APPDATA\postgresql\pgpass.conf"` يعطي `True`.

### 1.6 الجداول والمدير والأدوار والفحص
```powershell
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py createsuperuser
venv\Scripts\python.exe manage.py setup_roles
venv\Scripts\python.exe manage.py collectstatic --noinput
venv\Scripts\python.exe manage.py check --deploy
```
آخر أمر يجب أن ينتهي بـ `System check identified no issues`. إن ظهر أي تحذير أو خطأ فأصلح `.env` قبل المتابعة
(الأشهر: `DEBUG` ليس `0`، أو `ALLOWED_HOSTS` فارغ، أو `SECRET_KEY` قصير).

### 1.7 تجربة يدوية للخادم
```powershell
venv\Scripts\python.exe manage.py serve
```
يجب أن ترى `الخادم يعمل على http://0.0.0.0:8080/` (بمنفذك). افتح `http://127.0.0.1:8080/` على نفس الجهاز وادخل بالمدير
(الاسم يجب أن يكون في `ALLOWED_HOSTS`، وإلا تظهر "Bad Request (400)").
إن ظهرت "تعذّر تشغيل الخادم على المنفذ" فالمنفذ مشغول: غيّر `PORT` في `.env` وأعد الأمر.
أوقفه بـ **Ctrl+C** قبل الخطوة التالية.

### 1.8 جدار الحماية (PowerShell كمسؤول، مرة واحدة)
بنفس رقم `PORT`:
```powershell
New-NetFirewallRule -DisplayName "Ocean Wood 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow -Profile Private,Domain
```
ثم من جهاز فرع: `http://192.168.1.10:8080/` (بعنوان الخادم ومنفذه) بعد الخطوة 1.9.

### 1.9 المهمة المجدولة للخادم (تشغيل تلقائي مع الجهاز)
PowerShell كمسؤول. غيّر `اسم-المستخدم` لحساب Windows الذي يعمل عليه النظام:
```powershell
$action = New-ScheduledTaskAction -Execute 'C:\Django_projects\ocean_wood\venv\Scripts\python.exe' `
  -Argument 'manage.py serve' -WorkingDirectory 'C:\Django_projects\ocean_wood'
$trigger = New-ScheduledTaskTrigger -AtStartup
$settings = New-ScheduledTaskSettingsSet -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0
Register-ScheduledTask -TaskName 'OceanWood Server' -Action $action -Trigger $trigger -Settings $settings `
  -User 'اسم-المستخدم' -RunLevel Limited
Start-ScheduledTask -TaskName 'OceanWood Server'
```
يطلب كلمة مرور الحساب. تحقّق: `(Get-ScheduledTask -TaskName 'OceanWood Server').State` يعطي `Running`، والنظام يفتح من جهاز فرع.
المنفذ يُقرأ من `.env` عند كل تشغيل: لتغييره غيّر `PORT` ثم `Stop-ScheduledTask` و`Start-ScheduledTask`.

### 1.10 المهمة المجدولة للنسخ الاحتياطي
بنفس الحساب الذي أنشأ `pgpass.conf`. مجلد النسخ يُفضَّل على قرص غير قرص النظام:
```powershell
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument '-NoProfile -ExecutionPolicy Bypass -File C:\Django_projects\ocean_wood\scripts\backup.ps1 -BackupDir D:\ocean_wood_backups'
$trigger = New-ScheduledTaskTrigger -Daily -At 2:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable
Register-ScheduledTask -TaskName 'OceanWood Backup' -Action $action -Trigger $trigger -Settings $settings
Start-ScheduledTask -TaskName 'OceanWood Backup'
```
تحقّق بعد دقيقة: ملف `.dump` جديد في `D:\ocean_wood_backups`، و"Last Run Result" للمهمة في Task Scheduler يساوي `0x0`.

انتقل إلى القسم 3.

---

## 2. تحديث جهاز عليه النظام

1. **ملف كلمة المرور موجود:** `Test-Path "$env:APPDATA\postgresql\pgpass.conf"` يعطي `True` (وإلا الخطوة 1.5).
2. **نسخة احتياطية أولًا** (والنظام ما زال يعمل):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\backup.ps1 -BackupDir D:\ocean_wood_backups
   ```
   يجب أن ترى `نجح النسخ` وملف `ocean_wood_<التاريخ>_<الوقت>.dump` جديدًا. اكتب اسمه.
3. **أوقف النظام:** `Stop-ScheduledTask -TaskName 'OceanWood Server'`
4. ضع ملفات النسخة الجديدة. **لا تستبدل** ملف `.env` ولا مجلدات `logs` و`staticfiles` و`backups`.
   إن كان `.env` بلا سطر `PORT` فالمنفذ 8080. وإن كانت مهمة الخادم القديمة تشغّل `waitress-serve.exe ... :8000`
   فاحذفها (`Unregister-ScheduledTask -TaskName 'OceanWood Server'`) وأنشئها من جديد كما في 1.9، وعدّل قاعدة جدار الحماية
   للمنفذ الجديد (1.8). أو اكتب `PORT=8000` في `.env` لتبقى الروابط القديمة كما هي.
5. نفّذ بالترتيب، وتوقف عند أول خطأ:
   ```powershell
   venv\Scripts\python.exe -m pip install -r requirements.txt
   venv\Scripts\python.exe manage.py migrate
   venv\Scripts\python.exe manage.py setup_roles
   venv\Scripts\python.exe manage.py collectstatic --noinput
   venv\Scripts\python.exe manage.py check --deploy
   ```
   - لا تستعمل `setup_roles --reset` إلا إن قصدت إزالة صلاحيات أضفتها يدويًا.
   - `check --deploy` يجب أن ينتهي بـ `System check identified no issues`.
6. **شغّل النظام:** `Start-ScheduledTask -TaskName 'OceanWood Server'`، وافتح العنوان من جهاز آخر وادخل،
   وافتح فاتورة قديمة واطبعها.

إن فشل أي أمر: لا تعدّل القاعدة يدويًا. احتفظ بنص الخطأ، واستعد النسخة إن لزم (القسم 7 ب).

---

## 3. المدير ومجموعته

1. ادخل بحساب المدير العام (superuser).
2. **الإعدادات والنظام ← المستخدمون ←** اختر المدير:
   - **حالة الموظف** مفعّلة.
   - **المجموعات:** أضف **مدير**. احفظ.
3. لكل موظف آخر: حالة الموظف مفعّلة، ومجموعته (**بائع** أو **محاسب**)، و**فرعه**.
4. أعد تشغيل `setup_roles`: إن ذكر في آخره مستخدمين بلا "حالة الموظف" ففعّلها لهم (بدونها لا يدخلون اللوحة).

جرّب الدخول بحساب بائع على جهاز البيع: يجب أن يرى شاشة البيع، ولا يرى "الإلغاء" ولا "مرتجع".

## 4. بيانات الشركة

**الإعدادات والنظام ← بيانات الشركة:** الاسم، والشعار، والهاتف، والعنوان، والرقم الضريبي، ونص أسفل الفاتورة.
تظهر في الفاتورة A4 والإيصال 80mm. افتح أي فاتورة واضغط "طباعة A4" للتأكد من شكلها.

## 5. الرصيد الافتتاحي لكل فرع

قبل أول فاتورة. البيع يُرفض إن كان رصيد الصنف في الفرع أقل من الكمية (للبائع)، فبدون رصيد افتتاحي لا يبيع البائع شيئًا.

لكل فرع (والمستودع):
1. عُدّ البضاعة الموجودة فعلًا.
2. **المخزون ← الجرد والرصيد الافتتاحي ← إضافة**.
3. **النوع: رصيد افتتاحي**، و**الفرع**، و**التاريخ** (يوم البدء أو قبله).
4. سطر لكل صنف: **الكمية الموجودة فعلًا**. احفظ.
5. راجع **المخزون ← الكميات المتوفرة** لهذا الفرع.

ملاحظات:
- السند المحفوظ لا يُعدَّل. الخطأ يُصحَّح بإلغاء السند ثم سند جديد، أو لاحقًا بسند "تسوية جرد".
- **ديون الزبائن القديمة:** في صفحة كل زبون حقل **الرصيد الافتتاحي** (المبلغ الذي عليه قبل بدء النظام).

## 6. تجربة الطابعة الحرارية (80mm)

مرة واحدة على كل جهاز بيع:
1. ثبّت تعريف الطابعة من الشركة المصنعة، واختر في خصائصها ورق **80mm** (أو 80 × 297 / Receipt).
2. أنشئ فاتورة تجربة صغيرة، واضغط **"حفظ وطباعة إيصال"** (Shift+F9).
3. في نافذة الطباعة في المتصفح:
   - **الطابعة:** الحرارية.
   - **الهوامش:** بلا (None).
   - **المقياس:** افتراضي (100%).
   - **الرؤوس والتذييلات (Headers and footers):** غير محددة، حتى لا يُطبع العنوان والتاريخ أعلى الإيصال.
   - اضغط طباعة. المتصفح يحفظ هذه الاختيارات للمرات القادمة.
4. تأكد أن الإيصال لا يُقص من الجانبين، وأن الأرقام والأسماء العربية واضحة.
5. ألغِ فاتورة التجربة (من حساب المدير، بسبب "تجربة طباعة")، حتى لا تؤثر على المخزون والمبيعات.

إن قُصّ الإيصال: جرّب في خصائص الطابعة عرض 72mm أو "Fit to page width"، ثم اطبع مرة ثانية.
سجّل ما حدث (صورة للإيصال تكفي): هو أساس إصلاحات الطباعة في المرحلة القادمة.

## 7. تجربة استعادة نسخة احتياطية

النسخة التي لم تُجرَّب استعادتها قد لا تنفع وقت الحاجة. جرّبها اليوم الأول، ثم شهريًا.

### أ) تجربة آمنة (لا تمس القاعدة الحقيقية)
```powershell
$bin  = 'C:\Program Files\PostgreSQL\17\bin'      # رقم الإصدار حسب جهازك
$dump = 'D:\ocean_wood_backups\ocean_wood_2026-12-10_0900.dump'   # اسم نسختك من القسم 1.10 أو 2
& "$bin\createdb.exe" -U postgres -O ocean_wood ocean_wood_test
& "$bin\pg_restore.exe" -U postgres --no-owner --role=ocean_wood -d ocean_wood_test $dump
& "$bin\psql.exe" -U postgres -d ocean_wood_test -c "select count(*) from sales_sale"
& "$bin\psql.exe" -U postgres -d ocean_wood        -c "select count(*) from sales_sale"
& "$bin\dropdb.exe" -U postgres ocean_wood_test
```
الرقمان (التجربة والحقيقية) يجب أن يتساويا إن لم تُدخَل فواتير بعد النسخة. الأمر الأخير يحذف **قاعدة التجربة فقط**
(`ocean_wood_test`)؛ تأكد من الاسم قبل تشغيله.

### ب) استعادة فعلية
فقط بعد عطل أو تلف. الخطوات في `README.md` ← "الاستعادة من نسخة احتياطية ← ب". ما أُدخل بعد وقت النسخة يضيع.

## 8. بعد الانتهاء

- [ ] `check --deploy` بلا ملاحظات، و`DEBUG=0` في `.env`.
- [ ] مهمة الخادم `OceanWood Server` تعمل، والنظام يفتح من كل فرع على `http://عنوان-الخادم:PORT/`.
- [ ] مهمة النسخ اليومي `OceanWood Backup` مجدولة، وآخر نتيجة لها `0x0`.
- [ ] مجلد النسخ يُنسخ أسبوعيًا خارج الجهاز.
- [ ] كل بائع جرّب: فاتورة كاش، وفاتورة على الحساب، ودفعة، وطباعة إيصال (`docs/SELLER_GUIDE.md`).
- [ ] المدير يعرف: فك قفل حساب (الإعدادات والنظام ← الحسابات المقفولة)، وإلغاء فاتورة، والمرتجع.
