# عبر المحيط للأخشاب: نظام المخزون وحسابات الزبائن

نظام ويب (Django + PostgreSQL) يعمل على جهاز خادم واحد في الشركة، وتفتحه أجهزة الفروع من المتصفح عبر الشبكة المحلية.

- [التثبيت أول مرة](#التثبيت-أول-مرة)
- [التشغيل اليومي (waitress)](#التشغيل-اليومي-waitress)
- [النسخ الاحتياطي](#النسخ-الاحتياطي)
- [الاستعادة من نسخة احتياطية](#الاستعادة-من-نسخة-احتياطية)
- [تحديث النظام](#تحديث-النظام)
- [السجلات (logs)](#السجلات-logs)
- [إعدادات .env](#إعدادات-env)
- [جهاز المبرمج](#جهاز-المبرمج)

المسارات أدناه تفترض أن المشروع في `C:\Django_projects\ocean_wood`. غيّرها إن كان في مكان آخر.
الأوامر تُكتب في PowerShell من داخل مجلد المشروع، إلا إن ذُكر غير ذلك.

---

## التثبيت أول مرة

### 1. البرامج المطلوبة
- **Python 3.15** من python.org (فعّل خيار "Add python.exe to PATH" أثناء التثبيت).
- **PostgreSQL** (الإصدار 16 أو أحدث). احفظ كلمة مرور المستخدم `postgres` التي تختارها أثناء التثبيت.

### 2. قاعدة البيانات
افتح "SQL Shell (psql)" من قائمة ابدأ، وادخل بالمستخدم `postgres`، ثم:
```sql
CREATE USER ocean_wood WITH PASSWORD 'اختر-كلمة-مرور-قوية';
CREATE DATABASE ocean_wood OWNER ocean_wood;
```

### 3. ملفات النظام والمكتبات
```powershell
cd C:\Django_projects\ocean_wood
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. ملف الإعدادات `.env`
انسخ `.env.example` باسم `.env` في نفس المجلد، ثم املأه:
- `DB_PASSWORD`: كلمة مرور المستخدم `ocean_wood` من الخطوة 2.
- `SECRET_KEY`: مفتاح جديد لهذا التثبيت. ولّده بالأمر التالي والصق الناتج كما هو:
  ```powershell
  venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
  ```
- `DEBUG=0` دائمًا على جهاز التشغيل.
- `ALLOWED_HOSTS`: عنوان الخادم في الشبكة واسمه، مثل `192.168.1.10,ocean-server,localhost`.
  تعرف العنوان بالأمر `ipconfig` (سطر IPv4 Address).
- `USE_HTTPS=0` ما دام النظام يعمل عبر http على الشبكة المحلية.
- `PORT`: منفذ الخادم، الافتراضي `8080`. الأجهزة تفتح النظام على `http://عنوان-الخادم:PORT/`.
  غيّره إن كان برنامج آخر على الجهاز يستعمل المنفذ نفسه. للفحص: `Get-NetTCPConnection -LocalPort 8080 -State Listen`
  (إن ظهر سطر فالمنفذ مشغول).

ملف `.env` فيه أسرار: لا تُرسله لأحد، ولا تضعه في git.

### 5. إنشاء الجداول وأول مستخدم مدير
```powershell
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py createsuperuser
venv\Scripts\python.exe manage.py setup_roles
venv\Scripts\python.exe manage.py collectstatic --noinput
venv\Scripts\python.exe manage.py check --deploy
```
الأمر الأخير يجب أن ينتهي بـ `System check identified no issues`.

ثم من اللوحة: **الإعدادات والنظام ← بيانات الشركة** (الاسم والشعار والهاتف والعنوان والرقم الضريبي ونص أسفل
الفاتورة). تظهر في الفاتورة A4 والإيصال.

### 6. الأدوار والموظفون
`setup_roles` ينشئ ثلاث مجموعات (الصلاحيات بالتفصيل في `core/roles.py`):

| المجموعة | ما يستطيع |
|---|---|
| مدير | كل المبيعات والأصناف والمخزون، والإلغاء، ومرتجعات المبيعات، والفاتورة بتاريخ قديم بلا حد، والبيع بأكثر من رصيد الفرع (مع تحذير)، وأرقام كل الفروع، وبيانات الشركة، وسجل التعديلات |
| محاسب | يرى الفواتير والمرتجعات والمخزون في كل الفروع، ويسجّل الدفعات ويلغيها، ويدير العملاء. لا يبيع ولا يلغي فاتورة ولا يغيّر الأسعار |
| بائع | شاشة البيع (بحدود رصيد الفرع)، وقبض الدفعات، وإضافة عميل. التاريخ حتى 3 أيام للخلف، ولا إلغاء ولا مرتجع |

لكل موظف: أنشئه من **المستخدمون**، وفعّل **حالة الموظف**، واختر مجموعته، وأسند له فرعه.
الأمر آمن للتكرار ولا يحذف صلاحية أضفتها يدويًا؛ `setup_roles --reset` يعيد كل مجموعة لصلاحيات دورها تمامًا.
إدارة المستخدمين للمدير العام (superuser) وحده.

---

## التشغيل اليومي (waitress)

لا تستخدم `runserver` على جهاز التشغيل: هو للتطوير فقط. الخادم هو waitress، ويشغّله الأمر `serve`
على المنفذ `PORT` من ملف `.env` (الافتراضي 8080):
```powershell
cd C:\Django_projects\ocean_wood
venv\Scripts\python.exe manage.py serve
```
ثم من أي جهاز في الشبكة: `http://192.168.1.10:8080/` (بعنوان الخادم، وبالمنفذ الذي في `PORT`).
إن ظهرت رسالة "تعذّر تشغيل الخادم على المنفذ" فبرنامج آخر يستعمل المنفذ: غيّر `PORT` في `.env`، وافتح المنفذ
الجديد في جدار الحماية.

### السماح بالمنفذ في جدار الحماية (مرة واحدة، PowerShell كمسؤول)
بنفس رقم `PORT` في `.env`:
```powershell
New-NetFirewallRule -DisplayName "Ocean Wood 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow -Profile Private,Domain
```

### التشغيل التلقائي عند تشغيل الجهاز (Task Scheduler)
PowerShell كمسؤول (غيّر `اسم-المستخدم` لحساب Windows الذي يعمل عليه النظام):
```powershell
$action = New-ScheduledTaskAction -Execute 'C:\Django_projects\ocean_wood\venv\Scripts\python.exe' `
  -Argument 'manage.py serve' -WorkingDirectory 'C:\Django_projects\ocean_wood'
$trigger = New-ScheduledTaskTrigger -AtStartup
$settings = New-ScheduledTaskSettingsSet -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0
Register-ScheduledTask -TaskName 'OceanWood Server' -Action $action -Trigger $trigger -Settings $settings `
  -User 'اسم-المستخدم' -RunLevel Limited
```
سيطلب كلمة مرور الحساب. المنفذ يُقرأ من `.env` عند كل تشغيل، فتغييره لا يحتاج تعديل المهمة: غيّر `PORT`، ثم أوقف
المهمة وشغّلها. للإيقاف أو التشغيل اليدوي: `Stop-ScheduledTask -TaskName 'OceanWood Server'` و `Start-ScheduledTask -TaskName 'OceanWood Server'`.

---

## النسخ الاحتياطي

السكربت `scripts\backup.ps1` يأخذ نسخة كاملة من القاعدة بـ `pg_dump`، ويتأكد أنها سليمة، ويحذف النسخ الأقدم من 30 يومًا.
الملفات بأسماء مثل `ocean_wood_2026-12-08_0200.dump`، وكل تشغيل يُسجَّل في `backup.log` بجانبها.

### 1. ملف كلمة المرور `pgpass.conf` (مرة واحدة)
السكربت لا يحتوي كلمة المرور، ولا يقرؤها من `.env`. يأخذها `pg_dump` من هذا الملف:
1. أنشئ المجلد `%APPDATA%\postgresql` (اكتب `%APPDATA%` في شريط عنوان مستكشف الملفات، ثم أنشئ مجلدًا باسم `postgresql`).
2. أنشئ فيه ملفًا نصيًا باسم `pgpass.conf` (تأكد أن الامتداد ليس `.txt`)، وفيه سطر واحد:
   ```
   localhost:5432:ocean_wood:ocean_wood:كلمة-مرور-ocean_wood
   ```
   الصيغة: `الخادم:المنفذ:القاعدة:المستخدم:كلمة المرور`.

الملف داخل مجلد حساب Windows الحالي، فلا يقرؤه مستخدمو الجهاز الآخرون.
**مهم:** شغّل مهمة النسخ بنفس حساب Windows الذي أنشأت له الملف. إن شغّلتها بحساب آخر فمرّر مكان الملف بالمعامل `-PgPassFile`.

### 2. تجربة يدوية
اختر مجلد النسخ، ويفضَّل أن يكون على قرص آخر غير قرص النظام:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Django_projects\ocean_wood\scripts\backup.ps1 -BackupDir D:\ocean_wood_backups
```
يجب أن ترى `نجح النسخ` وملف `.dump` جديدًا في المجلد.

السكربت يجد `pg_dump` تلقائيًا في `C:\Program Files\PostgreSQL\<الإصدار>\bin`. إن لم يجده فمرّر `-PgBin "C:\Program Files\PostgreSQL\17\bin"`.

### 3. الجدولة اليومية (Task Scheduler)
PowerShell بنفس الحساب الذي أنشأ `pgpass.conf`:
```powershell
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
  -Argument '-NoProfile -ExecutionPolicy Bypass -File C:\Django_projects\ocean_wood\scripts\backup.ps1 -BackupDir D:\ocean_wood_backups'
$trigger = New-ScheduledTaskTrigger -Daily -At 2:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable
Register-ScheduledTask -TaskName 'OceanWood Backup' -Action $action -Trigger $trigger -Settings $settings
```
- `-StartWhenAvailable`: إن كان الجهاز مطفأ الساعة 2 فجرًا، تعمل المهمة عند تشغيله.
- للتأكد من نجاح آخر نسخة: افتح Task Scheduler وانظر "Last Run Result" للمهمة `OceanWood Backup`. القيمة `0x0` تعني نجاحًا، و`0x1` فشلًا (السبب في `backup.log`).
- أو بالواجهة: Task Scheduler ← Create Basic Task ← Daily ← Start a program: `powershell.exe`، والمعاملات نفسها أعلاه.

### 4. نسخة خارج الجهاز
النسخ على نفس الجهاز لا تحمي من سرقته أو احتراقه أو تلف أقراصه. انسخ مجلد النسخ أسبوعيًا على الأقل إلى قرص خارجي، أو إلى مجلد سحابي (OneDrive أو Google Drive)، أو إلى جهاز آخر.

---

## الاستعادة من نسخة احتياطية

### أ) تجربة الاستعادة دون المسّ بالقاعدة الحقيقية (يُنصح بها شهريًا)
```powershell
$bin = 'C:\Program Files\PostgreSQL\17\bin'
& "$bin\createdb.exe" -U postgres -O ocean_wood ocean_wood_test
& "$bin\pg_restore.exe" -U postgres --no-owner --role=ocean_wood -d ocean_wood_test D:\ocean_wood_backups\ocean_wood_2026-12-08_0200.dump
& "$bin\psql.exe" -U postgres -d ocean_wood_test -c "select count(*) from sales_sale"
& "$bin\dropdb.exe" -U postgres ocean_wood_test
```
إن ظهر عدد الفواتير فالنسخة صالحة. الأمر الأخير يحذف قاعدة التجربة.

### ب) استعادة فعلية (بعد عطل أو تلف)
هذه الخطوات تستبدل القاعدة الحالية كلها بمحتوى النسخة. ما أُدخل بعد وقت النسخة يضيع.
1. أوقف النظام: `Stop-ScheduledTask -TaskName 'OceanWood Server'`.
2. إن كانت القاعدة الحالية ما زالت تعمل، خذ منها نسخة أولًا (احتياطًا):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File C:\Django_projects\ocean_wood\scripts\backup.ps1 -BackupDir D:\ocean_wood_backups\before_restore
   ```
3. احذف القاعدة وأنشئها فارغة، ثم استعد النسخة (يسأل عن كلمة مرور `postgres`):
   ```powershell
   $bin = 'C:\Program Files\PostgreSQL\17\bin'
   & "$bin\dropdb.exe" -U postgres ocean_wood
   & "$bin\createdb.exe" -U postgres -O ocean_wood ocean_wood
   & "$bin\pg_restore.exe" -U postgres --no-owner --role=ocean_wood -d ocean_wood D:\ocean_wood_backups\ocean_wood_2026-12-08_0200.dump
   ```
4. شغّل النظام: `Start-ScheduledTask -TaskName 'OceanWood Server'`، وافتح قائمة الفواتير وتأكد من آخر فاتورة.

---

## تحديث النظام

1. خذ نسخة احتياطية يدويًا (قسم النسخ الاحتياطي، الخطوة 2) وتأكد أنها نجحت.
2. أوقف النظام: `Stop-ScheduledTask -TaskName 'OceanWood Server'`.
3. ضع ملفات النسخة الجديدة مكان القديمة (`git pull` أو نسخ الملفات). لا تستبدل ملف `.env` ولا مجلدات `logs` و`staticfiles` و`backups`.
   إن كانت مهمة الخادم القديمة تشغّل `waitress-serve.exe` بمنفذ مكتوب فيها، فأعد إنشاءها بـ `manage.py serve`
   (قسم التشغيل اليومي)، واكتب المنفذ في `PORT` (`docs/GO_LIVE.md` القسم 2).
4. ثم:
   ```powershell
   venv\Scripts\python.exe -m pip install -r requirements.txt
   venv\Scripts\python.exe manage.py migrate
   venv\Scripts\python.exe manage.py setup_roles
   venv\Scripts\python.exe manage.py collectstatic --noinput
   venv\Scripts\python.exe manage.py check --deploy
   ```
   إن رفض `migrate` التحديث برسالة عربية تذكر أرقام فواتير، فاتبع ما تقوله الرسالة: القاعدة لم تتغير.
5. شغّل النظام: `Start-ScheduledTask -TaskName 'OceanWood Server'`.

---

## قفل الدخول بعد محاولات خاطئة

5 كلمات مرور خاطئة لنفس اسم المستخدم من نفس الجهاز توقف الدخول بهذا الاسم من هذا الجهاز **30 دقيقة**،
وتظهر للموظف رسالة "الدخول موقوف مؤقتًا". الأجهزة الأخرى والموظفون الآخرون لا يتأثرون.

- **فك القفل من اللوحة (المدير):** الإعدادات والنظام ← **الحسابات المقفولة** ← حدّد السطر ← "فك القفل عن
  الحسابات المحددة" ← تنفيذ. العملية تُسجَّل في سجل التعديلات.
- **إن قُفل حساب المدير نفسه:** انتظر 30 دقيقة، أو على جهاز الخادم:
  ```powershell
  venv\Scripts\python.exe manage.py axes_reset_username اسم-المستخدم
  ```

---

## السجلات (logs)

`logs\ocean_wood.log` في مجلد المشروع. يتغير الملف كل منتصف ليل، وتبقى ملفات آخر 60 يومًا بأسماء مثل `ocean_wood.log.2026-12-07`.
فيه كل خطأ 500 بتفاصيله الكاملة (أرسله للمبرمج عند أي عطل)، وتحذيرات الأمان، ورسائل الخادم.
لتغيير المكان: `LOG_DIR=D:\ocean_wood_logs` في `.env`.

---

## إعدادات .env

| المتغير | الإنتاج | الشرح |
|---|---|---|
| `DB_NAME` `DB_USER` `DB_PASSWORD` `DB_HOST` `DB_PORT` | حسب التثبيت | اتصال PostgreSQL |
| `SECRET_KEY` | إلزامي | مفتاح التوقيع. جديد لكل تثبيت، ولا يتغير بعد ذلك (تغييره يُخرج كل المستخدمين) |
| `DEBUG` | `0` | `1` يعرض تفاصيل الأخطاء للمستخدمين: لجهاز المبرمج فقط |
| `ALLOWED_HOSTS` | عنوان الخادم واسمه | مفصولة بفواصل. أي اسم آخر يُرفض |
| `USE_HTTPS` | `0` | `1` فقط بعد تركيب شهادة HTTPS، وإلا لا يستطيع أحد الدخول |
| `PORT` | `8080` (الافتراضي) | منفذ الخادم (`manage.py serve`). غيّره إن كان المنفذ مشغولًا ببرنامج آخر، وافتحه في جدار الحماية |
| `LOG_DIR` | اختياري | مكان السجلات (الافتراضي `logs` في المشروع) |

إعدادات البيع في `config/settings.py`:
- `SALES_BACKDATE_DAYS = 3`: البائع يدخل فاتورة بتاريخ اليوم أو حتى 3 أيام سابقة.
  من يملك صلاحية "يمكنه إدخال فاتورة بتاريخ قديم بلا حد" (`sales.backdate_sale`) لا حد له. التاريخ في المستقبل ممنوع على الجميع.

---

## جهاز المبرمج

```powershell
venv\Scripts\python.exe -m pip install -r requirements-dev.txt
venv\Scripts\playwright.exe install chromium
```
في `.env`: `DEBUG=1`. ثم:
```powershell
venv\Scripts\python.exe manage.py runserver 8080   # أو أي منفذ غير مشغول ببرنامج آخر
venv\Scripts\python.exe manage.py test
venv\Scripts\python.exe manage.py seed      # بيانات تجريبية (DEBUG=1 فقط)
```
التوثيق الداخلي (قرارات وفحوص سابقة) في مجلد `docs/`.
