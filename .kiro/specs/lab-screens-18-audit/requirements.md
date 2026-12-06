# Requirements: Phase 18, Click-level Role Audit

**Spec ID:** lab-screens-18-audit (branch `main`, no ticket)
**Date:** 2026-05
**Status:** In Review

## Summary
Prove, per role and per spec page, which buttons and flows work against the API. Output a gap audit that fixes the scope of phases 19 to 26. No product code changes.

## Affected Services
- `frontend/src/components/workstations/*`, `frontend/src/services/api.js`, `core/urls.py`, `core/views.py` (read only)
- New: `tests/audit_roles.py` (or Playwright script), `lab-screens-gap-audit.md`

## User Stories
- As the owner, I want every spec page marked Built, Built-with-gap or Missing, so that later phases target real gaps.
- As a developer, I want a repeatable script that logs in as each role and exercises each action, so that regressions show up.

## Acceptance Criteria
- [ ] One row per page 1 to 60 and per role button group: status, API endpoint used, defect.
- [ ] Each of the 10 roles logs in with its seed account and lands on its allowed workstation only.
- [ ] Buttons using `alert()`, empty handlers or local state only are listed by file and line.
- [ ] API calls the UI should make but cannot (no endpoint) are listed with the page number.
- [ ] Gap audit confirms or removes each planned table in `docs/DB_SCHEMA.md` section 2.
- [ ] `lab-screens-handoff.md` phase table updated.

## Scope
In: static scan, API-level role script, optional browser pass if Docker is running.
Out: fixing defects (phases 19 to 25), billing gateways, WhatsApp/SMS.

## Dependencies
Docker Desktop running (backend, Postgres, Redis, seed data). Seed logins from `docs/SEED_DATA.md`.

## Assumptions
- Existing tests in `tests/` stay as is. The new script is read-only against seed data.
- If Docker stays unavailable, the audit stays static and is labelled as such.

## References
`lab_screen_specifications.md`, `idea.md`, `FINAL_HANDOVER.md`, `HANDOVER_PHASE_17.md`, `lab-screens-handoff.md`, `docs/DB_SCHEMA.md`
