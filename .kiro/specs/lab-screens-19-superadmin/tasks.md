# Tasks: Phase 19, Role Enforcement and Super Admin Flows

**Spec ID:** lab-screens-19-superadmin
**Status:** In Progress (requirements, design, tasks auto-approved by user)

## Pre-Implementation
- [x] Requirements, design approved
- [ ] Stack up (`docker compose up -d`), restart `web` after backend edits

## 1. Auth and models
- [ ] Add `rest_framework.authtoken` and `TokenAuthentication` to settings
- [ ] `RoleChoices.FINANCE`, `compliance.AuditLog` (insert only), `makemigrations`
- [ ] `apps/compliance/audit.py::log_action`
- [ ] Login returns real token and logs `auth.login` / `auth.login_failed`; logout deletes token; `auth/me` uses request.user
- [ ] Seed: finance user gets FINANCE role, idempotent

## 2. Permissions and scoping
- [ ] `apps/accounts/permissions.py`: `RoleAccess`, `BranchScopedMixin`
- [ ] Apply to every ViewSet and APIView in `core/views.py` per design table
- [ ] Doctor and patient own-record scoping

## 3. Super Admin endpoints
- [ ] users CRUD plus `set_password`, `deactivate`, last Super Admin guard, `add_doctor` uses caller branch
- [ ] profiles, analytes, reference-intervals CRUD with audit on price or discount change
- [ ] commission-rules CRUD
- [ ] branches CRUD with `phc_days_left`
- [ ] audit-log list, filters, CSV export
- [ ] consolidated P&L report
- [ ] HL7 messages list and ingest audit row

## 4. Frontend
- [ ] `api.js` token interceptor, 401 handling, new functions
- [ ] `SuperAdminDashboard.jsx` pages 2 to 7 and 56 wired, dead buttons and `alert()` removed
- [ ] Other workstations keep working with token (smoke each)

## 5. Tests and verification
- [ ] `tests/test_permissions.py` (role matrix, branch scope, last admin guard, audit immutable)
- [ ] `tests/audit_roles.py` shows 403 where expected, update expected matrix
- [ ] `makemigrations --check`, `npm run build`
- [ ] Old E2E scripts pass or are adjusted for tokens

## 6. Docs and commit
- [ ] `docs/DB_SCHEMA.md` (AuditLog, FINANCE), `docs/SEED_DATA.md`, handoff log, gap audit statuses
- [ ] One file per commit, stage by path, no push
