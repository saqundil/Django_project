<#
.SYNOPSIS
    نسخة احتياطية لقاعدة بيانات "عبر المحيط للأخشاب" (PostgreSQL) بـ pg_dump، وحذف النسخ الأقدم من 30 يومًا.

.DESCRIPTION
    - اسم الملف من الوقت الحالي (Get-Date)، لا من متغير التاريخ في cmd الذي يختلف شكله حسب لغة Windows:
        ocean_wood_2026-12-08_0200.dump
    - كلمة المرور من ملف pgpass.conf (لا تُكتب في السكربت ولا في سطر الأمر). انظر README.md.
    - اسم القاعدة والمستخدم والخادم والمنفذ من ملف .env للمشروع (DB_NAME, DB_USER, DB_HOST, DB_PORT)،
      ويمكن تمريرها كمعاملات. كلمة المرور في .env لا تُقرأ هنا.
    - النسخة تُكتب أولًا باسم .partial، وتُفحص بـ pg_restore --list، ثم يُعاد تسميتها إلى .dump.
      فالملف .dump يعني نسخة مكتملة وسليمة.
    - النسخ القديمة تُحذف فقط بعد نجاح النسخة الجديدة، وفقط الملفات ocean_wood_*.dump في مجلد النسخ.
    - كل تشغيل يُسجَّل في backup.log داخل مجلد النسخ. رمز الخروج 0 = نجاح، 1 = فشل (يظهر في Task Scheduler).

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File C:\Django_projects\ocean_wood\scripts\backup.ps1 -BackupDir D:\ocean_wood_backups
#>
param(
    # مجلد النسخ. الأفضل على قرص آخر غير قرص النظام، مع نسخ دوري إلى خارج الجهاز.
    [string]$BackupDir = (Join-Path (Split-Path $PSScriptRoot -Parent) 'backups'),
    [int]$KeepDays = 30,
    # مجلد bin في PostgreSQL. فارغ = يُبحث عنه في PATH ثم في C:\Program Files\PostgreSQL\<الإصدار>\bin
    [string]$PgBin = '',
    # ملف كلمة المرور. الافتراضي مكانه المعتاد لمستخدم Windows الحالي.
    [string]$PgPassFile = (Join-Path $env:APPDATA 'postgresql\pgpass.conf'),
    [string]$EnvFile = (Join-Path (Split-Path $PSScriptRoot -Parent) '.env'),
    [string]$DbName = '',
    [string]$DbUser = '',
    [string]$DbHost = '',
    [string]$DbPort = ''
)

$ErrorActionPreference = 'Stop'

function Write-Log([string]$Message) {
    $line = '{0}  {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Message
    Write-Output $line
    Add-Content -Path (Join-Path $BackupDir 'backup.log') -Value $line -Encoding UTF8
}

function Read-EnvFile([string]$Path) {
    $values = @{}
    if (Test-Path $Path) {
        foreach ($raw in Get-Content -Path $Path -Encoding UTF8) {
            $line = $raw.Trim()
            if ($line -eq '' -or $line.StartsWith('#') -or -not $line.Contains('=')) { continue }
            $name, $value = $line.Split('=', 2)
            $values[$name.Trim()] = $value.Trim().Trim('"').Trim("'")
        }
    }
    return $values
}

function Find-PgTool([string]$Name) {
    if ($PgBin -ne '') {
        $path = Join-Path $PgBin "$Name.exe"
        if (Test-Path $path) { return $path }
        throw "لم يُعثر على $Name.exe في $PgBin"
    }
    $command = Get-Command "$Name.exe" -ErrorAction SilentlyContinue
    if ($null -ne $command) { return $command.Source }
    # أحدث إصدار مثبّت (مجلدات مثل 16 و 17)
    $found = Get-ChildItem -Path 'C:\Program Files\PostgreSQL\*\bin' -Filter "$Name.exe" -Recurse -ErrorAction SilentlyContinue |
        Sort-Object { [int]($_.Directory.Parent.Name -replace '\D', '0') } -Descending |
        Select-Object -First 1
    if ($null -ne $found) { return $found.FullName }
    throw "لم يُعثر على $Name.exe. مرّر مجلد bin في PostgreSQL بالمعامل -PgBin"
}

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

try {
    $envValues = Read-EnvFile $EnvFile
    if ($DbName -eq '') { $DbName = $envValues['DB_NAME'] }
    if ($DbUser -eq '') { $DbUser = $envValues['DB_USER'] }
    if ($DbHost -eq '') { $DbHost = $envValues['DB_HOST'] }
    if ($DbPort -eq '') { $DbPort = $envValues['DB_PORT'] }
    if (-not $DbHost) { $DbHost = 'localhost' }
    if (-not $DbPort) { $DbPort = '5432' }
    if (-not $DbName -or -not $DbUser) {
        throw "اسم القاعدة أو المستخدم غير معروف: لم يُعثر عليهما في $EnvFile ولم يُمرَّرا كمعاملات."
    }

    if (-not (Test-Path $PgPassFile)) {
        throw "ملف كلمة المرور غير موجود: $PgPassFile . أنشئه كما في README.md (قسم النسخ الاحتياطي)."
    }
    # pg_dump يقرأ كلمة المرور من هذا الملف، ولا يسأل عنها أبدًا (-w)
    $env:PGPASSFILE = $PgPassFile

    $pgDump = Find-PgTool 'pg_dump'
    $pgRestore = Find-PgTool 'pg_restore'

    $stamp = Get-Date -Format 'yyyy-MM-dd_HHmm'
    $final = Join-Path $BackupDir "ocean_wood_$stamp.dump"
    $partial = "$final.partial"

    Write-Log "بدء النسخ: القاعدة $DbName على ${DbHost}:$DbPort"
    & $pgDump --host $DbHost --port $DbPort --username $DbUser --no-password --format custom --file $partial $DbName
    if ($LASTEXITCODE -ne 0) { throw "فشل pg_dump (رمز الخروج $LASTEXITCODE)." }

    if (-not (Test-Path $partial) -or (Get-Item $partial).Length -eq 0) { throw 'ملف النسخة فارغ.' }

    # فحص أن الملف نسخة سليمة يمكن قراءتها (لا يستعيد شيئًا)
    & $pgRestore --list $partial | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "ملف النسخة تالف: فشل pg_restore --list (رمز الخروج $LASTEXITCODE)." }

    Move-Item -Path $partial -Destination $final -Force
    $sizeMb = [math]::Round((Get-Item $final).Length / 1MB, 2)
    Write-Log "نجح النسخ: $final ($sizeMb MB)"

    # حذف القديم بعد نجاح الجديد فقط
    $cutoff = (Get-Date).AddDays(-$KeepDays)
    $old = Get-ChildItem -Path $BackupDir -Filter 'ocean_wood_*.dump' | Where-Object { $_.LastWriteTime -lt $cutoff }
    foreach ($file in $old) {
        Remove-Item -Path $file.FullName -Force
        Write-Log "حُذفت نسخة أقدم من $KeepDays يومًا: $($file.Name)"
    }
    # بقايا محاولات فاشلة سابقة
    Get-ChildItem -Path $BackupDir -Filter 'ocean_wood_*.dump.partial' |
        Where-Object { $_.FullName -ne $partial } | Remove-Item -Force

    exit 0
}
catch {
    Write-Log "فشل النسخ الاحتياطي: $($_.Exception.Message)"
    if ($partial -and (Test-Path $partial)) { Remove-Item -Path $partial -Force }
    exit 1
}
