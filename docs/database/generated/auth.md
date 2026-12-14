# قاموس البيانات: `auth`

> مولَّد بـ `scripts/document_database.py` من الكود، بلا اتصال بقاعدة البيانات. لا تعدّله يدويًا.
> الأنواع مستنتجة من `field.db_type()` لمحرك PostgreSQL؛ `on_delete` سلوك Django وليس بالضرورة قيدًا في SQL.

## `auth_group`

- **النموذج:** `auth.Group` (مجموعة)
- **المصدر:** `venv/Lib/site-packages/django/contrib/auth/models.py`
- **الوصف (docstring):** Groups are a generic way of categorizing users to apply permissions, or some other label, to those users. A user can belong to any number of groups. A user in a group automatically has all the permissions granted to that group. For example, if the group 'Site editors' has the permission can_edit_home_page, any user in that group will have that permission. Beyond permissions, groups are a convenient way to categorize users to apply some label, or extended functionality, to them. For example, you could create a group 'Special users', and you could write code that would do special things to those users -- such as giving them access to a members-only portion of your site, or sending them members-only email messages.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `name` | `name` CharField | `varchar(150)` | NOT NULL | UNIQUE |  |  |  |

## `auth_group_permissions`

- **النموذج:** `auth.Group_permissions` (group-permission علاقة)
- **المصدر:** `venv/Lib/site-packages/django/contrib/auth/models.py`
- **جدول ربط ينشئه Django تلقائيًا** لحقل ManyToMany.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `group_id` | `group` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_group.id` (CASCADE) |  |
| `permission_id` | `permission` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_permission.id` (CASCADE) |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | group, permission |  |

## `auth_permission`

- **النموذج:** `auth.Permission` (الصلاحية)
- **المصدر:** `venv/Lib/site-packages/django/contrib/auth/models.py`
- **الوصف (docstring):** The permissions system provides a way to assign permissions to specific users and groups of users. The permission system is used by the Django admin site, but may also be useful in your own code. The Django admin site uses permissions as follows: - The "add" permission limits the user's ability to view the "add" form and add an object. - The "change" permission limits a user's ability to view the change list, view the "change" form and change an object. - The "delete" permission limits the ability to delete an object. - The "view" permission limits the ability to view an object. Permissions are set globally per type of object, not per specific object instance. It is possible to say "Mary may change news stories," but it's not currently possible to say "Mary may change news stories, but only the ones she created herself" or "Mary may only change news stories that have a certain status or publication date." The permissions listed above are automatically created for each model.
- **الترتيب الافتراضي (ordering):** `content_type__app_label, content_type__model, codename`
- **صلاحيات مخصّصة:** `can_eat`

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `name` | `name` CharField | `varchar(255)` | NOT NULL |  |  |  |  |
| `content_type_id` | `content_type` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `django_content_type.id` (CASCADE) |  |
| `codename` | `codename` CharField | `varchar(100)` | NOT NULL |  |  |  |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | content_type, codename |  |

## `auth_user`

- **النموذج:** `auth.User` (المستخدم)
- **المصدر:** `venv/Lib/site-packages/django/contrib/auth/models.py`
- **الوصف (docstring):** Users within the Django authentication system are represented by this model. Username and password are required. Other fields are optional.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `password` | `password` CharField | `varchar(128)` | NOT NULL |  |  |  |  |
| `last_login` | `last_login` DateTimeField (blank) | `timestamp with time zone` | NULL |  |  |  |  |
| `is_superuser` | `is_superuser` BooleanField | `boolean` | NOT NULL |  | Python: `False` |  |  |
| `username` | `username` CharField | `varchar(150)` | NOT NULL | UNIQUE |  |  |  |
| `first_name` | `first_name` CharField (blank) | `varchar(150)` | NOT NULL |  |  |  |  |
| `last_name` | `last_name` CharField (blank) | `varchar(150)` | NOT NULL |  |  |  |  |
| `email` | `email` EmailField (blank) | `varchar(254)` | NOT NULL |  |  |  |  |
| `is_staff` | `is_staff` BooleanField | `boolean` | NOT NULL |  | Python: `False` |  |  |
| `is_active` | `is_active` BooleanField | `boolean` | NOT NULL |  | Python: `True` |  |  |
| `date_joined` | `date_joined` DateTimeField | `timestamp with time zone` | NOT NULL |  | Python: `django.utils.timezone.now()` |  |  |

## `auth_user_groups`

- **النموذج:** `auth.User_groups` (user-group علاقة)
- **المصدر:** `venv/Lib/site-packages/django/contrib/auth/models.py`
- **جدول ربط ينشئه Django تلقائيًا** لحقل ManyToMany.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `user_id` | `user` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_user.id` (CASCADE) |  |
| `group_id` | `group` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_group.id` (CASCADE) |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | user, group |  |

## `auth_user_user_permissions`

- **النموذج:** `auth.User_user_permissions` (user-permission علاقة)
- **المصدر:** `venv/Lib/site-packages/django/contrib/auth/models.py`
- **جدول ربط ينشئه Django تلقائيًا** لحقل ManyToMany.

| العمود | حقل Django | نوع PostgreSQL | Null | مفاتيح/فهرس | الافتراضي | العلاقة و on_delete | الخيارات |
|---|---|---|---|---|---|---|---|
| `id` | `id` AutoField (blank) | `integer` | NOT NULL | PK |  |  |  |
| `user_id` | `user` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_user.id` (CASCADE) |  |
| `permission_id` | `permission` ForeignKey | `integer` | NOT NULL | FK INDEX |  | ForeignKey → `auth_permission.id` (CASCADE) |  |

**القيود المركّبة:**

| الاسم | النوع | الحقول | الشرط |
|---|---|---|---|
| `(unique_together)` | unique_together | user, permission |  |
