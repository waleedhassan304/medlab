# Lab Screens Gap Audit (Phase 18)

Evidence: `docs/audit-buttons.md` (static scan of 13 `.jsx` files), `docs/audit-role-matrix.md` (live API, Docker stack up, 9 seeded roles). **No browser click-through was done**, so every status is `static` (code reading and API calls), not `browser-verified`.
Status: Built = UI wired to API. Gap = UI exists, some buttons dead or local-only. Missing = no backend for it.

## Cross-cutting findings
1. **(Fixed in Phase 19)** **No server-side role gating.** All 9 roles got 200 on all 15 endpoints and could create a patient (`audit-role-matrix.md`). Only the React role map restricts access. Fix in Phase 19: DRF permission class per ViewSet, queryset scoped by `assigned_branch`.
2. **21 buttons have no handler** (list below). **1 more** (`Digitally Sign & Release STAT Alert`, Pathologist) only changes local state.
3. `GET /api/auth/me/` returns 400 for a plain GET with session cookie. Check in Phase 19.
4. No endpoint for: audit log, inventory, B2B invoices, user settings, public verify, notifications, reconciliation, payout batches.
5. Only 27 functions in `services/api.js`. Most tabs show seed JSON or local state.

## Dead buttons (file, line, label, spec page)
File | Line | Label | Page | Phase
---|---|---|---|---
SuperAdminDashboard | 213 | + Create New Profile / Analyte | 2 | 19
SuperAdminDashboard | 292 | + Add Doctor Commission Agreement | 4 | 19
SuperAdminDashboard | 340 | Export PHC Audit Bundle | 6 | 19
LabAdminDashboard | 236 | + Publish New Weekly Roster | 9 | 20
LabAdminDashboard | 346 | Download PHC Audit Bundle (ZIP) | 16 | 20
LabAdminDashboard | 386 | + Generate Vendor Purchase Order | 17 | 20
TechnicianWorkstation | 281 | Log QC Calibration Sign-off | 24 | 21
TechnicianWorkstation | 295 | Reconnect Sockets | 59 | 25
PathologistWorkstation | 226 | View Cumulative Delta History | 50 | 23
PathologistWorkstation | 229 | Digitally Sign & Release STAT Alert (local only) | 52 | 23
DoctorPortal | 134 | Batch Download (ZIP) | 40 | 23
DoctorPortal | 167 | View PDF | 40 | 23
DoctorPortal | 235 | Download Tax Statement PDF | 41 | 23
PatientPortal | 85 | Generate 48-Hour Clinician Share Link | 47 | 24
PatientPortal | 106 | Download Signed PDF | 47 | 24
PhlebotomistWorkstation | 169 | Google Maps GPS | 53 | 24
CorporateFinanceWorkstation | 134 | Export FBR Tax Schedule | 55 | 25
CorporateFinanceWorkstation | 199 | Create Corporate Invoice | 55 | 25
SystemContingencyConsole | 120 | Scan Another Barcode | 59 | 25
SystemContingencyConsole | 123 | Return to Active Worklist | 59 | 25
SystemContingencyConsole | 148 | Download SOP PDF | 59 | 25

## Page matrix
Page | Role | Status | Evidence | Phase
---|---|---|---|---
1 Global dashboard | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
2 Test catalog | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
3 RBAC and users | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
4 Commission rules | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
5 HL7 and API hub | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
6 Audit log | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
7 Branch hub | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
8 Branch dashboard | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
9 Shift builder | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
10 Technician activity | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
11 Reconciliation | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
12 Dues ledger | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
13 Commission ledger | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
14 Bulk payout | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
15 Analytics | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
16 PHC hub | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
17 Inventory | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
18 Incidents and CAPA | Lab Admin | Built (phase 20, API-tested, see handoff for omitted sub-features) | see Phase 20 log | done
19 Shift login and bench | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
20 Active shift dashboard | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
21 Accessioning | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
22 Pending worklist | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
23 Result entry and delta | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
24 QC monitor | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
25 Rejection and redraw | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
26 Shift handover | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
27 Preliminary and critical notify | Technician | Built (phase 21, API-tested, omissions in spec) | see Phase 21 log | done
28 Front desk dashboard | Receptionist | Built (phase 22, API-tested, no gateway or SMS by instruction) | see Phase 22 log | done
29 Registration and OCR | Receptionist | Built | `createPatient` (OCR not checked) | 22
30 Returning patient | Receptionist | Built | `getPatients` | 22
31 Test ordering | Receptionist | Built | `createOrderWithBilling` | 22
32 POS checkout | Receptionist | Built | split payments in order call | 22
33 Receipt and token | Receptionist | Built (phase 22, API-tested, no gateway or SMS by instruction) | see Phase 22 log | done
34 Collection coordination | Receptionist | Built (phase 22, API-tested, no gateway or SMS by instruction) | see Phase 22 log | done
35 Report pickup | Receptionist | Built (phase 22, API-tested, no gateway or SMS by instruction) | see Phase 22 log | done
36 Dues collection | Receptionist | Built (phase 22, API-tested, no gateway or SMS by instruction) | see Phase 22 log | done
37 Cash close | Receptionist | Built (phase 22, API-tested, no gateway or SMS by instruction) | see Phase 22 log | done
38 Doctor overview | Doctor | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
39 CPOE | Doctor | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
40 Result roster | Doctor | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
41 Commission statements | Doctor | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
42 Analytics | Doctor | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
43 Profile and signature | Doctor | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
44 Patient home | Patient | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
45 Registration and booking | Patient | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
46 GPS tracking | Patient | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
47 Report vault | Patient | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
48 Biomarker trends | Patient | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
49 Pathologist dashboard | Pathologist | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
50 Verification and signing | Pathologist | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
51 Narrative studio | Pathologist | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
52 Critical management | Pathologist | Built (phase 23, API-tested, omissions in spec) | see Phase 23 log | done
53 Phlebotomist dashboard | Phlebotomist | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
54 Bedside scan | Phlebotomist | Built (phase 24, API-tested, omissions in spec) | see Phase 24 log | done
55 B2B billing | Finance | Built (phase 25, API-tested; biometric, kiosk PIN and SMS out of scope) | see Phase 25 log | done
56 Consolidated P and L | Super Admin | Built (phase 19, API-tested) | see Phase 19 log | done
57 Auth, MFA, biometric | Universal | Built (phase 25, API-tested; biometric, kiosk PIN and SMS out of scope) | see Phase 25 log | done
58 Settings | Universal | Built (phase 25, API-tested; biometric, kiosk PIN and SMS out of scope) | see Phase 25 log | done
59 Offline and maintenance | Universal | Built (phase 25, API-tested; biometric, kiosk PIN and SMS out of scope) | see Phase 25 log | done
60 Public QR verify | Public | Built (phase 25, API-tested; biometric, kiosk PIN and SMS out of scope) | see Phase 25 log | done

Totals at Phase 18: Built 16, Gap 33, Missing 11. After Phase 19: pages 1 to 7 and 56 are Built. After Phase 20: pages 8 to 18 are Built with the omissions listed in the handoff (none browser-verified). After Phase 26 all 60 pages are Built and a browser pass (navigation only) found no errors. After Phase 25: pages 55 and 57 to 60 built. After Phase 24: pages 44 to 48, 53 and 54 built. After Phase 23: pages 38 to 43 and 49 to 52 built. After Phase 22: pages 28 and 33 to 37 built under the no gateway and no SMS rule. After Phase 21: pages 19 to 27 are Built with omissions listed in the Phase 21 spec. (static judgement, not click-tested).

## Planned schema (confirmed against audit)
All ten items in `docs/DB_SCHEMA.md` section 2 stay. None dropped. Pages 12, 15, 48, 56 stay query-only, no new tables.
