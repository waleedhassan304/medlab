# Requirements: Phase 23, Doctor and Pathologist (pages 38 to 43, 49 to 52)

**Status:** Approved (user waived gates). Constraint: no SMS, WhatsApp or payment gateway.

## Acceptance Criteria
- [x] 38 Doctor overview from the doctor's own orders, results and commission.
- [x] 39 CPOE uses the real profile catalog, the doctor is forced as referrer, price is computed on the server.
- [x] 40 Result roster scoped to the doctor, View PDF, batch ZIP (max 25 released reports), cumulative trend with drift flag.
- [x] 41 Commission list and a monthly statement PDF.
- [x] 42 Analytics: referrals by month, top tests, abnormal rate.
- [x] 43 Own profile fields and signature image upload (PNG or JPEG, 1 MB). Role and branch cannot be edited.
- [x] 49 Pathologist queue by category (critical hold, delta, routine), STAT first.
- [x] 50 Sign needs password re-entry (replaces the sandbox PIN 1234), VERIFIED state, blocks on unnotified critical values (reason of 10+ characters to override), blocks on open QC reject, stamps verified_by and verified_at on every result.
- [x] 51 Narrative stored on the order and printed on the PDF. Editable only before signing.
- [x] 52 Critical value log and notify desk with read-back.

## Fixed on the way
- `verify_order` and `sign_report` imported email functions that do not exist (HTTP 500 when a critical result or a patient email existed). Now use the existing task and service class.
- The report PDF and email were generated at technician verification, before any pathologist signature. They are now generated at signing, and the PDF names the actual signer (it printed a fixed name before).
- The sign endpoint returned a hard-coded authenticity code. Removed. Real code arrives with public verification in phase 25.
- The offline queue stored the signature PIN in localStorage and could replay a signature later. The signing call is no longer queued.
- A client could send its own `total_amount` when creating an order. The server now always uses the sum of profile prices.

## Out of scope
Prevalence alerts and referral heatmaps (42), doctor clinic address and letterhead (43), acknowledgement of critical alerts by the doctor (needs a field), amendment and addendum of signed reports, image or histopathology attachments (51), batch sign of routine cases, delegated sign-off.
