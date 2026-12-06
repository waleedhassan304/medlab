# Design: Phase 18, Click-level Role Audit

**Spec ID:** lab-screens-18-audit
**Date:** 2026-05
**Status:** In Review

## Overview
Three read-only passes, merged into `lab-screens-gap-audit.md`:
1. **Static scan** of `frontend/src/components/workstations/*.jsx`: for each button, record handler type (API call, local state, `alert()`, empty). Map to spec page numbers by tab label.
2. **API role matrix** (`tests/audit_roles.py`): log in as each seeded role, call every router endpoint with GET and one safe write per role, record status codes. Output a role by endpoint table.
3. **Browser pass** (only if Docker is up): load each workstation per role, click each button, record console errors and failed requests.

## Database Changes
None. Output confirms or removes each item in `docs/DB_SCHEMA.md` section 2.

## API Changes
None. Known finding to verify in pass 2: `REST_FRAMEWORK` uses `IsAuthenticated` only (`core/settings.py`), and ViewSets in `core/views.py` show no role permission class. If true, any logged-in role can call any endpoint, and the UI role map in `App.jsx` is the only gate. This becomes a Phase 19 task (role permission classes, scoped querysets by `assigned_branch`).

Also check: auth is Session/Basic, so the React client must send cookies or credentials. Pass 2 uses `requests.Session` with login via `/api/auth/login/`.

## Celery Tasks
None. Note whether `generate_patient_report_pdf` and commission tasks run on order sign (pass 2, check via response and DB).

## Elasticsearch Changes
None (not used).

## Integration Changes
None. SMTP uses the console or dev backend, not called by the audit.

## Permissions & Auth
Audit script uses seed accounts from `docs/SEED_DATA.md` (shared dev password). It creates no users. Write probes use a single throwaway patient with a `AUDIT-` name prefix, deleted at the end. It refuses to run if `DEBUG` is false or the base URL is not localhost.

## Backend Changes
New files only:
- `tests/audit_roles.py`: login per role, endpoint matrix, writes `docs/audit-role-matrix.md`.
- `tests/audit_buttons.py`: regex scan of the `.jsx` files, writes `docs/audit-buttons.md` (file, line, label, handler type).
- `lab-screens-gap-audit.md`: 60 rows (page, role, status Built / Built-with-gap / Missing, evidence, phase that fixes it).

## Verification
- Scripts run twice with the same output (idempotent, no leftover `AUDIT-` rows).
- Every page 1 to 60 appears once in the gap audit.
- Static-only or browser-verified is stated per row.
