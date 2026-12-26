# MedLab LIMS Runbook

## Start and stop
```
docker compose up -d            # db, redis, web (Django :8000), celery, frontend (nginx :3000)
docker compose restart web      # after pulling code: applies migrations and keeps seed data
docker compose build frontend && docker compose up -d frontend   # after changing frontend code
```
The web container reloads Python code by itself, but a restart is the safe way to apply migrations.

## Seed data
`docker compose exec web python manage.py seed_data` (safe to repeat). Details in `docs/SEED_DATA.md`.
Demo logins (password `MedLab2026!`): admin, labadmin, pathologist, technologist, technician, receptionist, phlebotomist, finance, drasif (doctor), patient.

## Tests
| What | Command |
|---|---|
| Django unit and API tests (169, add `apps.clinical.test_hardening`) | `docker compose exec web python manage.py test apps.accounts.test_permissions apps.accounts.test_auth apps.shifts.test_rules apps.finance.test_finance apps.finance.test_frontdesk apps.finance.test_b2b_commission apps.compliance.test_westgard apps.clinical.test_bench apps.clinical.test_clinician apps.clinical.test_patient apps.clinical.test_public_sync` |
| Live lifecycle across all roles (39 checks, cleans up after itself) | `python tests/e2e_lifecycle.py` (needs `pip install requests`) |
| Live money and lab flows: dues, refunds, expenses, cash close, commissions, payouts, agents, reject and redraw, return to bench (69 checks, cleans up) | `python tests/e2e_finance_lab.py` |
| Browser click-through in Chrome (every role, every workstation tab) | `cd tests/ui; npm install; npm run smoke` |
| Browser form tests (12 scenarios incl. signing, cash close, B2B payment, QC, rider visit; need docker compose for cleanup) | `cd tests/ui; npm run forms` |
| Migrations match models | `docker compose exec web python manage.py makemigrations --check --dry-run` |
Run one Django test command at a time (shared test database). The older scripts in `tests/` (`run_e2e_verification.py`, `test_screen_specifications_e2e.py`, `test_all_roles_end_to_end.py`, `test_backend_full_flow.py`) do not call the API and prove nothing about behaviour.

## Settings to change for a real deployment
| Setting | Where | Why |
|---|---|---|
| `VITE_DEMO_LOGIN=false` | frontend build | hides prefilled password and quick role buttons |
| `PASSWORD_RESET_URL`, `PUBLIC_VERIFY_BASE` | web environment | links in emails and on report QR codes |
| `AUTH_TOKEN_TTL_HOURS` | web environment | session length, default 12 |
| `SECRET_KEY` | web environment | also protects stored MFA secrets, rotating it forces MFA re-enrolment |
| email backend | Django settings | decides whether password reset and report emails are delivered |
| `DEBUG`, `CORS_ALLOW_ALL_ORIGINS` | `core/settings.py` | currently development values |

## Roles and what they can reach
Enforced on the server in `apps/accounts/permissions.py` (`RoleAccess`, `BranchScopedMixin`). The role to screen map in `frontend/src/App.jsx` matches it.
