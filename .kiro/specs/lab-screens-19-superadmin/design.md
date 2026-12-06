# Design: Phase 19, Role Enforcement and Super Admin Flows

**Spec ID:** lab-screens-19-superadmin
**Date:** 2026-05
**Status:** Approved (auto-approved by user instruction)

## Findings that change the plan
- Every view in `core/views.py` is `AllowAny`. The API is fully anonymous, and `AuthLoginView` returns a fake string token. The Phase 18 matrix only looked "open" because requests were never checked.
- The frontend has a `FINANCE` role and workstation, but `RoleChoices` has no `FINANCE`. The seeded finance user therefore has another role.
- Cross-origin SPA with Session auth needs CSRF and cookie handling. Decision below.

## Auth decision
Use DRF `TokenAuthentication` (`rest_framework.authtoken`, built in, one table `authtoken_token`). Login returns the real token. `api.js` adds `Authorization: Token <t>` through an axios interceptor. Logout deletes the token. Session and Basic stay enabled for Django admin and for the existing audit scripts. Reason: no CSRF, works across ports, no new dependency.
Shortcut: one token per user, no expiry. Upgrade to expiring tokens or JWT when MFA lands (Phase 25).

## Database Changes
- `accounts.RoleChoices` gains `FINANCE` (choices change only, auto migration).
- `compliance.AuditLog`: actor FK User (SET_NULL), actor_role, action (char 60, indexed), entity_type, entity_id, detail JSON, branch FK null, created_at (auto, indexed). Insert only: `save()` raises if `pk` exists, `delete()` raises, admin is read only.
- `rest_framework.authtoken` migrations (library).
No other table. Commission rules, branches, catalog and users already exist.

## API Changes
Permissions live in `apps/accounts/permissions.py`:
- `RoleAccess(BasePermission)`: reads `view.read_roles`, `view.write_roles` and optional `view.action_roles = {'action': roles}`. Safe methods use `read_roles`, others `write_roles`, an action overrides both. Missing config means deny.
- `BranchScopedMixin`: `branch_field` string (for example `branch`, `registered_branch`, `order__branch`). Non Super Admin staff get `queryset.filter(<branch_field>=user.assigned_branch)`. Staff with no branch get `none()`. Out-of-scope detail lookups therefore 404.
- Doctor scope: orders `referring_doctor=user`, commissions `doctor=user`. Patient scope: `Patient.user_account=user` and their orders and invoices.

Role table (`R` read, `W` write):

Resource | SUPER | LAB_ADMIN | FINANCE | RECEPT | TECH, TECHNOLOGIST | PATHOL | PHLEB | DOCTOR | PATIENT
---|---|---|---|---|---|---|---|---|---
users | RW | R | - | - | - | - | - | R doctors list | -
branches | RW | R | R | R | R | R | R | - | -
departments, profiles, analytes | RW | R, W discount only | R | R | R | R | R | R | -
patients | RW | RW | R | RW | R | R | R | R own referred | R self
orders | RW | RW | R | RW | R | RW (verify, sign) | R | RW own | R own
specimens | RW | RW | - | R | RW | R | RW | - | -
results | RW | R | - | R | RW | RW | - | R own | R own
invoices, payments | RW | RW | RW | RW | - | - | - | - | R own
commissions | RW | RW | RW | - | - | - | - | R own | -
shifts | RW | RW | - | - | R | - | - | - | -
qc-runs | RW | RW | - | - | RW | R | - | - | -
incidents | RW | RW | - | - | RW | R | R | - | -
audit-log | R | - | - | - | - | - | - | - | -
dashboard stats | all staff, numbers filtered by branch for non Super Admin

Anonymous allowed only: `auth/login`, `v1/health/ping`, `v1/system/maintenance` (GET), public verify (Phase 25). HL7 ingest and sync batch require a token.

New endpoints (all under `/api/`, router unless noted):
- `users/` full CRUD (Super Admin), actions `set_password`, `deactivate`. Guard: cannot deactivate or demote the last active Super Admin. `add_doctor` stays, now Super Admin or Lab Admin, and uses the caller's branch instead of `Branch.objects.first()`.
- `profiles/`, `analytes/`, `reference-intervals/` CRUD (Super Admin write).
- `commission-rules/` CRUD (Super Admin write, Finance read). Editing a rule never touches settled entries.
- `branches/` CRUD (Super Admin write). Serializer exposes `phc_license_expiry` and a computed `phc_days_left`.
- `audit-log/` list (Super Admin), filters `actor`, `action`, `date_from`, `date_to`, plus `audit-log/export/` CSV.
- `reports/consolidated-pnl/?from=&to=` (Super Admin, Finance): per branch revenue (`Invoice.net_amount`), discounts, paid, dues, commission (`DoctorCommissionEntry.commission_earned`), net = revenue minus commission. Aggregated in one query set per branch.
- `hl7/messages/` list: last 50 `AuditLog` rows with action `hl7.ingest`. `hl7/ingest/` writes that row. Test message uses the existing ingest.
- `auth/me/` fix: return the token user (no `username` param). Keeps `?username` ignored.

Audit helper: `apps/compliance/audit.py::log_action(request, action, entity, detail=None)`. Called explicitly from views for: login (ok, failed), user create, update, deactivate, set_password; price or discount change; rule change; branch change; verify_order; sign_report; settle_payout; hl7 ingest. Detail holds ids and changed field names only.

## Celery Tasks
None new.

## Elasticsearch Changes
None.

## Integration Changes
None.

## Permissions & Auth
As above. `core/settings.py`: add `rest_framework.authtoken` to `INSTALLED_APPS`, put `TokenAuthentication` first in `DEFAULT_AUTHENTICATION_CLASSES`. Default permission stays `IsAuthenticated`, each view sets `RoleAccess`.

## Backend Changes
New: `apps/accounts/permissions.py`, `apps/compliance/audit.py`, AuditLog model plus generated migration, `core/reports.py` (P&L view). Edits: `core/views.py` (permission and scope attributes, new ViewSets), `core/serializers.py`, `core/urls.py`, `core/settings.py`, seed (`finance` user role, an extra Lab Admin check). Role matrix test: `tests/test_permissions.py` using Django's test client with tokens.

## Frontend Changes
- `api.js`: token interceptor, 401 handler that clears the stored user, new functions for users, catalog, rules, branches, audit log, P&L, HL7.
- `SuperAdminDashboard.jsx`: wire pages 2 to 7 and 56 to those functions, replace dead buttons with modals or inline forms, remove the 3 `alert()` stubs.
- `App.jsx`: `ROLE_WORKSTATION_MAP` unchanged.

## Verification
`tests/test_permissions.py` (matrix and branch scope and last super admin guard and audit immutability), `tests/audit_roles.py` shows 403 where the table says so, old E2E scripts adjusted only where they relied on anonymous access, `npm run build`, `python manage.py makemigrations --check`.
