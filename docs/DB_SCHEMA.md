# MedLab LIMS Database Schema

Database: PostgreSQL 16. Models live in `apps/<app>/models.py`. Migrations are generated with `makemigrations`, never hand-edited.
Section 1 is the current schema (read from the models on `main`, commit 71f6590). Section 2 lists the only additions planned, each tied to a spec page. Update this file in the same commit as any model change.

## 1. Current schema

### accounts
`User` (extends `AbstractUser`)
- role (`RoleChoices`: SUPER_ADMIN, LAB_ADMIN, FINANCE, PATHOLOGIST, TECHNOLOGIST, TECHNICIAN, RECEPTIONIST, PHLEBOTOMIST, REFERRING_DOCTOR, PATIENT; default TECHNICIAN), employee_id (unique, null), cnic, council_registration_number, phone_number
- assigned_branch FK `branches.Branch` (SET_NULL), is_mfa_enforced, digital_signature (image), mfa_secret (signed TOTP secret, empty when off), preferences (JSON)

### branches
`Branch`: code (unique), name, branch_type, city, address, phone, email, phc_license_number, phc_license_expiry, daily_capacity, is_active, created_at

### catalog
- `Department`: name (unique), code (unique), description, head_of_department FK User
- `Profile` (orderable test or panel): code (unique), name, department FK, standard_price, max_discount_percentage, loinc_code, specimen_type, turnaround_minutes, is_auto_verify, is_active
- `Analyte`: profile FK (null), department FK, code (unique), name, unit, loinc_code, decimal_precision, default_price, delta_check_threshold, delta_timeframe_hours
- `ReferenceInterval`: analyte FK, gender, age_min_years, age_max_years, normal_low/high, critical_low/high, text_range

### clinical
- `Patient`: mr_number (unique), full_name, father_or_husband_name, gender, date_of_birth, age_years, cnic (indexed), phone_number (indexed), secondary_phone, email, address, city, known_allergies, clinical_history, registered_branch FK, user_account 1:1 User (portal login), created_at
- `DiagnosticOrder`: order_number (unique), patient FK, branch FK, referring_doctor FK User, doctor_name_free_text, priority, status, clinical_notes, icd10_code, profiles M2M, analytes M2M, order_items_json, security_code (unique, public MED-XXXX-XXXX), report_hash (SHA-256 of signed results), narrative_report, total_amount, discount_amount, net_payable, created_at
- `Specimen`: barcode (unique), order FK, tube_type, department FK, collector FK User, collected_at, received_at_bench, technician_receiver FK User, status, rejection_reason, rejection_code
- `HomeCollectionRequest`: patient FK, branch FK, order 1:1 DiagnosticOrder (null), address, scheduled_slot (indexed), phlebotomist FK User (null), status (REQUESTED, ASSIGNED, EN_ROUTE, ARRIVED, COLLECTED, CANCELLED), latitude, longitude, location_updated_at, created_at
- `Result`: specimen FK, analyte FK, measured_value, numeric_value, unit, reference_range_display, is_critical_high, is_critical_low, is_abnormal, delta_flag, delta_previous_value, technician FK, verified_by FK, verified_at, created_at

### finance
- `CorporateClient`: name (unique), client_type, contract_discount_pct, credit_limit, contact_email, is_active
- `Invoice`: corporate_client FK (null), claim_status, employee_ref, preauth_ref, invoice_number (unique), order 1:1 DiagnosticOrder, patient FK, branch FK, cashier FK, gross_amount, discount_amount, discount_reason, net_amount, paid_amount, dues_amount, is_fully_paid, created_at
- `Payment`: invoice FK, amount, payment_method, transaction_reference, created_at
- `DoctorCommissionRule`: doctor FK, rule_type, percentage_rate, flat_fee_per_profile, minimum_invoice_threshold, is_active
- `DoctorCommissionEntry`: doctor FK, order FK, invoice FK, billed_amount, commission_earned, is_settled, settlement_reference, payout_batch FK (null), created_at
- `PayoutBatch`: reference (unique), created_by FK User, total_amount, entry_count, created_at. One bulk settlement run (page 14).
- `DailyCashClose`: branch FK, business_date, expected_amount, counted_amount, variance, notes, closed_by FK User, closed_at. Unique (branch, business_date). Expected = that day's CASH payments for the branch.

### shifts
- `ShiftRoster`: staff_member FK, branch FK, department FK, date (indexed), shift_type, bench_name, is_published
- `ShiftAttendance`: roster 1:1, clock_in_time, clock_out_time, is_late, overtime_hours, handover_notes

### compliance
- `QualityControlRun`: analyte FK, control_lot_number, control_level, target_mean, standard_deviation, measured_value, z_score, westgard_rule_evaluation, is_in_control, technician FK, corrective_action, created_at
- `InventoryItem`: branch FK, name, sku, lot_number, unit, quantity, reorder_level, expiry_date (null), requires_cold_chain, created_at. One row per lot, unique (branch, sku, lot_number).
- `CriticalNotification`: result FK, notified_user FK (null), recipient_name, notified_by FK, method (PHONE, EMAIL, IN_PERSON), read_back_confirmed, created_at. Legal record that a critical result was communicated.
- `AuditLog` (insert only, `save()` on existing row and `delete()` raise): actor FK User (SET_NULL), actor_role, action (indexed), entity_type, entity_id, detail JSON (ids and field names only), branch FK, created_at (indexed)
- `AdverseIncident`: incident_number (unique), branch FK, severity, title, description, immediate_action_taken, root_cause_analysis, capa_plan, reported_by FK, is_resolved, created_at

### Library tables
`authtoken_token` (DRF): one API token per user, created at login, deleted at logout, password reset and deactivation.

### Relationships
```
Branch 1-* User(assigned_branch), Patient, DiagnosticOrder, Invoice, ShiftRoster, AdverseIncident
Patient 1-* DiagnosticOrder 1-1 Invoice 1-* Payment
DiagnosticOrder 1-* Specimen 1-* Result *-1 Analyte *-1 Profile *-1 Department
Invoice + DiagnosticOrder + doctor(User) -> DoctorCommissionEntry
ShiftRoster 1-1 ShiftAttendance
```

## 2. Planned additions (only where a spec page has no storage)
Nothing here exists yet. Each item is created in the phase named, and only if the Phase 18 audit confirms the page cannot be served by current tables. Anything computable from existing rows (analytics, P&L, dues ledger, biomarker trends, B2B statements) gets a query, not a table.

Table or field | Phase | Page | Why it is needed
---|---|---|---

Out of scope for new tables: rejection and redraw (use `Specimen.status` and `rejection_*`), shift handover (`ShiftAttendance.handover_notes`), PHC hub (`Branch.phc_*`), commission rules UI (`DoctorCommissionRule`), HL7 hub (no storage, logs only).

Built in Phase 20: `InventoryItem`, `DailyCashClose`, `PayoutBatch` (+ `DoctorCommissionEntry.payout_batch`). Not built: refunds, petty cash, opening float, stock lots with FEFO, reminders and write-offs, evidence documents.
Built in Phase 21: `CriticalNotification`. Rejection and redraw use `Specimen` (status REJECTED, rejection_code) plus a new `Specimen` row in PENDING_DRAW on the same order.
Built in Phase 23: `DiagnosticOrder.narrative_report`. A pathologist signature is recorded as `Result.verified_by` and `verified_at` plus an `order.sign` audit entry.
Built in Phase 24: `HomeCollectionRequest`. A cancelled home order keeps its invoice with dues set to 0.
Built in Phase 25: all remaining planned items. Section 2 is now empty. Tokens: `authtoken_token.created` is checked against 12 hours. Offline sync idempotency keys are `AuditLog` rows with action `sync.applied`.

## Phase 29 addition: clinical_patientdocument

Columns: id, patient (FK Patient), kind (ID_CARD, INSURANCE, OTHER), file (private upload), original_name, uploaded_by (FK User, nullable), uploaded_at. Files are served only by the authenticated view /api/patient-documents/<id>/file/. Migration: clinical 0006.

## Phase 30 additions (compliance hub, migration compliance 0005)

- compliance_equipment: branch, department, name, serial_number (unique per branch), is_active.
- compliance_calibrationlog: equipment, performed_by, performed_at, passed, next_due, notes. Result entry and QC are locked (HTTP 423, CALIBRATION_LOCK) for a department that has equipment but no unit with a passing, in-date calibration.
- compliance_sopdocument (unique branch, title, version) and compliance_sopacknowledgement (unique sop, user).
- compliance_staffcredential: user, title, number, expiry_date.
- compliance_adverseincident.assigned_to (nullable FK User) for RCA tasks.

## Phase 31 additions (shift-based assignment, migration clinical 0007)

clinical_diagnosticorder gains three nullable FKs to User: assigned_phlebotomist, assigned_technician, assigned_pathologist. Set at order creation from the published rosters that cover the current time (and were not clocked out). Every 5 minutes the Celery task apps.shifts.tasks.reassign_shift_work moves open work off anyone with less than 30 minutes of shift left to the least loaded person on shift with more time. Each move is an AuditLog row (order.reassigned).

## Phase 33 additions (finance operations)

- finance_expense: branch, category, description, amount, spent_on, recorded_by. Included in the consolidated P&L (expenses, net_profit).
- finance_commissionagent: name, phone, percentage_rate, is_active.
- finance_agentcommissionentry: agent, order (one per order), billed_amount, commission_earned, is_settled, settlement_reference. Accrues when the order is DELIVERED and the invoice is paid in full.
- clinical_diagnosticorder.agent (nullable FK).
- accounts_user.bank_account_title and bank_iban: shown in the doctor payout CSV.
- Refunds add no table: a negative finance_payment plus a matching reduction of the invoice net and paid amounts.

## Phase 34 additions (specimen custody, migration clinical 0009)

- clinical_specimen: parent (self FK, aliquots), storage_location, stored_at, retain_until, disposed_at, disposed_by.
- clinical_specimenevent: specimen, event (COLLECTED, RECEIVED, REJECTED, ALIQUOTED, STORED, DISPOSED), actor, location, note, at. Written when a tube is collected, accessioned, rejected, split, stored or disposed. Tubes handled before this phase have no events.
- Aliquots have status PROCESSED, carry no results, and are ignored by the worklist, auto-verify and the report PDF.

## Phase 36 additions (cost and profit, migration catalog 0003)

catalog_profile.cost_price: what one test costs the lab. Copied into each order item (order_items_json.cost_price) when the order is made, so a later cost change does not rewrite past profit. Visible only to Super Admin, Lab Admin and Finance. Endpoints: /api/reports/test-profit/ and /api/reports/test-profit/<profile_id>/ (orders of one test).
