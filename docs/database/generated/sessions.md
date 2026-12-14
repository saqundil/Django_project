# قاموس البيانات: `sessions`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `django_session`

- **النموذج:** `sessions.Session` (جلسة)
- **المصدر:** `venv/Lib/site-packages/django/contrib/sessions/models.py`
- **الوصف (docstring):** Django provides full support for anonymous sessions. The session framework lets you store and retrieve arbitrary data on a per-site-visitor basis. It stores data on the server side and abstracts the sending and receiving of cookies. Cookies contain a session ID -- not the data itself. The Django sessions framework is entirely cookie-based. It does not fall back to putting session IDs in URLs. This is an intentional design decision. Not only does that behavior make URLs ugly, it makes your site vulnerable to session-ID theft via the "Referer" header. For complete documentation on using Sessions in your code, consult the sessions documentation that is shipped with Django (also available on the Django web site).

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `session_key` | `session_key` CharField | `varchar(40)` | NOT NULL | PK |  |  |  |
| `session_data` | `session_data` TextField | `text` | NOT NULL |  |  |  |  |
| `expire_date` | `expire_date` DateTimeField | `timestamp with time zone` | NOT NULL | INDEX |  |  |  |
