# Requirements: Phase 19, Role Enforcement and Super Admin Flows

**Spec ID:** lab-screens-19-superadmin (branch `main`, no ticket)
**Date:** 2026-05
**Status:** In Review

## Summary
Two parts. (A) Enforce roles and branch scoping on the server, because the Phase 18 matrix showed all 9 roles can read and write every endpoint. (B) Make the Super Admin screens (pages 1 to 7, 56) work end to end. Evidence: `lab-screens-gap-audit.md`, `docs/audit-role-matrix.md`.

## Affected Services
- `core/views.py`, `core/urls.py`, `core/serializers.py`, `core/settings.py` (REST permission default)
- `apps/accounts` (permission classes), `apps/compliance` (new `AuditLog`), `apps/finance` (rule endpoints), `apps/branches`
- `frontend/src/components/workstations/SuperAdminDashboard.jsx`, `frontend/src/services/api.js`
- `docs/DB_SCHEMA.md`, `docs/SEED_DATA.md`

## User Stories
- As a lab owner, I want each role limited to its own data and actions on the server, so that a technician or doctor cannot read invoices or change users by calling the API.
- As a Super Admin, I want to create users, assign roles and branches and disable accounts (page 3).
- As a Super Admin, I want to add and edit catalog profiles and analytes (page 2).
- As a Super Admin, I want to manage doctor commission rules (page 4).
- As a Super Admin, I want to see HL7 ingest activity and test a message (page 5).
- As a Super Admin or compliance officer, I want an immutable audit log I can filter and export (page 6).
- As a Super Admin, I want to create and edit branches and see per-branch figures (page 7).
- As a Super Admin, I want a consolidated P&L across branches (page 56).

## Acceptance Criteria
### A. Role enforcement
- [ ] Each ViewSet declares allowed roles per action (read vs write). Anonymous gets 401. Disallowed role gets 403.
- [ ] Default permission stays `IsAuthenticated`, and each view adds a role class (no endpoint left open by omission).
- [ ] Staff with `assigned_branch` see only that branch's patients, orders, invoices, specimens and shifts. Super Admin sees all. Doctors see only their referred orders and own commissions. Patients see only their own records. Out-of-branch object access returns 404.
- [ ] `tests/audit_roles.py` re-run shows 403 where the role matrix in the spec says so. Expected matrix is stored in the test.
- [ ] Existing frontend flows for non-admin roles still work (front desk order, technician result entry, pathologist sign, phlebotomist collect, doctor CPOE).

### B. Super Admin pages
- [ ] Page 3: list, create, edit role and branch, deactivate and reset password. Cannot demote or deactivate the last Super Admin.
- [ ] Page 2: create and edit Profile, Analyte and ReferenceInterval. Price and discount ceiling changes write an audit entry.
- [ ] Page 4: list, create, edit and deactivate `DoctorCommissionRule`. Previously settled entries are not recalculated.
- [ ] Page 5: show last N HL7 messages with parse result (from audit log) and a "send test message" action that calls the existing ingest.
- [ ] Page 6: `AuditLog` is insert only. Records login, user changes, price changes, result verify and sign, commission settle, rule changes. Filter by actor, action and date. CSV export (button currently dead).
- [ ] Page 7: create and edit Branch, toggle active, show PHC licence expiry warning.
- [ ] Page 56: consolidated revenue, discounts, commission and net by branch and date range, computed from `Invoice` and `DoctorCommissionEntry` (no new table).
- [ ] Every dead button on pages 2, 4, 6 listed in the gap audit has a working handler.

## Scope
### In Scope
Items above, one test per new behaviour, seed updates, schema doc update, handoff log.
### Out of Scope
Lab Admin, technician, front desk and later screens (phases 20 to 25). MFA enforcement (Phase 25). Billing gateways. JWT (session auth stays).

## Dependencies
Phase 18 audit. Docker stack. Planned table `AuditLog` from `docs/DB_SCHEMA.md` section 2 (only new table this phase).

## Assumptions and defaults (change on review if wrong)
1. Role to access mapping:
   - SUPER_ADMIN: everything.
   - LAB_ADMIN: all of own branch except user management and global catalog edits.
   - FINANCE: invoices, payments, commissions, B2B (read all branches or own, default own).
   - RECEPTIONIST: patients, orders, invoices, payments, specimens (own branch).
   - TECHNICIAN and TECHNOLOGIST: specimens, results, QC, shifts (own branch).
   - PATHOLOGIST: orders, results, sign.
   - PHLEBOTOMIST: specimens (own).
   - DOCTOR: own referred orders and commissions, create orders.
   - Patient: own record only.
2. Role checks live in one place, `apps/accounts/permissions.py`, with a small role-to-action table. No new auth backend.
3. Audit log is written by one helper called from views, not by signals, so the actor is always known.
4. `AuditLog.detail` never stores passwords or full patient data, only ids and changed field names.
5. Branch scoping uses `User.assigned_branch`. Users with no branch see nothing except Super Admin.

## Risks
- Enforcing roles can break flows that the old open API hid. Mitigation: run the full role test and the old E2E scripts after each ViewSet.
- `GET /api/auth/me/` returns 400 (Phase 18 finding). Investigate here since the frontend depends on session state.

## References
`lab-screens-gap-audit.md`, `lab-screens-handoff.md`, `docs/DB_SCHEMA.md`, `docs/audit-role-matrix.md`, `lab_screen_specifications.md` pages 1 to 7 and 56 and Part 0.
