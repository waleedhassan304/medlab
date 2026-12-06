# Lab Screens Handoff (living record)

Source of truth: `lab_screen_specifications.md` (60 pages), `idea.md`. Earlier history: `HANDOVER_PHASE_*.md`, `FINAL_HANDOVER.md`, `docs/SEED_DATA.md`.
Goal of phases 18+: every button and flow works for every role, backed by the API (not local state), with a test per flow.

## Start of each session
1. Read this file, then `git status` and `git log --oneline -5`.
2. Docker Desktop must be running (it was not at audit time). Backend: `docker compose up`, seed runs in `entrypoint.sh`.
3. Run one test process at a time (shared test DB).

## Baseline (audit on branch `main`, commit 71f6590)
- Backend: apps `accounts, branches, catalog, clinical, compliance, finance, shifts`. API in `core/views.py`, routes in `core/urls.py`.
- Registered ViewSets: users, branches, departments, profiles, analytes, patients, orders, specimens, results, invoices, payments, commissions, shifts, qc-runs, incidents. Plus auth, dashboard stats, hl7 ingest, health ping, sync batch, maintenance.
- Frontend: React + Vite, one component per workstation in `frontend/src/components/workstations/`, API client `frontend/src/services/api.js` (about 27 functions).
- Role routing: `ROLE_WORKSTATION_MAP` in `frontend/src/App.jsx`.
- Handover files claim 100% pass on `tests/run_e2e_verification.py`, `test_all_roles_end_to_end.py`, `test_screen_specifications_e2e.py`. Those are API level. They do not click UI buttons.

## Gap audit v1 (static, read-only; not yet click-verified)
Workstation | Spec pages | Buttons / onClick | Live API functions used | Concern
---|---|---|---|---
SuperAdminDashboard | 1-7, 56 | 8 / 5 | stats, branches, profiles, discount policy | RBAC users (3), commission rules (4), HL7 hub (5), audit log (6), branch CRUD (7), P&L (56) have no API calls. 3 `alert()` stubs.
LabAdminDashboard | 8-18 | 11 / 8 | stats, shifts, commissions, settle, profiles, discount | Shift builder (9), activity (10), reconciliation (11), dues ledger (12), payout batch (14), analytics (15), PHC (16), inventory (17), incidents (18): read-only or local. 3 `alert()`.
TechnicianWorkstation | 19-27 | 7 / 5 | results, orders, verify, update result | Accessioning (21), rejection/redraw (25), shift handover (26), QC entry (24), critical notify (27) not wired. QC runs API exists but is unused here.
FrontDeskWorkstation | 28-37 | 34 / 36 | profiles, patients, create patient, doctors, order, history | Collection coordination (34), report pickup (35), dues collection (36), cash close (37) need check. 3 `alert()`. 1842 lines, one file.
DoctorPortal | 38-43 | 7 / 3 | orders, commissions, create order | Analytics (42), profile and signature (43), roster (40) need check.
PatientPortal | 44-48 | 5 / 3 | orders | Registration and booking (45), GPS (46), report download (47), biomarker trends (48) need check.
PathologistWorkstation | 49-52 | 7 / 6 | orders, results, sign | Narrative studio (51), critical notification log (52) need check.
PhlebotomistWorkstation | 53-54 | 4 / 3 | specimens, confirm collection | Route, bedside barcode scan, reject at bedside need check.
CorporateFinanceWorkstation | 55 | 5 / 3 | commissions, settle | B2B client invoices and statements have no API.
UniversalAuthGateway / Settings | 57-58 | 8 / 8 | login | MFA, PIN, settings save have no API.
SystemContingencyConsole | 59 | 5 / 2 | none (offline queue in api.js) | Sync flow untested from UI.
PublicVerifyPortal | 60 | 1 / 1 | none | Verify must call a backend endpoint (not found in `core/urls.py`).

Missing API surfaces seen in `core/urls.py`: audit log, inventory, B2B clients/invoices, user settings, public verify, notifications, rejection/redraw, reconciliation, payout batches.

## Phase plan
Phase | Scope | Status
---|---|---
18 | Click-level audit of all 60 pages per role with a Playwright or vitest smoke script, produce `lab-screens-gap-audit.md` | Done (static + API, no browser pass), see `lab-screens-gap-audit.md`
19 | Role enforcement plus Super Admin pages 1-7, 56 | Done (API smoke tested, 10 Django tests; no browser click-through)
20 | Lab Admin pages 8-18 | Done (API smoke tested, 20 Django tests; no browser click-through)
21 | Technician pages 19-27 | Done (API smoke tested, 31 Django tests; no browser click-through)
22 | Front Desk pages 28-37 (no payment gateway, no SMS) | Done (API smoke tested, 13 Django tests; no browser click-through)
23 | Doctor and Pathologist (38-43, 49-52) | Done (API smoke tested, 20 new Django tests; no browser click-through)
24 | Patient and Phlebotomist (44-48, 53-54) | Done (API smoke tested, 21 new Django tests; no browser click-through, no real device GPS test)
25 | Corporate finance, auth/settings, offline, public verify (55, 57-60) | Done (API smoke tested, 47 new Django tests, 164 in total; no browser click-through)
26 | Full role regression, browser click-through, final handover | Done
27 | Hardening and form-level browser tests | Done

## How a phase is built
1. Spec folder `.kiro/specs/lab-screens-NN-name/{requirements,design,tasks}.md`. Approval gates apply unless the user waives them.
2. Backend: model plus migration (generated, never hand-edited), service, serializer, ViewSet, scoped by branch and role, one test per behaviour.
3. Seed: extend `seed_data` idempotently, document in `docs/SEED_DATA.md`.
4. Frontend: add functions to `services/api.js`, replace local-state and `alert()` stubs with API calls, no dead buttons.
5. Verify: targeted pytest, `python tests/test_all_roles_end_to_end.py`, `npm run build`, manual role walkthrough.
6. Append "As built" block here, then commit one feature per commit, stage files individually, no push.

## Risks
- Docker was not running at audit time, so nothing was executed.
- Handover docs show mojibake (encoding). Treat as display only.
- `FrontDeskWorkstation.jsx` is 1842 lines, so edits need targeted ranges.
- Untracked: `.kiro/`, `graphify-out/`. Modified: `.gitignore`. Not mine, do not stage.

## Phase log
### Phase 18 (audit)
Done: `tests/audit_buttons.py`, `tests/audit_roles.py`, `docs/audit-buttons.md`, `docs/audit-role-matrix.md`, `lab-screens-gap-audit.md`, `docs/DB_SCHEMA.md`. Both scripts rerun with identical output; no `AUDIT-` rows left.
Result: 16 pages Built, 33 Gap, 11 Missing. 21 dead buttons.
Open: browser click-through not done. `GET /api/auth/me/` returns 400.
Risky: ALL roles can read and write ALL endpoints (no DRF role permissions). Phase 19 must start with this before more features, since later phases add finance and audit data.
Needs `pip install requests` in the venv for the audit script.

### Phase 19 (role enforcement and Super Admin)
Done:
- Real auth: DRF token (`authtoken`), `Authorization: Token x`. Login, logout and `auth/me` fixed. Every view was `AllowAny` before; now `IsAuthenticated` plus `RoleAccess` (`apps/accounts/permissions.py`) with branch, doctor and patient scoping (`BranchScopedMixin`). Only login, health ping and maintenance are public.
- New role `FINANCE` (seed finance user uses it). New `compliance.AuditLog` (insert only) and `log_action` helper. Logged: login, user, branch, profile, analyte and rule changes, discount change, order verify and sign, commission settle, HL7 ingest, audit export.
- New endpoints: `commission-rules`, `reference-intervals`, `audit-log` (+`export`), `reports/consolidated-pnl`, `hl7/messages`, user `set_password` and `deactivate` with last Super Admin guard.
- `SuperAdminDashboard.jsx` rewritten: pages 1 to 7 and 56 all use live API, no `alert()`.
- Tests: `apps/accounts/test_permissions.py` (10 tests, run `docker compose exec web python manage.py test apps.accounts.test_permissions`). `tests/audit_roles.py` now uses tokens.
Open:
- No browser click-through of the new UI (only `docker compose build frontend` and API smoke tests).
- `sign_report` PIN check is weak (`pin != '1234' and len(pin) < 4`), not touched. Fix with Pathologist phase.
- Legacy scripts in `tests/` (`run_e2e_verification`, `test_screen_specifications_e2e`, `test_all_roles_end_to_end`) do not call the API, so they say nothing about role enforcement.
- Patients with no `registered_branch` are hidden from branch staff. Cross-branch patient lookup (page 30) needs a decision.
- Token has no expiry (shortcut, upgrade with MFA in phase 25).
Risky: other workstations were smoke tested at API level only (receptionist order, tech, pathologist, phlebotomist, doctor, finance). Click them in a browser before relying on them.

### Phase 20 (Lab Admin pages 8 to 18)
Done:
- Models (generated migrations): `PayoutBatch`, `DailyCashClose`, `InventoryItem`, `DoctorCommissionEntry.payout_batch`.
- `apps/shifts/rules.py`: overlap, 12 h rest, 48 h per ISO week, 6 consecutive days. `ShiftRosterViewSet` validates, has `week` and `publish_week`.
- `core/views_labadmin.py`: branch dashboard, technician activity, reconciliation (closes once per day, variance over PKR 100 raises an incident), dues ledger with aging, test analytics, PHC readiness and bundle, inventory (receive, consume, purchase order CSV), payout batches (atomic, CSV).
- `InvoiceViewSet.collect` (pages 12 and 36), `commissions/summary`, `incidents/{id}/resolve` (needs root cause and CAPA).
- `LabAdminDashboard.jsx` rewritten on live data for pages 8 to 18 plus discount policy. Dead buttons fixed.
- Tests: `apps/shifts/test_rules.py` (7), `apps/finance/test_finance.py` (20). Run `docker compose exec web python manage.py test apps.shifts apps.finance apps.accounts`.
Open (spec features not built, see requirements out-of-scope list): shift swap workflow, reminder cadence and write-off (12), commission disputes (13), approval step for payouts (14), PHC evidence uploads and validity windows (16), FEFO lots and analyzer consumption and cold-chain sensors (17), automatic incident sources and SLA timers (18), refunds, petty cash and opening float (11).
Known limits: list endpoints are paginated at 50, so the unsettled commission list and users list show the first 50 only (add `page_size_query_param` if this matters). PHC readiness shows real gaps in seed data (licence expiry in the past, staff without registration numbers). Purchase order suggests 2 x reorder level.
Risky: no browser click-through yet.

### Phase 21 (Technician pages 19 to 27)
Done: see `.kiro/specs/lab-screens-21-technician/`. New: `CriticalNotification` table, `apps/compliance/westgard.py`, `apps/clinical/result_rules.py`, `core/views_bench.py`, specimen accession and reject actions (reject creates a redraw specimen), `results/{id}/enter` with reference range, critical and delta flags, QC record with Westgard and lock, shift clock in and out with handover rules. `TechnicianWorkstation.jsx` rewritten.
Tests: `apps/compliance/test_westgard.py`, `apps/clinical/test_bench.py`. Run `docker compose exec web python manage.py test apps.compliance.test_westgard apps.clinical.test_bench`.
Open: out-of-scope list in the spec (late clock-in approval, per-analyte stability, smear workflow, plausibility and AMR rules, QC target admin, L-J chart, patient SMS, 30 minute critical SLA timer). The delta check only compares against any earlier numeric result for the patient (released or not).
Risky: no browser click-through. The seed data has old timestamps, so the worklist shows large elapsed times.

### Phase 22 (Front Desk pages 28 to 37)
Constraint from the owner: no payment gateway integration and no SMS or WhatsApp alerts. Payments are recorded by the cashier (reference required for card and wallet lines). Report delivery is physical pickup only.
Done: see `.kiro/specs/lab-screens-22-frontdesk/`. New `core/views_frontdesk.py`, `FrontDeskDesk.jsx`. `confirm_collection` now needs PENDING_DRAW state (the phlebotomist screen will see 409 for other states). No schema change.
Tests: `apps/finance/test_frontdesk.py`.
Open: not built list in the spec (chair board, no-show, signature pad, supervisor authentication, deposit task, POS batch reconciliation, refunds). Pickup state is derived from audit log rows. Seed dates are old, so token numbers only exist for orders created today.
Risky: no browser click-through. The existing POS tab still has demo default amounts in its cash and card inputs.

### Phase 23 (Doctor and Pathologist)
Done: see `.kiro/specs/lab-screens-23-doctor-pathologist/`. Includes five real bugs fixed (broken email imports, report sent before signing, fixed signer name and fake authenticity code, PIN in the offline queue, client-set order total).
Behaviour change: signing now needs the pathologist's account password (not PIN 1234). Seed password is `MedLab2026!`.
Tests: `apps/clinical/test_clinician.py`. Run `docker compose exec web python manage.py test apps.clinical.test_clinician`.
Open: out-of-scope list in the spec. The public verification code on the PDF QR is still the order number URL, real tamper-proof codes are phase 25. Email on signing uses the existing SMTP service (console or SMTP backend), not SMS.
Risky: no browser click-through. The seed has 1 critical hold in the pathologist queue (order 99214), signing it needs a notification first.
Reminder: after pulling migrations run `docker compose restart web` (the entrypoint applies them), otherwise endpoints return 500 for the missing column.

### Phase 24 (Patient and Phlebotomist)
Done: see `.kiro/specs/lab-screens-24-patient-phlebotomist/`. New table `HomeCollectionRequest`. Patient portal, booking with slots and fee rule, tracking by polling, report vault, share link, biomarker trends, rider app, desk dispatch.
Tests: `apps/clinical/test_patient.py`. Run `docker compose exec web python manage.py test apps.clinical.test_patient`. After pulling run `docker compose restart web` to apply migrations.
Open: out-of-scope list in the spec.
Risks to review (found, not fixed):
- Self registration has no phone or email verification, so anyone can create accounts (rate limit 10 per hour per IP only).
- Order creation at the POS (`create_order_with_billing`) accrues a fixed 15 percent commission and ignores `DoctorCommissionRule`. `calculate_doctor_commission_task` may also accrue on verify. Check for double or wrong commission before using payouts for real money.
- `ProfileViewSet` returns `max_discount_percentage` to doctors and patients (internal pricing policy).
- The sign-in screen pre-fills the demo password and lists demo users. Remove before any real deployment.
- Order numbers at the POS use `count()+10001`, which can collide under concurrent requests.
- Rider position is trusted as sent (range checked only), the browser Geolocation API needs HTTPS on real devices.

### Phase 25 (Corporate finance, auth, offline, public verification)
Done: see `.kiro/specs/lab-screens-25-finance-auth-system/`. Includes the commission engine fix (rules based, once per order, after release and payment), real offline sync (the old one was a mock that said APPLIED to everything), expiring tokens, lockout, TOTP, password reset by email, account page, maintenance read-only mode, public report verification with tamper detection.
Tests: run all modules with
`docker compose exec web python manage.py test apps.accounts.test_permissions apps.accounts.test_auth apps.shifts.test_rules apps.finance.test_finance apps.finance.test_frontdesk apps.finance.test_b2b_commission apps.compliance.test_westgard apps.clinical.test_bench apps.clinical.test_clinician apps.clinical.test_patient apps.clinical.test_public_sync`.
Closed from Phase 24 risks: commission engine, sign-in demo password leak in the error message, collision-free order numbers are NOT fixed (still `count()+10001` at the POS).
Open: out-of-scope list in the spec. Throttles and lockout counters use the Redis cache, so flushing Redis clears lockouts. TOTP secrets are protected by the Django SECRET_KEY (rotate the key and users must re-enrol). PASSWORD_RESET_URL and PUBLIC_VERIFY_BASE default to localhost:3000, set them for production. The email backend decides whether reset mails actually leave the server.
Risky: no browser click-through of any phase 19 to 25 screen. Seeded patients that were billed before phase 25 still show old commission entries created by the 15 percent rule.

### Phase 26 (regression, browser pass, final handover)
Done:
- `tests/e2e_lifecycle.py`: 38 live checks. Register, order, collect, accession, results, verify, sign, public verification, doctor PDF, commission, pickup, corporate claim and payment, patient self registration, home visit with tracking, sync rejection, role negatives. Deletes what it creates.
- `tests/ui/click_through.mjs`: signs in as all 9 demo roles in Chrome and visits every workstation and every tab it is allowed to see (about 160 clicks). Fails on page errors, HTTP 5xx or 403 responses, blank screens and error banners. It does not click buttons that change data.
- First browser run found real defects that no API test could see, now fixed: the receptionist, finance, lab admin and super admin menus offered screens their server roles cannot use (patient portal, doctor portal, phlebotomist, front desk for finance), each showing a permission error. `ROLE_WORKSTATION_MAP` now matches the server. Every role also gets Account and Security.
- Header showed a hard-coded "HL7 Stream Active (12ms)" and a search box that did nothing. Replaced by a real server status badge (`ServerStatusBadge.jsx`, pings the health endpoint every 15 s). Page titles in the header carried wrong page numbers, corrected.
- `docs/RUNBOOK.md`: start, seed, test, deployment settings.

Final state: all 60 pages have a working screen on live data. Gaps by design (see each phase spec for the full lists): AI OCR on patient registration (page 29), biometric and kiosk PIN login, SMS and WhatsApp, payment gateways and insurer export formats, shift swaps, dues reminders and write offs, PHC evidence uploads, FEFO stock lots, geo-fenced booking and ETA, per-device session list.
Known risks (carry forward):
1. The browser pass clicks navigation only. Forms that change data (create order, sign report, close cash drawer, B2B payment) were exercised through the API tests and `e2e_lifecycle.py`, not by a person typing into the forms. Do one manual pass on those before go-live.
2. Real GPS (browser geolocation needs HTTPS), real email delivery, a real authenticator app, and a phone-size layout were never tried.
3. POS order numbers use `count()+10001` and can collide under concurrent requests.
4. The `ProfileViewSet` exposes `max_discount_percentage` to doctors and patients.
5. `apps/accounts/management/commands/seed_data.py` is an older duplicate of `core/management/commands/seed_data.py` and is never run. Delete it when convenient.
6. Redis holds lockout counters, throttles and the maintenance switch. Flushing it resets them.
7. The legacy scripts in `tests/` named in `docs/RUNBOOK.md` give false assurance. Remove or rewrite them.

### Phase 27 (hardening and form tests)
Done: see `.kiro/specs/lab-screens-27-hardening/`. Closed risks 3 (POS number collisions), 4 (discount ceiling exposed) and 5 (duplicate seed file) from the phase 26 list.
Real bug found by typing into the front desk form: registering a patient returned HTTP 500 whenever any patient had ever been deleted (MR number came from a row count in three places). Fixed in `Patient.save`.
Browser form tests: `cd tests/ui; npm run forms` (7 scenarios, they clean up after themselves). Registration is rate limited to 10 per hour per address, if that test fails with "registration rejected" clear the cache (`docker compose exec web python manage.py shell -c "from django.core.cache import cache; cache.clear()"`).
Totals now: 169 Django tests, 38 lifecycle checks, about 160 navigation clicks, 7 form scenarios.
Still open: risks 1 and 2 of the phase 26 list (forms for signing, cash close, B2B payment, QC and the rider app only tested by API, real GPS, email, authenticator app and phone layout never tried), risks 6 and 7 (Redis state, legacy `tests/` scripts that print success without calling the API).

### Phase 28 (remaining form tests and legacy warnings)
`tests/ui/forms.mjs` now has 12 scenarios. Added: pathologist signs through the dialog (real password), front desk closes the cash drawer with a note count, finance records a corporate client payment, technician saves a QC run, phlebotomist completes a home visit (start, arrive, identity, tube scan, temperature). Each builds its data through the API and removes it afterwards (database cleanup uses `docker compose exec web python manage.py shell`, so the stack must be run with docker compose). Run twice in a row with no leftovers.
The four legacy scripts in `tests/` print a warning that they make no API calls.
Closed from the phase 26 risk list: risk 1 (data changing forms tested only by API) except the forms that were not in scope: shift roster edit, incident logging, user edit and password reset, B2B claim approval and PHC download. Risk 7 reduced to a warning banner.
Still open: real GPS and HTTPS, real email delivery, a real authenticator app, phone-size layout, Redis state (risk 6).
