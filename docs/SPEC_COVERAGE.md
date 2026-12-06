# Coverage against idea.md and lab_screen_specifications.md

Honest status after phase 28. "Done" means the flow works in the browser or API tests. "Partial" means the core flow works but part of what the document describes is missing. Items the owner excluded (payment gateways, SMS, WhatsApp) are marked Excluded.

## idea.md
| Section | Requirement | Status | Note |
|---|---|---|---|
| 2.1 | Multi-branch, master catalog, branch switching | Partial | Catalog is global and branches exist. Super Admin has no branch switcher in the UI (API accepts `?branch=`). |
| 2.2 | AI-OCR intake | Not built | |
| 2.2 | Duplicate prevention: search by ID before creating a record | Not built | Front desk can create a second record for the same CNIC or phone. |
| 2.2 | FHIR patient profiles | Not built | |
| 2.3 | Categories, profiles, analytes, LOINC | Done | |
| 2.4 | Barcode labels, chain of custody timestamps | Partial | Collection, accession and rejection are stamped. No transit, aliquoting, storage or disposal events. |
| 2.4 | Rejection codes notify front desk and the referring physician | Partial | Front desk sees the redraw request. The physician is not notified. |
| 3.1 | Dynamic pending worklist with historical baseline and live colour cues | Partial | Worklist and flags work. Flags appear after saving, not while typing. Baseline is shown only on delta failure. |
| 3.2 | HL7 machine interface | Partial | HL7 ingest endpoint exists (needs a login token now). No FHIR, no analyzer simulator or live worklist population test in this project phase. |
| 3.3 | Integrated calculators (eGFR, ASCVD, FLI, CURB-65) | Partial | Calculator code exists in `apps/clinical/calculators.py` but is not wired into result entry. |
| 3.4 | Levey-Jennings charts | Not built | Westgard rules and a QC table work. No chart. |
| 3.4 | Auto-verification | Not built | `Profile.is_auto_verify` exists but nothing uses it. |
| 4.1 | POS, discounts, split payments | Done | |
| 4.1 | Insurance claims electronic submission and remittance | Partial | Claims, approval, CSV export, manual payment. No standard claim format, no remittance import. |
| 4.1 | Online payments, wallets | Excluded | By instruction. |
| 4.2 | Multi-branch consolidation | Partial | Revenue, discounts, dues, commission per branch. No expenses. |
| 4.3 | Shift reports with patients attended and revenue per shift | Partial | Shifts, results entered, late and overtime. No patients attended or revenue per technician. |
| 4.3 | Test-wise analytics | Done | |
| 4.4 | Daily expense reports | Not built | There is no expense model. |
| 4.4 | Patient dues and doctor dues ledgers | Done | |
| 4.4 | Bulk settlement by bank file | Partial | Batch settle and CSV file. No bank file format, no API payout, no patient refunds. |
| 5.x | Doctor database, percentage and flat fee, ledgers | Done | TIERED rules and agent shares are not calculated. |
| 5.2 | Agent share model (marketing reps, B2B agents, test exclusions) | Not built | Only referring doctors. |
| 6.1 | HR credential repository with uploaded CNIC and degrees, expiry alerts | Partial | Registration numbers and branch licence expiry are checked. No document upload, no alerts. |
| 6.1 | SOP library with read receipts and training logs | Not built | Only the downtime SOP PDF. |
| 6.1 | Equipment calibration, maintenance schedule, lockout | Not built | |
| 6.1 | Incident and CAPA tracking | Done | No supervisor assignment of RCA tasks. |
| 6.1 | One click PHC audit bundle with rosters and checklists | Partial | JSON of five computed checks only. |
| 6.2 | Signed reports with QR verification | Done | |
| 6.3 | Immutable audit log with who, what, where, when | Done | |
| 6.3 | A required reason code ("why") for clinical modifications | Partial | Reason is required for some actions only (critical release, rejection). |
| 7.1 | AI sample inspection, NLP | Not built | Out of reach for this project. |
| 7.2 | IoT cold chain sensors | Not built | Only manual bag temperature at collection. |
| 7.3.1 | Doctor portal | Done | |
| 7.3.2 | Patient portal: self register, book, GPS, longitudinal graphs | Done | Online payments excluded. No ID document upload. |
| 8.2.1 | Custom roles and granular permissions screen | Not built | Ten fixed roles. Users, branches and catalog are editable. |
| 8.2.1 | SSO, webhook and external gateway settings | Not built | MFA by authenticator app is built. |
| 8.2.2 | Compliance and MSDS hub, inventory, CAPA | Partial | See 6.1. Inventory has alerts and purchase order CSV, no vendor records. |
| 8.2.3 | Sample rejection and aliquot router | Partial | Rejection with redraw. No aliquoting. |
| 8.2.5 | Patient billing, invoices and payments page | Not built | Patients cannot see their invoices. Easy next step. |

## lab_screen_specifications.md (60 pages)
All 60 pages have a working screen on live data. Each phase spec lists what was left out of its pages (`.kiro/specs/lab-screens-NN-*/requirements.md`). The largest omissions: shift swaps (9), reminders and write-offs (12), commission disputes (13), payout approval (14), PHC evidence (16), FEFO stock and analyzer consumption (17), automatic incident sources (18), kiosk PIN and biometric (19, 57), smear workflow and plausibility rules (22, 23), L-J chart and QC targets (24), SMS (25, 33 and others), chair board (34), signature pad (35), supervisor sign-off (37), prevalence analytics (42), coverage zones and ETA (45, 46), consent controlled public snapshot (60).

## Suggested order for the next phase
1. Patient billing page (8.2.5), duplicate patient check at registration (2.2), Super Admin branch switcher.
2. Levey-Jennings chart and wiring the calculators into result entry (3.3, 3.4).
3. Compliance hub: equipment register with calibration lockout, SOP library with read receipts, credential uploads (6.1). Largest block of work.
4. Expenses and the P&L (4.4).
