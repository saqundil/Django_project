# جرد الـ migrations

> مولَّد بـ `scripts/document_database.py`. **هذا جرد تاريخي مرتب بالاسم، وليس ترتيب التنفيذ ولا المخطط النهائي.**
> المخطط النهائي في قاموس البيانات (`<app>.md`). ترتيب التنفيذ يحدده Django من الاعتماديات (dependencies).

## الأوراق (leaf nodes)

- `admin.0003_logentry_add_action_flag_choices`
- `auth.0013_alter_permission_options`
- `axes.0010_accessattemptexpiration`
- `catalog.0008_base_units`
- `contenttypes.0002_remove_content_type_name`
- `core.0004_login_lock`
- `inventory.0008_stockmovement_reversal`
- `sales.0009_allow_negative_stock_permission`
- `sessions.0001_initial`

## فهرس كائنات SQL في RunSQL

لا توجد عمليات `RunSQL` في أي migration محمّلة، فلا دوال ولا triggers ولا views معرّفة بـ SQL.

## `admin` (3)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` | `venv/Lib/site-packages/django/contrib/admin/migrations/0001_initial.py` | `auth.__first__`, `contenttypes.__first__` | CreateModel: Create model LogEntry |
| `0002_logentry_remove_auto_add` | `venv/Lib/site-packages/django/contrib/admin/migrations/0002_logentry_remove_auto_add.py` | `admin.0001_initial` | AlterField: Alter field action_time on logentry |
| `0003_logentry_add_action_flag_choices` | `venv/Lib/site-packages/django/contrib/admin/migrations/0003_logentry_add_action_flag_choices.py` | `admin.0002_logentry_remove_auto_add` | AlterField: Alter field action_flag on logentry |

## `auth` (13)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` | `venv/Lib/site-packages/django/contrib/auth/migrations/0001_initial.py` | `contenttypes.__first__` | CreateModel: Create model Permission<br>CreateModel: Create model Group<br>CreateModel: Create model User |
| `0002_alter_permission_name_max_length` | `venv/Lib/site-packages/django/contrib/auth/migrations/0002_alter_permission_name_max_length.py` | `auth.0001_initial` | AlterField: Alter field name on permission |
| `0003_alter_user_email_max_length` | `venv/Lib/site-packages/django/contrib/auth/migrations/0003_alter_user_email_max_length.py` | `auth.0002_alter_permission_name_max_length` | AlterField: Alter field email on user |
| `0004_alter_user_username_opts` | `venv/Lib/site-packages/django/contrib/auth/migrations/0004_alter_user_username_opts.py` | `auth.0003_alter_user_email_max_length` | AlterField: Alter field username on user |
| `0005_alter_user_last_login_null` | `venv/Lib/site-packages/django/contrib/auth/migrations/0005_alter_user_last_login_null.py` | `auth.0004_alter_user_username_opts` | AlterField: Alter field last_login on user |
| `0006_require_contenttypes_0002` | `venv/Lib/site-packages/django/contrib/auth/migrations/0006_require_contenttypes_0002.py` | `auth.0005_alter_user_last_login_null`, `contenttypes.0002_remove_content_type_name` |  |
| `0007_alter_validators_add_error_messages` | `venv/Lib/site-packages/django/contrib/auth/migrations/0007_alter_validators_add_error_messages.py` | `auth.0006_require_contenttypes_0002` | AlterField: Alter field username on user |
| `0008_alter_user_username_max_length` | `venv/Lib/site-packages/django/contrib/auth/migrations/0008_alter_user_username_max_length.py` | `auth.0007_alter_validators_add_error_messages` | AlterField: Alter field username on user |
| `0009_alter_user_last_name_max_length` | `venv/Lib/site-packages/django/contrib/auth/migrations/0009_alter_user_last_name_max_length.py` | `auth.0008_alter_user_username_max_length` | AlterField: Alter field last_name on user |
| `0010_alter_group_name_max_length` | `venv/Lib/site-packages/django/contrib/auth/migrations/0010_alter_group_name_max_length.py` | `auth.0009_alter_user_last_name_max_length` | AlterField: Alter field name on group |
| `0011_update_proxy_permissions` | `venv/Lib/site-packages/django/contrib/auth/migrations/0011_update_proxy_permissions.py` | `auth.0010_alter_group_name_max_length`, `contenttypes.0002_remove_content_type_name` | RunPython `update_proxy_model_permissions` |
| `0012_alter_user_first_name_max_length` | `venv/Lib/site-packages/django/contrib/auth/migrations/0012_alter_user_first_name_max_length.py` | `auth.0011_update_proxy_permissions` | AlterField: Alter field first_name on user |
| `0013_alter_permission_options` | `venv/Lib/site-packages/django/contrib/auth/migrations/0013_alter_permission_options.py` | `auth.0012_alter_user_first_name_max_length` | AlterModelOptions: Change Meta options on permission |

## `contenttypes` (2)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` | `venv/Lib/site-packages/django/contrib/contenttypes/migrations/0001_initial.py` | — | CreateModel: Create model ContentType<br>AlterUniqueTogether: Alter unique_together for contenttype (1 constraint(s)) |
| `0002_remove_content_type_name` | `venv/Lib/site-packages/django/contrib/contenttypes/migrations/0002_remove_content_type_name.py` | `contenttypes.0001_initial` | AlterModelOptions: Change Meta options on contenttype<br>AlterField: Alter field name on contenttype<br>RunPython `noop`<br>RemoveField: Remove field name from contenttype |

## `sessions` (1)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` | `venv/Lib/site-packages/django/contrib/sessions/migrations/0001_initial.py` | — | CreateModel: Create model Session |

## `axes` (10)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` | `venv/Lib/site-packages/axes/migrations/0001_initial.py` | — | CreateModel: Create model AccessAttempt<br>CreateModel: Create model AccessLog |
| `0002_auto_20151217_2044` | `venv/Lib/site-packages/axes/migrations/0002_auto_20151217_2044.py` | `axes.0001_initial` | AlterField: Alter field ip_address on accessattempt<br>AlterField: Alter field trusted on accessattempt<br>AlterField: Alter field user_agent on accessattempt<br>AlterField: Alter field username on accessattempt<br>AlterField: Alter field ip_address on accesslog<br>AlterField: Alter field trusted on accesslog<br>AlterField: Alter field user_agent on accesslog<br>AlterField: Alter field username on accesslog |
| `0003_auto_20160322_0929` | `venv/Lib/site-packages/axes/migrations/0003_auto_20160322_0929.py` | `axes.0002_auto_20151217_2044` | AlterField: Alter field failures_since_start on accessattempt<br>AlterField: Alter field get_data on accessattempt<br>AlterField: Alter field http_accept on accessattempt<br>AlterField: Alter field ip_address on accessattempt<br>AlterField: Alter field path_info on accessattempt<br>AlterField: Alter field post_data on accessattempt<br>AlterField: Alter field http_accept on accesslog<br>AlterField: Alter field ip_address on accesslog<br>AlterField: Alter field path_info on accesslog |
| `0004_auto_20181024_1538` | `venv/Lib/site-packages/axes/migrations/0004_auto_20181024_1538.py` | `axes.0003_auto_20160322_0929` | AlterModelOptions: Change Meta options on accessattempt<br>AlterModelOptions: Change Meta options on accesslog<br>AlterField: Alter field attempt_time on accessattempt<br>AlterField: Alter field user_agent on accessattempt<br>AlterField: Alter field username on accessattempt<br>AlterField: Alter field attempt_time on accesslog<br>AlterField: Alter field logout_time on accesslog<br>AlterField: Alter field user_agent on accesslog<br>AlterField: Alter field username on accesslog |
| `0005_remove_accessattempt_trusted` | `venv/Lib/site-packages/axes/migrations/0005_remove_accessattempt_trusted.py` | `axes.0004_auto_20181024_1538` | RemoveField: Remove field trusted from accessattempt |
| `0006_remove_accesslog_trusted` | `venv/Lib/site-packages/axes/migrations/0006_remove_accesslog_trusted.py` | `axes.0005_remove_accessattempt_trusted` | RemoveField: Remove field trusted from accesslog |
| `0007_alter_accessattempt_unique_together` | `venv/Lib/site-packages/axes/migrations/0007_alter_accessattempt_unique_together.py` | `axes.0006_remove_accesslog_trusted` | RunPython `deduplicate_attempts`<br>AlterUniqueTogether: Alter unique_together for accessattempt (1 constraint(s)) |
| `0008_accessfailurelog` | `venv/Lib/site-packages/axes/migrations/0008_accessfailurelog.py` | `axes.0007_alter_accessattempt_unique_together` | CreateModel: Create model AccessFailureLog |
| `0009_add_session_hash` | `venv/Lib/site-packages/axes/migrations/0009_add_session_hash.py` | `axes.0008_accessfailurelog` | AddField: Add field session_hash to accesslog |
| `0010_accessattemptexpiration` | `venv/Lib/site-packages/axes/migrations/0010_accessattemptexpiration.py` | `axes.0009_add_session_hash` | CreateModel: Create model AccessAttemptExpiration |

## `core` (4)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` (initial) | `core/migrations/0001_initial.py` | `contenttypes.0002_remove_content_type_name`, `auth.__first__` | CreateModel: Create model AuditLog |
| `0002_alter_auditlog_action` | `core/migrations/0002_alter_auditlog_action.py` | `core.0001_initial` | AlterField: Alter field action on auditlog |
| `0003_company_settings` | `core/migrations/0003_company_settings.py` | `core.0002_alter_auditlog_action` | CreateModel: Create model CompanySettings |
| `0004_login_lock` | `core/migrations/0004_login_lock.py` | `axes.0010_accessattemptexpiration`, `core.0003_company_settings` | CreateModel: Create proxy model LoginLock |

## `catalog` (8)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` (initial) | `catalog/migrations/0001_initial.py` | — | CreateModel: Create model Branch<br>CreateModel: Create model Customer<br>CreateModel: Create model Product |
| `0002_customer_unique_customer_phone` | `catalog/migrations/0002_customer_unique_customer_phone.py` | `catalog.0001_initial` | RunPython `check_duplicate_phones`<br>AddConstraint: Create constraint unique_customer_phone on model customer |
| `0003_search_name` | `catalog/migrations/0003_search_name.py` | `catalog.0002_customer_unique_customer_phone` | AddField: Add field search_name to customer<br>AddField: Add field search_name to product<br>RunPython `fill_search_name` |
| `0004_branch_users` | `catalog/migrations/0004_branch_users.py` | `catalog.0003_search_name`, `auth.__first__` | AddField: Add field users to branch |
| `0005_alter_branch_options_product_reorder_level` | `catalog/migrations/0005_alter_branch_options_product_reorder_level.py` | `catalog.0004_branch_users` | AlterModelOptions: Change Meta options on branch<br>AddField: Add field reorder_level to product |
| `0006_grant_view_all_branches` | `catalog/migrations/0006_grant_view_all_branches.py` | `auth.0012_alter_user_first_name_max_length`, `contenttypes.0002_remove_content_type_name`, `catalog.0005_alter_branch_options_product_reorder_level`, `sales.0005_payment_payment_date_idx_sale_sale_date_idx` | RunPython `grant` |
| `0007_units_and_dimensions` | `catalog/migrations/0007_units_and_dimensions.py` | `catalog.0006_grant_view_all_branches` | CreateModel: Create model Unit<br>AddField: Add field length_mm to product<br>AddField: Add field thickness_mm to product<br>AddField: Add field width_mm to product<br>AlterField: Alter field unit on product<br>AddField: Add field stock_unit to product<br>CreateModel: Create model ProductUnit |
| `0008_base_units` | `catalog/migrations/0008_base_units.py` | `catalog.0007_units_and_dimensions` | RunPython `create_units` |

## `inventory` (8)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` (initial) | `inventory/migrations/0001_initial.py` | `catalog.0001_initial`, `contenttypes.0002_remove_content_type_name` | CreateModel: Create model StockMovement |
| `0002_receipt_receiptitem_transfer_transferitem` | `inventory/migrations/0002_receipt_receiptitem_transfer_transferitem.py` | `catalog.0001_initial`, `inventory.0001_initial`, `auth.__first__` | CreateModel: Create model Receipt<br>CreateModel: Create model ReceiptItem<br>CreateModel: Create model Transfer<br>CreateModel: Create model TransferItem |
| `0003_alter_receipt_options_alter_transfer_options_and_more` | `inventory/migrations/0003_alter_receipt_options_alter_transfer_options_and_more.py` | `inventory.0002_receipt_receiptitem_transfer_transferitem`, `auth.__first__` | AlterModelOptions: Change Meta options on receipt<br>AlterModelOptions: Change Meta options on transfer<br>AddField: Add field cancel_reason to receipt<br>AddField: Add field cancelled_at to receipt<br>AddField: Add field cancelled_by to receipt<br>AddField: Add field status to receipt<br>AddField: Add field cancel_reason to transfer<br>AddField: Add field cancelled_at to transfer<br>AddField: Add field cancelled_by to transfer<br>AddField: Add field status to transfer |
| `0004_stockmovement_export_permission` | `inventory/migrations/0004_stockmovement_export_permission.py` | `inventory.0003_alter_receipt_options_alter_transfer_options_and_more` | AlterModelOptions: Change Meta options on stockmovement |
| `0005_warehouse_viewer_group` | `inventory/migrations/0005_warehouse_viewer_group.py` | `auth.0012_alter_user_first_name_max_length`, `contenttypes.0002_remove_content_type_name`, `catalog.0004_branch_users`, `inventory.0004_stockmovement_export_permission` | RunPython `create_group` |
| `0006_stock_count` | `inventory/migrations/0006_stock_count.py` | `catalog.0006_grant_view_all_branches`, `inventory.0005_warehouse_viewer_group`, `auth.__first__` | CreateModel: Create model StockCount<br>CreateModel: Create model StockCountItem |
| `0007_sale_return` | `inventory/migrations/0007_sale_return.py` | `inventory.0006_stock_count` | AlterField: Alter field kind on stockmovement |
| `0008_stockmovement_reversal` | `inventory/migrations/0008_stockmovement_reversal.py` | `catalog.0006_grant_view_all_branches`, `contenttypes.0002_remove_content_type_name`, `inventory.0007_sale_return` | AddField: Add field reverses to stockmovement<br>AlterField: Alter field kind on stockmovement<br>AddConstraint: Create constraint stockmovement_reversal_has_source on model stockmovement |

## `sales` (9)

| الـ migration | الملف | يعتمد على | العمليات |
|---|---|---|---|
| `0001_initial` (initial) | `sales/migrations/0001_initial.py` | `catalog.0001_initial`, `auth.__first__` | CreateModel: Create model Sale<br>CreateModel: Create model SaleItem |
| `0002_payment` | `sales/migrations/0002_payment.py` | `catalog.0001_initial`, `sales.0001_initial`, `auth.__first__` | CreateModel: Create model Payment |
| `0003_alter_payment_options_alter_sale_options_and_more` | `sales/migrations/0003_alter_payment_options_alter_sale_options_and_more.py` | `sales.0002_payment`, `auth.__first__` | AlterModelOptions: Change Meta options on payment<br>AlterModelOptions: Change Meta options on sale<br>AddField: Add field cancel_reason to payment<br>AddField: Add field cancelled_at to payment<br>AddField: Add field cancelled_by to payment<br>AddField: Add field status to payment<br>AddField: Add field cancel_reason to sale<br>AddField: Add field cancelled_at to sale<br>AddField: Add field cancelled_by to sale<br>AddField: Add field status to sale |
| `0004_pos_submission` | `sales/migrations/0004_pos_submission.py` | `sales.0003_alter_payment_options_alter_sale_options_and_more` | CreateModel: Create model PosSubmission |
| `0005_payment_payment_date_idx_sale_sale_date_idx` | `sales/migrations/0005_payment_payment_date_idx_sale_sale_date_idx.py` | `catalog.0005_alter_branch_options_product_reorder_level`, `sales.0004_pos_submission`, `auth.__first__` | AddIndex: Create index payment_date_idx on field(s) date of model payment<br>AddIndex: Create index sale_date_idx on field(s) date of model sale |
| `0006_amount_check_constraints` | `sales/migrations/0006_amount_check_constraints.py` | `catalog.0006_grant_view_all_branches`, `sales.0005_payment_payment_date_idx_sale_sale_date_idx`, `auth.__first__` | RunPython `check_existing_data`<br>AddConstraint: Create constraint payment_amount_positive on model payment<br>AddConstraint: Create constraint sale_discount_not_negative on model sale<br>AddConstraint: Create constraint sale_paid_not_negative on model sale<br>AddConstraint: Create constraint sale_total_not_negative on model sale<br>AddConstraint: Create constraint sale_cash_has_no_paid_at_sale on model sale<br>AddConstraint: Create constraint saleitem_qty_positive on model saleitem<br>AddConstraint: Create constraint saleitem_price_not_negative on model saleitem<br>AddConstraint: Create constraint saleitem_total_not_negative on model saleitem |
| `0007_backdate_sale_permission` | `sales/migrations/0007_backdate_sale_permission.py` | `sales.0006_amount_check_constraints` | AlterModelOptions: Change Meta options on sale |
| `0008_sale_return` | `sales/migrations/0008_sale_return.py` | `catalog.0006_grant_view_all_branches`, `sales.0007_backdate_sale_permission`, `auth.__first__` | CreateModel: Create model SaleReturn<br>CreateModel: Create model SaleReturnItem<br>AddIndex: Create index salereturn_date_idx on field(s) date of model salereturn<br>AddConstraint: Create constraint salereturn_total_not_negative on model salereturn<br>AddConstraint: Create constraint salereturnitem_qty_positive on model salereturnitem<br>AddConstraint: Create constraint salereturnitem_total_not_negative on model salereturnitem<br>AddConstraint: Create constraint salereturn_item_once on model salereturnitem |
| `0009_allow_negative_stock_permission` | `sales/migrations/0009_allow_negative_stock_permission.py` | `sales.0008_sale_return` | AlterModelOptions: Change Meta options on sale |
