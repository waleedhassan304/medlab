# Requirements: Phase 25, Corporate Finance, Auth, Offline and Public Verification (pages 55, 57 to 60)

**Status:** Approved (user waived gates). Constraint: no SMS, WhatsApp or payment gateway.

## Acceptance Criteria
- [x] 55 Corporate and insurance clients (contract discount, credit limit). Claims are invoices linked to a client with employee ID and pre-authorization. Flow DRAFT, SUBMITTED, APPROVED or REJECTED (reason), resubmit, PAID. Contract discount applied once at approval. Duplicate and credit limit checks. Payments applied oldest approved claim first. Consolidated invoice preview and PDF, claims CSV export. Corporate receivables are excluded from patient dues and do not hold report pickup.
- [x] 57 Sign-in: tokens expire (12 h) and rotate at login, lockout after 5 failures (15 min), non-enumerating errors with no password hint, optional TOTP authenticator app (secret stored signed, codes single use, replay blocked), forgot password by email link (15 min, single use), enforced-MFA accounts flagged.
- [x] 58 Account and security page: profile, change password (policy validated, ends session), MFA setup and removal, display preferences (validated, STAT sound cannot be muted for bench staff), sign out everywhere.
- [x] 59 Offline sync is real: queued actions replay through the normal endpoints with their permission checks, idempotent by client id, statuses APPLIED, ALREADY_APPLIED, CONFLICT, REJECTED. Client keeps failed actions. Maintenance read-only mode (Super Admin switch, middleware returns 503 for writes). Downtime SOP PDF.
- [x] 60 Public verification by code: signing creates a MED-XXXX-XXXX code and a SHA-256 of the signed results. Public page shows authenticity, masked patient, pathologist, never values. A changed result flips the status to integrity failed. Certificate PDF, fraud report creates an incident. Rate limited.
- [x] Commission now follows `DoctorCommissionRule`: accrued once when the report is released and the invoice is fully paid, never changes after settlement. The hard-coded 15 percent at order creation is gone.

## Fixed on the way
- The sync endpoint was a mock that reported every action as APPLIED without doing anything, so the device could discard unsent data.
- Offline helpers queued actions even when the server had rejected them (for example a discount over the ceiling), and the POS then showed a success screen without an order number. Server rejections are now shown, only network failures queue.
- The login error revealed the demo password. Demo sign-in helpers are now controlled by `VITE_DEMO_LOGIN` (default on, set `false` for real use).
- The old "Auth Gateway" screen accepted any 4 digit kiosk PIN and showed a fake biometric match. Removed.

## Out of scope
SMS codes, biometric and kiosk PIN (hardware), per-device session list, password history of the last 5, X12 837 or insurer specific export, remittance advice import, contract rate cards per test, co-pay split, verification log table, CAPTCHA on the public page, snapshot of values on the public page (consent flag), TIERED commission rules.
