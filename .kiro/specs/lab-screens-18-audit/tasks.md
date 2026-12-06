# Tasks: Phase 18, Click-level Role Audit

**Spec ID:** lab-screens-18-audit
**Date:** 2026-05
**Status:** Not Started

## Pre-Implementation
- [x] Requirements approved
- [x] Design approved
- [x] Docker Desktop running, stack up, seed loaded (else audit is static only and labelled so)

## Audit scripts (new files only, no product code)
- [x] `tests/audit_buttons.py`: scan each workstation `.jsx`, classify every `<button>` and `onClick` as api / local-state / alert / empty, map to page by tab label. Write `docs/audit-buttons.md`.
- [x] `tests/audit_roles.py`: refuse to run unless base URL is localhost. Log in per role via `/api/auth/login/`, call each router endpoint (GET plus one safe write), write `docs/audit-role-matrix.md`. Clean up `AUDIT-` rows.
- [x] One small test: both scripts produce identical output on a second run.

## Browser pass (only if Docker is up)
- [ ] Load each workstation per role, click each button, record console errors and failed requests into `docs/audit-buttons.md`. (NOT DONE, deferred)

## Gap audit
- [x] `lab-screens-gap-audit.md`: 60 rows, status, evidence, fixing phase. Mark each row static or browser-verified.
- [x] Confirm or drop each planned table and field in `docs/DB_SCHEMA.md` section 2.
- [x] Record the role-permission finding (any role can call any endpoint?) with evidence.

## Docs and commit
- [x] Update phase table and add "As built" block in `lab-screens-handoff.md`.
- [ ] Commit one file per commit (`docs(audit): ...`, `chore(tests): ...`), stage by path, no push. Do not stage `.gitignore`, `graphify-out/`.

## Verification
- [x] Pages 1 to 60 each appear once.
- [x] No leftover `AUDIT-` rows in the database.
- [x] Existing tests untouched and still pass: `python tests/test_all_roles_end_to_end.py`.


