# أسماء متغيرات البيئة التي يقرؤها الكود

> الأسماء فقط. القيم في ملف `.env` على كل جهاز، وهو خارج git ولا يُنسخ إلى أي توثيق.

| المتغير | أين يُقرأ |
|---|---|
| `ALLOWED_HOSTS` | `config/settings.py:39` |
| `APPDATA` | `scripts/backup.ps1:26` |
| `DB_HOST` | `config/settings.py:138`, `scripts/backup.ps1:77` |
| `DB_NAME` | `config/settings.py:135`, `scripts/backup.ps1:75` |
| `DB_PASSWORD` | `config/settings.py:137` |
| `DB_PORT` | `config/settings.py:139`, `scripts/backup.ps1:78` |
| `DB_USER` | `config/settings.py:136`, `scripts/backup.ps1:76` |
| `DEBUG` | `config/settings.py:35` |
| `LOG_DIR` | `config/settings.py:199` |
| `PORT` | `config/settings.py:56` |
| `SECRET_KEY` | `config/settings.py:32` |
| `TEST_REPORTS_DIR` | `config/settings.py:252` |
| `USE_HTTPS` | `config/settings.py:44` |
