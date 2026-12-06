# Design: Phase 25

**Status:** Approved

Schema (generated migrations): `User.mfa_secret`, `User.preferences`; `DiagnosticOrder.security_code` (unique) and `report_hash`; `finance.CorporateClient`; `Invoice.corporate_client`, `claim_status`, `employee_ref`, `preauth_ref`.
Code: `core/authentication.py` (expiring token), `apps/accounts/mfa.py` (RFC 6238 with the standard library), `core/views_auth.py`, `core/views_system.py` (sync, maintenance, SOP), `core/middleware.py`, `apps/clinical/verification.py`, `core/views_public.py`, `core/views_b2b.py`, `apps/finance/commission.py`.
Decisions: replay of offline actions uses an in-process API client so every rule applies (shortcut noted in code). Idempotency keys are `AuditLog` rows (`sync.applied`). Maintenance state lives in the cache. Contract discount is applied to the claim at approval so payments and dues stay simple. One token per user, so per-device sessions need a session table later.
