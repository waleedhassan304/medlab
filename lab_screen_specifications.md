# MedLab LIMS — Complete Screen Specifications, Wireframe Text, Frontend Logic & Backend Logic

> **How to read this document.** Each of the 60 screens keeps its original wireframe text (layout, copy, sample data). Every screen now also carries three engineering blocks: **Frontend Logic** (state, validation, interaction, real-time behaviour), **Backend Logic & API** (endpoints, business rules, state transitions, background jobs, events) and **Data, Permissions & Audit** (entities touched, permission codes, audit events, failure/edge cases). Cross-cutting rules that apply to many screens are defined once in **Part 0** below and referenced by section number (for example *"see 0.7.3"*).
>
> Sample values in wireframes (names, amounts, timestamps) are illustrative. Rules, formulas, thresholds and state names in the logic blocks are normative.

---

## Part 0: Platform Logic Reference (Shared by All Screens)

### 0.1 Conventions, Identifiers & Glossary

* **Time:** All timestamps stored as UTC (`timestamptz`); displayed in the user's branch time zone (default `Asia/Karachi`, PKT, UTC+5, no DST). Business-day cut-off for reports and reconciliation is the **branch-local calendar day** (00:00–23:59:59 PKT), not UTC.
* **Money:** Stored as integer minor units (paisa) in `bigint` with an ISO currency code (`PKR`). No floating point anywhere in the money path. Rounding rule for any computed amount (discount, commission, tax): **round half up to 2 decimals (to the paisa)**, applied once per line, never to a running total. Allocation of a discount across lines is pro-rata with the remainder paisa assigned to the highest-value line, so the lines always sum exactly to the header.
* **Identifier formats (all server-generated, never client-supplied):**
  | Entity | Format | Generation rule |
  | :--- | :--- | :--- |
  | Patient MRN | `MR-` + 6 digits (`MR-004521`) | Tenant-wide DB sequence; never reused, never recycled after merge or deletion |
  | Order | `ORD-<YYYY>-<n>` (`ORD-2026-99214`) | Per-tenant yearly sequence |
  | Invoice | `INV-<YYYY>-<n>` (`INV-2026-88122`) | Per-tenant yearly gap-free sequence allocated at *payment completion*, not at draft (so drafts never burn numbers). The short counter form `INV-88122` is the display alias |
  | Specimen (physical container record) | `SAMP-<n>` | Created at collection / accessioning |
  | Tube / aliquot barcode | `BC-<orderSerial>-<seq>` (`BC-99214-01`), Code 128 | One per tube; aliquots receive the next `<seq>`. One `SAMP-` record may be referenced by several barcodes; barcode is the scannable key |
  | Queue token | `<prefix>-<n>` (`P-042`, `A-045`, `F-012`, `R-009`) | Per-branch, per-day counter, resets at 00:00 branch time. Prefix = queue type (P phlebotomy, A registration, F fasting-STAT, R report pickup) |
  | Report authenticity code | `MED-XXXX-XXXX` (12 characters incl. hyphens) | Crypto-random from the unambiguous alphabet `23456789ABCDEFGHJKMNPQRSTUVWXYZ` (no `0 O 1 I L`), unique per tenant; collision re-roll |
  | Staff | `EMP-<n>`; Admin alias `ADM-<n>`; Doctor `DOC-<n>`; Branch `BR-<nn>` | Branch screen aliases such as `LHR-HUB-01` are display codes mapped 1:1 to `BR-<nn>` in the branch table (`branch.display_code`) |
* **Branch code mapping used in this document:** `BR-01` = `LHR-HUB-01` (Lahore Main), `BR-02` = `LHR-BR-02` (Gulberg), `BR-03` = `KHI-HUB-01` (Clifton), `BR-04` = `ISB-BR-01` (Blue Area), `BR-05` = `MUL-SAT-01` (Multan Nishtar).
* **Soft delete only:** Clinical, financial and identity records are never physically deleted by application code. "Delete/void/cancel" creates a reversal or tombstone row with reason, actor and timestamp.

### 0.2 Architecture & Deployment Mapping

* **Style:** Modular services behind one API gateway; every service is stateless and horizontally scalable. Initial deployment may run as a modular monolith with the same module boundaries, split later without contract changes.
* **Services / modules:** `identity` (auth, RBAC, sessions) · `patient` · `catalog` (tests, profiles, prices, reference ranges) · `order` (orders, billing line items) · `billing` (invoices, payments, refunds, dues, cash drawers) · `specimen` (collection, accession, custody, rejection) · `result` (entry, calculators, delta, verification, release) · `qc` (IQC, Westgard, calibration) · `instrument` (HL7/ASTM/FHIR gateway, parsers, dead-letter queue) · `report` (PDF, QR, hash, delivery) · `commission` (rules, accrual, ledger, settlement) · `notify` (WhatsApp/SMS/email/push) · `workforce` (rosters, shifts, clock-in, handover) · `inventory` · `compliance` (PHC MSDS, SOPs, credentials, incidents/CAPA) · `analytics` (read models) · `audit` (hash-chained log) · `dispatch` (home visits, routing, GPS) · `integration` (payments, banks, EMR webhooks).
* **Data stores:** PostgreSQL (system of record, row-level security on `tenant_id`; monthly range partitions on `audit_log`, `result`, `ledger_entry`, `instrument_message`); Redis (sessions, catalog/reference-range cache, rate limits, pub/sub for WebSocket fan-out, short-lived locks); S3-compatible object store with Object Lock (reports, images, credentials, audit anchors); Elasticsearch/OpenSearch (patient search, audit search); message broker (RabbitMQ/SQS) for async work.
* **Transactional outbox:** Every state change that must trigger side effects (notifications, commission accrual, WebSocket push, analytics) writes an `outbox_event` row in the **same DB transaction**; a relay publishes it to the broker with at-least-once delivery. All consumers are idempotent (dedupe on `event_id`).
* **Multi-tenancy & branches:** `tenant_id` on every row (enforced by Postgres RLS using `SET app.tenant_id` per request). `branch_id` on operational rows. Users have a *home branch* plus an explicit list of *permitted branches*; Super Admin has `ALL`. All list endpoints implicitly filter by the caller's permitted branches.
* **Environments & config:** Feature flags per tenant (for example `auto_verification`, `wht_enabled`, `ai_ocr`). Secrets only from a secrets manager. No clinical threshold is hard-coded; all live in configuration tables with effective dates.
* **Read/analytics isolation:** Dashboards and analytics (Pages 1, 15, 42, 56) read from read replicas / materialized views refreshed on events or every 60 seconds, never from the primary OLTP tables, and display an "as of" timestamp.

### 0.3 Authentication, Sessions & Authorization

#### 0.3.1 Authentication

* **Staff login:** username/Staff ID + password (Argon2id hashed, min 12 characters, breached-password check) → MFA challenge (TOTP RFC 6238, 30 s step, ±1 step tolerance, or SMS OTP 6 digits valid 5 minutes, max 3 sends/10 min) → issue tokens. Bench kiosks may use fingerprint as the *second factor* only after a first factor (badge/ID) is presented; biometric templates are stored on the kiosk secure element or as irreversible templates, never raw images.
* **Tokens:** JWT access token (15 min, contains `sub`, `tenant`, `role`, `branch`, `perm_version`) + opaque rotating refresh token (7 days, rotation on every use, reuse of an old refresh token revokes the whole session family). Tokens stored in `HttpOnly; Secure; SameSite=Strict` cookies for web; secure storage (Keychain/Keystore) for mobile.
* **Lockout:** 5 consecutive failures within 15 minutes locks the account for 15 minutes (progressive back-off); 3 failures on MFA code locks MFA for 5 minutes. A Super Admin / Lab Admin can unlock; unlock is audited. The Page 3 sample "Locked (3 Fails)" is the *kiosk PIN* policy (3 failures) and follows the same unlock path.
* **Inactivity:** Bench terminals auto-lock after 15 minutes idle (PIN/biometric re-entry resumes the same session, unsaved form state preserved); office roles 30 minutes; patient/doctor portals 20 minutes. Absolute session cap 12 hours (staff) / 8 hours (portal).
* **Step-up authentication (fresh TOTP within the last 5 minutes) is mandatory for:** digital signature of reports, bulk settlement execution/approval, write-offs, refunds above the configured limit, role/permission changes, break-glass activation, PHC audit bundle export, and viewing full CNIC/bank details.

#### 0.3.2 Authorization model

* **RBAC + ABAC:** permission = `module.action`; role = set of permissions; plus attribute rules evaluated on every request: *branch scope*, *department scope* (a technologist sees only worklists of departments assigned to the active bench), *relationship scope* (a doctor sees only patients where `order.referring_doctor_id = self`; a patient sees only own/linked family records), *time scope* (shift-bound access: technologists can only perform bench actions while clocked in).
* **Enforcement points:** (1) API gateway verifies token and coarse role; (2) each endpoint declares required permission(s) via decorator; (3) data layer applies RLS and branch/relationship filters; (4) field-level serializers remove forbidden fields (for example commission fields are absent, not nulled, in technician payloads). The UI hides forbidden controls, but UI hiding is never relied upon.
* **Maker–checker:** Operations marked ✱ require a second, different authorized user: batch settlement above PKR 100,000, discounts above the receptionist limit, write-offs, commission rule changes, catalog publish to branches, and report amendment after release.
* **Break-glass:** Time-boxed (default 60 minutes) elevation granted to the requesting user for a specific patient/resource. Requires reason code and free text (min 20 characters), immediate high-priority notification to CMO + Super Admin, and mandatory post-event review task (due 24 h). Every action during the window is tagged `breakglass=true` in the audit log.

#### 0.3.3 Permission catalogue and default role matrix

Legend: ✔ = granted · ◐ = granted with limits stated on the screen · ✗ = never. Roles: **SA** Super Admin · **LA** Lab Admin · **PA** Pathologist · **TE** Technologist · **RE** Receptionist · **PH** Phlebotomist · **DR** Referring Doctor · **PT** Patient · **FI** Finance/Accounts · **CO** Compliance Auditor.

| Permission code | SA | LA | PA | TE | RE | PH | DR | PT | FI | CO |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `patient.read` / `patient.create` / `patient.update` | ✔ | ✔ | ◐ read | ◐ read | ✔ | ◐ read | ◐ own referrals | ◐ self | ◐ read | ◐ read |
| `patient.merge` | ✔ | ✔ ✱ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `order.create` | ✔ | ✔ | ✗ | ✗ | ✔ | ✗ | ✔ (CPOE) | ◐ self-booking | ✗ | ✗ |
| `invoice.create`, `payment.receive` | ✔ | ✔ | ✗ | ✗ | ✔ | ◐ cash on home visit | ✗ | ◐ online pay | ✔ | ✗ |
| `discount.apply` | tier 3 | tier 2 ✱ | ✗ | ✗ | tier 1 (≤10%) | ✗ | ✗ | ✗ | ✗ | ✗ |
| `payment.refund`, `invoice.void` | ✔ | ✔ | ✗ | ✗ | request only | ✗ | ✗ | ✗ | ✔ | ✗ |
| `dues.writeoff` | ✔ ✱ | ✔ ✱ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✔ ✱ | ✗ |
| `specimen.collect` | ✗ | ✗ | ✗ | ✔ | ✗ | ✔ | ✗ | ✗ | ✗ | ✗ |
| `specimen.accession`, `specimen.reject` | ✗ | ✔ | ✗ | ✔ | ✗ | ◐ flag only | ✗ | ✗ | ✗ | ✗ |
| `result.enter` | ✗ | ✗ | ✔ | ✔ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `result.verify` / `result.release` | ✗ | ✗ | ✔ | ◐ auto-verifiable only | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `result.amend` (after release) | ✗ | ✗ | ✔ ✱ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `qc.run`, `qc.review` | ✗ | ✔ review | ✔ review | ✔ run | ✗ | ✗ | ✗ | ✗ | ✗ | ✔ read |
| `critical.notify` / `critical.close` | ✗ | ✗ | ✔ both | ✔ notify; close only if policy allows | ✗ | ✗ | ✗ | ✗ | ✗ | ✔ read |
| `catalog.manage` / `catalog.publish` | ✔ ✱ | ◐ branch overrides | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `commission.rule.manage` | ✔ ✱ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `commission.ledger.read` | ✔ | ✔ | ✗ | ✗ (blocked) | ✗ | ✗ | ◐ own only | ✗ | ✔ | ✔ |
| `settlement.create` / `settlement.approve` | ✔ / ✔ | ✔ / ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✔ / ✔ ✱ | ✗ |
| `user.manage`, `rbac.manage` | ✔ | ◐ staff of own branch, no role elevation | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `shift.manage` / `roster.publish` | ✔ | ✔ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `shift.clockin` | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✗ | ✗ | ✗ | ✗ |
| `inventory.manage` | ✔ | ✔ | ✗ | ◐ consume/receive | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| `incident.manage` / `compliance.export` | ✔ | ✔ | ◐ raise | ◐ raise | ◐ raise | ◐ raise | ✗ | ✗ | ✗ | ✔ |
| `audit.read` / `audit.export` | ✔ | ◐ own branch | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✔ |
| `report.read` | ✔ | ✔ | ✔ | ✔ | ◐ released only | ✗ | ◐ own referrals, released only | ◐ own, released only | ✗ | ◐ |

* Lab Technician commission/discount permissions are **hard-denied** (cannot be granted even by customizing the role); the Page 3 privilege matrix shows these as locked.

### 0.4 API, Real-Time & Error Conventions

* **Base URL & versioning:** `https://api.medlab.pk/api/v1/...` (REST/JSON, UTF-8). FHIR R4 under `/fhir/r4`. Breaking changes ship as `/v2` with 12-month overlap.
* **Standard response envelope:**
  ```json
  { "data": { }, "meta": { "request_id": "01J...", "as_of": "2026-11-05T08:12:44Z", "next_cursor": null }, "errors": [] }
  ```
  Error item: `{ "code": "RESULT_LOCKED_QC_FAIL", "message": "...", "field": "analytes[3].value", "details": { } }`. HTTP status: 400 validation · 401 unauthenticated · 403 forbidden · 404 not found (also used when RLS hides a record) · 409 state conflict / version mismatch · 412 precondition failed · 422 business-rule violation · 423 locked · 429 rate limited · 5xx server.
* **Pagination:** cursor-based (`?limit=50&cursor=`), max 200. Sorting via `sort=field,-field` on whitelisted fields only.
* **Idempotency:** All POSTs that create money, clinical or notification side effects accept `Idempotency-Key` (UUID). Server stores the key + request hash + response for 24 h; same key with a different body returns 422 `IDEMPOTENCY_KEY_REUSED`.
* **Optimistic concurrency:** Mutable aggregates carry an integer `version` (also exposed as `ETag`). Updates require `If-Match`; mismatch returns 409 `VERSION_CONFLICT` with the current server copy so the UI can show a merge dialog.
* **Rate limits:** per user 600 req/min; per tenant 20,000 req/min; login 10/min/IP; public verification 30/min/IP; OTP send as in 0.3.1. Limits return `Retry-After`.
* **WebSocket (Socket.io) rooms:** `tenant:{id}`, `branch:{id}:worklist:{dept}`, `branch:{id}:queue`, `user:{id}`, `visit:{id}:gps`, `instrument:{id}`. Event payloads carry `{event_id, entity, id, version, patch}`; clients drop events with a version older than local state, and on reconnect request `GET /sync?since=<last_event_id>`; if the gap exceeds the server buffer (10 minutes) the client does a full refetch. Fallback to 5-second polling if the socket cannot connect in 10 seconds.
* **File uploads:** pre-signed URLs; server verifies MIME by magic bytes, max size (images 10 MB, documents 20 MB), antivirus scan before the object becomes `available`.

**Common error code catalogue (extend per module):** `AUTH_MFA_REQUIRED`, `AUTH_STEP_UP_REQUIRED`, `ACCOUNT_LOCKED`, `FORBIDDEN_SCOPE`, `VERSION_CONFLICT`, `PATIENT_DUPLICATE_SUSPECTED`, `ORDER_DUPLICATE_TEST`, `PRICE_CHANGED`, `PAYMENT_AMOUNT_MISMATCH`, `PAYMENT_GATEWAY_TIMEOUT`, `DISCOUNT_LIMIT_EXCEEDED`, `INVOICE_IMMUTABLE`, `SPECIMEN_WRONG_STATE`, `SPECIMEN_EXPIRED_STABILITY`, `RESULT_LOCKED_QC_FAIL`, `RESULT_OUT_OF_AMR`, `RESULT_REQUIRES_REASON`, `CRITICAL_NOT_ACKNOWLEDGED`, `REPORT_HELD_FOR_PAYMENT`, `SETTLEMENT_DUAL_AUTH_REQUIRED`, `SETTLEMENT_ITEM_ALREADY_RESERVED`, `IBAN_INVALID`, `ROSTER_RULE_VIOLATION`, `INSTRUMENT_LOCKED_MAINTENANCE`, `IDEMPOTENCY_KEY_REUSED`, `RATE_LIMITED`.

### 0.5 Core Data Model (Key Entities & Relationships)

| Entity | Key fields (besides `id`, `tenant_id`, `created_at`, `created_by`, `version`) | Notes |
| :--- | :--- | :--- |
| `branch` | `code`, `display_code`, `type` (hub/satellite/collection/kiosk), `timezone`, `daily_cap`, `phc_license_no`, `license_expiry`, `status` | Parent `tenant`; routing rules reference it |
| `user` / `staff_profile` | `staff_no`, `role_id`, `home_branch_id`, `cnic_enc`, `council_reg_no`, `council_expiry`, `mfa_methods`, `status` | CNIC AES-256 field-encrypted; unique (tenant, cnic_hash) |
| `patient` | `mrn`, `cnic_enc`, `cnic_hash`, `name`, `father_husband_name`, `dob`, `sex`, `phones[]`, `email`, `address`, `flags[]`, `allergies[]`, `merged_into_id` | Unique (tenant, cnic_hash) where cnic present; `phone_hash` indexed for dup check |
| `doctor` | `doctor_no`, `pmdc_no`, `clinic`, `bank_iban_enc`, `bank_verified_at`, `tax_filer_status`, `commission_rule_id` | Portal user optional |
| `test` (hierarchy) | `code`, `level` (category/profile/analyte), `parent_id`, `department_id`, `loinc`, `specimen_type_id`, `unit`, `decimals`, `method`, `tat_minutes`, `auto_verify`, `amr_low/high`, `price` | Profile ↔ analyte many-to-many with `sort_order` |
| `reference_range` | `test_id`, `sex`, `age_min_days`, `age_max_days`, `condition`, `low`, `high`, `crit_low`, `crit_high`, `effective_from/to` | Selected per patient at result time; selected range **snapshotted** onto the result |
| `price_list` / `price_item` | `scope` (master/branch/corporate), `test_id`, `amount`, `effective_from/to` | Resolution order in 0.7.2 |
| `order` / `order_line` | `order_no`, `patient_id`, `referring_doctor_id`, `branch_id`, `priority`, `source` (walk-in/cpoe/home/corporate), `status`; line: `test_id`, `price`, `discount`, `net`, `status` | Line is the unit of billing, commission and TAT |
| `invoice` / `payment` / `refund` | invoice: `invoice_no`, `order_id`, `gross`, `discount`, `net`, `paid`, `due`, `status`; payment: `method`, `amount`, `gateway_ref`, `drawer_id`, `status` | Payment rows are append-only |
| `specimen` / `specimen_event` | specimen: `barcode`, `order_id`, `tube_type`, `collected_at/by`, `status`, `location`; event = chain-of-custody row (who/what/where/when/temp) | Events immutable |
| `result` / `result_version` | `order_line_id`, `analyte_id`, `value_raw`, `value_num`, `unit`, `flag`, `range_snapshot`, `delta_snapshot`, `source` (instrument/manual/calculated), `status`, `entered_by`, `verified_by` | Every edit creates a new `result_version`; current pointer on `result` |
| `report` / `report_version` | `report_no`, `order_id`, `version`, `status`, `pdf_key`, `sha256`, `security_code`, `signed_by`, `signed_at`, `supersedes_id` | Amendment = new version |
| `critical_alert` / `critical_attempt` | analyte, value, threshold, `due_at`, `status`, attempts[] (time, method, outcome), `acknowledged_by_name/role`, `read_back` | SLA 30 min |
| `instrument` / `instrument_message` / `qc_run` / `qc_rule_eval` | message raw payload + parse status; QC: `level`, `value`, `z`, `rules_failed[]`, `status` | `instrument_message` partitioned, raw kept 24 months |
| `commission_rule` / `commission_accrual` / `ledger_entry` / `settlement_batch` / `settlement_item` | accrual line stores a **snapshot** of the rule version used; ledger is double-entry style (debit/credit, immutable) | See 0.7.4 and 0.7.5 |
| `cash_drawer` / `drawer_session` / `cash_count` | session: opening float, expected, counted, variance, sealed_bag_no, status | One open session per cashier per counter |
| `shift` / `roster_entry` / `swap_request` / `handover` | roster_entry: staff, date, shift_code, bench, status; handover: outgoing, incoming, checklist, signatures | |
| `inventory_item` / `lot` / `stock_txn` / `purchase_order` | lot: `lot_no`, `expiry`, `qty`, `status` (active/quarantine/expired) | FEFO consumption |
| `incident` / `capa_action` | severity, 5-whys, owner, due date, verification | |
| `notification` / `notification_attempt` | channel, template, payload hash, status, provider_ref | PII-minimized payloads |
| `audit_log` | `seq`, `ts_utc`, `actor_id`, `ip`, `device`, `entity_type`, `entity_id`, `action`, `before`, `after`, `reason`, `prev_hash`, `hash` | Append-only (see 0.7.9) |
| `outbox_event`, `idempotency_key`, `job_run` | infrastructure tables | |

### 0.6 State Machines (Authoritative Status Lifecycles)

Illegal transitions return 409 `STATE_TRANSITION_INVALID` and are never auto-corrected.

| Aggregate | States and allowed transitions |
| :--- | :--- |
| **Order line** | `ORDERED` → `AWAITING_COLLECTION` → `COLLECTED` → `RECEIVED` (accessioned) → `IN_PROCESS` → `RESULTED` → `PENDING_VERIFICATION` → `VERIFIED` → `RELEASED`; side exits: `REJECTED` (→ `AWAITING_COLLECTION` via redraw), `CANCELLED` (only before `COLLECTED`, or after with approved refund), `OUTSOURCED` (→ `RESULTED` on external return) |
| **Specimen** | `LABELLED` → `COLLECTED` → `IN_TRANSIT` → `RECEIVED` → `ACCEPTED` or `REJECTED` → `IN_ANALYSIS` → `STORED` → `DISPOSED`; `ALIQUOTED` is an event, not a terminal state |
| **Result** | `ENTERED` (draft) → `AUTO_PARSED` (from instrument) → `TECH_REVIEWED` → `AUTO_VERIFIED` or `PENDING_PATH` → `VERIFIED` → `RELEASED` → (`AMENDED` creates a new version, previous becomes `SUPERSEDED`); `HELD` is an overlay flag (QC hold, delta hold, critical hold) |
| **Report** | `DRAFT` (watermarked) → `AWAITING_SIGNATURE` → `RELEASED` → `AMENDED`/`SUPERSEDED` → `REVOKED` (rare; requires Super Admin + pathologist + reason). `HELD_FOR_PAYMENT` is a delivery overlay (see 0.7.3) |
| **Invoice** | `DRAFT` → `PARTIALLY_PAID` / `PAID` → (`VOIDED` via reversal, or `REFUNDED_PARTIAL` / `REFUNDED`); dues shown as `PARTIAL_DUE` in UI when `due > 0` |
| **Payment** | `INITIATED` → `PENDING_GATEWAY` → `CONFIRMED` / `FAILED` / `EXPIRED`; `CONFIRMED` → `REVERSED` only via refund record |
| **Commission accrual** | `ACCRUED` → `RESERVED` (in a batch) → `PAID` ; `ACCRUED` → `REVERSED` (refund/void) ; `ACCRUED` → `DISPUTED` (frozen until resolved) ; `RESERVED` → `ACCRUED` (batch cancelled / bank failure) |
| **Settlement batch** | `DRAFT` → `PENDING_APPROVAL` → `APPROVED` → `SUBMITTED` → `PARTIALLY_SETTLED` / `SETTLED` / `FAILED`; `CANCELLED` allowed only before `SUBMITTED` |
| **Critical alert** | `OPEN` → `ATTEMPTING` → `ACKNOWLEDGED` (read-back done) → `CLOSED`; `ESCALATED` overlay when SLA breached |
| **Home visit** | `REQUESTED` → `CONFIRMED` → `ASSIGNED` → `DISPATCHED` → `EN_ROUTE` → `ARRIVED` → `COLLECTING` → `COLLECTED` → `HANDED_OVER_TO_LAB`; exits `RESCHEDULED`, `CANCELLED`, `NO_ANSWER`, `REFUSED` |
| **Shift (staff day)** | `SCHEDULED` → `CLOCKED_IN` → `HANDOVER_PENDING` → `CLOCKED_OUT`; `MISSED`, `LATE`, `SWAPPED` flags |
| **Incident** | `REPORTED` → `UNDER_INVESTIGATION` → `CAPA_ASSIGNED` → `CAPA_IN_PROGRESS` → `VERIFICATION_DUE` → `VERIFIED_CLOSED` ; reopen allowed with reason |

### 0.7 Shared Business-Logic Engines

#### 0.7.1 Patient identity & duplicate prevention

1. **Normalize before compare:** CNIC → digits only, validated as 13 digits (display `#####-#######-#`); phone → E.164 (`03001234567` ⇒ `+923001234567`); name → lower-case, remove honorifics, collapse spaces, transliteration-aware (Muhammad/Mohammad/Mohd).
2. **Blocking match (hard stop):** exact `cnic_hash` match ⇒ cannot create a new patient; UI must select the existing record. Minors without CNIC use guardian CNIC + child name + DOB.
3. **Soft match (warning, override with reason):** same `phone_hash` AND DOB equal, OR name similarity (Jaro-Winkler ≥ 0.92) AND DOB equal AND same sex. Result returns up to 5 candidates with score and the fields that matched.
4. A shared household phone is allowed (family numbers), so phone alone never blocks.
5. **Merge:** `patient.merge` ✱ merges source into target; all orders/results move to target; source gets `merged_into_id` and redirects forever; both MRNs remain searchable; fully audited and reversible within 30 days only by Super Admin.
6. **Age:** computed from DOB at the *collection date* and stored as `age_days` on the order (drives reference ranges). If only age was entered, DOB is stored as 1 Jan of the derived year with `dob_estimated=true`.

#### 0.7.2 Pricing, discounts & totals

* **Price resolution order (first match wins), evaluated at order time and stored on the line:** (1) corporate contract price for the client; (2) branch override price; (3) master catalog price; each must be active on the order date. If a price changes between cart and checkout, the API returns 409 `PRICE_CHANGED` with new totals and the UI asks for confirmation.
* **Profile vs analyte:** Ordering a profile bills the profile price only. If an individually ordered analyte is already contained in a profile on the same order, the API returns 422 `ORDER_DUPLICATE_TEST` with options *(keep profile only / keep both)*. Repeating the same test for the same patient within the configurable window (default 24 h) shows a warning, not a block.
* **Discount tiers (percent of gross):** Tier 1 receptionist up to 10 % (Senior Citizen 10 %, Doctor Referral Concession 10 %); Tier 2 lab admin up to 50 % (Staff Relative 20 %) with ✱ approval; Tier 3 super admin/finance up to 100 % (Zakat/hardship). Only one discount scheme per invoice; a discount cannot make a line negative; discount reason is mandatory; Doctor Referral Concession requires a referring doctor on the order.
* **Totals:** `gross = Σ line.price`; `discount` allocated pro-rata (0.1); `tax = Σ taxable_line × rate` (diagnostic services 0 % by default, configurable by test and province); `net = gross − discount + tax`; `due = net − Σ confirmed payments + Σ refunds`.
* **Invoice immutability:** after the first confirmed payment, line items cannot be edited; corrections are by void (reversal) + new invoice, or credit note.

#### 0.7.3 Payments, dues & report-hold policy

* A payment request carries `{method, amount}` splits. Server rule: `Σ splits ≥ net` for full payment; `Σ splits < net` is allowed only if `allow_credit` is true for the patient/doctor/corporate client (and a patient mobile number is verified); the difference becomes `due`. Overpayment is only legal for **cash** (returns change; change is never stored as credit).
* **Mobile wallet / card:** create a gateway intent (`PENDING_GATEWAY`), poll/receive webhook; timeout 120 seconds → `EXPIRED`; amount in webhook must equal intent amount, else flagged `PAYMENT_AMOUNT_MISMATCH` and not applied. Webhooks are signature-verified (HMAC) and idempotent on `gateway_ref`. Card data never touches LIMS servers (tokenized at the gateway; PCI-DSS SAQ-A).
* **Report hold:** if `invoice.due > 0` and the test/patient is not exempt (corporate/insured/doctor-account clients), the report is created normally but delivery to patient channels is set to `HELD_FOR_PAYMENT`; the doctor portal still shows the result if `doctor_gets_results_regardless=true` (policy per tenant). Hold auto-releases on the payment-confirmed event that brings `due` to 0.
* **Voids & refunds:** void allowed same business day, before specimen `COLLECTED` (otherwise it becomes a refund request), by receptionist-request + lab admin approval; refund above `refund_limit` (default PKR 2,000) needs step-up + second approver. Both create reversal ledger entries and reverse commission accruals.
* **Cash drawer:** every cash movement (receipt, change, refund, petty cash, dues receipt) posts to the open `drawer_session`; expected cash = opening float + cash receipts + cash dues receipts − cash refunds − petty cash. A session can close only if all counted denominations are entered; variance ≠ 0 requires reason and supervisor co-sign; a sealed bag number is mandatory.

#### 0.7.4 Reference ranges, flags, critical values & delta checks

* **Range selection:** pick the active `reference_range` row with the narrowest age window containing `age_days`, matching sex (fallback to "any"), and matching optional `condition` (pregnancy, fasting, neonatal day-of-life); ties break by most recent `effective_from`. The chosen row is snapshotted on the result.
* **Value parsing:** numeric with optional qualifier (`<0.01`, `>1000`); decimals rounded half-up to the analyte's `decimals`; non-numeric allowed only for qualitative analytes (`Positive/Negative/Reactive`). Unit conversion is catalogue-driven (for example mg/dL ↔ mmol/L) and always shows the unit used.
* **Flags:** `N` normal; `L`/`H` outside range; `LL`/`HH` outside critical limits (critical overrides L/H); `A` abnormal qualitative; `<`/`>` outside analytical measurement range (AMR) ⇒ reportable only with a dilution/"greater than" annotation. Colours (colour-blind safe, always paired with a text/icon): blue = low, red = high/critical, green = normal, amber = review.
* **Plausibility ("logical impossibility") checks:** hard-block examples: MCHC > 40 or < 20, Hct ≠ 3 × Hb ± 5 % beyond tolerance, negative values, differential percentages not summing to 100 ± 2, calculated results using missing inputs. Soft-warn for improbable but possible values.
* **Delta check:** per analyte rule `{window_hours, abs_delta, pct_delta, rate}`. Compares against the most recent *released* result for the same patient and analyte within the window. Example Hemoglobin: abs shift > 2.5 g/dL within 72 h fails. A failed delta puts the result on `HELD(delta)`; the technologist must either rerun, confirm sample identity (mislabel check), or add a comment; a pathologist verifies. First-ever results show `First recorded`.
* **Critical values:** Critical flag creates a `critical_alert` with `due_at = measured_at + 30 min`. Escalation ladder: attempt 1 to the ordering clinician; auto-prompt redial after 5 minutes if busy/no answer; after 2 failed attempts or 15 minutes, notify the pathologist on duty; at 25 minutes, notify the lab director and try the clinic/ward alternate number; at 30 minutes mark `ESCALATED` (SLA breach, visible on Pages 1, 8, 49, 52). Closure requires: person notified (name + role), time, number/channel, read-back confirmed (value spoken back), and notifier identity. The report can be released with an open critical alert only by pathologist override with a reason; the report then carries the line "Critical value notification pending" until closed.
* **Calculators (sandboxed formula engine, versioned):** formulas are stored as expressions over analyte codes, evaluated server-side with exact decimal arithmetic; the UI shows the preview but the server value is authoritative. Examples used on screens: Mentzer Index = `MCV / RBC`; ANC = `WBC × Neutrophil% / 100` (cells/µL = `WBC(10^3/µL) × 1000 × N% / 100`); LDL by Friedewald = `TC − HDL − TG/5` only when TG < 400 mg/dL (otherwise measured/Martin-Hopkins); eGFR by CKD-EPI 2021 creatinine equation; Fatty Liver Index, ASCVD pooled cohort, CURB-65. A calculator returns `NOT_COMPUTABLE` (never zero) if any input is missing, flagged, or rejected.

#### 0.7.5 Auto-verification

A result auto-verifies (skips pathologist queue) only if **all** of the following are true; any failure routes it to `TECH_REVIEWED → PENDING_PATH` with the failing rule recorded:
1. The analyte has `auto_verify = enabled` in the catalogue and the tenant flag is on.
2. Source is an instrument result (never manual morphology).
3. Instrument and analyte QC for the current run are `IN_CONTROL` (no unresolved `REJECT`), instrument is not `LOCKED_MAINTENANCE`, and calibration is current.
4. Value inside AMR and not flagged `LL/HH`, `<`/`>` or instrument error code.
5. Delta check passed (or no previous result).
6. Plausibility checks passed; specimen indices (hemolysis/lipemia/icterus) below analyte limits; no open specimen comment or rejection.
7. Patient not on an "always manual review" list (for example neonates, oncology), and no pending clinical-consult flag.
Auto-verified results are still included in a daily random 2 % audit sample for pathologist retrospective review.

#### 0.7.6 Quality control (Westgard multirule)

* For each QC observation: `z = (x − μ) / σ` using the *currently assigned* mean/SD for that control lot, level and instrument. Rules evaluated in this order, per analyte, across levels and the previous runs:
  | Rule | Trigger | Action |
  | :--- | :--- | :--- |
  | `1_2s` | One control beyond ±2σ | **Warning only**; evaluate the remaining rules |
  | `1_3s` | One control beyond ±3σ | **Reject** |
  | `2_2s` | Two consecutive controls beyond the same ±2σ side (within run across levels, or across runs) | **Reject** |
  | `R_4s` | One control > +2σ and another > −2σ in the same run (range ≥ 4σ) | **Reject** |
  | `4_1s` | Four consecutive controls beyond the same ±1σ side | **Reject** |
  | `10_x` | Ten consecutive controls on the same side of the mean | **Reject** |
* **Reject effect:** the instrument-analyte pair is placed in `QC_LOCK`; results produced since the last accepted QC are quarantined (`HELD(qc)`) for review/rerun; new results on that analyte cannot be verified or released until a corrective-action entry is saved and a passing repeat QC run is recorded. Warning effect: allowed to proceed with a banner and a required acknowledgement by the operator.
* **Lot changes** require a new mean/SD (initially from the manufacturer insert, replaced with lab-established values after ≥ 20 data points); the first 20 points use a provisional SD flag on the chart.
* A QC run missing for a rostered day by 09:00 branch time raises a compliance task (MSDS-04).

#### 0.7.7 Commission engine (accrual rules)

* **Rule types:** `PERCENT_NET` (percentage of net collected revenue), `FLAT_PER_PROFILE`, `FLAT_PER_REFERRAL`, `TIERED_MARGINAL` (rate bands by referrals in a calendar month; a higher rate applies *only to referrals beyond the threshold*, no retroactive restatement), `B2B_MARGIN` (wholesale price list rather than payout). Parameters: base (`net_collected`), excluded test codes/departments, minimum invoice, per-test cap, deductible costs (e.g. sampling kit), valid-from/valid-to, auto-renewal.
* **When to accrue:** on the `payment.confirmed` event, proportionally to the amount collected against the invoice (`accrual = eligible_base × rate × collected / net`). Dues collected later accrue later. Unpaid dues never create commission.
* **Eligible base:** `Σ (line.net for lines not excluded)` after pro-rata discount; if `invoice.net < minimum_invoice` ⇒ no accrual; per-test cap applied per line after rate.
* **Worked example (Page 32 / 41):** net 4,905.00, 15 % PERCENT_NET, no exclusions/deductions ⇒ 4,905 × 0.15 = **735.75**. With the PCR line (net 1,200) excluded: (4,905 − 1,200) × 0.15 = 555.75.
* **Rule versioning:** a rule edit creates a new version with `effective_from`; accrual rows snapshot `rule_id + version + inputs`, so past statements never change. Changes need ✱ approval and are written to the rule change log (Page 4).
* **Reversal:** refund, void or result-cancelled-refund creates a negative accrual in the same ledger referencing the original; if the original was already `PAID`, the negative balance is netted against the next settlement (never clawed back automatically).
* **Disputes:** a disputed line is `DISPUTED` and excluded from settlement until resolved; resolution creates an adjustment entry with reason.
* **Compliance risk scoring (advisory):** `Safe Harbor` = flat fee configured in advance and consistent with a documented fair-market-value note; `Low / Cleared` = percentage with legal sign-off on file; `Review Flag` = tiered/volume-scaling or rate above `risk_rate_threshold`, or missing sign-off. Scores recalculate when a rule changes; Review Flag rules require compliance acknowledgement before the next settlement run.

#### 0.7.8 Settlement, withholding tax & bank integration

* **Eligibility for a batch:** doctor `status=active`, bank account verified (IBAN passes validation and name-match/penny-test completed), no open dispute on the lines, `Σ ACCRUED ≥ minimum_payout`. Below-threshold balances carry forward untouched.
* **IBAN validation:** Pakistani IBAN = 24 characters `PK` + 2 check digits + 4-letter bank code + 16 alphanumerics; validate by ISO 7064 mod-97-10 and bank code in the supported-bank table.
* **Tax:** withholding tax computed at settlement per doctor `tax_filer_status` from the effective-dated `tax_rate` table (sample screens show the 10 % case): `wht = round(payout × rate)`, `net_transfer = payout − wht`. WHT is posted to a liability ledger and included in the monthly tax statement.
* **Execution:** creation reserves lines (`RESERVED`) transactionally to prevent double payment (unique constraint on accrual line → batch item). Dual authorization if `Σ net_transfer > PKR 100,000` (creator ≠ approver, both with fresh step-up TOTP). Submission to the bank API is per item with `bank_ref` idempotency; a daily job polls statuses and reconciles. Failed items return to `ACCRUED` with reason; successful items create vouchers (PDF) and WhatsApp/email notification.
* **Cancellation** before submission releases reservations. After submission, reversal only via bank-return handling.

#### 0.7.9 Audit log (immutable, hash-chained)

* **Every** create/update/state-change/export/view of PHI writes an `audit_log` row in the same transaction as the change (synchronous for writes; asynchronous but guaranteed via outbox for read/view events).
* **Content ("Five Ws"):** Who (user, role, device, IP), What (action code, entity type/id), Where (module, branch, screen), When (UTC `ts`), Why (reason code + note; required for clinical edits, overrides, voids, discounts above tier 1, break-glass).
* **Integrity:** `hash = SHA256(prev_hash || canonical_json(row))`, chained per tenant; hourly Merkle root written to Object-Lock storage and optionally anchored to an external timestamping service; DB role used by the application has `INSERT`/`SELECT` only. A verification job re-walks the chain nightly and alerts on any mismatch. "Blockchain ledger" in screen copy means this tamper-evident chain plus external anchor, not a public blockchain.
* **Retention:** audit and clinical records ≥ 10 years (configurable per regulation); online 24 months, then cold storage (still queryable with a longer SLA).

#### 0.7.10 Notifications

* **Channels:** WhatsApp Business API, SMS (Jazz/Telenor/Twilio fallback), email, push, voice call (critical). Templates are pre-approved and versioned; language `en` / `ur`.
* **Rules:** PHI-minimized content (never include result values in SMS/WhatsApp, except authorized doctor critical alerts by voice); links are signed, single-patient and expire (default 7 days; clinician share links 48 h). Quiet hours 22:00–07:00 for non-urgent. Channel fallback chain with retries (WhatsApp → SMS → email) using exponential back-off, max 3 attempts. Opt-in consent stored per channel; STOP keyword honored. Delivery receipts update `notification_attempt` and are shown where the UI references "Sent".

#### 0.7.11 Report generation, QR & public verification

* **Generation:** async job renders PDF/A from the released report version (Urdu/English), embeds pathologist digital signature (X.509 PKI, PAdES), QR, security code and hash footer. `sha256` of the final PDF is stored and anchored in the audit chain. Re-rendering a released version must reproduce the same hash (rendering is deterministic: pinned fonts, fixed template version).
* **Public verification (`verify.medlab.pk`):** lookup by security code; response only for `RELEASED` or `AMENDED` versions; displays PII-minimized data (patient initials + age/sex; full name only if tenant policy enables it and the patient consented), verification status, issue/verification times, signer. For superseded versions the page shows "SUPERSEDED — a newer version exists" and revoked ones "REVOKED". Rate limited and CAPTCHA after 5 failures/IP; verification attempts logged without storing result data.

#### 0.7.12 Offline-first behaviour

* **Local store:** IndexedDB (web) / encrypted SQLite (SQLCipher on mobile and bench PCs). Each queued action stores `{client_id, idempotency_key, created_at_client, user, payload, status}`.
* **Allowed offline:** result entry for manual tests (saved as `PROVISIONAL`), specimen scanning/accession, phlebotomist collection capture, cash receipts with locally numbered receipts (range pre-allocated per terminal, reconciled to the official sequence on sync), queue tokens.
* **Not allowed offline:** verification/signing/release, card or wallet payments, settlements, user/role changes, commission rule changes, catalog publish.
* **Sync:** FIFO replay with idempotency keys; server revalidates every action with current state. Conflicts (for example the specimen was rejected meanwhile) never overwrite: item moves to a "Needs attention" list with a diff. Clock skew: server stamps `received_at`; client time is kept as `occurred_at` only if skew < 5 minutes, else flagged.

#### 0.7.13 Turnaround-time (TAT) clocks & KPI dictionary

* **TAT clock:** starts at specimen `COLLECTED` (home visits: handover timestamp for lab TAT, collection timestamp for patient TAT); stops at report `RELEASED`. Paused during `REJECTED → recollected` (restarts at the new collection time) and for outsourced tests uses the contractual TAT. STAT target 45 min (config); routine per test (`tat_minutes`).
* **Visual TAT states (used on Pages 20, 22, 49):** Green = elapsed ≤ 50 % of target; Amber = elapsed > 50 % and ≤ 100 %; Flashing Red = elapsed > 100 % or critical STAT.
* **KPI formulas (single source for all dashboards):**
  | KPI | Formula |
  | :--- | :--- |
  | TAT compliance % | `released_within_target / released × 100` for the period |
  | Average TAT | mean(`released_at − collected_at`) of released lines |
  | Specimen rejection rate | `rejected tubes / received tubes × 100` |
  | Gross margin % (test) | `(billed − direct reagent & consumable cost) / billed × 100` |
  | Effective commission share | `accrued commission / referral net collected × 100` |
  | Aging buckets (dues) | days since invoice date, buckets 0–15, 16–30, 31–60, >60 |
  | Collection efficiency | `net collected / net billed` |
  | Compliance readiness | `standards with evidence valid and in date / total applicable standards × 100` |

### 0.8 Frontend Global Standards

* **Stack & structure:** React + TypeScript SPA (web) with role-based routing and lazy-loaded route bundles; React Native for the phlebotomist and patient mobile apps; patient portal also ships as a PWA. Design-system components shared across web and mobile where possible.
* **State management:** server state via a query cache (stale-while-revalidate, keys include branch and filters); WebSocket events patch the cache; local UI state kept in the component or a small store; form state in a form library with schema validation (the same JSON-schema/Zod definitions are generated from the API contract to avoid drift).
* **Forms & validation:** validate on blur and on submit; inline error text bound to the field with `aria-describedby`; server error codes mapped to field messages; never clear user input on a failed submit; unsaved-changes guard on navigation; double-submit prevention (disable + idempotency key reused on retry).
* **Performance budgets:** first meaningful paint ≤ 2 s on a bench PC (i3, 4 GB), worklist re-render for 500 rows ≤ 100 ms (virtualized grid), keystroke-to-render ≤ 50 ms on result entry, bundle per role ≤ 350 KB gzip initial.
* **Keyboard-first for high-throughput roles:** documented hotkeys (`F1` new patient, `F2` search/scan, `F3` billing, `F4` scan tube, `F5` print, `F12` biometric, `Enter` primary action, `Esc` cancel, `Ctrl+K` command palette, `Tab` order follows the visual order). Barcode scanners are treated as keyboards: an input that receives characters at < 30 ms intervals ending in `Enter` is interpreted as a scan.
* **Accessibility & localisation:** WCAG 2.1 AA; critical colours always paired with text/icons; minimum 4.5:1 contrast; focus visible; screen-reader labels; English and Urdu (RTL) with Noto Nastaliq/Naskh fallback; numbers/dates formatted by locale (`DD Mon YYYY`, 24-hour clock in clinical screens).
* **Feedback patterns:** optimistic updates only for non-clinical, reversible actions (preferences, filters); clinical and financial actions wait for server confirmation and show progress; success toasts auto-dismiss in 4 s, errors persist until dismissed; destructive actions use a confirm dialog that names the target and requires a reason where audit demands.
* **Safe display of PHI:** screens that may be seen by the public (queue display, token calling) show token numbers only; masked CNIC (`35201-*****89-5`) by default with "reveal" requiring permission and being audited; screenshots of PHI on mobile are blocked on supported platforms (`FLAG_SECURE`); clipboard copy of full CNIC disabled.
* **Print & thermal output:** print stylesheets with fixed widths (A4 reports, 80 mm receipts, 50×25 mm labels); print actions create a `print_event` (who, what, reprint count). Reprints of receipts/reports show "DUPLICATE COPY".
* **Observability:** client errors and slow interactions reported to the telemetry service with `request_id` (no PHI in logs); every error toast shows a short reference code the user can read to support.

### 0.9 Non-Functional Requirements

* **Availability:** 99.9 % monthly for core clinical workflows; RPO ≤ 5 minutes, RTO ≤ 1 hour; multi-AZ database with point-in-time recovery; daily encrypted backups restored in a monthly drill.
* **Capacity targets:** 5,000 patients/day/branch peak; 50 concurrent bench users per branch; 100 instrument messages/second per tenant; 1 M audit events/day.
* **Security:** TLS 1.3, AES-256 at rest, field-level encryption for CNIC and bank accounts, key rotation yearly, quarterly penetration test, dependency scanning in CI, OWASP ASVS L2.
* **Data protection & retention:** PHI access logged; patient data export on request; erasure requests cannot delete legally retained clinical records and result in restriction + anonymization of non-retained fields.
* **Downtime procedure:** paper SOP-ADM-18, pre-numbered requisition slips; back-entry within 24 hours with `entered_late=true` and original time recorded.

---

## Page 1: Global Enterprise Dashboard (Super Administrator)

* **Tagline / Banner:**
  * "ENTERPRISE REAL-TIME COMMAND CENTER — Multi-Branch Consolidated Oversight"
  * "Live multi-facility monitoring across 14 diagnostic branches, 3 central reference hubs, and 28 collection points nationwide."
* **Global Date & Branch Selector Bar:**
  * Active Filter: `[ Today: 05 Nov 2026 ]` | Quick Filters: `Today` | `Yesterday` | `MTD` | `QTD` | `YTD` | `Custom Range`
  * Branch Filter: `[ All Branches (14 Active) ▼ ]`
  * Network Status: `[ All 14 Systems Online | HL7 Server: 99.98% Up | DB Latency: 14ms ]`
* **Executive KPI Ribbon:**
  * **Consolidated Gross Revenue:** PKR 2,845,900 `(+14.2% vs last Thursday)`
  * **Total Patient Accessions:** 1,428 Patients `(892 Walk-in | 340 Doctor Referred | 196 Home Sampling)`
  * **Test Volumes Processed:** 5,310 Tests `(4,300 Routine | 860 STAT | 150 Outsourced Reference)`
  * **Turnaround Time (TAT) Compliance:** 96.4% on-time `(Target >= 95.0% | Avg TAT: 2h 15m)`
  * **Specimen Rejection Rate:** 1.28% `(63 tubes rejected / 4,910 total tubes)`
  * **Critical Values Dispatched:** 19 Unacknowledged / 42 Total Today
* **Branch Performance Matrix Table:**
  | Branch Identifier | City / Region | Active Staff | Today's Patients | Revenue (PKR) | Avg TAT | Overdue Samples | Rejection % | Status |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | LHR-HUB-01 (Main) | Lahore - Jail Rd | 34 Clocked In | 480 | 985,400 | 1h 45m | 3 | 0.8% | `[ Normal ]` |
  | LHR-BR-02 (Gulberg) | Lahore - Gulberg III | 12 Clocked In | 195 | 382,100 | 2h 10m | 1 | 1.1% | `[ Normal ]` |
  | KHI-HUB-01 (Clifton)| Karachi - South | 28 Clocked In | 412 | 874,200 | 2h 05m | 5 | 1.4% | `[ Attention ]` |
  | ISB-BR-01 (Blue Area)| Islamabad - Capital | 16 Clocked In | 240 | 452,000 | 1h 55m | 0 | 0.9% | `[ Normal ]` |
  | MUL-SAT-01 (Nishtar) | Multan - Cantt | 8 Clocked In | 101 | 152,200 | 3h 15m | 8 | 2.4% | `[ Degraded ]` |
* **Operational Bottleneck & Escalation Panel:**
  * **MUL-SAT-01 Alert:** Biochemistry Analyzer Sysmex BX-4000 flagged maintenance downtime. Automatic load balancing routing serum samples to Lahore Hub via cold courier.
  * **STAT Critical Escalation:** Patient MR-004525 Troponin-I `4.82 ng/mL` unconfirmed by Dr. Farhan Riaz after 25 mins. Telephonic redial engaged.
* **Master System Action Buttons:**
  * `[ Download Enterprise PDF Report ]` | `[ Export Financial CSV ]` | `[ System Health Diagnostics ]` | `[ Emergency Broadcast ]`


#### Logic Specification - Page 1 (Frontend, Backend & Data)

* **Frontend Logic:**
  * On load, read the saved filter (date preset + branch set) from the user's profile; defaults to `Today` / `All permitted branches`. Changing any filter updates the URL query string (shareable, back-button safe) and refetches all widgets in parallel; each widget has its own skeleton and error state so one failing widget never blanks the page.
  * KPI ribbon values come with a delta badge computed server-side against the comparison period (for `Today` the same weekday last week, as in "vs last Thursday"; for `MTD` the same days of last month). Negative-good metrics (rejection %, overdue) invert the colour rule: a rise is red.
  * Branch matrix is a sortable, virtualized table; clicking a row drills into Page 8 with the branch pre-selected (only for branches in the user's scope). Status chips: `Normal`, `Attention`, `Degraded` with text, not colour alone.
  * Live updates: subscribes to `tenant:{id}` summary events; KPI numbers animate only when the change is > 0.5 % to avoid visual noise; a small "as of hh:mm:ss" label turns amber if no update for 90 s and shows a "Reconnecting…" pill.
  * `Emergency Broadcast` opens a modal with audience (all staff / branch / department), message (max 280 chars), severity, and requires step-up MFA before sending. `Export` buttons open a progress toast and deliver the file via a download link when the async job finishes.
* **Backend Logic & API:**
  * `GET /api/v1/analytics/enterprise/summary?from=&to=&branches=` returns KPI ribbon + per-branch rows from the read model (0.2); `GET /api/v1/analytics/enterprise/escalations` returns open critical escalations and degraded-branch alerts; `GET /api/v1/system/health` returns HL7 uptime and DB latency (internal probe values, cached 15 s).
  * KPI definitions follow 0.7.13: TAT compliance = reports released within target ÷ reports released; Rejection rate = rejected tubes ÷ received tubes; "Critical Values Dispatched: 19 Unacknowledged / 42 Total" counts `critical_alert` rows created today with status not `CLOSED` versus all.
  * Branch status rule (computed, not manually set): `Degraded` if any of: instrument locked > 30 min, overdue samples ≥ 5 % of open, TAT compliance < 90 %, cold-chain alarm; `Attention` if TAT compliance < 95 % or overdue ≥ 3 %; otherwise `Normal`. Thresholds are tenant configuration.
  * Load balancing alert (Multan example): when an instrument is `DOWN` and a routing rule (Page 7) exists, the `dispatch` service creates courier tasks and updates specimen destination; the alert text is generated from that event, not typed by hand.
  * `POST /api/v1/broadcasts` creates the broadcast, fans out through `notify` (push + in-app banner) and writes an audit event.
  * Exports: `POST /api/v1/exports` `{type: 'enterprise_pdf'|'financial_csv', params}` → 202 with `job_id`; worker renders and stores in object storage with a 24 h signed URL.
* **Data, Permissions & Audit:**
  * Reads: `branch`, `order_line`, `invoice`, `payment`, `critical_alert`, `instrument`; permission `analytics.enterprise.read` (SA, plus CO read-only). Financial figures hidden for roles without `commission.ledger.read`/finance access.
  * Audit: dashboard exports and broadcasts (`EXPORT_ENTERPRISE`, `BROADCAST_SENT`) with filter parameters.
* **Edge Cases & Validation:**
  * A branch offline > 5 min shows last-known values with a grey "Stale" tag and is excluded from consolidated TAT averages (its revenue is still shown from the payments received).
  * Custom range limited to 366 days; ranges > 92 days use pre-aggregated daily tables and display "Daily granularity".
  * Time zone: day boundaries use each branch's local day; the consolidated view uses the tenant default zone and states it in the tooltip.

---

## Page 2: Master Test Catalog Manager (Super Administrator)

* **Header & Taxonomy Control:**
  * Title: "DIAGNOSTIC TEST ARCHITECTURE & PRICING REGISTRY"
  * Sub-heading: "Configure standardized test categories, multi-analyte panels/profiles, reference intervals, LOINC mappings, and pricing tiers across branches."
* **Search & Filter Controls:**
  * Search Bar: `Search by Test Name, Short Code, LOINC, Department, or Billing CPT...`
  * Taxonomy Filter: `[ Level: All (Categories / Profiles / Analytes) ▼ ]`
  * Department: `[ All Departments (Hematology, Biochemistry, Microbiology, Histopathology, Immunology) ▼ ]`
* **Test Catalog Hierarchical Tree / Grid:**
  | Taxonomy Level | Code | Display Name | Dept / Workstation | Standard Price (PKR) | LOINC Code | Specimen Type | Default TAT | Auto-Verify |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Profile** | `P-CBC` | Complete Blood Count with ESR | Hematology | 1,450 | 58410-2 | EDTA Whole Blood (2ml Lavender) | 120 Mins | `Enabled` |
  | ↳ Analyte | `A-HGB` | Hemoglobin | Hematology | (Included) | 718-7 | EDTA Whole Blood | 120 Mins | `Enabled` |
  | ↳ Analyte | `A-WBC` | Total Leukocyte Count (WBC) | Hematology | (Included) | 6690-2 | EDTA Whole Blood | 120 Mins | `Enabled` |
  | ↳ Analyte | `A-PLT` | Platelet Count | Hematology | (Included) | 777-3 | EDTA Whole Blood | 120 Mins | `Manual Review`|
  | **Profile** | `P-LFT` | Liver Function Tests Complete | Biochemistry | 2,200 | 24325-3 | Serum Separator Tube (3ml Gold) | 180 Mins | `Enabled` |
  | ↳ Analyte | `A-TBIL` | Total Bilirubin | Biochemistry | (Included) | 1975-2 | Serum | 180 Mins | `Enabled` |
  | ↳ Analyte | `A-SGPT` | ALT / SGPT | Biochemistry | (Included) | 1742-6 | Serum | 180 Mins | `Enabled` |
  | ↳ Analyte | `A-ALKP` | Alkaline Phosphatase | Biochemistry | (Included) | 6768-6 | Serum | 180 Mins | `Enabled` |
  | **Analyte** | `A-HBA1C`| Glycated Hemoglobin (HbA1c) | Special Chemistry | 1,800 | 4548-4 | Whole Blood (Lavender) | 240 Mins | `Enabled` |
* **Analyte Parameter Configuration Drawer (Focus: `A-HGB` Hemoglobin):**
  * Target Analyte: Hemoglobin (`A-HGB`) | Units: `g/dL` | Decimal Precision: `1`
  * Method: Spectrophotometric SLS / Electrical Impedance | Instrument Channel: `SYS_XN_HGB`
  * Stratified Reference Intervals:
    * Adult Male (18–65 yrs): `13.5 - 17.5 g/dL` | Critical Low: `< 7.0 g/dL` | Critical High: `> 20.0 g/dL`
    * Adult Female (18–65 yrs): `12.0 - 15.5 g/dL` | Critical Low: `< 6.5 g/dL` | Critical High: `> 19.0 g/dL`
    * Infant (0–1 yr): `11.0 - 14.0 g/dL` | Critical Low: `< 8.0 g/dL` | Critical High: `> 22.0 g/dL`
  * Delta Check Logic: Flag if delta value shifts `> 2.5 g/dL` within `72 hours`.
* **Action CTAs:**
  * `[ + Create New Profile ]` | `[ + Add Single Analyte ]` | `[ Push Catalog to All Branches ]` | `[ Import LOINC Mapping File ]`


#### Logic Specification - Page 2 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Tree/grid toggle: tree mode lazy-loads children on expand (`↳` rows), grid mode is flat with a `Taxonomy Level` filter. Search is debounced 250 ms and matches name, short code, LOINC, CPT and synonyms; results highlight the matching fragment and auto-expand the parent profile.
  * Selecting an analyte opens the right-hand configuration drawer. The drawer is a form with sections (Identity, Specimen, Method & instrument mapping, Reference intervals, Critical limits, Delta rule, Auto-verification, Pricing & branch overrides). Dirty state shows a "Unsaved changes" bar; `Esc` asks for confirmation.
  * Reference-interval editor is a grid with rows `{sex, age from, age to, condition, low, high, crit low, crit high}`; it validates live that rows for one sex do not overlap in age and that the union covers 0–120 years (gaps shown as a red "uncovered ages" banner). Age inputs accept `d/w/m/y` units and are normalised to days.
  * Profile editor: drag analytes in/out and re-order; the price field shows "Sum of parts" for reference but profile price is independent. Removing an analyte used by open orders is blocked with a list of affected orders.
  * `Push Catalog to All Branches` opens a diff dialog (added / changed / removed items, price changes with old → new) and a branch checklist; requires reason and ✱ second approval; shows progress per branch.
* **Backend Logic & API:**
  * `GET /api/v1/catalog/tests?level=&dept=&q=&cursor=`; `GET/PUT /api/v1/catalog/tests/{id}` (If-Match version); `POST /api/v1/catalog/profiles`; `PUT /api/v1/catalog/profiles/{id}/members`; `POST /api/v1/catalog/import/loinc` (CSV/JSON, dry-run option returns row-level errors); `POST /api/v1/catalog/publish` `{branches[], reason}`.
  * **Versioning:** catalog edits are saved as a *draft revision*; publish makes the revision active at `effective_from` (default now). Orders and results always reference the revision active when the order was created (historical orders never change when the catalog changes).
  * Validation rules: unique `code` per tenant; analyte requires unit, decimals (0–6), specimen type and department; profile requires ≥ 1 analyte; price ≥ 0; LOINC must match pattern `^\d{1,5}-\d$` and exist in the loaded LOINC table (warning if deprecated); critical limits must lie outside the normal range (`crit_low < low`, `crit_high > high`); delta windows 1–720 h.
  * Reference-range changes affect **new** results only; a re-evaluation tool (`POST /catalog/tests/{id}/reflag-preview`) lists unreleased results whose flags would change.
  * Auto-verify toggle is rejected for analytes without a configured AMR or delta rule (422 `RESULT_REQUIRES_RULES`).
  * Branch push: for each branch, upsert price/test revisions in a single transaction; branch-level overrides (price or disabled test) are preserved unless the admin ticks "overwrite overrides". The relay invalidates the Redis catalog cache by key `catalog:{tenant}:{branch}:{rev}`.
* **Data, Permissions & Audit:**
  * Tables: `test`, `profile_member`, `reference_range`, `price_item`, `catalog_revision`; permissions `catalog.manage` (SA), `catalog.publish` ✱; Lab Admin may only set branch price/disable overrides.
  * Audit: every field change with before/after, reason required for reference range, critical limit, delta, auto-verify and price changes.
* **Edge Cases & Validation:**
  * Duplicate LOINC across two analytes is allowed only when marked as method variants; otherwise a warning is shown.
  * Disabling a test hides it from ordering screens immediately but leaves existing orders processable.
  * Pediatric ranges: neonates are stored in days; the `Infant (0–1 yr)` row is interpreted as 0–364 days.

---

## Page 3: Role-Based Access Control (RBAC) & User Provisioning (Super Administrator)

* **Tagline & Security Context:**
  * Title: "ENTERPRISE IDENTITY, PRIVILEGE MATRIX & RBAC DIRECTORY"
  * Subtitle: "Enforce least-privilege security, HIPAA PHI data access controls, and Pakistani healthcare compliance rosters."
* **Role Summary Tabs:**
  * Super Admin (3) | Lab Administrator (14) | Pathologist (8) | Lab Technologist (42) | Receptionist (28) | Phlebotomist (31) | Referring Doctor (320)
* **User Accounts Directory Table:**
  | Staff ID | Full Name | Official Role | Assigned Branch | CNIC / Council ID | Two-Factor (MFA) | Last Active | Account Status | Actions |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `EMP-1001` | Dr. Tariq Masood | Super Administrator | Enterprise (All) | 35201-1234567-1 | `Enforced (TOTP)` | 10 mins ago | `Active` | `[ Edit ]` `[ Keys ]` |
  | `EMP-1042` | Dr. Shireen Akram | Senior Pathologist | LHR-HUB-01 | PMDC 12890-P | `Enforced (TOTP)` | Active Now | `Active` | `[ Edit ]` `[ Perms ]` |
  | `EMP-2015` | Zubair Hassan | Lab Technologist | LHR-HUB-01 | PMF 99214-T | `Enforced (SMS)` | Active Now | `Active` | `[ Edit ]` `[ Suspend ]` |
  | `EMP-3044` | Hina Shah | Front Desk Receptionist | LHR-BR-02 | 35202-9876543-2 | `Standard` | 25 mins ago | `Active` | `[ Reset PIN ]` |
  | `EMP-4012` | Kamran Baig | Mobile Phlebotomist | LHR Fleet Area 1 | 35201-5544332-1 | `Mobile Device Linked`| 5 mins ago | `Active` | `[ Track Device ]` |
  | `EMP-2088` | Salman Durrani | Lab Technologist | MUL-SAT-01 | PMF 88123-T | `Enforced (SMS)` | Yesterday | `Locked (3 Fails)` | `[ Unlock ]` |
* **Granular Privilege Matrix Configuration Drawer (Technician Role):**
  * `[✓]` Can view assigned department pending worklist
  * `[✓]` Can enter raw analyte observations and machine manual readings
  * `[✓]` Can initiate sample rejection and order redraws
  * `[✓]` Can run instrument calibration and Levey-Jennings QC logs
  * `[✗]` Can modify verified/released clinical results *(Locked to Pathologist/Admin)*
  * `[✗]` Can view doctor commission ledgers and payout percentages *(Strictly Blocked)*
  * `[✗]` Can grant patient discounts or write off billing balances *(Strictly Blocked)*
* **Emergency Override ("Break-Glass Protocol"):**
  * Emergency Access Escalate: Allows technician to unlock restricted bio-profile under critical life-saving event.
  * Mandatory Audit Note: Reason code + automatic high-priority email notification pushed to CMO and Super Admin.
* **Control Actions:**
  * `[ + Provision New Staff User ]` | `[ Export Security Audit Bundle ]` | `[ Enforce Enterprise-wide Password Reset ]`


#### Logic Specification - Page 3 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Role tabs show live counts; user table supports filters (branch, status, MFA state, license-expiry within 90 days) and bulk actions (suspend, force password reset) with a selection counter and a confirmation dialog listing every affected user.
  * `Provision New Staff User` wizard: (1) identity (CNIC validation, council number + expiry for clinical roles), (2) role and branch scope, (3) MFA method and device linking, (4) review + send invitation. The wizard blocks "Next" until each step validates; role defaults pre-fill the permission preview.
  * Privilege drawer: checkbox list grouped by module, with locked (greyed + tooltip "Blocked by policy") items that cannot be toggled; a "Compare with default role" diff view; saving shows an impact summary ("12 users affected").
  * Break-glass panel shows active elevations with remaining time and a "Revoke now" button; creating a new elevation is requested from the user's own session (this screen only reviews them).
  * Sensitive fields are masked (`35201-*****67-1`); `Reveal` requires step-up and logs a view event.
* **Backend Logic & API:**
  * `GET /api/v1/users?role=&branch=&status=&q=`; `POST /api/v1/users` (creates user in `INVITED` state, sends one-time activation link valid 48 h); `PATCH /api/v1/users/{id}` ; `POST /api/v1/users/{id}/suspend|unlock|reset-pin|reset-mfa`; `GET/PUT /api/v1/roles/{id}/permissions`; `POST /api/v1/security/force-password-reset` `{scope}`.
  * Rules: role elevation (granting a role with more permissions than the grantor holds) is refused; a Lab Admin cannot create a Super Admin; the last active Super Admin cannot be suspended or downgraded (422 `LAST_SUPER_ADMIN`); custom role permissions must be a subset of the platform permission catalogue (0.3.3) and may not grant hard-denied permissions to the technician role.
  * Clinical roles (pathologist, technologist, doctor) require `council_reg_no` and `council_expiry`; the nightly job sets accounts to `SUSPENDED_LICENSE_EXPIRED` on expiry (after a 14-day grace configurable) and raises a task one 45/30/14 days before.
  * Permission changes increment `perm_version`; tokens carrying an older version are rejected on next refresh (≤ 15 min), and a `user:{id}` socket event forces immediate re-auth for sensitive revocations.
  * Break-glass: `POST /api/v1/breakglass` `{patient_id, reason_code, note}` validates the reason (≥ 20 chars), grants a scoped 60-minute grant, emits high-priority notifications (CMO + SA) and creates a review task. Every call under a grant adds `breakglass_grant_id` to audit rows.
  * `Enforce Enterprise-wide Password Reset` sets `must_change_password=true` for the selected scope, revokes refresh tokens, and sends instructions; excluded: the executing admin until the job completes.
* **Data, Permissions & Audit:**
  * Tables: `user`, `staff_profile`, `role`, `role_permission`, `user_branch_scope`, `mfa_device`, `breakglass_grant`; permissions `user.manage`, `rbac.manage` (SA), limited `user.manage` for Lab Admin within own branch.
  * Audit events: `USER_CREATED`, `ROLE_CHANGED`, `PERMISSION_CHANGED`, `ACCOUNT_LOCKED/UNLOCKED`, `MFA_RESET`, `BREAKGLASS_GRANTED/USED/REVOKED`, `SECURITY_BUNDLE_EXPORTED`.
* **Edge Cases & Validation:**
  * CNIC uniqueness across staff and doctors; duplicate attempt shows which existing profile holds it (to authorized viewers only).
  * Bulk suspend never includes the actor; suspension revokes all refresh tokens and live sockets within 5 seconds.
  * Phlebotomist device linking binds `device_id`; a second device requires admin approval.

---

## Page 4: Commission Rules Engine & Legal Compliance Desk (Super Administrator)

* **Header:** COMMISSION ENGINE & REFERRAL REVENUE ALLOCATION RULES
* **Compliance Advisory Banner:**
  * "REGULATORY NOTICE: In accordance with international fair trade standards and ethical healthcare frameworks, fixed flat-rate handling allocations are recommended over diagnostic volume-scaling inducements."
* **Global Rule Templates:**
  * Template A: Flat Fair-Market Referral Allowance (PKR 200 per ultrasound / PKR 150 per standard profile)
  * Template B: Tiered Clinical Engagement Rate (10% standard, scaling to 15% above 50 patients/mo)
  * Template C: B2B Institutional Collection Partner Margin (Fixed 25% wholesale pricing invoice)
* **Active Doctor Assignment Matrix:**
  | Doctor Ref ID | Clinician Name | PMDC Registration | Clinic / Hospital Affiliation | Rule Type | Percentage Rate | Excluded Tests | Minimum Invoice | Compliance Risk |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `DOC-0012` | Dr. Asif Khan | PMDC 45812-S | Khan Clinic & Maternity, LHR | Percentage | 15.0% Net | Genetic Panels, PCR | PKR 1,000 | `Low / Cleared` |
  | `DOC-0045` | Dr. Sara Malik | PMDC 66201-P | City Medical Complex, LHR | Flat Fee | PKR 250 / Profile | Emergency STAT | None | `Safe Harbor` |
  | `DOC-0108` | Dr. Bilal Ahmed | PMDC 33190-N | Ahmed Surgical Hospital, KHI | Tiered | 12% - 18% Band | Blood Bank, Biopsy | PKR 1,500 | `Review Flag` |
  | `DOC-0211` | Dr. Qasim Rizvi | PMDC 78120-P | Shifa Family Practice, ISB | Flat Fee | PKR 150 / Profile | Routine Urine | None | `Safe Harbor` |
* **Rule Editor Modal (Dr. Asif Khan - `DOC-0012`):**
  * Calculation Method: `[ Percentage of Net Collected Revenue ▼ ]`
  * Allocation Percentage: `15.0%`
  * Deductions: Minus Reagent Cost `[ No ]` | Minus Disposable Sampling Kit (PKR 80) `[ No ]`
  * Cap Limit: Maximum commission per single high-ticket test: `PKR 1,500`
  * Valid Dates: `01 Jan 2026` to `31 Dec 2026` | Auto-renewal: `[ Checked ]`
* **Automated Audit Safeguards:**
  * Rule Change Log: "Super Admin moved Dr. Bilal Ahmed from a 20% flat rate to the 12%-18% tiered band on 01 Oct 2026 to conform with QMS."
* **Action Buttons:**
  * `[ + Add Doctor Commission Rule ]` | `[ Run Audit Compliance Scan ]` | `[ Export Doctor Rate Agreements ]`


#### Logic Specification - Page 4 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Assignment matrix has inline compliance badges and a filter `Compliance Risk = Review Flag`. Opening the Rule Editor modal loads the active version plus history; the form recalculates a **live preview** ("Sample invoice PKR 4,905 → commission PKR 735.75") on every field change using the same API the backend uses (`POST /commission/rules/simulate`), never a duplicated formula in the client.
  * Calculation method select changes the visible fields: `Percentage` (rate, base, caps), `Flat` (amount, unit: per profile / per referral), `Tiered` (band table with from–to patients and rate, marginal), `B2B Margin` (price list picker). Switching clears incompatible fields after confirmation.
  * Excluded tests multi-select supports tests, departments and tags (for example "Genetic", "PCR"); selected exclusions appear as removable chips with the number of historical invoices affected.
  * Rule templates A/B/C can be applied to a doctor with one click, then edited; the editor shows "Differs from template" diff.
  * The compliance banner is static; the per-rule risk chip opens a panel with the reasoning (e.g. "Percentage model linked to volume: legal sign-off missing").
* **Backend Logic & API:**
  * `GET /api/v1/commission/rules?doctor=&risk=`; `POST /api/v1/commission/rules` (creates new version, state `PENDING_APPROVAL`); `POST /api/v1/commission/rules/{id}/approve` ✱ (approver ≠ author); `POST /api/v1/commission/rules/simulate`; `POST /api/v1/commission/compliance-scan`; `GET /api/v1/commission/rules/{id}/history`.
  * Validation: percent 0–100 with max 2 decimals; flat ≥ 0; cap ≥ 0; `valid_to > valid_from`; tier bands contiguous and non-overlapping; one *active* rule per doctor per date (overlaps rejected 422 `RULE_OVERLAP`); rules cannot be backdated before the last closed settlement date (accrued lines are never recalculated).
  * Accrual semantics follow 0.7.7 (accrue on collected payment; exclusions and minimum invoice; caps; kit deduction subtracts the configured amount from the eligible base per invoice when set to *Yes*). In the sample, Dr. Asif Khan has the sampling-kit deduction set to **No** so that PKR 4,905 yields exactly PKR 735.75 (Pages 32, 41).
  * Auto-renewal: nightly job clones expiring rules to the next period with `PENDING_APPROVAL` status 30 days before `valid_to`; if not approved, the rule lapses and accrual stops (alert to Super Admin).
  * Compliance scan job evaluates all active rules against policy (flat/percentage, thresholds, sign-off presence, FMV note present, outlier detection: effective share > 20 % of revenue) and writes a `compliance_scan_result` with findings; results feed the Risk column.
  * Rule change log is derived from `commission_rule_version` + audit events; entries are immutable and exportable (`Export Doctor Rate Agreements` generates a PDF with signature blocks).
* **Data, Permissions & Audit:**
  * Tables: `commission_rule`, `commission_rule_version`, `rule_template`, `compliance_scan_result`, `legal_signoff`; permission `commission.rule.manage` ✱ (SA only). Lab Admin/Finance can read.
  * Audit: `RULE_CREATED`, `RULE_APPROVED`, `RULE_EXPIRED`, with before/after JSON and reason.
* **Edge Cases & Validation:**
  * Changing a rate mid-month applies from `effective_from` (default next business day 00:00 branch time); invoices already collected remain on the old version.
  * A doctor without a verified PMDC number cannot have an active rule.
  * Self-referral guard: a rule cannot be created for a doctor who is also a lab staff member without compliance flag `CONFLICT_OF_INTEREST_REVIEWED`.

---

## Page 5: Interoperability, HL7 Engine & API Hub (Super Administrator)

* **Title:** CLINICAL INTEROPERABILITY, HL7/FHIR GATEWAYS & INSTRUMENT INTERFACES
* **Gateway Status Bar:**
  * HL7 v2.x Listening Port: `2575 (TCP/IP MLLP Active)` | Inbound Messages Today: `14,812` | Ack Error Rate: `0.02%`
  * FHIR R4 REST API: `https://api.medlab.pk/fhir/r4` | Endpoints: `Patient, Observation, DiagnosticReport`
  * EMR Webhook Integrations: `3 Systems Connected (Shifa HIS, DoctorDesk Cloud, Instacare)`
* **Analyzer Interface Connections Table:**
  | Instrument ID | Manufacturer & Model | Department | Connection Protocol | IP / Serial Address | Status | Last Data Packet Received | Parsing Engine |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `EQ-HEM-01` | Sysmex XN-1000 Automated Hematology | Hematology | ASTM / RS-232 TCP | 192.168.1.101:5000 | `● Online Receiving` | 14 seconds ago (CBC 18 Analytes) | SysmexASTM_v2 |
  | `EQ-BIO-01` | Roche Cobas 6000 Chemistry Analyzer | Biochemistry | HL7 v2.5 MLLP | 192.168.1.105:2575 | `● Online Receiving` | 42 seconds ago (LFT / Lipid) | RocheCobas_HL7 |
  | `EQ-IMM-01` | Abbott Architect i2000SR Immunoassay | Immunology | ASTM E1394 | 192.168.1.109:4001 | `● Online Receiving` | 2 mins ago (Troponin / Thyroid) | AbbottArchitect_v1 |
  | `EQ-COA-01` | Stago Compact Max Coagulation | Coagulation | Serial to Ethernet | 192.168.1.112:8000 | `⚠ Intermittent Ping`| 18 mins ago (PT/INR) | Stago_Bidirectional |
  | `EQ-MIC-01` | bioMérieux VITEK 2 Compact | Microbiology | Proprietary Network | 192.168.1.118:2000 | `● Standby / Ready` | 1 hour ago (AST Sensitivity) | Vitek_DirectParse |
* **Raw HL7 Message Inspection Console (Live Stream):**
  ```text
  MSH|^~\&|SysmexXN|LHRMain|MedLabLIMS|LHRMain|20261105131522||ORU^R01|MSG009821|P|2.5
  PID|1||MR-004521^^^MedLab^MR||Ali^Muhammad||19880412|M|||Street 14 Gulberg Lahore||03001234567
  OBR|1|ORD-2026-99214|BC-99214-01|58410-2^Complete Blood Count^LN|||20261105125500|||||||||DOC-0012^Dr Asif Khan
  OBX|1|NM|718-7^Hemoglobin^LN||14.2|g/dL|13.5-17.5|N|||F|||20261105131500|SYS_XN_01
  OBX|2|NM|6690-2^Leukocytes^LN||8.4|10*3/uL|4.0-11.0|N|||F|||20261105131500|SYS_XN_01
  OBX|3|NM|777-3^Platelets^LN||245|10*3/uL|150-450|N|||F|||20261105131500|SYS_XN_01
  ```
* **Message Routing Rules:**
  * Automatic Match by Barcode / Specimen ID (OBR-2 / OBR-3 mapped to Sample Tube ID).
  * Auto-populate Pending Worklist with verification status: `Auto-Populated (Awaiting Tech Review)`.
* **Action CTAs:**
  * `[ Test Instrument Ping ]` | `[ View Error Dead-Letter Queue (3) ]` | `[ Download Interoperability Audit Log ]`


#### Logic Specification - Page 5 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Gateway status bar polls `GET /interop/status` every 10 s (or WebSocket `instrument:*` events); each instrument row shows a connection state chip with a mini sparkline of messages/min and last packet time (relative, auto-updating each second).
  * Raw HL7 console streams parsed messages via WebSocket with pause/resume, text filter (patient MRN, message type), and "copy segment". Segments are syntax-highlighted; PHI fields (PID-5 name, PID-3 MRN) are masked unless the viewer has `interop.view_phi` (default SA only), and the unmask action is audited.
  * Instrument edit drawer: protocol (ASTM E1394 / HL7 v2.x MLLP / serial-to-Ethernet / proprietary), host:port or COM settings, parser profile, test-code mapping grid (`instrument code ↔ LIMS analyte`), unit conversion, flags mapping. `Test Instrument Ping` shows result of TCP connect, handshake and echo with latency.
  * Dead-letter queue (DLQ) viewer lists failed messages with error reason, raw payload, suggested fix; actions: `Edit & Reprocess`, `Discard (reason)`, `Assign to specimen`.
* **Backend Logic & API:**
  * Inbound listener: MLLP server on port 2575 (`<VT>msg<FS><CR>` framing); ASTM adapter handles ENQ/ACK/NAK frames with checksum; each message gets an `instrument_message` row (`RECEIVED`) before parsing. An HL7 ACK (`AA` accepted / `AE` error / `AR` rejected) is returned within 3 seconds; unparsable messages return `AE` and enter the DLQ.
  * **Parsing & matching pipeline:** (1) parse segments (MSH, PID, OBR, OBX); (2) resolve specimen by `OBR-3` (filler/placer tube barcode) → fallback `OBR-2` (order number) → fallback `PID-3` + collection time window; (3) map `OBX-3` code (LOINC or instrument code) to analyte through the instrument mapping; (4) convert units if `OBX-6` differs from the catalogue unit; (5) apply reference-range selection, flags and delta (0.7.4); (6) store as `AUTO_PARSED` result linked to the order line; (7) publish worklist event with status `Auto-Populated (Awaiting Tech Review)`.
  * Result status handling: `OBX-11` `P` preliminary stored as draft; `F` final accepted; `C` corrected creates a new result version and notifies the technologist (never silently overwrites verified data); duplicates identified by (`instrument`, `message control id`) are acknowledged but ignored.
  * Instrument lock: if the instrument is in `LOCKED_MAINTENANCE` or QC lock, parsed results are stored but marked `HELD(qc|maintenance)` and cannot be verified (0.7.6).
  * Bidirectional query (host query): `QRY^Q02`/ASTM query returns the pending order tests for the scanned barcode; unknown barcodes return "no order" and raise an alert.
  * FHIR: `GET/POST /fhir/r4/Patient|Observation|DiagnosticReport` with OAuth2 client-credentials scopes per EMR integration; only `RELEASED` reports are exposed; `Observation` includes LOINC code, value, unit, reference range, interpretation.
  * Webhooks to EMRs are signed (HMAC-SHA256 header), retried with back-off for 24 h, and queued in an outbound DLQ after final failure.
  * Message retention: raw payload 24 months, parsed rows with results permanently.
* **Data, Permissions & Audit:**
  * Tables: `instrument`, `instrument_mapping`, `instrument_message`, `integration_client`, `dlq_item`; permissions `interop.manage` (SA), `interop.read` (LA).
  * Audit: instrument config changes, mapping changes, DLQ discards/reprocessing, PHI unmask, credential rotation.
* **Edge Cases & Validation:**
  * Matching depends on identifiers: the sample message carries the order number `ORD-2026-99214` in OBR-2 and the tube barcode `BC-99214-01` in OBR-3, which is how it links to the specimen on Page 21.
  * Barcode not found: message goes to DLQ with reason `SPECIMEN_NOT_FOUND`; the technologist can attach it manually after verifying identity.
  * Result for an analyte not ordered is stored as `UNORDERED` and shown in a separate "Extra results" panel; it never auto-attaches to a report.
  * Time drift: if OBR/OBX timestamps differ from server time by > 10 minutes, a warning is raised on the instrument.

---

## Page 6: Global Immutable Audit Log Viewer (Super Administrator / Compliance)

* **Header:** SYSTEM TRACEABILITY & REGULATORY AUDIT EXPLORER
* **Security Seal:** "WORM (Write-Once-Read-Many) Cryptographic Storage. Every modification to patient health info, billing ledgers, or clinical results is permanently stamped with user, IP, and UTC timestamp."
* **Search & Forensic Query Filters:**
  * Filter by User: `[ All Staff Users ▼ ]` | Module: `[ Clinical Result Entry ▼ ]`
  * Event Type: `[ Update / Override / Critical Action ▼ ]` | Date Window: `Last 24 Hours`
* **Audit Trail Records Table:**
  | Log ID | Timestamp (PKT) | Actor (ID & Name) | Client IP & Host | Target Entity / Record | Action Executed | Previous State | New Modified State | Justification Reason |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `LOG-99201` | 13:12:04 | `EMP-1042` Dr. Shireen A. | 192.168.1.42 (Path-Wks) | `RES-44120` (Fatima N.) | `Result Override` | Platelet: `42 x10^3/uL` | Platelet: `185 x10^3/uL` | "EDTA clump resolved by manual peripheral smear scan" |
  | `LOG-99200` | 13:08:44 | `EMP-3044` Hina Shah | 192.168.1.18 (FrontDesk) | `INV-88124` (Ahmed R.) | `Discount Applied` | Balance: `PKR 2,200` | Balance: `PKR 1,980 (10%)` | "Referring doctor concession request card shown" |
  | `LOG-99198` | 12:45:12 | `EMP-2015` Zubair Hassan | 192.168.1.88 (Tech-Hem) | `SAMP-1094` (Kamran M.) | `Sample Rejected` | Status: `Accessioned` | Status: `Rejected - Hemolyzed` | "Gross hemolysis index 3+, unusable for accurate K+/LDH" |
  | `LOG-99182` | 11:30:19 | `EMP-1001` Dr. Tariq M. | 10.0.0.1 (VPN / Admin) | `DOC-0045` Dr. Sara M. | `Commission Rate Edit` | Rate: `10% Net` | Rate: `Flat PKR 250` | "Contract updated to 2026 Fair Harbor standard" |
* **Record Cryptographic Verification Tool:**
  * Selected Entry: `LOG-99201`
  * SHA-256 Hash: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
  * Status: `✔ Cryptographic Signature Valid (Block #41,209 Integrity Confirmed)`
* **Export Actions:**
  * `[ Export Official Regulatory PDF ]` | `[ Export CSV for PHC Inspection ]` | `[ Send to External Legal Counsel ]`


#### Logic Specification - Page 6 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Filter bar with user, module, entity ID, action type, date-time range, IP and free-text over `reason`; "Last 24 Hours" default; saved queries per user. Results are server-paginated (cursor) and never fully loaded; row expansion shows a JSON diff (field-level before/after) with sensitive values masked.
  * Selecting an entry runs `Verify` on demand: shows the stored hash, recomputed hash and chain position; a green check means the chain from that entry back to the last anchored Merkle root is valid; red shows the first mismatching block.
  * Export dialog requires purpose (regulator/legal/internal), scope, and recipient; exports to external counsel require ✱ approval and watermark the PDF with recipient and timestamp.
  * No edit or delete control exists anywhere in the screen; there is no "undo".
* **Backend Logic & API:**
  * `GET /api/v1/audit?actor=&module=&entity=&action=&from=&to=&q=&cursor=` served from the search index (near-real-time lag ≤ 5 s) with fallback to partitioned DB for ranges older than the index horizon; `GET /api/v1/audit/{id}/verify`; `POST /api/v1/audit/exports`.
  * Hash chain per 0.7.9: `hash_n = SHA256(hash_{n-1} || canonical_json(entry_n))`; blocks are the hourly Merkle roots stored in Object Lock; verification recomputes up to the nearest anchor. The displayed hash is the full 64 hex characters (the sample value is illustrative).
  * Query restrictions: viewers see only branches in their scope; Compliance Auditor sees all but cannot see decrypted CNIC/bank values (masked in `before/after`). Searching by patient identifiers writes an `AUDIT_QUERIED` event (auditing the auditors).
  * Retention and legal hold: a legal hold flag on an entity or date range blocks archival/deletion jobs; holds are set only by SA + CO jointly.
  * Export formats: PDF (signed, with chain proof), CSV for PHC with column set fixed by regulator template; export job logs file hash.
* **Data, Permissions & Audit:**
  * Tables: `audit_log` (append-only, partitioned by month), `audit_anchor`, `audit_export`; permissions `audit.read`, `audit.export`; DB role for the app has no `UPDATE`/`DELETE` privilege on audit tables.
  * Audit: reading the audit log, exporting, verifying, and legal-hold changes.
* **Edge Cases & Validation:**
  * An entry within the current hour is "pending anchor" (chain valid, anchor not yet published); the UI says so instead of failing verification.
  * If verification fails, the system raises a P1 security incident, blocks audit exports, and notifies SA + CO.
  * Time range > 31 days requires at least one more filter to protect performance.

---

## Page 7: Multi-Branch & Franchise Management Hub (Super Administrator)

* **Title:** ENTERPRISE NETWORK, FRANCHISE GOVERNANCE & LOGISTICS MAP
* **Overview Metrics:**
  * Active Branches: 14 | Satellite Labs: 6 | Collection Kiosks: 28 | Courier Bikes Dispatched: 18
* **Branch Entity Configuration Table:**
  | Branch Code | Branch Name | Category | City / Location | Manager In-Charge | Daily Sample Cap | Cold-Chain Status | PHC License No. | License Expiry | Operational Status |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `BR-01` | Lahore Main Hub | Main Processing Center | Jail Road, Lahore | Dr. Shireen Akram | Unlimited (5,000/day)| `Optimal (4.1°C)` | PHC-LAB-0012 | 14 Nov 2027 | `● Fully Active` |
  | `BR-02` | Gulberg Collection Hub | Collection & Rapid Bench | Gulberg III, Lahore | Asim Rauf | 300 / day | `Optimal (3.8°C)` | PHC-COL-0091 | 02 Mar 2027 | `● Fully Active` |
  | `BR-03` | Clifton Reference Center | Zonal Central Hub | Clifton Block 4, Karachi | Dr. Danish Qureshi | 3,000 / day | `Optimal (4.0°C)` | SHCC-LAB-0419 | 19 Aug 2027 | `● Fully Active` |
  | `BR-04` | Islamabad Diagnostics | Regional Hub | Blue Area, Islamabad | Nida Parveen | 1,500 / day | `Optimal (4.2°C)` | ICT-HEALTH-088 | 10 Jan 2027 | `● Fully Active` |
  | `BR-05` | Multan Satellite Branch | Satellite Testing Center | Nishtar Road, Multan | Tariq Mehmood | 400 / day | `⚠ Alert (7.8°C)` | PHC-LAB-0312 | 15 Dec 2026 | `▲ Maintenance` |
* **Branch Logistics Routing Rule Engine:**
  * Rule 1: Special Molecular (PCR / COVID / HBV viral loads) from Gulberg & Multan routed to **Lahore Main Hub** via daily temperature-controlled courier (departs 14:00 & 20:00).
  * Rule 2: Biopsy specimens from Islamabad collection centers auto-assigned to **Dr. Shireen Akram (Head of Histopathology)**.
* **Control Buttons:**
  * `[ + Register New Franchise Branch ]` | `[ Edit Sample Logistics Schedule ]` | `[ Download Branch Compliance Matrix ]`


#### Logic Specification - Page 7 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Map/list toggle: a map shows branches, collection kiosks and live courier positions; clicking a marker opens the branch panel. Cold-chain value shows colour and text (`Optimal`, `Alert`, `Critical`) and refreshes every 30 s from IoT stream.
  * Branch form (create/edit): identity, category, address with map pin, manager (search staff), daily sample cap, operating hours per weekday, PHC license number/expiry/upload, bank/cash settings, tax registration, time zone. Inline validation with required-by-category rules (collection kiosks do not need analyzers).
  * Logistics rule builder is a visual `IF … THEN …` editor: conditions (test category/code, origin branch, priority, time window), actions (destination branch, courier schedule, auto-assign pathologist). A **rule tester** accepts a sample order and shows which rule matched and the resulting route.
  * License expiry shows a countdown badge: amber at 90 days, red at 30 days; expired branches display `License Expired` and the action `Request Suspension Review`.
* **Backend Logic & API:**
  * `GET/POST /api/v1/branches`, `PATCH /api/v1/branches/{id}`, `POST /api/v1/branches/{id}/status` `{status, reason}`; `GET/PUT /api/v1/logistics/rules`; `POST /api/v1/logistics/rules/test`; `GET /api/v1/logistics/couriers/live`.
  * Branch creation seeds from tenant defaults: copies the current published catalog revision, price list, SOP set and roles; creates a default cash drawer and queue configuration. Branch codes are immutable after first order.
  * **Routing engine:** rules evaluated in ascending priority; first match wins; evaluated at specimen `COLLECTED` and re-evaluated if the destination goes `DOWN`. Output is a `specimen_route` with `ship_by` (next courier departure) and `due_at` considering stability limits; if the sample's stability would expire before the next departure, the engine selects an earlier or alternate departure or flags `NO_VIABLE_ROUTE` to the lab admin.
  * Daily sample cap: when a branch reaches 90 % of its cap, warn the manager; at 100 % new accessions are allowed for STAT only unless `hard_cap` is set; the cap resets at branch midnight.
  * Cold-chain: sensor readings are stored; thresholds per storage unit (2–8 °C fridge: warning > 7.0 or < 2.5 for 10 min, alarm > 8.0 or < 2.0 for 15 min; −20 °C freezer: alarm > −15 °C for 15 min). Alarms create a `cold_chain_event`, notify manager and roster-on-call, and auto-create an incident (Page 18) if the alarm persists > 30 min.
  * Status changes to `Maintenance`/`Suspended` stop new registrations at that branch after confirmation, reroute pending courier collections, and notify affected staff and patients with booked home visits.
* **Data, Permissions & Audit:**
  * Tables: `branch`, `branch_hours`, `logistics_rule`, `specimen_route`, `courier_task`, `sensor_reading`; permission `branch.manage` (SA).
  * Audit: branch create/edit/status, rule changes, license uploads.
* **Edge Cases & Validation:**
  * Two rules with identical conditions and priority are rejected; a rule whose destination lacks the required capability (no PCR equipment) is rejected.
  * Franchise branches (separate legal entity) have `franchise=true`: financial consolidation applies royalty/revenue-share settings (Page 56) and data visibility is restricted to that franchisee's users.

---

## Page 8: Branch Operations Dashboard (Lab Administrator / Manager)

* **Top Navigation & Context:**
  * Active Facility: `Lahore Main Processing Hub (BR-01)` | Shift: `Morning Shift`
  * System Date: `Thursday, 05 Nov 2026` | Manager On Duty: `Asim Rauf (Admin ID: ADM-012)`
* **Real-Time Operational Counter:**
  * **Today's Patients Registered:** 480 `(Walk-in: 320 | Online/Home: 160)`
  * **Gross Receipts Today:** PKR 985,400 `(Cash: 420,000 | Cards: 310,000 | Digital Wallets: 185,400 | Dues: 70,000)`
  * **Specimens Accessioned:** 1,120 Tubes `(Hematology: 450 | Biochemistry: 510 | Serology: 160)`
  * **Pending Verification Queue:** 84 Tests `(14 STAT urgent | 70 Routine)`
  * **Average Report Turnaround Time:** 1 Hour 42 Minutes `(Bench Target: 2h 00m)`
  * **Active Incident Flags:** 1 Near-Miss (Mislabeled Tube Caught at Accessioning)
* **Live Staff On-Duty Roster Board:**
  | Staff Member | Designation | Assigned Bench | Clock-In Time | Samples Processed | QC Status | Current Activity |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | Zubair Hassan | Senior Technologist | Hematology (Sysmex XN) | 06:55 (On Time) | 182 | `Passed (07:15)` | Running Batch #4 |
  | Nadia Khalid | Medical Technologist | Biochemistry (Cobas 6000) | 07:02 (On Time) | 240 | `Passed (07:22)` | Entering Manual Titrations |
  | Omer Farooq | Junior Technician | Sample Accessioning | 06:48 (On Time) | 390 | `N/A` | Scanning Inbound Courier Batch |
  | Dr. Shireen Akram | Consultant Pathologist| Final Verification Station | 08:30 (On Time) | 128 Verified | `Approved QC` | Reviewing Peripheral Smears |
  | Hina Shah | Head Receptionist | Cash Desk 1 | 06:50 (On Time) | 142 Invoiced | `Drawer Bal: OK`| Registering Walk-in Patient |
* **Urgent Action / STAT Alert Feed:**
  * `[STAT 13:14]` Patient MR-004523 (Cardiac Ward): CK-MB and Troponin-I urgent report due in 16 mins.
  * `[QC WARN 12:40]` Cobas Electrolyte ISE module: Potassium Cal slope drift approaching 1.8 SD. Recalibration prompt.
* **Quick Action Links:**
  * `[ Create Emergency Staff Shift Swap ]` | `[ Trigger End-of-Day Reconciliation ]` | `[ Export PHC Shift Sheet ]`


#### Logic Specification - Page 8 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Header context (branch, shift, date) comes from the session; the Lab Admin can switch only among their permitted branches. Counters subscribe to the branch room and update in place; each counter links to the relevant drill-down with filters pre-applied (for example *Pending Verification* → Page 49 filtered queue summary).
  * Staff roster board shows clock-in status with colours for `On Time`, `Late (n min)`, `Absent`; click a row for a staff panel (activity, QC status, current bench). The `QC Status` cell mirrors Page 24 status for the staff's bench instruments.
  * STAT/alert feed is ordered by severity then time; each item has `Acknowledge` and `Open` actions; acknowledging stores the user and time so other admins see who owns it.
  * Quick actions: `Create Emergency Staff Shift Swap` opens a dialog to pick absent staff and replacement (only qualified staff for the bench are listed); `Trigger End-of-Day Reconciliation` checks prerequisites (all cashier drawers closed, all handovers signed) and lists blockers.
* **Backend Logic & API:**
  * `GET /api/v1/branches/{id}/ops/summary` (counters), `GET .../ops/roster-live`, `GET .../ops/alerts`; `POST /api/v1/alerts/{id}/ack`; `POST /api/v1/shifts/emergency-swap`; `POST /api/v1/reconciliation/eod/start`.
  * Counter definitions: patients registered = distinct patients with a payment-confirmed or credit invoice created today; gross receipts split by payment method; *Dues* = `net − confirmed payments` for invoices created today; specimens accessioned = tubes with status `RECEIVED` today by department; pending verification = result lines in `PENDING_VERIFICATION`; avg TAT = 0.7.13.
  * Incident flags come from `incident` rows opened today at this branch (including near-misses auto-created by the mislabel detector at accessioning).
  * Alerts are produced by rules: STAT due within 20 min and not resulted; QC warn/reject; instrument down; cold-chain; staffing below minimum (`< 4 Techs + 1 Pathologist` per Page 9); courier delay > 20 min.
  * Emergency swap enforces roster rules (rest ≥ 12 h, weekly ≤ 48 h, qualification) and notifies both staff; publishes an updated roster version.
  * EOD reconciliation computes per-counter expected totals, compares to drawer sessions (Page 11/37), and locks the business day for edits to receipts (adjustments afterwards need a dated adjustment entry).
* **Data, Permissions & Audit:**
  * Reads: `invoice`, `payment`, `specimen`, `result`, `roster_entry`, `clock_event`, `incident`; permissions `branch.ops.read`, `shift.manage`; no commission data returned.
  * Audit: alert acknowledgement, emergency swap, EOD trigger.
* **Edge Cases & Validation:**
  * If a manager is not on the roster, "Manager On Duty" shows the acting manager from the branch settings and a warning.
  * Counters exclude voided invoices and include refunds as negative receipts; the screen footnote shows "Net of refunds".

---

## Page 9: Weekly Shift Management & Schedule Builder (Lab Administrator)

* **Header:** SHIFT MANAGEMENT, ROTATION PLANNER & BENCH ALLOCATION ENGINE
* **Schedule Configuration Bar:**
  * Active Week: `02 Nov 2026 - 08 Nov 2026` | Department: `[ All Laboratory Benches ▼ ]`
  * Status: `● Published & Live to Staff Mobile Devices` | Minimum Staffing Requirement: `4 Techs + 1 Pathologist / Shift`
* **Shift Calendar Grid (Department: Hematology & Accessioning):**
  | Staff Member | Monday 02 | Tuesday 03 | Wednesday 04 | Thursday 05 (Today) | Friday 06 | Saturday 07 | Sunday 08 |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Zubair Hassan** (Sr. Tech) | `M (07-15) Hem` | `M (07-15) Hem` | `M (07-15) Hem` | `M (07-15) Hem [Active]` | `M (07-15) Hem` | `OFF` | `OFF` |
  | **Nadia Khalid** (Technologist) | `M (07-15) Bio` | `M (07-15) Bio` | `M (07-15) Bio` | `M (07-15) Bio [Active]` | `E (15-23) Bio` | `E (15-23) Bio` | `OFF` |
  | **Rashid Minhas** (Technician) | `E (15-23) Hem` | `E (15-23) Hem` | `E (15-23) Hem` | `E (15-23) Hem [Upcoming]`| `E (15-23) Hem` | `E (15-23) Hem` | `OFF` |
  | **Sajid Vohra** (Night Tech) | `N (23-07) All` | `N (23-07) All` | `N (23-07) All` | `N (23-07) All [Upcoming]`| `OFF` | `N (23-07) All` | `N (23-07) All` |
  | **Omer Farooq** (Accessioning) | `M (07-15) Acc` | `M (07-15) Acc` | `M (07-15) Acc` | `M (07-15) Acc [Active]` | `M (07-15) Acc` | `OFF` | `OFF` |
* **Shift Conflict & Compliance Auto-Check:**
  * Double-booking errors: `0 Detected`
  * Rest period between shifts: `All > 12 Hours (Compliant with Pakistan Labor & PHC MSDS)`
  * Overtime warnings: `Rashid Minhas, Nadia Khalid and Sajid Vohra each scheduled for 48 hours this week (At threshold: 48h; no further shifts can be added)`
* **Shift Swap Request Inbox (1 Pending Review):**
  * Requester: `Nadia Khalid` requests swap with `Faiza Batool` on Friday 06 Nov (Evening for Morning).
  * Impact: Department coverage maintained (Bio bench occupied).
  * Action: `[ Approve Swap ]` | `[ Reject Swap ]`
* **Publishing Controls:**
  * `[ + Add Custom Shift Row ]` | `[ Copy Previous Week ]` | `[ Auto-Assign AI Rotation ]` | `[ Export PHC Roster PDF ]`


#### Logic Specification - Page 9 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Weekly grid supports drag-and-drop of shift chips between cells with live validation: a cell turns red with an explanatory tooltip if the move breaks a rule (rest period, double-booking, weekly hours, qualification, leave). Valid moves are saved to a **draft** roster version; nothing is visible to staff until `Publish`.
  * Shift codes are configurable (`M 07–15`, `E 15–23`, `N 23–07`, custom). Bench assignment is a second selector inside the cell. Bulk fill: select a row/column to apply a pattern (e.g. Mon–Fri `M`).
  * Compliance panel recalculates on every change (debounced 300 ms) and lists violations with "Jump to cell".
  * `Auto-Assign AI Rotation` shows a preview diff (old → new) with a fairness score (weekend/night distribution) and must be accepted explicitly; it never publishes automatically.
  * Swap inbox: each request shows the before/after coverage per bench and rule check results; approve/reject requires a comment on rejection.
* **Backend Logic & API:**
  * `GET /api/v1/rosters?week=&dept=`; `PUT /api/v1/rosters/{id}/entries` (batch); `POST /api/v1/rosters/{id}/validate`; `POST /api/v1/rosters/{id}/publish`; `POST /api/v1/rosters/copy-week`; `POST /api/v1/rosters/auto-assign`; `POST /api/v1/swaps/{id}/approve|reject`; `GET /api/v1/rosters/{id}/export/phc`.
  * **Validation rules (hard):** no overlapping shifts for the same staff; ≥ 12 h rest between shift end and next start (the night shift end at 07:00 counts to the next start); ≤ 48 working hours per ISO week and ≤ 6 consecutive working days; staff must hold the qualification for the bench (for example only registered pathologists on the verification station); no scheduling on approved leave; minimum staffing per shift = `4 technologists + 1 pathologist` (configurable per branch/department). **Soft:** overtime warning at ≥ 44 h; night-shift ≥ 3 consecutive nights; fairness metrics.
  * Publishing creates an immutable roster version, notifies staff (push/WhatsApp), writes clock-in expectations, and starts the swap/overtime tracking window. Edits after publish create a new version and notify only affected staff.
  * **Swap workflow:** requester → counterpart accepts → admin approves; server re-validates the post-swap roster; swaps between different qualification levels are rejected. Approved swaps update both roster entries atomically.
  * Auto-assign solver: constraint satisfaction with the hard rules above; objective = coverage first, then fairness, then preference match; returns top solution and unmet constraints.
  * Hours are computed from shift duration (8 h per `M`/`E`/`N` shift): six shifts = 48 h, which is "at threshold" (warning, allowed), whereas 49 h or more is a hard violation.
* **Data, Permissions & Audit:**
  * Tables: `roster`, `roster_version`, `roster_entry`, `shift_code`, `leave`, `swap_request`; permissions `shift.manage`, `roster.publish`.
  * Audit: publish, post-publish edits, swap decisions, override of a soft warning (reason).
* **Edge Cases & Validation:**
  * A hard-rule violation can be force-published only by SA with a recorded reason and is flagged on the PHC roster export.
  * Public holidays pulled from the tenant calendar; holiday shifts count toward the overtime rule.
  * Time-zone-safe shift ends (night shift belongs to the day on which it starts).

---

## Page 10: Technician Shift Activity & Audit Records (Lab Administrator)

* **Title:** TECHNICIAN ACTIVITY, THROUGHPUT & WORKBENCH AUDIT LOGS
* **Context Filter:**
  * Technician: `[ Zubair Hassan (EMP-2015) ▼ ]` | Shift: `Thursday 05 Nov - Morning Shift (07:00 - 15:00)`
  * Current Shift Elapsed Time: `6h 15m` | Assigned Bench: `Hematology & Coagulation`
* **Shift Performance Summary Cards:**
  * **Patients Handled:** 78 Patients
  * **Tests Resulted:** 182 Tests `(142 Automated Sysmex | 40 Manual Morphology & Reticulocytes)`
  * **QC Runs Executed:** 4 Runs `(3 Passed | 1 Warning Resolved)`
  * **Rejections Logged:** 3 Samples `(2 Clotted CBC | 1 Insufficient Volume)`
  * **Average Result Entry Speed:** 1.8 mins / manual entry `(Bench target: < 3.0 mins)`
  * **Shift Financial Value Processed:** PKR 264,800
* **Shift Patient Processing Ledger:**
  | Time | Specimen ID | Patient Name | MR Number | Ordered Tests | Method | Result Summary | Flag / Alerts | Tech Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 13:10 | `SAMP-9812` | Muhammad Ali | `MR-004521` | Complete Blood Count (CBC) | Automated HL7 | Hb 14.2, WBC 8.4, Plt 245 | `Normal` | `Verified & Pushed` |
  | 12:45 | `SAMP-9804` | Fatima Nawaz | `MR-004522` | Complete Blood Count + ESR | Manual & Auto | Hb 8.1, Plt 42 (Low) | `Critical Low Plt` | `Smear Reviewed & Pushed`|
  | 12:15 | `SAMP-9788` | Usman Tariq | `MR-004519` | Prothrombin Time (PT/INR) | Stago Auto | PT 13.2s, INR 1.12 | `Normal` | `Verified & Pushed` |
  | 11:32 | `SAMP-9760` | Baby of Ayesha | `MR-004510` | Neonatal CBC & Bilirubin | Microtainer | Hb 17.5, Microscopic band 8%| `Shift to Left` | `Held for Senior Review`|
  | 10:14 | `SAMP-9711` | Zahid Mehmood | `MR-004498` | CBC + Platelets | EDTA Purple | Gross Clot Detected | `Specimen Clotted` | `REJECTED - Redraw Sent` |
* **Productivity & Quality Metric Charts:**
  * Hourly Test Output Histogram (Peak: 10:00–11:00 with 42 tests processed).
  * Error / Discrepancy Index: `0.00% verification rejection by Pathologist this shift`.
* **Action Buttons:**
  * `[ Print Shift Handover Document ]` | `[ View Full Patient Details ]` | `[ Admin Shift Performance Sign-Off ]`


#### Logic Specification - Page 10 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Staff and shift selectors default to the staff member and shift chosen from Page 8/9; changing them reloads cards, ledger and charts. Elapsed time ticks live for an in-progress shift; for completed shifts it shows the final duration.
  * Ledger table supports filtering by method (Automated/Manual), flag, action; each row expands to show the audit trail for that specimen at this bench (who/what/when). Columns are configurable and exportable.
  * Charts: hourly histogram bars are clickable (filters ledger to that hour); the error index tooltip explains the formula.
  * `Admin Shift Performance Sign-Off` opens a dialog with the computed score, comment box, and two outcomes (Sign-off / Request clarification); sign-off locks the shift record.
* **Backend Logic & API:**
  * `GET /api/v1/shifts/{id}/activity`, `GET /api/v1/shifts/{id}/ledger?cursor=`, `POST /api/v1/shifts/{id}/signoff`, `GET /api/v1/shifts/{id}/handover.pdf`.
  * Attribution rule: an action belongs to the technologist who performed it while **clocked in at this bench**; activity is joined by `actor_id` + time interval, so handover boundaries split correctly.
  * Metrics: *Patients handled* = distinct patients with ≥ 1 result entered/verified by the technologist in the shift; *Tests resulted* = result lines finalized by the technologist (automated = instrument source accepted by the technologist, manual = keyed entries); *Average result entry speed* = mean(time from opening the entry form to saving) for manual entries, excluding sessions > 15 min; *Financial value processed* = Σ net price of the order lines resulted; *Verification rejection %* = pathologist rejections ÷ results submitted.
  * Data is derived from `result_version`, `qc_run`, `specimen_event`, `audit_log`; materialized per shift at clock-out and recalculated if late edits occur.
  * Sign-off creates a `shift_signoff` row (admin, timestamp, comment) and freezes metrics; amendments after sign-off require reopen with reason.
* **Data, Permissions & Audit:**
  * Permission `shift.activity.read` (LA, SA); technicians can read only their own shift activity. Monetary value is hidden from technicians.
  * Audit: sign-off, reopen, exports.
* **Edge Cases & Validation:**
  * Specimens verified after the technologist's clock-out are attributed to the pathologist, not the technologist.
  * Rejected specimens count under "Rejections logged" and are excluded from "Tests resulted".
  * If the technologist worked at two benches, the ledger has a bench column and the summary splits by bench.

---

## Page 11: Branch Financial Accounts & Daily Reconciliation (Lab Administrator)

* **Header:** BRANCH FINANCIAL CONTROLLER & END-OF-DAY CASH RECONCILIATION
* **Shift Accounting Context:**
  * Facility: `Lahore Main Hub (BR-01)` | Shift Period: `07:00 - 15:00 (Morning Shift)`
  * Head Cashier: `Hina Shah (Counter #1)` | Co-Cashier: `Usman Ghani (Counter #2)`
* **Daily Inflow Summary Ledger:**
  | Payment Classification | Counter #1 (PKR) | Counter #2 (PKR) | Digital / Online Gateway (PKR) | Consolidated Total (PKR) |
  | :--- | :--- | :--- | :--- | :--- |
  | **Cash Received** | 280,000 | 140,000 | — | 420,000 |
  | **Credit / Debit Card POS** | 190,000 | 120,000 | — | 310,000 |
  | **Mobile Wallets (JazzCash / EasyPaisa)**| 95,400 | 90,000 | — | 185,400 |
  | **Corporate Credit / Insurance Claims** | 45,000 | 25,000 | — | 70,000 |
  | **Gross Shift Billed** | 610,400 | 375,000 | — | **PKR 985,400** |
  | **Authorized Patient Discounts** | (18,200) | (9,800) | — | (PKR 28,000) |
  | **Net Realized Collection** | 592,200 | 365,200 | — | **PKR 957,400** |
* **Physical Cash Drawer Reconciliation Desk:**
  * Physical Cash Counted in Drawer #1: `PKR 296,700`
  * System Calculated Cash Requirement: `PKR 296,700` *(280,000 cash sales + 18,500 dues collected - 1,800 refund RF-12)*
  * Variance: `PKR 0.00 (Balanced / Zero Discrepancy)`
  * Petty Cash Disbursed from Drawer #2: `PKR 3,500` *(Logged: Emergency Distilled Water Purchase - Receipt #441)*
* **Refunds & Billing Cancellations Logged:**
  * Refund #RF-12: `Muhammad Bilal (MR-004410)` - PKR 1,800 (Fasting Lipid cancelled by patient prior to sample draw - Approved by Admin).
* **Sign-Off & Handover Formalities:**
  * Cash Deposited to Safe Bag Code: `SAFE-LHR-9921`
  * Bank Courier Pickup Scheduled: `15:30 Allied Bank Cash Van`
* **Action CTAs:**
  * `[ Close & Seal Shift Financial Drawer ]` | `[ Print Bank Deposit Slip ]` | `[ Export Full Audit Reconciliation PDF ]`


#### Logic Specification - Page 11 (Frontend, Backend & Data)

* **Frontend Logic:**
  * The inflow ledger is a read-only pivot (counter × payment class) that recomputes when the shift/counter filter changes; every cell is clickable to list underlying transactions. Totals are computed server-side; the client only formats.
  * Cash reconciliation panel: user enters counted denominations (or total); variance is calculated live as `counted − expected` and coloured (zero = green, non-zero = red with required reason field). `Close & Seal Shift Financial Drawer` stays disabled until all counters in scope are in `COUNTED` state, safe-bag code is scanned/entered, and the bank pickup is scheduled.
  * Petty cash entries require category, amount, receipt photo/number; the running expected cash updates immediately.
  * Refund list shows status (`Approved`, `Pending`) with approver; admin can approve inline with step-up when the refund exceeds the limit.
* **Backend Logic & API:**
  * `GET /api/v1/finance/branches/{id}/shift-inflow?shift=`; `GET /api/v1/finance/drawer-sessions?shift=`; `POST /api/v1/finance/drawer-sessions/{id}/count`; `POST /api/v1/finance/drawer-sessions/{id}/close`; `POST /api/v1/finance/petty-cash`; `POST /api/v1/finance/refunds/{id}/approve`; `GET /api/v1/finance/deposit-slip/{id}.pdf`.
  * **Expected cash formula (0.7.3):** `opening float + cash receipts + cash dues collected − cash refunds − petty cash disbursed`. Sample: Counter #1 = 280,000 (cash sales) + 18,500 (dues collected, Page 37) − 1,800 (refund RF-12) = **296,700**, which is the figure that must match Page 37. Petty cash of PKR 3,500 in the sample is disbursed from Counter #2's drawer and therefore reduces only Counter #2's expected cash.
  * Net realized collection = gross billed − authorized discounts − uncollected credit (corporate/insurance and dues are not "realized" until paid). The sample shows both gross billed and net realized to reconcile with Page 8.
  * Closing is atomic: validates every drawer session has `counted_total` and variance reasons; sets session `CLOSED`, writes ledger entries for bank-bound cash, creates the deposit slip, generates `bank_pickup` task, and blocks backdated receipts for that business day.
  * Variance policy: |variance| ≤ PKR 100 requires note; > PKR 100 requires supervisor co-sign and creates a `cash_variance` incident; repeated variance by the same cashier (≥ 3 in 30 days) flags a review task.
  * Refund approval rules: allowed only for invoice lines not yet `RESULTED`, or with documented lab fault; creates a negative payment, reverses commission accrual (0.7.7), and records on the drawer that paid it.
* **Data, Permissions & Audit:**
  * Tables: `drawer_session`, `cash_count`, `petty_cash`, `refund`, `deposit`, `bank_pickup`; permissions `finance.reconcile` (LA, FI, SA).
  * Audit: counts, variance reasons, closure, refund approvals, reopen of a closed drawer (SA only, reason).
* **Edge Cases & Validation:**
  * A cashier cannot close their own drawer without a different person recording the receipt of the safe bag (two-person rule).
  * Late payments received after closure post to the next open session, never to the closed one.
  * Denomination count must reconcile arithmetic (client and server both recompute); only valid PKR denominations are accepted.

---

## Page 12: Patient Dues & Credit Receivables Ledger (Lab Administrator / Finance)

* **Title:** PATIENT OUTSTANDING DUES, RECEIVABLES & AGING ANALYSIS
* **Financial Overview Cards:**
  * **Total Patient Receivables:** PKR 412,800 `(Across 184 Accounts)`
  * **Aging 0–15 Days:** PKR 248,000 `(60% - Normal collection cycle)`
  * **Aging 16–30 Days:** PKR 94,800 `(23% - Follow-up triggered)`
  * **Aging 31–60 Days:** PKR 45,000 `(11% - SMS Reminders active)`
  * **Aging >60 Days (Bad Debt Risk):** PKR 25,000 `(6% - Escalated for Admin Write-off review)`
* **Patient Outstanding Balances Table:**
  | MR Number | Patient Full Name | Contact Number | Last Invoice Date | Ordered Tests | Total Bill (PKR) | Amount Paid (PKR) | Current Due (PKR) | Aging Days | Recovery Status | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `MR-004120`| Tariq Mehmood | 0300-4129841 | 18 Oct 2026 | Biopsy & Histopath | 6,500 | 2,000 | **4,500** | 18 Days | `SMS Sent (02 Nov)`| `[ Receive Payment ]` |
  | `MR-003890`| Begum Nusrat | 0321-9988112 | 04 Oct 2026 | Comprehensive Cardiac Panel | 8,200 | 4,000 | **4,200** | 32 Days | `Call Promised Mon` | `[ Log Call Note ]` |
  | `MR-004455`| Imran Rafiq | 0333-5120099 | 02 Nov 2026 | CBC + Dengue NS1 Ag | 2,800 | 1,000 | **1,800** | 3 Days | `First Notice Due` | `[ Send WhatsApp ]` |
  | `MR-002910`| Khalid Javaid | 0302-8877114 | 15 Aug 2026 | Thyroid Profile (T3/T4/TSH) | 3,200 | 1,000 | **2,200** | 82 Days | `Unreachable Phone` | `[ Write-Off Review ]` |
* **Individual Recovery Workspace Modal (Tariq Mehmood - `MR-004120`):**
  * Original Invoice: `INV-2026-09142` (Dated 18 Oct 2026) | Original Balance: `PKR 4,500`
  * Settlement Input: Payment Received `[ PKR 4,500 ]` | Method: `[ Cash Desk 1 ▼ ]`
  * Waive Penalty / Dues Adjustment: `PKR 0.00`
* **Automated Batch Action Bar:**
  * `[ Send WhatsApp Reminders to 0-30 Day Accounts ]` | `[ Export Receivables Aging Report ]` | `[ Batch Dues Write-Off ]`


#### Logic Specification - Page 12 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Aging cards act as filters. The table supports multi-select; selection enables batch actions (Send WhatsApp, Export, Write-off review). Row actions change by status (e.g. `Write-Off Review` appears only for > 60 days).
  * Recovery modal shows invoice lines, payments so far and the new payment form with method; the "Waive / Adjustment" field requires reason and permission and shows the remaining due after adjustment before confirming. If the amount exceeds the due, the field turns red and the confirm button is disabled.
  * Call/note logging: quick-add note with outcome (Promised date, Unreachable, Disputed) and follow-up date; follow-ups appear in a "My follow-ups today" strip.
  * Batch reminders open a preview of the first message and the count of recipients (opted-in only); sending is blocked outside allowed hours (07:00–21:00) and the UI shows when it will be scheduled.
* **Backend Logic & API:**
  * `GET /api/v1/finance/receivables?bucket=&q=&cursor=`; `POST /api/v1/finance/receivables/{invoiceId}/payments`; `POST .../notes`; `POST .../adjustments`; `POST /api/v1/finance/receivables/reminders` `{ids|filter, channel}`; `POST /api/v1/finance/writeoffs` ✱.
  * Receivable = invoice with `due > 0` and status not `VOIDED`. Aging days = `today − invoice_date` (branch date). Buckets per 0.7.13; the "recovery status" is derived from the latest contact note/reminder or system rule (e.g. `First Notice Due` = due > 0 and no reminder yet and age ≥ 2 days).
  * **Reminder cadence (configurable):** day 3 WhatsApp, day 15 SMS + call task, day 31 SMS + letter, day 61 escalation to write-off review. Max 1 reminder per channel per 72 h; honors opt-out and quiet hours (0.7.10).
  * Payment application: payment posts to the oldest invoice first unless a specific invoice is selected; partial payments allowed; each payment creates a drawer entry if cash, updates commission accrual for the collected portion (0.7.7), and triggers report release if `due` becomes 0 (0.7.3).
  * **Write-off:** allowed only when aged > 60 days (configurable) with at least 2 documented contact attempts; requires ✱ approval by finance/admin; creates `BAD_DEBT` ledger entry; the patient flag `credit_blocked=true` prevents future credit; commission already accrued on the written-off part is reversed.
  * Waiver/adjustment above 10 % of the original bill requires ✱ approval.
* **Data, Permissions & Audit:**
  * Tables: `invoice`, `payment`, `receivable_note`, `reminder`, `write_off`, `adjustment`; permissions `dues.read`, `dues.collect`, `dues.writeoff` ✱.
  * Audit: payments, waivers, write-offs, reminders (template + recipient hash).
* **Edge Cases & Validation:**
  * Patients with unreachable phone numbers (3 failed deliveries) are flagged `contact_invalid` and excluded from batches.
  * Total of aging buckets must equal total receivables (a nightly check alerts on mismatch).
  * Duplicate send guard: same template to same patient within 72 h is skipped and reported in the batch result.

---

## Page 13: Doctor & Referral Commission Ledger (Lab Administrator / Finance)

* **Header:** REFERRING DOCTOR COMMISSION LEDGER & PARTNER BALANCE SHEET
* **Monthly Partner Performance Summary:**
  * Total Referring Doctors Registered: 320 Clinicians
  * Active Partners This Month: 142 Clinicians
  * Total Referral Billing Generated (MTD): PKR 3,840,000
  * Accrued Commission Payable: PKR 482,500 `(12.57% Effective Revenue Share)`
  * Commission Disbursed (MTD): PKR 240,000 | Pending Settlement: PKR 242,500
* **Doctor Commission Statement Table:**
  | Doctor ID | Clinician Name | Specialization / Clinic | Patients Referred (MTD) | Gross Referral Value (PKR) | Rate Structure | Accrued Commission (PKR) | Paid Out (PKR) | Pending Balance (PKR) | Last Settlement Date | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `DOC-0012` | Dr. Asif Khan | Consultant Physician, LHR | 48 | 148,000 | 15% Net | 22,200 | 10,000 | **12,200** | 15 Oct 2026 | `[ Settle ]` `[ Statement ]` |
  | `DOC-0045` | Dr. Sara Malik | Gynecologist, City Clinic | 62 | 210,000 | Flat PKR 250 | 15,500 | 15,500 | **0** | 01 Nov 2026 | `[ History ]` `[ Statement ]` |
  | `DOC-0108` | Dr. Bilal Ahmed | General Surgeon, KHI | 34 | 185,000 | Tiered (12% band) | 22,200 | 0 | **22,200** | 01 Oct 2026 | `[ Settle ]` `[ Statement ]` |
  | `DOC-0211` | Dr. Qasim Rizvi | Family Medicine, ISB | 29 | 68,000 | Flat PKR 150 | 4,350 | 0 | **4,350** | Never | `[ Settle ]` `[ Statement ]` |
* **Individual Referral Transaction Breakdown Drawer (Dr. Asif Khan):**
  * 05 Nov 11:20 | Patient: Muhammad Ali | CBC, LFT, Lipid | Bill: PKR 4,905 | Share: 15% = `PKR 735.75`
  * 04 Nov 16:40 | Patient: Tahira Bibi | HbA1c, Renal Profile | Bill: PKR 3,200 | Share: 15% = `PKR 480.00`
  * 03 Nov 10:15 | Patient: Kamran Butt | Dengue Serology | Bill: PKR 2,100 | Share: 15% = `PKR 315.00`
* **Dispute & Audit Controls:**
  * Dispute Flag: "Dr. Asif questioned excluding PCR COVID panel from commission. System referenced Rule #CR-12 (Excluded test per QMS policy)."
* **Action CTAs:**
  * `[ Open Bulk Settlement Console ]` | `[ Generate Monthly Doctor Tax Statements ]` | `[ Export CSV Ledger ]`


#### Logic Specification - Page 13 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Summary cards and statement table are scoped by month selector (default current month) and optional doctor group. Table columns sort and filter; row `Settle` opens Page 14 pre-filtered to that doctor and cycle; `Statement` opens a PDF preview.
  * The transaction drawer lists each invoice with applied rule, base, rate and result; exclusions are marked with a tooltip citing the rule ID (for example `CR-12`). A line can be flagged `Dispute` by the admin.
  * Dispute panel: shows the doctor's query, system explanation (which rule excluded which line), attachments, and resolution form (Upheld / Adjusted with amount / Rejected) with a mandatory note.
* **Backend Logic & API:**
  * `GET /api/v1/commission/ledger?month=&doctor=&cursor=`; `GET /api/v1/commission/ledger/{doctorId}/lines`; `POST /api/v1/commission/lines/{id}/dispute`; `POST /api/v1/commission/disputes/{id}/resolve`; `GET /api/v1/commission/statements/{doctorId}?month=`; `POST /api/v1/commission/tax-statements/generate`.
  * Ledger math (0.7.7): `Accrued` = Σ accrual lines in month; `Paid out` = Σ settlement items `PAID`; `Pending` = Accrued (all-time, not yet reserved/paid) − adjustments; opening balances carry across months. Sample line for Muhammad Ali uses the real invoice net (PKR 4,905 × 15 % = **735.75**), consistent with Pages 32 and 41.
  * "Effective Revenue Share" = accrued ÷ referral net collected (Page 13 sample: 482,500 ÷ 3,840,000 = 12.57 %).
  * `Active Partners` = doctors with ≥ 1 collected referral in the month. `Never` in Last Settlement means no settled batch item.
  * Dispute resolution: *Upheld* → no change, response sent with rule reference; *Adjusted* → creates an adjustment ledger entry (positive or negative) with reason; both notify the doctor through the portal and WhatsApp. Disputed lines are excluded from settlement eligibility until resolved.
  * Monthly tax statements: PDF per doctor with accruals, WHT deducted, net paid; generated by a background job and stored; doctors can download from Page 41.
* **Data, Permissions & Audit:**
  * Tables: `commission_accrual`, `ledger_entry`, `commission_dispute`, `settlement_item`; permissions `commission.ledger.read` (LA, FI, SA), `commission.dispute.resolve`.
  * Audit: dispute lifecycle, manual adjustments, statement generation.
* **Edge Cases & Validation:**
  * Technicians and receptionists never receive commission amounts; the endpoint returns 403 and the route is not shown.
  * Month-end close: after `Lock Month Ledger` (Page 56) adjustments post to the following month with a reference to the original.
  * Rounding differences between line sum and displayed total are impossible by design: totals are sums of rounded lines.

---

## Page 14: Bulk Doctor Settlement & Payout Engine (Lab Administrator / Finance)

* **Tagline & Security Warning:**
  * Title: "AUTOMATED BULK COMMISSION DISBURSEMENT & BANK PAYMENT BATCHES"
  * Security Context: "Dual-authorization required for batches over PKR 100,000. All transactions generate individual payment voucher PDF receipts."
* **Batch Initialization Filters:**
  * Select Settlement Cycle: `[ October 2026 Monthly Settlement - Cycle 2 ▼ ]`
  * Destination Bank: `[ HBL Corporate Direct Clearing API / 1-Link IBFT ▼ ]`
  * Minimum Payout Threshold: `PKR 1,000` (Balances below carry forward)
* **Settlement Candidate Selection Table:**
  | `[✓]` | Doctor ID | Doctor Name | Registered Bank Account / IBAN | Outstanding Dues (PKR) | Approved Payout (PKR) | Payment Mode | Withholding Tax (WHT 10%) | Net Disbursed (PKR) |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `[✓]` | `DOC-0012` | Dr. Asif Khan | PK36HABB00012345678901 | 12,200 | 12,200 | HBL Direct IBFT | (1,220) | 10,980 |
  | `[✓]` | `DOC-0108` | Dr. Bilal Ahmed | PK42SCBL0000001122334455 | 22,200 | 22,200 | Standard Chartered IBFT| (2,220) | 19,980 |
  | `[✓]` | `DOC-0211` | Dr. Qasim Rizvi | PK19MEZN0009988776655443 | 4,350 | 4,350 | Meezan Bank IBFT | (435) | 3,915 |
  | `[✓]` | `DOC-0310` | Dr. Farhana Naz | PK88BAHL0001112223334445 | 18,500 | 18,500 | Bank AL Habib IBFT | (1,850) | 16,650 |
  | `[ ]` | `DOC-0419` | Dr. Waqas Munir | (Bank Account Pending Verification) | 2,100 | Hold | Bank Account Hold | — | Hold |
* **Batch Summary Ribbon:**
  * Selected Doctors: `4 Clinicians` | Gross Amount: `PKR 57,250`
  * Total Tax Withheld: `PKR 5,725` | **Total Net Bank Transfer:** `PKR 51,525`
* **Execution & Verification Workflow:**
  * Step 1: Admin reviews calculated tax and net disbursements.
  * Step 2: System issues 6-digit TOTP authentication request to Admin.
  * Step 3: Batch submitted via 1-Link API. Live confirmation references generated per recipient.
  * Step 4: Automated WhatsApp alert sent to each doctor: "Your commission settlement voucher for October 2026 has been transferred."
* **Action Buttons:**
  * `[ Execute 1-Link API Batch Transfer ]` | `[ Download Bank Upload CSV ]` | `[ Cancel Batch ]`


#### Logic Specification - Page 14 (Frontend, Backend & Data)

* **Frontend Logic:**
  * The wizard has four steps: (1) cycle & bank filters, (2) candidate review, (3) summary & authorization, (4) submission results. Candidate rows can be unchecked; unchecking updates the ribbon totals immediately. Rows that are ineligible (unverified bank, dispute, below threshold) are visible but disabled with a reason tooltip.
  * Summary ribbon is computed by the server (`POST /settlements/preview`) and rendered as-is; the client displays WHT and net per row and the grand totals. If the batch exceeds PKR 100,000 the screen shows a "Second approver required" banner and asks to choose the approver.
  * TOTP prompt appears as a modal; wrong code shows remaining attempts. After submission the page switches to a live status table (`Submitted`, `Confirmed`, `Failed`) driven by WebSocket updates.
  * `Download Bank Upload CSV` is enabled only after the batch is approved; the file is generated server-side with the bank's template.
* **Backend Logic & API:**
  * `POST /api/v1/settlements/preview` `{cycle, bank, min_payout}`; `POST /api/v1/settlements` creates `DRAFT` and reserves accrual lines; `POST /api/v1/settlements/{id}/approve` (second approver) ✱; `POST /api/v1/settlements/{id}/submit` (step-up TOTP); `GET /api/v1/settlements/{id}`; `POST /api/v1/settlements/{id}/cancel`; `GET /api/v1/settlements/{id}/bank-file`.
  * Eligibility, WHT and IBAN rules follow 0.7.8. Sample arithmetic: payouts 12,200 + 22,200 + 4,350 + 18,500 = 57,250; WHT at 10 % = 5,725; net transfer = 51,525. Doctor `DOC-0419` (PKR 2,100) passes the PKR 1,000 minimum but is excluded because the bank account is unverified (`Hold`); the lines stay `ACCRUED`.
  * Reservation integrity: unique index on `(accrual_line_id)` in `settlement_item` where batch not cancelled prevents double payment under concurrent batches; creation runs in a serializable transaction with row locks.
  * Bank submission: per item `POST` to the 1-Link/IBFT API with `bank_ref = batch_id-item_id` as idempotency key; responses mapped to `CONFIRMED` / `FAILED` (reason). Timeouts do not mark failure; an exponential poller queries status for up to 24 h. A failed item can be retried or released back to accrued.
  * Documents: for each confirmed item generate a voucher PDF (batch no., doctor, gross, WHT, net, reference) and notify the doctor via WhatsApp/email.
  * Ledger postings on confirmation: debit `Commission Payable`, credit `Bank`, credit `WHT Payable`; failed items post nothing.
* **Data, Permissions & Audit:**
  * Tables: `settlement_batch`, `settlement_item`, `bank_transaction`, `voucher`; permissions `settlement.create`, `settlement.approve` ✱ (creator ≠ approver).
  * Audit: batch creation, edits (selection changes), approval, submission, bank responses, cancellation.
* **Edge Cases & Validation:**
  * If a doctor's bank details changed within the last 7 days, the item is flagged `RECENT_BANK_CHANGE` and needs approver acknowledgement.
  * Partial bank outages: batch becomes `PARTIALLY_SETTLED`; the screen offers `Retry failed items`.
  * Cycle already settled: attempting to include lines from a locked month returns 422.

---

## Page 15: Test-Wise Volume & Profitability Analytics (Lab Administrator)

* **Header:** CLINICAL DIAGNOSTIC VOLUME, MARGIN & WORKLOAD INTELLIGENCE
* **Time Horizon:** `Current Month: November 2026 (01 - 05 Nov MTD)` | Facility: `Lahore Main Hub`
* **Executive Summary Widgets:**
  * Total Diagnostic Runs: 4,892 Tests | Direct Reagent Cost: PKR 489,200
  * Gross Test Revenue: PKR 3,845,000 | **Average Gross Margin:** `87.2%`
* **Analyte & Profile Performance Table:**
  | Test Code | Test / Profile Name | Volume (MTD) | Share of Volume | Total Billed (PKR) | Avg Reagent Cost / Test (PKR) | Gross Margin % | Average Turnaround Time | Quality Rejection Rate |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `P-CBC` | Complete Blood Count (CBC) | 1,420 | 29.0% | 2,059,000 | 110 | 92.4% | 1h 25m | 0.8% |
  | `P-LFT` | Liver Function Tests (LFT) | 890 | 18.2% | 1,958,000 | 240 | 89.1% | 1h 55m | 1.1% |
  | `A-HBA1C`| Glycated Hemoglobin | 610 | 12.5% | 1,098,000 | 320 | 82.2% | 2h 10m | 0.2% |
  | `P-LIP` | Lipid Profile Complete | 540 | 11.0% | 1,080,000 | 210 | 89.5% | 1h 45m | 0.9% |
  | `P-RFT` | Renal Function Tests (RFT) | 480 | 9.8% | 720,000 | 140 | 90.6% | 1h 30m | 0.4% |
  | `A-TROP` | Troponin-I Quantitative STAT | 92 | 1.9% | 276,000 | 850 | 71.6% | 0h 38m (STAT) | 0.0% |
  | `A-PCR-HCV`| HCV RNA Qualitative by PCR | 64 | 1.3% | 320,000 | 1,800 | 64.0% | 24h 00m | 1.5% |
* **Deep Diagnostic Insights:**
  * Highest Margin Asset: Complete Blood Count (`P-CBC` generates 92.4% gross contribution).
  * Fastest Growing Test: Dengue NS1 Antigen (+180% week-on-week due to seasonal post-monsoon surge).
  * Underperforming Reagents: Troponin cartridge wastage logged at 3 expired cartridges due to low night shift demand at satellite clinic. Action taken: centralized to Main Hub.
* **Action Links:**
  * `[ Download Full Profitability Spreadsheets ]` | `[ Adjust Test Reagent Costs ]` | `[ View Departmental Workload ]`


#### Logic Specification - Page 15 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Period and facility selectors default to current month and the user's branch; "All branches" available to SA. Table sort/filter client-side for the loaded 500 rows, server-side beyond.
  * Charts: margin vs volume scatter, weekly trend lines; hover shows formula tooltips. Insight cards are generated from rules and link to the relevant test row.
  * `Adjust Test Reagent Costs` opens an editable grid (cost per test with effective date) and shows the margin impact preview before saving.
* **Backend Logic & API:**
  * `GET /api/v1/analytics/tests?from=&to=&branch=&dept=` from materialized view `mv_test_daily` (refresh on event and nightly full rebuild); `GET /api/v1/analytics/tests/{code}/trend`; `PUT /api/v1/catalog/reagent-costs`.
  * Metrics (0.7.13): volume = result-complete order lines for the test (profiles counted once, analytes counted separately in the analyte view); billed = Σ line net; direct cost = per-test standard reagent/consumable cost (optionally actual consumption from inventory when `use_actual_cost=true`); margin % = (billed − cost) ÷ billed.
  * The Executive Summary uses the same period and facility as the table. "Total Diagnostic Runs 4,892" is the Lahore Hub month-to-date volume, which is a different scope from the network-wide daily volume on Page 1.
  * Insights: *Fastest growing* = highest week-over-week % change among tests with ≥ 30 baseline volume; *Underperforming reagent* = lots with expired-unused quantity or consumption below 30 % of purchased; *Highest margin* = max margin among tests with ≥ 1 % share.
  * Cost changes are effective-dated and do not rewrite history.
* **Data, Permissions & Audit:**
  * Reads `order_line`, `invoice_line`, `reagent_cost`, `stock_txn`; permission `analytics.tests.read` (LA, SA, FI); cost edit `catalog.cost.manage`.
  * Audit: cost changes, exports.
* **Edge Cases & Validation:**
  * Outsourced tests show external lab cost instead of reagent cost, margin = billed − outsourcing fee.
  * Test with zero volume is omitted unless "Show all" is toggled; division by zero returns `—`.
  * Discounts are already inside "billed" (net), so margin reflects discounting.

---

## Page 16: Punjab Healthcare Commission (PHC) MSDS Compliance Hub (Lab Administrator)

* **Title:** REGULATORY QMS COMPLIANCE & PHC MSDS ACCREDITATION DESK
* **Jurisdictional Standard:** "Punjab Healthcare Commission (PHC) Minimum Service Delivery Standards for Clinical Laboratories & Diagnostic Facilities (Reference: MSDS Standard-LAB-01 to LAB-09)."
* **Compliance Readiness Score:** `98.4% Audit Ready (24 of 24 Core Standards Cleared)`
* **PHC Compliance Modules Matrix:**
  | MSDS Code | Domain Description | Required Evidence Document | Update Frequency | Current Status | Last Verification Date | Responsible Officer |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `MSDS-01` | Staff Licensing & Valid Registrations | PMDC / PMF Licenses & CNICs | Annual / Expiry Track | `✔ 100% Verified` | 01 Nov 2026 | Asim Rauf (Admin) |
  | `MSDS-02` | Standard Operating Procedures (SOPs) | 84 Signed Clinical SOPs | Bi-Annual Review | `✔ All Read-Receipted`| 15 Oct 2026 | Dr. Shireen Akram |
  | `MSDS-03` | Equipment Calibration & Validation | Calibration Certificates & Logs | Quarterly / Periodic | `✔ All Certified` | 28 Oct 2026 | Zubair Hassan (Tech) |
  | `MSDS-04` | Internal Quality Control (IQC) | Levey-Jennings Daily LJ Records| Daily Continuous | `✔ 100% Logged` | Today 07:30 | Zubair Hassan (Tech) |
  | `MSDS-05` | Infection Control & Hospital Waste | Color-Coded Waste Manifests | Daily Incineration Log | `✔ Compliant` | Yesterday 18:00 | Safety Officer Farooq |
  | `MSDS-06` | Adverse Incident & CAPA Reporting | Digital Incident Investigation Logs| As Occurring | `✔ 1 Closed Case` | 24 Oct 2026 | Asim Rauf (Admin) |
  | `MSDS-07` | Cold-Chain & Sample Integrity | IoT 24/7 Temperature Telemetry | Real-Time Continuous | `✔ Logged (4.1°C)` | Continuous | System IoT Engine |
* **Upcoming Staff Credential Expirations:**
  * Warning: `Zubair Hassan (PMF-99214-T)` expires in 45 days (19 Dec 2026). Renewal packet initiated.
* **Instant Action CTAs:**
  * `[ Export PHC Complete Audit Bundle (ZIP/PDF) ]` | `[ View Incineration Waste Register ]` | `[ Upload New SOP ]`


#### Logic Specification - Page 16 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Readiness score ring at the top aggregates the matrix; clicking a row opens a detail drawer with evidence list, upload control, history, owner and next due date. Overdue evidence shows a red "Expired" badge.
  * Credentials panel lists upcoming expiries with `Start Renewal` buttons that create a task for the staff member and HR owner.
  * `Upload New SOP` wizard: metadata (code, title, version, owner, effective date, review date), file (PDF), distribution list (roles/departments), read-receipt required toggle. After publishing, a progress bar shows read-receipt completion.
  * `Export PHC Complete Audit Bundle` has options (period, branches, standard subset) and a preview of included artifacts with item counts before generating.
* **Backend Logic & API:**
  * `GET /api/v1/compliance/standards`; `GET /api/v1/compliance/standards/{code}/evidence`; `POST .../evidence` (file + metadata); `GET /api/v1/compliance/credentials/expiring?days=`; `POST /api/v1/compliance/sops`; `POST /api/v1/compliance/sops/{id}/publish`; `POST /api/v1/compliance/audit-bundles` → job.
  * **Status computation per standard:** `Compliant` if all required evidence exists, is within its validity window and has been verified; `At risk` if any evidence expires within 30 days; `Non-compliant` if expired or missing. Readiness % = compliant standards ÷ applicable standards (0.7.13).
  * Auto-evidence feeds: MSDS-01 from `staff_profile` credentials; MSDS-02 from SOP read receipts (≥ 100 % of assigned staff within 14 days); MSDS-03 from calibration logs; MSDS-04 from QC runs (Page 24) with missing-day detection; MSDS-06 from incidents (Page 18) closed within SLA; MSDS-07 from IoT telemetry continuity (≥ 99 % uptime and no unresolved excursions).
  * Credential expiry job (daily 02:00): raises tasks at 90/45/30/14/7 days, notifies the staff and the admin, and at expiry removes clinical privileges (see Page 3) after the grace period.
  * SOP versioning: a new version supersedes the old; read receipts reset; old versions remain viewable (read-only, watermarked "Superseded").
  * Audit bundle builder: collects roster PDFs, QC books, calibration certificates, SOP index, incident register, training logs, waste register into a ZIP with an index and manifest of SHA-256 hashes, signed by the system; link expires in 7 days and download is logged.
* **Data, Permissions & Audit:**
  * Tables: `compliance_standard`, `compliance_evidence`, `sop`, `sop_version`, `sop_receipt`, `training_log`, `credential`; permissions `compliance.manage` (LA), `compliance.export` (LA, CO, SA).
  * Audit: evidence upload/verification, SOP publish, bundle export.
* **Edge Cases & Validation:**
  * Header jurisdiction text is configurable per branch province (PHC for Punjab; SHCC/KP HCC/ICT equivalents in other provinces).
  * The scoring line "24 of 24 core standards" is generated from data; the sample matrix shows a subset of seven rows.
  * Evidence files must be PDF/JPG/PNG ≤ 20 MB; infected or unreadable files are rejected.

---

## Page 17: Inventory, Reagent & Cold-Chain Supply Manager (Lab Administrator)

* **Header:** LABORATORY REAGENT INVENTORY, LOT CONTROLS & SUPPLY CHAIN
* **Cold Storage Status:** Refrigerator A: `3.9°C (Normal)` | Refrigerator B: `4.2°C (Normal)` | Deep Freezer (-20°C): `-21.4°C (Normal)`
* **Critical Stock Threshold Alerts:** 2 Items Low Stock | 1 Lot Expiring within 30 Days
* **Reagent & Consumable Inventory Ledger:**
  | Item Code | Reagent / Consumable Name | Primary Analyzer | Current Stock | Unit of Measure | Reorder Level | Lot Number | Expiration Date | Consumption (7D) | Reorder Status | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `R-SYS-01` | Sysmex Cellpack DCL Diluent (20L) | Sysmex XN-1000 | 14 | Boxes | 6 Boxes | `L-99821` | 14 Aug 2027 | 8 Boxes | `Sufficient` | `[ Details ]` |
  | `R-SYS-02` | Sysmex Stromatolyser 4DL (5L) | Sysmex XN-1000 | 3 | Bottles | 4 Bottles | `L-88120` | 22 Nov 2026 | 2 Bottles | `⚠ Expiring Soon`| `[ Replace Lot ]` |
  | `R-COB-01` | Cobas c501 ALT/SGPT Gen.3 | Roche Cobas 6000 | 2 | Cassettes (800T)| 3 Cassettes | `L-77412` | 10 Jan 2027 | 4 Cassettes | `▲ Low Stock` | `[ Reorder PO ]` |
  | `R-COB-02` | Cobas c501 Bilirubin Total Gen.3 | Roche Cobas 6000 | 6 | Cassettes (1500T)| 2 Cassettes | `L-66129` | 18 Jun 2027 | 2 Cassettes | `Sufficient` | `[ Details ]` |
  | `C-VAC-01` | BD Vacutainer 2ml K2-EDTA (Lavender)| Manual Draw | 1,200 | Tubes | 500 Tubes | `L-33410` | 30 Dec 2027 | 450 Tubes | `Sufficient` | `[ Details ]` |
  | `C-VAC-02` | BD Vacutainer 4ml Clot Activator | Manual Draw | 350 | Tubes | 400 Tubes | `L-22190` | 15 Feb 2027 | 380 Tubes | `▲ Low Stock` | `[ Reorder PO ]` |
* **Purchase Order Generator Drawer (`PO-2026-089`):**
  * Vendor: `MedSource Pakistan Pvt Ltd (Authorized Roche Diagnostics Distributor)`
  * Selected Items: Cobas ALT Gen.3 (4 Cassettes) + Vacutainer Clot Activator (1,000 Tubes)
  * Estimated PO Total: `PKR 142,000` | Payment Terms: `Net 30 Days`
* **Stock Receipt (Lot Barcode Scan):**
  * Scan barcode on incoming reagent carton → system auto-logs Lot Number, Expiry, and updates inventory balance.
* **Control Buttons:**
  * `[ + Receive New Stock Shipment ]` | `[ Generate Vendor Purchase Order ]` | `[ Print Reagent Usage Ledger ]`


#### Logic Specification - Page 17 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Inventory grid with filters (analyzer, status, expiring ≤ 30 days, low stock). Status chips: `Sufficient`, `Low Stock`, `Expiring Soon`, `Expired/Quarantined`, `On Order`. Row expand shows lot-wise stock and consumption chart.
  * Receiving: barcode scan (GS1-128 / DataMatrix) of the carton fills item, lot, expiry and quantity; the user confirms quantity, storage location and temperature on arrival (cold-chain items require a logged temperature).
  * PO drawer: lines auto-suggested from low-stock items with suggested quantity; editable; shows vendor price from contract and total; submission requires approval based on value thresholds.
  * Cold storage tiles update live; clicking a tile opens a 24-hour chart and the excursion log.
* **Backend Logic & API:**
  * `GET /api/v1/inventory/items`; `POST /api/v1/inventory/receipts`; `POST /api/v1/inventory/consumption` (manual) ; `POST /api/v1/purchase-orders`; `POST /api/v1/purchase-orders/{id}/approve|send`; `GET /api/v1/inventory/cold-storage`; `POST /api/v1/inventory/lots/{id}/quarantine`.
  * **Stock rules:** FEFO (first-expiry-first-out) issue; stock = Σ active-lot quantities; automatic consumption from analyzer run counts (tests × reagent factor from the catalogue mapping) with manual correction entries. Expired lots auto-move to `QUARANTINE` at 00:00 on expiry date and cannot be assigned to an analyzer; instrument assignment checks lot validity.
  * **Reorder logic:** `reorder_point = max(configured reorder level, avg daily consumption (28 d) × (lead time days + safety days))`; suggested order quantity = `target stock − (on hand + on order)`, rounded up to pack size. Status `Low Stock` when on hand ≤ reorder point; `Expiring Soon` when the next lot to consume expires within 30 days **and** expected consumption before expiry < on-hand quantity.
  * Receiving verification: lot not previously seen and expiry in the past → blocked (422); expiry < 90 days → warning with approval; storage temperature outside range → quarantine + incident.
  * PO workflow: `DRAFT → PENDING_APPROVAL → SENT → PARTIALLY_RECEIVED → RECEIVED/CLOSED`; approval thresholds (for example > PKR 100,000 needs admin; > PKR 500,000 needs SA); receipt matches PO lines; over-receipt beyond tolerance (5 %) blocked.
  * Lot traceability: stock transactions link lot → instrument → QC runs → patient results (lot-to-result trace for recalls), exposed by `GET /inventory/lots/{id}/trace`.
* **Data, Permissions & Audit:**
  * Tables: `inventory_item`, `lot`, `stock_txn`, `purchase_order`, `po_line`, `vendor`, `cold_storage_unit`, `temperature_reading`; permissions `inventory.manage` (LA), `inventory.consume` (TE).
  * Audit: receipts, adjustments (reason mandatory), quarantines, PO approvals.
* **Edge Cases & Validation:**
  * Negative stock is blocked; a consumption event that would go negative creates an adjustment task instead.
  * Reagent lot changes on an analyzer require a QC run before patient testing resumes (0.7.6).
  * Vendor price differences from contract raise a flag at receipt.

---

## Page 18: Clinical Incident, Non-Conformance & CAPA Tracker (Lab Administrator)

* **Title:** ADVERSE EVENT LOG, QUALITY DEVIATIONS & CAPA TRACKER
* **Incident Metrics (Rolling 90 Days):**
  * Total Logged Deviations: 6 Cases | Root Causes Identified: 6 | Actions Closed: 5 | Open / Under Review: 1
* **Incident Dossier Table:**
  | Incident ID | Date & Time | Severity Category | Description of Event | Discovered At | Immediate Action Taken | Root Cause Analysis (5-Whys) | CAPA Preventative Action | Resolution Status |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `INC-2026-08`| 04 Nov 14:20 | `Minor` | Mislabeled EDTA Tube on Inbound Courier | Accessioning Desk | Sample rejected immediately; redraw dispatched | Phlebotomist drew 2 patients sequentially without labeling at bedside | Bedside barcode scanner protocol made mandatory for all home visits | `In Progress` |
  | `INC-2026-07`| 24 Oct 10:15 | `Moderate` | Potassium result 6.8 mEq/L reported on hemolyzed sample | Verifying Pathologist | Report withheld before release; tech coached; repeat drawn | Junior tech overlooked subtle mechanical hemolysis on visual check | Automated serum index check (H-Index) activated on Roche analyzer | `Verified & Closed`|
  | `INC-2026-06`| 12 Oct 09:00 | `Critical` | Freezers reached -12°C during UPS inverter failover | Temperature Telemetry | Samples relocated to Backup Deep Freezer B | Inverter battery bank failed under grid load shedding | Generator auto-start contactor serviced and weekly test routine instituted | `Verified & Closed`|
* **CAPA Resolution File (`INC-2026-08` Detailed View):**
  * Involved Staff: Phlebotomist Kamran Baig | Supervisor: Asim Rauf
  * CAPA Plan: Mandatory refresher training on ISO 15189 pre-analytical standard tube labeling completed 05 Nov.
  * Verification Due Date: `12 Nov 2026` (Random sample audit of 50 home-draw tubes).
* **Action CTAs:**
  * `[ + Log New Quality Incident ]` | `[ Schedule Staff Quality Re-training ]` | `[ Export Incident Log for PHC ]`


#### Logic Specification - Page 18 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Incident register table with severity colours (Minor / Moderate / Major / Critical) and status chips; filters by status, severity, branch, owner, overdue CAPA.
  * New incident form: when, where, who involved, category (pre-analytical, analytical, post-analytical, safety, IT, cold chain), severity (guided questionnaire suggests severity), description, immediate action, attachments. Draft autosaves every 10 s.
  * Detail view has a stepped workflow bar (Report → Investigate → CAPA → Verify). The 5-Whys editor is a repeatable list with a "root cause category" select. CAPA plan has owner, due date, action type (corrective / preventive), evidence upload and effectiveness check date.
  * Overdue CAPAs show a red countdown; reassigning requires a reason.
* **Backend Logic & API:**
  * `POST /api/v1/incidents`; `GET /api/v1/incidents?status=&severity=`; `PATCH /api/v1/incidents/{id}`; `POST /api/v1/incidents/{id}/rca`; `POST /api/v1/incidents/{id}/capa`; `POST /api/v1/incidents/{id}/verify`; `POST /api/v1/incidents/{id}/close`; `POST /api/v1/incidents/export/phc`.
  * **Auto-creation sources:** mislabel detected at accessioning; specimen rejection above threshold; critical value SLA breach; QC reject with patient results already released; cold-chain alarm > 30 min; cash variance > PKR 100 (Page 11); result amendment after release.
  * **SLA rules:** Critical: acknowledge in 1 h, containment in 4 h, RCA in 72 h; Major: RCA in 5 days; Moderate: 10 days; Minor: 30 days. CAPA verification date mandatory; closing requires evidence of effectiveness (for example random audit result); the system refuses closure if any CAPA action is open (422).
  * Severity matrix: patient harm potential × detectability; severity `Critical` triggers immediate notification to Super Admin and Compliance Auditor; a `Critical` incident involving a released result opens an amendment task for the pathologist.
  * Trend analytics: recurring root causes across incidents (same category/branch/person within 90 days) trigger a "Systemic issue" suggestion.
  * Immutable history: edits create new versions; closed incidents can be reopened with reason by LA/SA.
* **Data, Permissions & Audit:**
  * Tables: `incident`, `incident_rca`, `capa_action`, `incident_attachment`; permissions `incident.raise` (all staff), `incident.manage` (LA, SA, CO read).
  * Audit: all status changes, assignment, closure, and exports.
* **Edge Cases & Validation:**
  * Staff may raise incidents anonymously where the tenant policy allows; identity is stored encrypted and visible only to CO.
  * Names in incident descriptions are validated to staff directory references to prevent free-text PHI of patients (only MRN allowed).
  * Retention: incidents are kept for at least 10 years.

---

## Page 19: Technician Shift Login & Bench Assignment Station (Laboratory Technician)

* **Screen Title:** CLINICAL WORKBENCH ACCESSION & SHIFT CLOCK-IN TERMINAL
* **Staff Identification & Authentication Card:**
  * Employee ID: `EMP-2015` | Full Name: `Zubair Hassan (Senior Lab Technologist)`
  * Qualification: `B.Sc. Medical Laboratory Technology (Punjab Medical Faculty 99214-T)`
  * Current Time: `06:55 PKT` | Scheduled Shift: `Morning Shift (07:00 - 15:00)`
* **Shift Clock-In Verification Flow:**
  1. System checks schedule roster: `✔ Confirmed on Roster for Today (Lahore Main Hub)`
  2. Select Primary Bench / Workstation:
     * `(●) Hematology & Coagulation (Sysmex XN-1000 & Stago)`
     * `( ) Clinical Biochemistry (Roche Cobas 6000)`
     * `( ) Immunology & Serology (Abbott Architect)`
     * `( ) Clinical Pathology & Urine Microscopy`
     * `( ) Central Sample Accessioning Bench`
* **Shift Handover Acknowledgment Desk:**
  * Previous Shift (Night Shift) Handover Note from `Sajid Vohra`:
    * *"Night batch clear. 1 STAT blood culture incubated at 03:00. Sysmex monthly maintenance cycle was completed at 05:30; background counts are zero. Cellpack diluent is at 40%."*
  * Unacknowledged Critical Alerts from Night Shift: `None Pending`
* **Quality & Bio-Safety Pre-Shift Checklist:**
  * `[✓]` Personal Protective Equipment (PPE: Lab Coat, Nitrile Gloves, Face Shield) donned.
  * `[✓]` Biohazard waste bins inspected and empty liner verified.
  * `[✓]` Eyewash station pressure checked and operational.
* **Confirmation Action:**
  * `[ Complete Clock-In & Launch Hematology Worklist ]` | `[ Report Late / Request Shift Swap ]`


#### Logic Specification - Page 19 (Frontend, Backend & Data)

* **Frontend Logic:**
  * The screen is entered from the login flow or a kiosk badge scan. It pre-selects the rostered bench; changing to another bench shows a warning ("Not on today's roster for this bench") and requires a reason (and admin approval if the technologist lacks that bench's competency).
  * Handover notes from the previous shift are shown read-only with a checkbox "I have read the handover" (required). Any unacknowledged critical alerts are listed with `Open` links; clock-in is blocked while a critical alert is assigned to the bench and unacknowledged.
  * Safety checklist items are required checkboxes with timestamps; the primary button enables only when all are ticked and handover acknowledged.
  * Shows the current server time; if the device clock differs from server time by > 2 minutes it shows a warning (server time is used for the record).
* **Backend Logic & API:**
  * `GET /api/v1/shifts/my/today`; `POST /api/v1/shifts/clock-in` `{bench_id, checklist, handover_ack, device_id}`; `GET /api/v1/handovers/last?bench=`.
  * **Clock-in rules:** allowed from 30 minutes before to 60 minutes after the rostered start; outside window requires admin approval (`LATE_CLOCKIN` event). Earliest clock-in creates `actual_start`; lateness = actual − scheduled (beyond a 5-minute grace); clocking in without a roster entry is allowed only with admin approval and is flagged `UNSCHEDULED`.
  * Prevent double clock-in: a user has at most one `CLOCKED_IN` shift; a second attempt returns the existing shift.
  * Eligibility: license valid (Page 3/16), competency for the bench's instruments (training log), MFA performed within the last 12 h; failing any returns a specific error and blocks bench access.
  * Clock-in links the user to the bench's instruments for authorizing QC and result entry; permission to `result.enter` is granted only while clocked in for that department.
  * Late flag/notifications: if staff are 15 minutes late, the roster alert (Page 8) and the covering supervisor are notified.
* **Data, Permissions & Audit:**
  * Tables: `clock_event`, `bench_assignment`, `handover_ack`, `safety_checklist`; permission `shift.clockin`.
  * Audit: clock-in/out, bench changes, overridden restrictions.
* **Edge Cases & Validation:**
  * Network loss at clock-in: kiosk records locally and syncs; server timestamp = receipt time, client time stored as `occurred_at` within the skew rule (0.7.12).
  * Biometric kiosk match failure falls back to PIN + badge; three failures alert the admin.
  * The qualification text is displayed from the staff profile; it is not editable here.

---

## Page 20: Active Shift Dashboard (Laboratory Technician)

* **Top Header & Live Counters:**
  * Technologist: `Zubair Hassan` | Bench: `Hematology Station 1` | Shift Time: `07:00 - 15:00 (Elapsed: 4h 28m)`
* **Active KPI Metrics Bar:**
  * **Assigned Samples in Queue:** 23 Samples `(2 STAT | 1 Urgent | 20 Routine)`
  * **Processed This Shift:** 52 Patients / 121 Tests
  * **Instrument Status:** Sysmex XN-1000: `● Online (Ready)` | Stago Coag: `● Online (Ready)`
  * **Daily QC Status:** Level 1, 2, 3: `✔ Passed at 07:15 PKT`
  * **Critical Values Flagged:** 2 Cases `(Both notified and logged)`
* **Urgent STAT Worklist Ribbon:**
  * `[STAT - 14 Mins Remaining]` Sample `SAMP-9824`: Cardiac ICU, Troponin-I + CBC. Patient: Farooq Azam (Age 58).
  * `[STAT - 22 Mins Remaining]` Sample `SAMP-9829`: ER Trauma, Cross-match & STAT Hemoglobin.
* **Rapid Action Bench Navigation:**
  * `[ Dynamic Pending Worklist (23) ]` | `[ Barcode Accessioning Station ]` | `[ Daily QC Levey-Jennings Monitor ]`
  * `[ Sample Rejection Logger ]` | `[ Shift Handover & End Clock-Out ]`
* **Live Inbound Specimen Feed:**
  * 11:28 | Tube `9830` received from Front Desk (EDTA - CBC).
  * 11:27 | Tube `9831` received from Gulberg Courier Batch (Serum - LFT).
* **System Broadcast Alert:**
  * "Notice: Central water filtration reverse osmosis filter replaced at 10:00. Resistivity check: 18.2 MOhm/cm (Optimal)."


#### Logic Specification - Page 20 (Frontend, Backend & Data)

* **Frontend Logic:**
  * KPI bar and STAT ribbon refresh via the `branch:{id}:worklist:{dept}` socket; the STAT countdown is computed locally from `due_at` (server time offset applied) and turns amber at > 50 % elapsed, flashing red at > 100 % per 0.7.13. An audible chime plays once per new STAT (user preference, Page 58) and the title bar flashes until acknowledged.
  * Shortcut tiles navigate to Pages 22, 21, 24, 25, 26; the worklist count badge equals the queue size for the active bench and updates live.
  * Inbound specimen feed is a capped list (latest 20) with an "unreceived" indicator for tubes sent but not yet scanned at the bench.
  * Broadcast banner is dismissible per user; critical broadcasts stay until acknowledged.
* **Backend Logic & API:**
  * `GET /api/v1/bench/{id}/dashboard` (counters, instruments, QC status, STAT list); socket events `worklist.updated`, `stat.created`, `instrument.status`, `broadcast.created`.
  * Counters: *Assigned samples in queue* = order lines with status `RECEIVED`/`IN_PROCESS` assigned to the bench's departments; urgent split = `STAT`, `Urgent`, `Routine` (the sample shows 2 STAT + 1 Urgent + 20 Routine = 23 so that all queue figures agree with Page 22). *Processed this shift* uses the clock-in interval (Page 10). *Daily QC status* shows the worst current state across levels for the bench instruments (0.7.6).
  * "Critical Values Flagged: 2 (Both notified and logged)" counts `critical_alert` for this bench today with closed/total.
  * Instrument status comes from the interface heartbeat (green if message/heartbeat within 120 s); QC lock or maintenance lock shows `Locked` with reason.
  * Inbound feed is created from `specimen_event` (`SENT` by front desk/courier, `RECEIVED` at bench).
* **Data, Permissions & Audit:**
  * Reads `order_line`, `specimen_event`, `qc_run`, `instrument`, `critical_alert`; permission `bench.read` (TE for assigned bench).
  * Audit: none for passive reads (aggregated metrics are not PHI) except STAT acknowledgements.
* **Edge Cases & Validation:**
  * If the technologist is not clocked in, the page redirects to Page 19.
  * Instrument offline > 5 minutes while STAT in queue triggers an alert to the admin (Page 8) and shows "Manual mode available".
  * Elapsed shift time is computed from server clock-in time, not from the browser.

---

## Page 21: Sample Accessioning & Barcode Station (Laboratory Technician)

* **Title:** SPECIMEN ACCESSIONING, CHAIN OF CUSTODY & BARCODE LABEL PRINTER
* **Fast Barcode / Accession Scanner Input:**
  * Scanner Prompt: `Scan Patient MRN, Order Slip QR, or Pre-Printed Tube Barcode [ F2 ]`
  * Current Scanned ID: `ORD-2026-99214`
* **Linked Patient Demographic & Clinical Context:**
  * Patient Name: `Muhammad Ali` | Age / Sex: `38 Yrs / Male` | MR Number: `MR-004521`
  * Referring Doctor: `Dr. Asif Khan (Khan Clinic)` | Collection Time: `05 Nov 11:15 PKT`
  * Collector / Phlebotomist: `Kamran Baig (Phleb ID: 4012 - In-Lab Phlebotomy Chair 2)`
* **Diagnostic Orders & Specimen Requirements:**
  | Selected | Ordered Profile / Test | Department | Required Tube Type | Tube Status | Barcode Aliquot Assigned | Tube Condition Check |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `[✓]` | Complete Blood Count (CBC) | Hematology | 2ml K2-EDTA (Lavender) | `Received` | `BC-99214-01` | `Acceptable / No Clots` |
  | `[✓]` | Liver Function Tests (LFT) | Biochemistry | 3ml Clot Activator (Gold) | `Received` | `BC-99214-02` | `Acceptable / Clear` |
  | `[✓]` | Lipid Profile Complete (Fasting) | Biochemistry | 3ml Clot Activator (Gold) | `Received` | `BC-99214-03` | `Acceptable / Clear` |
* **Aliquot Barcode Label Generation:**
  * Direct Thermal Barcode Printer: `Zebra ZD410 (Status: Ready)`
  * Label Content: `[Code128 Barcode] | MR-004521 | Ali, M. | CBC / EDTA | 05-Nov 11:15`
* **Chain of Custody Timestamp Stamp:**
  * Received at Bench: `2026-11-05 11:25:14 PKT` by `Zubair Hassan (EMP-2015)`
* **Action CTAs:**
  * `[ Print 3 Aliquot Labels & Dispatch to Benches ]` | `[ Flag Sample Condition as Defective ]` | `[ Clear Scanner ]`


#### Logic Specification - Page 21 (Frontend, Backend & Data)

* **Frontend Logic:**
  * The scanner field is permanently focused (`F2` refocuses). Input from a scanner (characters < 30 ms apart ending in `Enter`) is routed by prefix/format: `MR-` patient, `ORD-` order, `BC-` tube, `P-`/`A-` token. A scan loads the order and displays each ordered test with its required tube; scanning each physical tube ticks the matching row. A tube scanned that is not part of the order shows a red "Unexpected tube" banner and does not tick anything.
  * Tube condition check is a required per-row select (Acceptable / Hemolyzed / Clotted / Insufficient / Wrong tube / Leaking / Unlabelled); anything other than Acceptable disables the row's accept action and offers `Reject` (opens Page 25 prefilled).
  * Mismatch guard: if the tube label's patient identifiers differ from the order record (name/MRN), the screen blocks acceptance and shows both values side by side; the technologist must choose *Reject as mislabelled* (creates incident) or *Verify with front desk*.
  * `Print 3 Aliquot Labels` sends ZPL to the selected printer, shows printer state; `Reprint` requires reason after the first print.
* **Backend Logic & API:**
  * `GET /api/v1/accession/lookup?code=`; `POST /api/v1/specimens/{barcode}/receive` `{condition, temperature?, volume?, notes}`; `POST /api/v1/specimens/{id}/aliquot` `{parts[]}`; `POST /api/v1/labels/print` `{barcodes[], printer_id}`; `POST /api/v1/specimens/{id}/flag`.
  * **Receiving rules:** specimen must be `COLLECTED`/`IN_TRANSIT` (else 409 `SPECIMEN_WRONG_STATE`); transit time compared with analyte stability limits (for example EDTA CBC 24 h at room temperature, glucose in grey-top 24 h, ammonia 15 min on ice); if exceeded the API returns `SPECIMEN_EXPIRED_STABILITY` with an option to accept with pathologist approval. Temperature-sensitive items require a recorded temperature within range.
  * Each receipt writes a `specimen_event` (`RECEIVED`, actor, station, timestamp, temperature) and changes the order line status to `RECEIVED` which puts the tests onto the department worklists (Page 22).
  * Aliquoting creates child specimen barcodes linked to the parent (`BC-99214-01` → `-01A`, `-01B`) with volumes; the parent's remaining volume must stay ≥ 0.
  * Order lines in the sample are limited to the three billed items (CBC, LFT, Lipid), giving three tubes and three labels, which matches the receipt on Page 33.
  * STAT orders trigger an immediate notification to the target bench (socket + chime) and set the TAT clock (0.7.13).
  * Printing: label template (Code128, MRN, short name, test group, tube type, collection time); a `print_event` is recorded; duplicate barcode creation is prevented by unique constraint.
* **Data, Permissions & Audit:**
  * Tables: `specimen`, `specimen_event`, `order_line`, `print_event`; permissions `specimen.accession`.
  * Audit: receipt, condition flags, aliquoting, reprints, forced accept after stability breach.
* **Edge Cases & Validation:**
  * Scanning a tube twice shows "Already received at 11:25 by Zubair Hassan" and does not create a second event.
  * Inter-branch tubes carry the origin branch; receiving at a branch that is not the routed destination triggers a rerouting prompt.
  * Collector shown is the phlebotomist who scanned the tube in Page 34/54; missing collector data blocks acceptance for home-collection tubes.

---

## Page 22: Dynamic Pending Worklist (Laboratory Technician)

* **Screen Header:** DYNAMIC REAL-TIME PENDING WORKLIST — HEMATOLOGY BENCH
* **Auto-Refresh Status:** `● Live WebSocket Connected | Auto-updating every 5 seconds`
* **Worklist Filters:**
  * Priority Filter: `[ All Priorities (2 STAT, 1 Urgent, 20 Routine) ▼ ]`
  * Department: `Hematology & Coagulation` | Test Type: `[ All (CBC, ESR, PT/INR) ▼ ]`
* **Interactive Pending Samples Grid:**
  | Urgency | Tube Barcode | MR Number | Patient Name | Age / Sex | Test Profile | Collection Time | Target TAT | Elapsed Time | Current Status | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `🔴 STAT` | `BC-99218-01` | `MR-004525` | Farooq Azam | 58M | CBC + Platelets | 11:10 | 45 Mins | 25 Mins `(Amber)` | `Analyzer Running` | `[ Enter Results ]` |
  | `🔴 STAT` | `BC-99220-01` | `MR-004527` | Baby of Zainab | 2D | Neonatal Hemoglobin | 11:20 | 45 Mins | 15 Mins `(Green)` | `Accessioned` | `[ Enter Results ]` |
  | `🟡 Urgent`| `BC-99212-01` | `MR-004518` | Bilquis Akhtar | 64F | PT / INR Coagulation | 10:50 | 90 Mins | 45 Mins `(Green)` | `Results Pending` | `[ Enter Results ]` |
  | `🟢 Routine`| `BC-99214-01` | `MR-004521` | Muhammad Ali | 38M | CBC with ESR | 11:15 | 120 Mins| 20 Mins `(Green)` | `Parsed from HL7` | `[ Review & Verify ]`|
  | `🟢 Routine`| `BC-99209-01` | `MR-004515` | Sajjad Ahmed | 45M | Complete Blood Count | 10:40 | 120 Mins| 55 Mins `(Green)` | `Smear Required` | `[ Open Smear Wks ]` |
* **Batch Multi-Select Bar:**
  * 0 Items Selected | Quick Options: `[ Select All Auto-Parsed Routine CBCs ]` | `[ Batch Approve Normal Ranges ]`
* **Workbench Visual Indicators:**
  * Green: elapsed time <= 50% of target TAT.
  * Amber: elapsed time > 50% and <= 100% of target TAT.
  * Flashing Red: TAT expired or Critical STAT.
* **Control Actions:**
  * `[ Scan Tube to Jump to Entry Screen ]` | `[ Print Worklist Batch Sheet ]` | `[ Transfer Sample to Bio Bench ]`


#### Logic Specification - Page 22 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Virtualized grid with live updates through the department room; new STAT rows appear at the top with a highlight animation and chime; rows that change status animate once. Sorting default: urgency, then remaining TAT ascending; users can pin a different sort for the shift.
  * TAT colouring per 0.7.13: Green when elapsed ≤ 50 % of target, Amber when > 50 % up to 100 %, Flashing Red when expired; text labels accompany the colours. (Sample: STAT with 25 of 45 minutes elapsed is Amber.)
  * Row actions depend on status: `Enter Results` (manual), `Review & Verify` (auto-parsed), `Open Smear Wks` (needs morphology). Scanning any tube (`F4`) jumps directly to its entry screen.
  * Multi-select enables batch actions; `Batch Approve Normal Ranges` is available only for rows that satisfy the auto-verification preconditions client-side preview, final decision server-side; failures are listed with the rule that blocked them.
  * Filters persist per user and bench. If the socket drops, a banner shows "Live updates paused – polling every 5 s" and rows still refresh.
* **Backend Logic & API:**
  * `GET /api/v1/worklists?dept=&priority=&status=&cursor=` (default sorting as above); socket `worklist.row.upsert` / `worklist.row.remove`; `POST /api/v1/worklists/batch-approve` `{line_ids[]}`; `POST /api/v1/worklists/transfer` `{line_ids[], dept}`; `GET /api/v1/worklists/print`.
  * **Queue membership:** order lines with status `RECEIVED` or `IN_PROCESS` (and `AUTO_PARSED` awaiting review) for the department; verified/released results are excluded, which is the "dynamic pending" filter from the product concept.
  * **Priority:** STAT > Urgent > Routine; within a level, ordering by `due_at = collected_at + target_tat`. Priority upgrade of an order (doctor or front desk) re-sorts immediately and notifies the bench.
  * **Status derivation:** `Accessioned` (received, no instrument data), `Analyzer Running` (instrument acknowledged order or in-run flag), `Parsed from HL7` (auto parsed, awaiting review), `Results Pending` (some analytes missing), `Smear Required` (rule: platelet/WBC flags or instrument suspect flags trigger a smear), `Held` (QC/delta/critical hold).
  * **Batch approve:** server re-evaluates 0.7.5 for each line; only passing lines transition; the response contains per-line outcomes. Batch size ≤ 200 lines per request.
  * Transfer to another bench requires the target department capability for the test; it appends a `specimen_event` and notifies the target bench.
  * Subscriptions are limited to departments of the clocked-in bench; a technician cannot subscribe to other departments' rooms.
* **Data, Permissions & Audit:**
  * Reads `order_line`, `specimen`, `result`, `instrument`; permission `worklist.read` (TE, PA, LA) scoped by department.
  * Audit: batch approvals (list of line IDs), transfers.
* **Edge Cases & Validation:**
  * Same patient with two tubes of the same department are grouped into one expandable row to prevent partial reporting.
  * The filter label shows counts that equal the queue totals on Page 20 (2 STAT, 1 Urgent, 20 Routine).
  * A line with an open rejection or pending recollection is shown disabled with the reason.

---

## Page 23: Result Entry & Dynamic Delta-Check Interface (Laboratory Technician)

* **Title:** MULTI-ANALYTE RESULT ENTRY & CLINICAL DECISION SUPPORT
* **Patient Header Ribbon:**
  * Name: `Muhammad Ali` | MRN: `MR-004521` | Age/Sex: `38 Yrs / Male` | Ref Dr: `Dr. Asif Khan`
  * Order ID: `ORD-2026-99214` | Sample ID: `BC-99214-01 (EDTA Whole Blood)` | Source: `Sysmex XN-1000 HL7 Stream`
* **Interactive Analyte Input & Delta Check Table:**
  | Analyte Parameter | Measured Value | Unit | Biological Reference Range | Color Indicator | Historical Result (18 Aug 2026) | Delta Shift | Delta Alert Flag |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Hemoglobin (Hb)** | `14.2` | g/dL | 13.5 - 17.5 | `🟢 Normal` | 14.5 g/dL | -0.3 g/dL | `Passed Delta` |
  | **Hematocrit (HCT)** | `42.5` | % | 40.0 - 52.0 | `🟢 Normal` | 43.1 % | -0.6 % | `Passed Delta` |
  | **RBC Count** | `4.85` | 10^6/uL | 4.50 - 5.90 | `🟢 Normal` | 4.90 10^6/uL | -0.05 | `Passed Delta` |
  | **MCV** | `87.6` | fL | 80.0 - 100.0 | `🟢 Normal` | 88.0 fL | -0.4 fL | `Passed Delta` |
  | **MCH** | `29.3` | pg | 27.0 - 33.0 | `🟢 Normal` | 29.6 pg | -0.3 pg | `Passed Delta` |
  | **MCHC** | `33.4` | g/dL | 32.0 - 36.0 | `🟢 Normal` | 33.6 g/dL | -0.2 g/dL | `Passed Delta` |
  | **RDW-CV** | `13.1` | % | 11.5 - 14.5 | `🟢 Normal` | 12.9 % | +0.2 % | `Passed Delta` |
  | **Total Leukocytes (WBC)** | `8.4` | 10^3/uL | 4.0 - 11.0 | `🟢 Normal` | 7.9 10^3/uL | +0.5 10^3/uL | `Passed Delta` |
  | **Neutrophils** | `62` | % | 40 - 75 | `🟢 Normal` | 60 % | +2 % | `Passed Delta` |
  | **Lymphocytes** | `28` | % | 20 - 45 | `🟢 Normal` | 30 % | -2 % | `Passed Delta` |
  | **Platelet Count** | `245` | 10^3/uL | 150 - 450 | `🟢 Normal` | 230 10^3/uL | +15 10^3/uL | `Passed Delta` |
  | **ESR (Westergren)** | `[ 12 ]` | mm/1st Hr | 0 - 15 | `🟢 Normal` | — | Manual Entry | `First Recorded` |
* **Embedded Clinical Calculators (Auto-Calculated):**
  * Mentzer Index (`MCV / RBC`): `18.06` *(> 13: Suggestive of iron deficiency rather than thalassemia trait)*
  * Absolute Neutrophil Count (ANC): `5,208 / uL (Normal)`
* **Morphology & Technologist Observations:**
  * RBC Morphology: `Normocytic, normochromic. No parasites seen.`
  * Platelet Smear Estimation: `Adequate on film. Confirms automated count.`
* **Result Action Buttons:**
  * `[ Verify & Submit for Pathologist Sign-Off ]` | `[ Rerun Test on Analyzer ]` | `[ Flag for Clinical Consultation ]`


#### Logic Specification - Page 23 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Rows are generated from the order's analytes in catalogue order; keyboard flow: `Tab`/`Enter` moves to the next editable cell, `Shift+Tab` back, `↑/↓` change row, `Ctrl+Enter` saves. Instrument-sourced values are shown read-only with a source tag; the technologist can click *Override (reason)* to edit.
  * Each keystroke updates the colour indicator and delta columns instantly using locally cached reference ranges (client mirror of 0.7.4); the server recomputes on save and wins any difference. Colour is always paired with text (`Low`, `High`, `Critical`).
  * Calculators panel updates automatically when inputs change; if an input is missing it displays "Waiting for: RBC".
  * Critical result entry triggers a blocking modal: "Critical value – notify clinician" which opens the critical call workflow (Page 27) and prevents submit until a notification task is created.
  * Delta failure: a red banner lists failed analytes; actions: *Confirm sample identity* (checkbox + comment), *Rerun on analyzer*, *Add comment*. Submit stays disabled until each failed delta has an action.
  * Unsaved-changes guard and local draft (autosave every 5 s to IndexedDB) protect against crashes/offline (0.7.12).
* **Backend Logic & API:**
  * `GET /api/v1/results/entry/{orderLineId}` returns analytes, current values, source, range snapshot, last released result per analyte, and calculators; `PUT /api/v1/results/entry/{orderLineId}` (draft save, If-Match); `POST /api/v1/results/entry/{orderLineId}/submit`; `POST /api/v1/results/{id}/rerun`; `POST /api/v1/results/{id}/comment`.
  * **Validation on save:** numeric parse and decimals (0.7.4), AMR (`RESULT_OUT_OF_AMR`), plausibility rules (for example Hct ≈ 3 × Hb ± 5 %; MCHC must equal Hb ÷ Hct × 100 within 1 unit; MCV = Hct ÷ RBC × 10 within 3 %), required fields, qualitative vocabularies. Overriding an instrument value requires reason code (`RESULT_REQUIRES_REASON`) and creates a new `result_version`.
  * **Delta:** compared with the last *released* value (sample: 18 Aug 2026 Hb 14.5, delta −0.3 g/dL passes the 2.5 g/dL/72 h rule). Delta is calculated on the entered value and the elapsed time between collection timestamps; first results show `First recorded`.
  * **Calculators:** Mentzer Index = MCV ÷ RBC = 87.6 ÷ 4.85 = **18.06**; ANC = WBC × Neutrophil % = 8.4 × 1000 × 0.62 = **5,208 /µL**. If any input is later edited, the calculated result is recomputed and its previous version is retained.
  * **Submit:** if auto-verification criteria are satisfied (0.7.5) and the analyte allows it, the result goes `AUTO_VERIFIED` → report assembly; otherwise `PENDING_PATH`. When QC lock is active on the instrument/analyte, submit returns 423 `RESULT_LOCKED_QC_FAIL`.
  * **Rerun:** creates a rerun request to the instrument interface (if bidirectional) or marks the line for manual re-measurement; both values are retained, the technologist selects the reportable value with reason; the other is stored as `SUPERSEDED_RERUN`.
  * Concurrency: two users editing the same line receive 409 `VERSION_CONFLICT`; the UI shows who is editing (soft lock with 5-minute lease).
* **Data, Permissions & Audit:**
  * Tables: `result`, `result_version`, `calculation_run`, `result_comment`; permission `result.enter` (TE, PA; requires being clocked in for the department).
  * Audit: every saved version with before/after; overrides and reruns with reason; critical creation.
* **Edge Cases & Validation:**
  * ESR (manual) can be saved without historical delta; units are fixed by the catalogue and cannot be edited.
  * Entering a result for an analyte not ordered is blocked (add via a new order line with billing).
  * Age/sex mismatch warnings appear if registration data conflicts with the range assumptions (e.g. infant ranges on adult DOB).

---

## Page 24: Quality Control (QC) Monitor & Levey-Jennings Engine (Laboratory Technician)

* **Header:** INTERNAL QUALITY CONTROL (IQC) & LEVEY-JENNINGS STATISTICAL MONITOR
* **Target Instrument & Analyte:**
  * Instrument: `Roche Cobas 6000 Chemistry Analyzer (EQ-BIO-01)`
  * Analyte: `Serum Alanine Aminotransferase (ALT / SGPT)`
  * Control Material: `PreciControl Universal Lot #PC-9912 (Exp: 30 Dec 2027)` | Level: `Level 2 (Abnormal Target: 125 U/L)`
* **Statistical Parameters Configuration:**
  * Assigned Target Mean ($\mu$): `125.0 U/L` | Standard Deviation ($\sigma$): `4.2 U/L`
  * $\pm 1\sigma$ Limits: `120.8 - 129.2 U/L` | $\pm 2\sigma$ Limits: `116.6 - 133.4 U/L` | $\pm 3\sigma$ Limits: `112.4 - 137.6 U/L`
* **Last 10 Consecutive Daily Runs (Levey-Jennings Data Points):**
  | Run Date / Time | Measured QC (U/L) | Deviation ($Z$-Score) | Westgard Rule Evaluation | QC Status | Operator ID | Corrective Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 05 Nov 07:22 (Today) | `126.1` | $+0.26\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 04 Nov 07:18 | `127.4` | $+0.57\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 03 Nov 07:15 | `134.0` | $+2.14\sigma$ | $1_{2s}$ Warning (Single point $> 2\sigma$)| `▲ Warning` | `EMP-2015` | Systematic check; continued |
  | 02 Nov 07:20 | `125.4` | $+0.09\sigma$ | All rules passed | `✔ In Control` | `EMP-2088` | None required |
  | 01 Nov 07:30 | `124.2` | $-0.19\sigma$ | All rules passed | `✔ In Control` | `EMP-2088` | None required |
  | 31 Oct 07:14 | `123.8` | $-0.28\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 30 Oct 07:25 | `122.1` | $-0.69\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 29 Oct 07:19 | `124.9` | $-0.02\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 28 Oct 07:40 | `139.2` | $+3.38\sigma$ | $1_{3s}$ Rejection Flag Triggered | `🔴 Out of Control` | `EMP-2015` | New reagent bottle loaded & recalibrated |
  | 28 Oct 08:15 (Rerun) | `125.2` | $+0.05\sigma$ | Recalibration passed | `✔ Restored` | `EMP-2015` | Analyzer unlocked for patient testing |
* **Interactive Levey-Jennings Visual Graph:**
  * Visual plot display rendering $+3\sigma, +2\sigma, +1\sigma, \text{Mean}, -1\sigma, -2\sigma, -3\sigma$ lines with connecting points.
  * Westgard Automated Evaluation: `System Normal. Trend is Stable. No systematic 10x or 4-1s violation.`
* **Action CTAs:**
  * `[ Log Manual QC Run ]` | `[ Recalibrate Analyzer Module ]` | `[ Export Monthly QC Book for Inspection ]`


#### Logic Specification - Page 24 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Instrument/analyte/level selectors; the Levey-Jennings chart is a time-series with ±1/2/3 σ bands, mean line, points coloured by status and tooltips listing run time, value, z-score, rule results, operator. Zoom/pan; toggle levels overlay; comparisons across lots show a vertical lot-change marker.
  * Manual QC entry form: control lot (scan barcode), level, value; shows live z-score and rule evaluation before saving. If the result is a Reject, the form requires corrective action selection and comments before the next run can be saved.
  * "Recalibrate Analyzer Module" is available only to users with `qc.calibrate`; it creates a calibration event and unlocks only after a passing QC.
  * Statistical configuration is read-only for technologists; lab admin can edit target mean/SD with reason and effective date.
* **Backend Logic & API:**
  * `GET /api/v1/qc/series?instrument=&analyte=&level=&from=&to=`; `POST /api/v1/qc/runs` (manual or from instrument interface); `POST /api/v1/qc/runs/{id}/corrective-action`; `PUT /api/v1/qc/targets/{id}` ; `GET /api/v1/qc/book?month=` (PDF).
  * Evaluation uses Westgard multirule (0.7.6) with `z = (x − μ)/σ`. In this chart μ = 125.0 U/L, σ = 4.2 U/L, so limits are 120.8–129.2 (±1σ), 116.6–133.4 (±2σ), 112.4–137.6 (±3σ). Examples: 129.8 gives z = +1.14 (inside ±2σ, all rules passed); 134.8 gives z = +2.33 (`1_2s` warning only); a value above 137.6 (for example 138.4, z = +3.19) triggers the `1_3s` reject.
  * On `Reject`: set `QC_LOCK` on the instrument-analyte pair, quarantine results since the last accepted QC, notify bench + admin, and require corrective action: reason category (reagent, calibrator, instrument, operator, other), action taken, and a passing repeat run. Unlock occurs automatically when a repeat run passes and the corrective action is saved.
  * On `Warning (1_2s)`: continue allowed with acknowledgement (stored); if a second warning occurs on the next run the system recommends re-evaluating for `2_2s`.
  * Missing QC detection: a scheduler flags analytes with no accepted QC within the configured frequency (daily plus after calibration, lot change, maintenance, reagent change).
  * Mean/SD for a new lot: provisional from insert; after 20 values the system proposes lab-established values for admin approval; changes are effective from a date and recorded.
* **Data, Permissions & Audit:**
  * Tables: `qc_material`, `qc_lot`, `qc_target`, `qc_run`, `qc_rule_eval`, `qc_corrective_action`, `calibration_event`; permissions `qc.run` (TE), `qc.review` (LA, PA), `qc.targets.manage` (LA).
  * Audit: runs, rule overrides (not permitted except by pathologist with reason), target changes, unlocks.
* **Edge Cases & Validation:**
  * Out-of-range impossible values (negative, > 10σ) are blocked as likely entry errors with a "confirm outlier" step.
  * A QC value entered for the wrong material lot is blocked via lot-expiry and level checks (expired control lots cannot be used).
  * Operators cannot edit past QC values; corrections append a new run with `supersedes_id` and reason.

---

## Page 25: Sample Rejection & Redraw Notification Workflow (Laboratory Technician)

* **Screen Title:** SPECIMEN REJECTION, REASON CODING & REDRAW INITIATION
* **Target Specimen Dossier:**
  * Specimen Barcode: `BC-99201-01` | Accession Date: `05 Nov 10:14 PKT`
  * Patient: `Zahid Mehmood` (Age 45M) | MRN: `MR-004498` | Ref Dr: `Dr. Bilal Ahmed`
  * Required Test: `Complete Blood Count & Platelet Aggregation`
* **Defect Reason Selection Desk:**
  * `[ ] REJ-01: Grossly Hemolyzed (Hemolysis Index > 3+)`
  * `[✓] REJ-02: Specimen Grossly Clotted (Micro/Macro Fibrin Clots in EDTA Tube)`
  * `[ ] REJ-03: Insufficient Volume (QNS - Quantity Not Sufficient for Analyzer Dead-Volume)`
  * `[ ] REJ-04: Incorrect Anticoagulant Tube (e.g. Heparin instead of EDTA)`
  * `[ ] REJ-05: Mismatched Label / Ambiguous Patient Identity`
  * `[ ] REJ-06: Broken Tube / Leakage in Transit Container`
* **Technologist Evidence & Documentation:**
  * Physical Finding Note: *"Tube was inverted and visual wooden stick check revealed macroscopic clot. EDTA whole blood unviable for automated hematology analyzer (risk of clogging aperture)."*
  * Photo Evidence Attachment: `[ clotted_tube_99201.jpg ] (Attached via bench webcam)`
* **Automated Cascade Protocol (Triggered upon Confirmation):**
  * Step 1: Status of `BC-99201-01` set to `Rejected - Redraw Mandatory`.
  * Step 2: Push Alert to Front Desk Reception: "Patient Zahid Mehmood requires redraw before leaving facility."
  * Step 3: Automated SMS to Patient: "MedLab: Sample redraw needed for Zahid Mehmood due to sample clotting. Please revisit sampling counter."
  * Step 4: Redraw notification dispatched to Referring Doctor Portal (`Dr. Bilal Ahmed`).
  * Step 5: Incident automatically posted to QA Non-Conformance Register.
* **Execution Buttons:**
  * `[ Confirm Specimen Rejection & Dispatch Notifications ]` | `[ Cancel & Return to Worklist ]`


#### Logic Specification - Page 25 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Page is opened from the worklist/accessioning with the specimen preloaded. Reason codes are radio buttons (single primary reason) with an optional secondary; selecting a reason shows its guidance text and the standard actions (for example *Hemolysis index > 3+: redraw required; use alternative if analyte unaffected*).
  * Evidence block: photo upload from webcam/device (compressed in-browser to ≤ 2 MB), free-text finding (min 15 chars). Confirm button stays disabled until reason and note are provided.
  * Confirmation modal summarises the cascade (front desk alert, patient SMS, doctor notification, incident) with checkboxes the technologist may deselect only for notifications that are policy-optional; mandatory ones are locked.
  * After confirmation, the screen shows delivery status per notification (queued/sent/failed) and a link to the redraw order.
* **Backend Logic & API:**
  * `POST /api/v1/specimens/{barcode}/reject` `{reason_code, secondary_code?, note, evidence_keys[], notify:{patient,doctor}}`; `GET /api/v1/rejection-reasons`; `POST /api/v1/orders/lines/{id}/redraw`.
  * **Atomic cascade (single transaction + outbox):** (1) specimen → `REJECTED`, order lines → `REJECTED` with `redraw_required=true`; (2) front desk task and socket alert; (3) SMS/WhatsApp to patient using the approved template (no clinical detail, only "sample recollection needed"); (4) doctor-portal notification (CPOE order unaffected); (5) auto-created `incident` entry in the QA register; (6) TAT clock paused and then restarted from the new collection; (7) billing note on the invoice that the redraw is free of charge.
  * Redraw order: creates a linked specimen request on the same order lines (no new charge), generates a priority token (F-prefix for fasting-STAT when applicable) and increments `redraw_count`; more than 2 redraws escalates to the pathologist.
  * Rejection reasons are codes with defaults: `REJ-01` hemolyzed (index > 3+), `REJ-02` clotted, `REJ-03` QNS, `REJ-04` wrong anticoagulant, `REJ-05` mislabelled/unidentified (also opens `Critical` incident if identity could not be proven), `REJ-06` broken/leaking. Some codes allow *Accept with comment* when pathologist approves (not for REJ-05).
  * Rate analytics: rejection rate per technologist/phlebotomist/collection site (0.7.13); threshold alerts when a phlebotomist exceeds 3 % over 7 days.
  * Reversal: rejection can be reversed only by pathologist with reason within 30 minutes if the sample is judged acceptable.
* **Data, Permissions & Audit:**
  * Tables: `specimen_rejection`, `rejection_reason`, `redraw_request`, `incident`, `notification`; permissions `specimen.reject`.
  * Audit: rejection with reason code, evidence hash, notifications dispatched, reversal.
* **Edge Cases & Validation:**
  * The sample shows specimen barcode `BC-99201-01` (accessioned 05 Nov 10:14), matching the rejection logged for Zahid Mehmood in Page 10.
  * If the patient has already left, the redraw request becomes a `callback` task for the front desk and, if home sampling is enabled, offers a free home draw.
  * Notifications honor patient contact opt-outs; failures raise a task for manual calling.

---

## Page 26: Shift Handover & End-of-Shift Checklist (Laboratory Technician)

* **Title:** CLINICAL SHIFT HANDOVER & PENDING SPECIMEN CONTINUITY LOG
* **Outgoing Operator Summary:**
  * Outgoing Technologist: `Zubair Hassan (EMP-2015)` | Shift: `Morning (07:00 - 15:00)`
  * Incoming Technologist: `Rashid Minhas (EMP-2044)` | Shift: `Evening (15:00 - 23:00)`
  * Current Time: `14:52 PKT`
* **Shift Handover Audit Checklist:**
  * `[✓]` All analyzer run queues checked: `Sysmex XN-1000 clear; Stago 1 test in incubation.`
  * `[✓]` Reagent status: `Cellpack diluent replaced; 18 Liters remaining. Clean cycle executed.`
  * `[✓]` Biohazard waste: `Sharps containers < 75% full; waste bags sealed and labeled.`
  * `[✓]` Temperature logs: `Reagent Fridge 4.0°C; Ambient room 21.5°C.`
* **Pending & In-Progress Sample Continuity Table:**
  | Specimen ID | Patient Name | Test Ordered | Current Status | Expected Time of Completion | Handover Instructions |
  | :--- | :--- | :--- | :--- | :--- | :--- |
  | `BC-99240-01` | Aftab Iqbal | Bone Marrow Iron Stain | `Staining in Jar` | 15:30 PKT | "Prussian blue stain initiated at 14:45. Wash and counterstain at 15:15." |
  | `BC-99244-01` | Maria Qureshi | STAT D-Dimer | `In Centrifuge` | 15:15 PKT | "Trauma ICU case. Run immediately on Stago upon spin completion." |
  | `BC-99248-01` | Tariq Jameel | Reticulocyte Count | `Incubating Dye` | 15:20 PKT | "New Methylene Blue dye mixed at 14:50. Smear needs manual 1000-cell count." |
* **Narrative Handover Notes:**
  * *"Evening shift: Cobas ISE module was recalibrated at 13:00 and passed. Reagent lot for Albumin will need replacement during your shift. 2 STAT trauma orders expected from Emergency at 15:30."*
* **Mutual Authentication Signatures:**
  * Outgoing Technologist: `Zubair Hassan [ Digitally Signed - 14:58 ]`
  * Incoming Technologist: `Rashid Minhas [ Acknowledged & Signed - 15:02 ]`
* **Action CTAs:**
  * `[ Finalize Handover & Clock-Out ]` | `[ Print Handover Sheet ]`


#### Logic Specification - Page 26 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Handover form assembles automatically: open worklist items (in-progress), reagent/QC status, instrument status, pending criticals, and cold-chain readings are pulled in read-only; the outgoing technologist adds instructions per item and narrative notes. Checklist items must be ticked.
  * Two-step signing: outgoing signs (step-up MFA or PIN), then the incoming user logs in on the same terminal or their device and acknowledges; the screen shows who must sign next and prevents the outgoing technician from clocking out until the incoming has acknowledged (or an admin overrides).
  * Pending items cannot be removed from the handover table; they can be completed (disappear when status becomes resulted) or transferred.
  * Print creates a PDF (A4) with both signatures and timestamps.
* **Backend Logic & API:**
  * `POST /api/v1/handovers` (draft) → `PUT /api/v1/handovers/{id}` → `POST /api/v1/handovers/{id}/sign-outgoing` → `POST /api/v1/handovers/{id}/acknowledge` (incoming) → `POST /api/v1/shifts/clock-out`.
  * Server builds the "pending continuity" list from order lines in `IN_PROCESS` (including manual procedures such as staining, centrifugation, incubation) assigned to the outgoing bench; each carries `expected_completion` entered by the technologist.
  * **Clock-out rules:** requires signed handover unless the next shift has no scheduled staff (then supervisor acknowledgement); open critical alerts must be closed or explicitly handed over with the incoming technologist's acceptance; open QC rejects block clock-out.
  * Incoming technologist is derived from the roster (Page 9) but may be changed by admin; mismatch is flagged.
  * Handover content is immutable after acknowledgement; later notes are appended as addenda.
  * The next shift's clock-in (Page 19) displays this handover as the "note from previous shift".
* **Data, Permissions & Audit:**
  * Tables: `handover`, `handover_item`, `handover_signature`, `clock_event`; permission `shift.handover`.
  * Audit: creation, signatures, overrides of required acknowledgements.
* **Edge Cases & Validation:**
  * Outgoing staff leaving early (sick): supervisor can create the handover on their behalf (`on_behalf_of`, flagged).
  * Items with expected completion beyond the incoming shift start require the incoming's explicit acceptance per item.
  * Temperature values must come from sensors/log; manual entries need the reading source.

---

## Page 27: Preliminary Report Preview & Critical Value Notification (Laboratory Technician)

* **Header:** DIAGNOSTIC REPORT DRAFT PREVIEW & CRITICAL VALUE ESCALATION
* **Report Header Watermark:** `PRELIMINARY UNVERIFIED DRAFT — NOT FOR CLINICAL RELEASE`
* **Report Header Banner:**
  * MedLab Diagnostic Center | PHC MSDS Certified | ISO 15189 Accredited
  * Patient: `Farooq Azam` | MRN: `MR-004525` | Age/Sex: `58Y / Male` | Ref Dr: `Dr. Farhan Riaz`
  * Inpatient / Location: `Gulberg Medical Center - ICU Bed 4` | Order: `ORD-99218`
* **Reported Analytes Grid (Cardiac Marker Profile):**
  | Analyte | Observed Value | Unit | Normal Reference Interval | Clinical Status |
  | :--- | :--- | :--- | :--- | :--- |
  | **Troponin-I (High Sensitivity)** | **4.82** | ng/mL | `< 0.04 ng/mL` | `🔴 CRITICAL HIGH` |
  | **CK-MB Mass** | **48.6** | ng/mL | `0.0 - 5.0 ng/mL` | `🔴 CRITICAL HIGH` |
  | **Total Creatine Kinase (CK)** | **520** | U/L | `24 - 190 U/L` | `🔴 HIGH` |
* **Mandatory Critical Value Telephonic Notification Desk:**
  * Regulatory Rule: "Critical life-threatening values must be telephonically read back and acknowledged within 30 minutes of measurement."
  * Recipient Contact: `Dr. Farhan Riaz (0300-8451290)`
  * Call Status: `Connected & Read-Back Confirmed`
  * Call Log Details:
    * Time of Call: `2026-11-05 13:28 PKT`
    * Notified Person: `Dr. Farhan Riaz (Attending Cardiologist)`
    * Read-Back Completed: `[✓] Yes (Confirmed: Troponin-I 4.82 ng/mL for Farooq Azam)`
    * Notifying Technologist: `Zubair Hassan (EMP-2015)`
* **Pre-Verification Actions:**
  * `[ Log Critical Call & Route to Pathologist for Release ]` | `[ Rerun Calibration Dilution ]`


#### Logic Specification - Page 27 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Preview renders the draft report exactly as the patient/doctor will see it, with a diagonal watermark "PRELIMINARY UNVERIFIED DRAFT" and a block on printing/PDF download unless the user has `report.preview.print` (watermarked output).
  * Critical rows are pinned at the top with red icons. A countdown shows the minutes left in the 30-minute notification window (time since measurement), turning red at 5 minutes.
  * The call log form pre-fills the contact from the ordering clinician/ward; options for alternates. Steps are explicit: *Dial → Reached person → Read-back → Document*. The "read-back confirmed" checkbox requires the person's name and role to be non-empty. If the call fails, the user records an attempt with outcome (busy, no answer, wrong number) and the system schedules the next attempt.
  * Click-to-call integrates with the telephony softphone when available; otherwise manual logging.
* **Backend Logic & API:**
  * `GET /api/v1/reports/preview/{orderId}`; `GET /api/v1/critical-alerts/{id}`; `POST /api/v1/critical-alerts/{id}/attempts` `{method, outcome, contact_name?, contact_role?, read_back?, notes}`; `POST /api/v1/critical-alerts/{id}/acknowledge`; `POST /api/v1/critical-alerts/{id}/route-to-pathologist`.
  * Critical detection and escalation ladder follow 0.7.4: alert created at result submission when flag is `LL/HH`; due at 30 minutes after measurement; auto-escalation timers run server-side regardless of the browser.
  * Acknowledgement requires: contact name and role, timestamp (server), channel, and read-back confirmation with the analyte and value; it stores the notifier's identity and (if telephony is integrated) a call record reference.
  * The preliminary draft is never delivered to patients/doctors; doctor portal shows "Result pending verification" until `RELEASED` (except authorized critical-notification text delivered by phone).
  * Routing: `Log Critical Call & Route to Pathologist for Release` posts the acknowledgement and sets the result line to `PENDING_PATH` with `critical=true`; pathologist queue prioritises it (Page 49).
  * `Rerun Calibration Dilution` creates an instrument rerun request for out-of-AMR values; the alert stays open but the due time is not extended.
* **Data, Permissions & Audit:**
  * Tables: `critical_alert`, `critical_attempt`, `report_version (DRAFT)`; permissions `critical.notify` (TE, PA).
  * Audit: each attempt, acknowledgement, escalation, override.
* **Edge Cases & Validation:**
  * Telephone numbers are stored in the doctor profile; wrong-number outcome triggers a data-quality task for the front desk.
  * If the clinician is unknown (walk-in, no referring doctor), the ladder starts with the patient's emergency contact only after pathologist approval, then the department's duty doctor.
  * Read-back mismatch (clinician repeats a different value) cannot be acknowledged; the technologist must repeat the read-back.

---

## Page 28: Front Desk Receptionist Dashboard (Front Desk Receptionist)

* **Screen Title:** FRONT DESK COUNTER OPERATIONS & PATIENT INTAKE DASHBOARD
* **Active Station:** Counter #1 | Cash Drawer Code: `DRW-01` | Receptionist: `Hina Shah (EMP-3044)`
* **Today's Front Desk Throughput Counters:**
  * Registered Walk-Ins: 142 Patients | Token Numbers Served: 158
  * Cash Collected: PKR 280,000 | Card POS: PKR 190,000 | Digital Wallets: PKR 95,400
  * Reports Ready for Physical Pickup: 18 Envelopes | Reports Sent Digital: 112 WhatsApp/SMS
* **Active Queue & Token Calling Desk:**
  * Current Serving Token: `Token # A-045 (General Registration)` `[ Call Next Token ]` `[ Recall ]`
  * Next in Line: Token # A-046 (General), Token # F-012 (Fasting STAT), Token # R-009 (Report Collection)
* **Quick Intake Action Buttons:**
  * `[ + Register New Patient (F1) ]` | `[ Quick Search Existing Patient (F2) ]` | `[ Quick Billing / POS (F3) ]`
  * `[ Home Sampling Dispatch Board ]` | `[ Print Report Pickup Envelope ]` | `[ End-of-Day Drawer Balance ]`
* **Recent Counter Invoices Ledger:**
  | Time | Invoice No. | MR Number | Patient Name | Total Bill (PKR) | Payment Mode | Dues Balance | Status | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 13:14 | `INV-88124` | `MR-004523` | Ahmed Raza | 3,400 | Card POS | 0 | `Paid` | `[ Print Receipt ]` |
  | 13:08 | `INV-88123` | `MR-004522` | Fatima Nawaz | 2,200 | Cash | 0 | `Paid` | `[ Print Receipt ]` |
  | 12:40 | `INV-88121` | `MR-004520` | Shazia Perveen | 4,200 | Cash (Partial) | 1,200 | `Partial Due`| `[ Print Receipt ]` |
  | 11:22 | `INV-88122` | `MR-004521` | Muhammad Ali | 4,905 | Cash + JazzCash (Split) | 0 | `Paid` | `[ Print Receipt ]` |
* **System Broadcast Notice:**
  * "Phlebotomist Kamran Baig currently available in In-Lab Room 2. Phlebotomist Tahir out on Home Draw."


#### Logic Specification - Page 28 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Counters update live via the branch room. The token panel mirrors the physical queue display; `Call Next Token` plays a chime, shows the token on the waiting-room display (token only, no PHI), and starts a service timer; `Recall` increments the recall counter (3 recalls → no-show prompt).
  * Hot keys: `F1` new patient, `F2` patient search, `F3` billing. The invoices table shows the latest 20 invoices for the counter with reprint action that is permission-controlled and logged as a duplicate.
  * The station banner shows the open cash drawer session; if none is open the user must open a drawer (opening float count) before any billing action is enabled.
  * Phlebotomist availability notice is driven by presence from Page 34.
* **Backend Logic & API:**
  * `GET /api/v1/frontdesk/dashboard?counter=`; `POST /api/v1/queue/tokens/next` `{queue}`; `POST /api/v1/queue/tokens/{id}/recall|complete|no-show`; `POST /api/v1/drawer-sessions/open` `{counter, opening_float}`.
  * **Token queue logic:** per-branch queues by type; priority order: STAT/fasting (`F`) > elderly/disabled flagged (`W` or flagged patient) > report collection (`R`) > general (`A`); within a class FIFO. Token numbering resets daily; tokens expire after 4 hours of inactivity.
  * Counters: walk-ins registered = patients created or revisited today at this counter; token served counter counts completed services; payment sums come from `payment` rows of this drawer session; reports ready for pickup = released reports with delivery method `PICKUP` not yet handed over; digital delivered = notifications with status `DELIVERED`.
  * Opening drawer creates the cash drawer session (0.7.3) with the counted opening float; only one open session per counter and cashier; opening while another is open returns 409.
  * Recent invoices: Dues and status derived from invoice state; Invoice number shown is the paid-invoice number allocated at payment completion.
* **Data, Permissions & Audit:**
  * Reads `queue_token`, `invoice`, `payment`, `report`, `drawer_session`; permission `frontdesk.use`.
  * Audit: drawer open/close, token skipped/no-show, reprint.
* **Edge Cases & Validation:**
  * A token called by two counters at once is prevented by a server-side atomic claim (`UPDATE … WHERE status='WAITING' RETURNING`).
  * The sample invoice row for `INV-88122` shows net PKR 4,905 paid via split (cash + JazzCash), consistent with Pages 31–33.
  * Offline: counter can still issue tokens and cash receipts with locally numbered receipts (0.7.12).

---

## Page 29: Patient Registration & AI-OCR Demographics Intake (Front Desk Receptionist)

* **Header:** NEW PATIENT REGISTRATION & DUPLICATE IDENTIFIER DETECTION
* **Automated Demographic Capture (AI-OCR Scanner):**
  * Hardware Interface: Flatbed Document / National ID Scanner `[ Scan National CNIC / Passport ]`
  * OCR Parsed Data Extracted:
    * CNIC Number: `35201-1239874-5` | Full Name: `Muhammad Ali`
    * Father / Husband Name: `Muhammad Akram` | Date of Birth: `12-04-1988 (Age: 38 Years)`
    * Gender: `Male` | Permanent Address: `House 14, Street 8, Gulberg III, Lahore`
* **Live Duplicate Prevention Scan:**
  * System searches national database for matching CNIC / Phone Number:
  * Result: `✔ Zero Duplicate Matches Found. System assigning new MRN: MR-004521.`
* **Demographic & Contact Form Fields:**
  * Full Legal Name: `[ Muhammad Ali ]` | Gender: `(●) Male ( ) Female ( ) Other`
  * Age: `[ 38 ] Years` | DOB: `[ 1988-04-12 ]`
  * Mobile Phone (Mandatory for SMS/WhatsApp Reports): `[ 0300-1234567 ]`
  * Secondary Phone / Relative: `[ 042-35789123 ]`
  * Email Address: `[ m.ali.pk88@gmail.com ]`
  * Referring Doctor (Mandatory): `[ Search Doctor: Dr. Asif Khan (Khan Clinic) ▼ ]`
  * Institutional / Corporate Account: `[ (None - Individual Walk-in) ▼ ]`
* **Special Patient Category Flags:**
  * `[ ] Fasting Patient (Priority Draw)` | `[ ] Wheelchair / Disabled Support` | `[ ] Difficult Vein History`
* **Form Action CTAs:**
  * `[ Save Patient & Proceed to Test Order Entry (Enter) ]` | `[ Cancel Intake ]`


#### Logic Specification - Page 29 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Scanner capture: image uploaded for OCR; fields returned are shown with confidence per field (green ≥ 0.9, amber 0.7–0.9, red < 0.7). Each field is editable; any edited OCR field is flagged `manually_corrected`. A side-by-side image preview with zoom helps verification; a mandatory "Details verified against original" checkbox appears before saving.
  * Duplicate scan runs on CNIC blur and on phone blur (debounced 400 ms): shows candidate matches in a panel with score and fields matched; the receptionist may select an existing patient (switch to Page 30) or continue with an override reason if only soft matches exist.
  * Age and DOB fields stay in sync: entering DOB computes age; entering age sets estimated DOB with a visible "estimated" tag. CNIC input auto-formats `#####-#######-#`; phone mask `03XX-XXXXXXX`; email validated; gender controls are required.
  * Referring doctor typeahead searches active doctors (name, PMDC, clinic); `Self / No Referral` is available where policy allows; selecting a doctor displays rule badge only for authorized roles (never commission data).
  * Enter saves and proceeds to Page 31; the MRN is only displayed after the server confirms creation.
* **Backend Logic & API:**
  * `POST /api/v1/patients/ocr` (multipart; document type CNIC/passport) → `{fields, confidence, image_key}`; `POST /api/v1/patients/duplicate-check` `{cnic, phone, dob, name, sex}`; `POST /api/v1/patients` `{…, duplicate_override?: {reason, matched_ids[]}}`; `GET /api/v1/doctors/search?q=`.
  * OCR processing: image processed server-side by the OCR engine; CNIC checksum/format validated (13 digits; first five digits province/district code table optional check); the original image is stored encrypted for 30 days unless retention policy requires keeping it (consent captured), then deleted; extracted fields are stored in the patient record only after user confirmation.
  * Duplicate logic and MRN allocation per 0.7.1; the MRN is allocated in the same transaction as the patient insert. Unique constraints guard races (two receptionists registering the same CNIC simultaneously: the second gets 409 `PATIENT_DUPLICATE_SUSPECTED` with the existing patient).
  * Required fields: name, sex, DOB/age, mobile (verified by OTP or by delivery of the first SMS; flagged `unverified` otherwise), referring doctor (policy: mandatory in sample tenant). Minor (< 18) requires guardian name and phone.
  * Consent: records consent to SMS/WhatsApp communication and data use with timestamp and version of terms.
  * Special flags (fasting, wheelchair, difficult vein) are stored on the patient visit (not permanent) except `difficult vein`, which persists.
* **Data, Permissions & Audit:**
  * Tables: `patient`, `patient_identifier`, `patient_consent`, `ocr_document`; permissions `patient.create`.
  * Audit: creation, OCR corrections, duplicate overrides (reason), consent.
* **Edge Cases & Validation:**
  * Foreign nationals: passport number replaces CNIC; uniqueness on (passport, country).
  * Unconscious/emergency patients can be registered as `Unknown Patient – <timestamp>` and merged later (0.7.1).
  * Name normalization stores both the displayed spelling and a search form.

---

## Page 30: Returning Patient Search & Profile Update (Front Desk Receptionist)

* **Title:** PATIENT RETRIEVAL & LONGITUDINAL RECORD LOOKUP
* **Universal Search Interface:**
  * Search Input: `Search by MR Number, Phone Number, CNIC, or Full Name...`
  * Entered Query: `0300-1234567` `[ Search Database ]`
* **Search Results Matrix:**
  | MR Number | Patient Full Name | Age / Sex | CNIC Number | Registered Phone | City / Area | Total Past Visits | Last Visit Date | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `MR-004521` | Muhammad Ali | 38M | 35201-1239874-5 | 0300-1234567 | Gulberg III, LHR | 4 Visits | 18 Aug 2026 | `[ Select Patient ]` |
  | `MR-001980` | Ali Muhammad | 62M | 35202-9988112-1 | 0300-1234567 | Model Town, LHR | 1 Visit | 12 Jan 2025 | `[ Select Patient ]` |
* **Selected Patient Longitudinal Dossier (`MR-004521`):**
  * Outstanding Balance from Past Visits: `PKR 0.00 (Clear)`
  * Known Allergies / Conditions: `Penicillin Allergy | Diabetic Monitoring`
  * Historical Diagnostic Orders:
    * 18 Aug 2026: Fasting Blood Glucose (118 mg/dL), HbA1c (6.8%)
    * 12 May 2026: Complete Blood Count, Urine Complete
* **Profile Verification & Field Updates:**
  * Verify Address: `House 14, Street 8, Gulberg III, Lahore` `[ Edit Address ]`
  * Update Referring Doctor for Today's Visit: `[ Dr. Asif Khan ▼ ]`
* **Action Buttons:**
  * `[ Proceed Directly to Test Ordering (F3) ]` | `[ View Past Historical Reports ]` | `[ Print Duplicate Card ]`


#### Logic Specification - Page 30 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Universal search auto-detects the query type (phone, CNIC, MRN, name) and shows results as the user types (min 3 characters, debounce 300 ms); keyboard navigation with arrows and `Enter` to select.
  * Results show a fuzzy-match indicator; patients with outstanding dues show a red balance chip; merged records show "Merged into MR-…" and open the target.
  * The dossier panel shows demographics, flags (allergies/conditions), outstanding balance and recent orders; editing demographics happens in a modal with change reason.
  * `Update Referring Doctor for Today's Visit` changes the doctor for the *new order only*, never historical orders.
* **Backend Logic & API:**
  * `GET /api/v1/patients/search?q=&type=` served from the search index with typo-tolerant matching; `GET /api/v1/patients/{id}` ; `PATCH /api/v1/patients/{id}` (If-Match); `GET /api/v1/patients/{id}/orders?limit=`; `GET /api/v1/patients/{id}/balance`.
  * Search ranking: exact MRN/CNIC > exact phone > prefix name > fuzzy name; results limited to the user's permitted branches' registered patients unless tenant-wide search is enabled (patients are tenant-wide by design for longitudinal continuity).
  * PHI protection: search results mask CNIC (`35201-*****74-5`); full CNIC requires `patient.view_identifier`. Every patient open creates a `PHI_VIEWED` audit event (aggregated per session per patient to avoid log flooding).
  * Update rules: demographic changes require reason; DOB/sex changes after results exist trigger a reference-range re-evaluation task for unreleased results and a warning for released ones; phone changes require OTP verification.
  * Balance: sum of `due` on non-voided invoices (Page 12 logic). If balance > credit limit, the UI warns before ordering and may require prepayment.
  * `Print Duplicate Card` prints MRN card with barcode, flagged as duplicate copy.
* **Data, Permissions & Audit:**
  * Reads `patient`, `order`, `invoice`; permissions `patient.read`, `patient.update`.
  * Audit: patient views, demographic edits (before/after), card prints.
* **Edge Cases & Validation:**
  * The two listed rows (same phone, different CNIC and age) illustrate shared numbers: both appear, neither blocks registration.
  * Searching for a deceased-flag patient shows a banner and blocks new orders unless a pathologist/admin override is applied.
  * Patients with `do_not_contact` still show but notification toggles are disabled.

---

## Page 31: Test Ordering, Package Selection & Order Summary (Front Desk Receptionist)

* **Screen Title:** DIAGNOSTIC TEST ORDER ENTRY & PRICING CALCULATOR
* **Patient Context:** `Muhammad Ali (MR-004521)` | Referring Doctor: `Dr. Asif Khan`
* **Fast Test Catalog Search & Picker:**
  * Search Input: `Type test name, panel keyword, or shortcode (e.g. CBC, LFT, Lipid, HbA1c)...`
  * Quick Category Filters: `[ All ]` | `[ Routine Profiles ]` | `[ Cardiac Markers ]` | `[ Hepatitis & Viral ]` | `[ Hormones ]`
* **Selected Diagnostic Items Table:**
  | Test Code | Description / Profile Name | Department | Specimen Required | Standard Price (PKR) | Discount (PKR) | Net Payable (PKR) | Priority | Remove |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `P-CBC` | Complete Blood Count with ESR | Hematology | EDTA Whole Blood | 1,450 | 0 | 1,450 | `[ Routine ▼ ]`| `[ ✕ ]` |
  | `P-LFT` | Liver Function Tests Complete | Biochemistry | Serum (Gold Top) | 2,200 | 0 | 2,200 | `[ Routine ▼ ]`| `[ ✕ ]` |
  | `P-LIP` | Lipid Profile Complete | Biochemistry | Serum (Fasting) | 1,800 | 0 | 1,800 | `[ Routine ▼ ]`| `[ ✕ ]` |
* **Discount & Concession Desk:**
  * Discount Type: `[ Standard 0% ▼ ]` (Options: Senior Citizen 10%, Doctor Referral Concession 10%, Staff Relative 20%, Hardship Zakat 100%)
  * Selected: `Doctor Referral Concession (10% on Gross)` `[ Apply Discount ]`
  * Discount Value: `- PKR 545.00` | Authorized By: `Front Desk Policy Level 1`
* **Order Financial Totals:**
  * Gross Total: `PKR 5,450.00` | Discount Applied: `- PKR 545.00`
  * Tax (GST/PST 0% on Diagnostic Medical Services): `PKR 0.00`
  * **Net Balance Due Today:** `PKR 4,905.00`
* **Clinical Notes & Symptoms Box:**
  * Clinician Note: *"Routine health checkup. Patient reports mild post-prandial fatigue. 12-hour overnight fasting confirmed."*
* **CTAs:**
  * `[ Proceed to Point of Sale & Billing (Enter) ]` | `[ Add More Tests ]` | `[ Cancel Order ]`


#### Logic Specification - Page 31 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Test picker is an incremental search (debounce 200 ms) over code, name, synonyms and keywords; the first match is highlighted and `Enter` adds it. Adding a profile that overlaps with already selected analytes shows a conflict dialog (keep profile only / keep both). Quick category chips filter the list; frequently ordered tests for the doctor appear first.
  * Totals panel recalculates after every change from the server quote (`POST /orders/quote`) so the client never computes prices itself; while the quote is loading, totals show a spinner and the proceed button is disabled.
  * Discount control lists only schemes allowed for the user's tier; selecting one shows the amount, required reason/document (for example senior citizen CNIC proof) and who authorizes. If the amount exceeds the user's tier, the control offers `Request Approval` which pushes a request to the lab admin and keeps the order in draft.
  * Priority per line (`Routine`, `Urgent`, `STAT`) with confirmation for STAT (shows surcharge if configured). Fasting requirement chips appear when any selected test requires fasting, with a prompt to confirm fasting duration.
  * Order summary shows specimen requirements (tube colours and counts) so the receptionist can prepare labels; test-specific instructions (e.g. 12-hour fasting) display inline.
* **Backend Logic & API:**
  * `GET /api/v1/catalog/search?q=&branch=`; `POST /api/v1/orders/quote` `{patient_id, doctor_id, lines[], discount?}` → priced lines, totals, specimen plan; `POST /api/v1/orders` (creates `ORDERED` order + `DRAFT` invoice, with `Idempotency-Key`); `PATCH /api/v1/orders/{id}`; `POST /api/v1/orders/{id}/cancel`.
  * Pricing, profile/analyte conflicts, discounts and totals are per 0.7.2. Sample: 1,450 + 2,200 + 1,800 = 5,450 gross; Doctor Referral Concession 10 % = 545.00; net 4,905.00; tax 0.
  * **Specimen plan:** groups lines by required tube type (merging compatible tests onto one tube, e.g. LFT + Lipid on one gold-top where the catalogue allows), computes minimum volume, and generates barcodes at payment completion. The plan changes if a line is added/removed.
  * Eligibility checks: patient `credit_blocked`, doctor `status=active` (if CPOE), tests enabled at this branch, required clinical information (for example sex-specific tests like PSA for female warns), and age restrictions.
  * Orders from the same patient within the duplicate window trigger the warning (0.7.2).
  * Clinical notes are saved with the order and visible to bench staff and pathologist; ICD-10 codes optional.
  * The order stays editable until the first confirmed payment; after that edits go through `PATCH` with a new invoice version or credit note rules.
* **Data, Permissions & Audit:**
  * Tables: `order`, `order_line`, `invoice (DRAFT)`, `discount_application`, `specimen_plan`; permissions `order.create`, `discount.apply` (tiered).
  * Audit: order creation, discount applied (scheme, amount, approver), line removal after quote, priority upgrades.
* **Edge Cases & Validation:**
  * Price changed since quote → `PRICE_CHANGED`; UI shows the delta and requires reconfirmation.
  * Empty order cannot proceed; removing the last line cancels the draft.
  * Outsourced tests show an extended TAT note and add the courier step.

---

## Page 32: Point of Sale (POS) & Multi-Method Billing Checkout (Front Desk Receptionist)

* **Header:** CASH DESK POINT OF SALE (POS) & PAYMENT CLEARANCE
* **Invoice Reference:** `INV-2026-88122` | Counter: `Desk #1` | Cashier: `Hina Shah`
* **Payable Amount Display:** `PKR 4,905.00`
* **Multi-Method Split Payment Modal:**
  * Payment Classification:
    * `[✓] Cash Drawer:` Amount Paid `[ PKR 2,000.00 ]`
    * `[✓] Mobile Wallet (JazzCash / EasyPaisa):` Amount Paid `[ PKR 2,905.00 ]`
    * `[ ] Credit / Debit Card Terminal:` Amount `[ 0.00 ]`
    * `[ ] Insurance / Corporate Co-Pay:` Amount `[ 0.00 ]`
    * `[ ] Patient Due (Credit Balance):` Balance `[ 0.00 ]`
* **Cash Transaction Calculator:**
  * Cash Tendered: `PKR 2,000.00` | Change to Return: `PKR 0.00`
* **Mobile Wallet Terminal Prompt (JazzCash Merchant QR):**
  * Merchant Transaction ID: `JC-TX-9912048` | Customer Phone: `0300-1234567`
  * Status: `✔ Payment Received & Confirmed by Gateway API (2,905 PKR)`
* **Doctor Referral Linkage Check:**
  * Referring Doctor: `Dr. Asif Khan (DOC-0012)`
  * System Auto-Calculation: Doctor Share (15% Net) = `PKR 735.75` *(Auto-posted to Doctor Ledger upon receipt)*
* **Billing Confirmation Actions:**
  * `[ Complete Payment & Print Tax Invoice (Enter) ]` | `[ Send Digital Receipt via WhatsApp ]` | `[ Void Transaction ]`


#### Logic Specification - Page 32 (Frontend, Backend & Data)

* **Frontend Logic:**
  * The payment form enforces the "Amount tendered + other methods ≥ Net payable" rule; a remaining-balance indicator updates live. Any amount short of net requires choosing `Patient Due`, which appears only if credit is allowed, and then displays a warning with the due amount and the promise-to-pay date field.
  * Cash widget: enter tendered, shows change; denominations quick buttons (500/1000/5000). Overpayment is accepted only for cash and shown as change.
  * Wallet/card: `Send Request` creates an intent; QR/prompt displays with a countdown (120 s); status changes via socket/polling from `Pending` to `Confirmed` or `Expired`. The final button remains disabled until all non-cash tenders are confirmed. If the gateway is slow, `Check Status` re-queries it.
  * Doctor share line is shown only to roles with commission permission (receptionists see only the doctor name and an "accrues on payment" tag, not the amount); in the wireframe the share preview is presented to authorized finance/admin users.
  * Keyboard: `Enter` completes payment; the `Void Transaction` button needs a reason and prompts for supervisor PIN.
* **Backend Logic & API:**
  * `POST /api/v1/invoices/{id}/payments` `{splits[{method, amount, ref?}]}` with `Idempotency-Key`; `POST /api/v1/payments/wallet/intent`; `GET /api/v1/payments/{id}`; webhook `POST /webhooks/payments/{provider}` (HMAC verified); `POST /api/v1/invoices/{id}/void`.
  * Payment rules per 0.7.3. In the sample: cash 2,000.00 + JazzCash 2,905.00 = 4,905.00 = net; due 0. Invoice number `INV-2026-88122` is allocated on completion; barcodes/tokens are generated in the same transaction.
  * Completion transaction (atomic): confirm all payments → allocate invoice number → set invoice `PAID` (or `PARTIALLY_PAID`) → move order lines to `AWAITING_COLLECTION` → create specimen records + barcodes → issue queue token → enqueue notifications and receipt PDF → post `payment.confirmed` event.
  * `payment.confirmed` event triggers commission accrual (0.7.7): doctor rule evaluation and ledger posting happen asynchronously within seconds. Sample: 15 % of 4,905 = 735.75 posted to `DOC-0012`. If the rule is missing/expired, accrual is skipped and an alert is raised to admin.
  * Gateway handling: webhook may arrive before the client polls; both paths converge on the same payment row (idempotent on gateway ref). If the webhook amount differs → `PAYMENT_AMOUNT_MISMATCH`, payment held for finance review.
  * Void: allowed per 0.7.3 (same day, before collection) with approval; creates reversal payments (cash returned from the drawer or gateway refund), cancels order lines and releases specimen records.
* **Data, Permissions & Audit:**
  * Tables: `invoice`, `payment`, `payment_intent`, `drawer_entry`, `commission_accrual`; permissions `payment.receive`, `invoice.void` (request vs approve).
  * Audit: payment completion, tender splits, voids with reason, gateway mismatches.
* **Edge Cases & Validation:**
  * Double-click or retry returns the original completion result via idempotency key.
  * Browser/tab closed during wallet wait: pending intent expires after 120 s; the invoice stays `DRAFT` and can be resumed from the order list.
  * Split with negative or zero amounts is rejected; maximum 4 tenders per invoice.

---

## Page 33: Receipt, Thermal Invoice & Collection Token View (Front Desk Receptionist)

* **Title:** TRANSACTION RECEIPT & PHLEBOTOMY QUEUE TOKEN DISPATCH
* **Thermal Receipt Output Preview (80mm Roll):**
  ```text
  ======================================================
                 MEDLAB CLINICAL DIAGNOSTICS
           Jail Road Main Processing Hub, Lahore
               Tel: 042-111-633522 / 0300-1234567
          PHC License: PHC-LAB-0012 | NTN: 4120984-2
  ======================================================
  RECEIPT / INVOICE: INV-2026-88122
  DATE: 05-Nov-2026 11:22 AM       CASHIER: Hina Shah
  PATIENT MRN: MR-004521           GENDER / AGE: 38Y / M
  PATIENT NAME: Muhammad Ali       PHONE: 0300-1234567
  REF DOCTOR: Dr. Asif Khan (Khan Clinic)
  ------------------------------------------------------
  SR. TEST / PROFILE DESCRIPTION           PRICE (PKR)
  1.  Complete Blood Count with ESR           1,450.00
  2.  Liver Function Tests (LFT) Complete     2,200.00
  3.  Lipid Profile Complete                  1,800.00
  ------------------------------------------------------
  GROSS TOTAL:                                5,450.00
  DISCOUNT (Doctor Concession 10%):            -545.00
  NET AMOUNT BILLED:                          4,905.00
  AMOUNT PAID (Cash: 2000, JazzCash: 2905):   4,905.00
  BALANCE DUES:                                   0.00
  ------------------------------------------------------
  REPORT DISPATCH SCHEDULE:
  Expected Online Report Time: Today 03:00 PM
  Track / Download Report: https://reports.medlab.pk
  Report Passcode: 4521-99
  ======================================================
                TOKEN NUMBER: P-042
  PLEASE PROCEED TO SAMPLING CHAIR 2 (ROOM 1)
  ======================================================
  ```
* **Automated Digital Dispatch Triggers:**
  * WhatsApp Message Dispatched: `✔ Sent to 0300-1234567 with PDF Receipt & Token Link`
  * Tube Barcode Labels Printed: `3 Labels Printed at Counter Thermal Printer`
* **Counter Action CTAs:**
  * `[ Hand Token & Labels to Patient ]` | `[ Reprint Receipt ]` | `[ Next Customer (Spacebar) ]`


#### Logic Specification - Page 33 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Receipt preview mirrors the 80 mm template; `Reprint` marks "DUPLICATE COPY" and increments the reprint counter (visible to admin). `Next Customer (Spacebar)` closes the screen and returns to Page 28.
  * Digital dispatch status shows per channel (WhatsApp/SMS/email) with retry button when failed; patient's consent is checked first and unavailable channels are disabled.
  * Label printing status is displayed per tube; `Reprint label` requires a reason and creates a print event. A "token card" preview shows the sampling chair assignment suggested by the phlebotomy desk (Page 34).
* **Backend Logic & API:**
  * `GET /api/v1/invoices/{id}/receipt` (JSON + ESC/POS payload); `GET /api/v1/invoices/{id}/receipt.pdf`; `POST /api/v1/invoices/{id}/dispatch` `{channels[]}`; `POST /api/v1/labels/print`.
  * **Expected report time** is computed by the server: for each line, `ETA = payment/collection time + test TAT` considering department working hours and courier schedules; the receipt shows the latest ETA across lines (sample: 03:00 PM).
  * **Report passcode:** short numeric code `MRN last 4 + '-' + 2 random digits` to access the online report together with the MRN or phone; limited to 5 attempts/hour; passcode is stored hashed. (The public authenticity code on Page 60 is separate.)
  * Token: assigned from the phlebotomy queue (`P-` prefix); the chair suggestion is made by least waiting time and gender-preference if flagged. Fasting-STAT and elderly tokens get priority prefix.
  * Receipt content is generated from immutable invoice data; reprints regenerate identical content with a "DUPLICATE" marker. Business info (NTN, license) is read from branch configuration.
  * WhatsApp dispatch uses an approved template with a signed short link (7-day expiry); PDF includes receipt details only (no results).
* **Data, Permissions & Audit:**
  * Tables: `invoice`, `print_event`, `notification`, `queue_token`; permission `receipt.print`.
  * Audit: reprints with counts; dispatch failures.
* **Edge Cases & Validation:**
  * Thermal printer offline: receipt can be emailed/WhatsApped or printed later; the system retries on reconnect.
  * Labels printed count must equal the specimen plan tubes (3 in the sample); mismatch blocks `Hand Token & Labels`.
  * Patients without a mobile number get only printed copies.

---

## Page 34: Sample Collection Room Coordination Desk (Front Desk / Phlebotomy)

* **Header:** IN-LAB PHLEBOTOMY QUEUE & COLLECTION WORKSTATION STATUS
* **Real-Time Sampling Queue:**
  * Waiting in Reception Waiting Hall: 8 Patients
  * Average Phlebotomy Wait Time: 4.5 Minutes
* **Phlebotomy Station Live Monitor:**
  | Chair / Room ID | Assigned Phlebotomist | Current Status | Current Patient In-Chair | Token Number | Tests to Draw | Elapsed Time | Next Patient Called |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Sampling Room 1 (Chair 1)** | Tariq Mehmood (Phleb) | `● Occupied (Drawing)`| Fatima Nawaz | `Token P-041` | CBC, ESR (Lavender)| 3 Mins | Token P-043 |
  | **Sampling Room 1 (Chair 2)** | Kamran Baig (Phleb) | `● Ready / Calling` | Muhammad Ali | `Token P-042` | CBC, LFT, Lipid | 0 Mins | Token P-044 |
  | **Sampling Room 2 (Pediatric)**| Saima Bano (Specialist)| `● Occupied (Drawing)`| Baby of Zainab | `Token P-039` | Neonatal Bilirubin | 8 Mins | Token P-045 |
  | **Sampling Room 3 (Home Dispatch)**| Imran Munir (Rider) | `● Out on Home Draw` | Home Visit #12 | `Area: DHA 5` | Lipid, HbA1c | — | Due back 12:45 |
* **Patient Identity Verification Protocol (Bedside Double-Check):**
  * Step 1: Phlebotomist scans Patient Token barcode `P-042`.
  * Step 2: System prompts verbal identity confirmation: *"Please state your full name and date of birth."*
  * Step 3: Barcode labels attached to tubes and scanned: `BC-99214-01`, `BC-99214-02`, `BC-99214-03`.
  * Step 4: Status updated to `Collected & Dispatched to Accessioning Bench`.
* **Action Buttons:**
  * `[ Call Next Patient to Chair 2 ]` | `[ Mark Patient as No-Show / Call Again ]` | `[ Alert Lab of STAT Delivery ]`


#### Logic Specification - Page 34 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Board shows chairs/rooms with status chips (`Ready`, `Occupied`, `Out`, `Break`). Phlebotomists update status from their own device; the front desk can override with reason. Drag a waiting token to a chair to assign.
  * Calling the next patient: `Call Next` picks the highest-priority token compatible with the chair/room capability (pediatric room accepts only pediatric tokens); plays chime and updates the waiting-hall display (token + chair only).
  * Bedside identity protocol UI runs on the phlebotomist tablet: scan token → patient card appears (name partially masked, age/sex) → required verbal confirmation checkboxes → scan each tube barcode → confirm collected. If a scanned tube's order does not belong to the token, a red stop screen appears.
  * No-show: after 3 recalls or 10 minutes the system prompts `Mark No-Show`; undo available for 10 minutes.
* **Backend Logic & API:**
  * `GET /api/v1/phlebotomy/board?branch=`; `POST /api/v1/phlebotomy/chairs/{id}/status`; `POST /api/v1/queue/tokens/{id}/assign`; `POST /api/v1/specimens/collect` `{token, tubes[{barcode, volume?, site?}], verified_name, verified_dob}`; `POST /api/v1/queue/tokens/{id}/no-show`; `POST /api/v1/phlebotomy/alert-lab` (STAT delivery).
  * **Collection transaction:** validates the token's order is `AWAITING_COLLECTION`, every scanned barcode belongs to that order and not already collected, then writes `specimen_event COLLECTED` (collector, time), updates order line status, and announces the batch to accessioning (`IN_TRANSIT` with `internal` route). The lab TAT clock starts here (0.7.13).
  * Identity protocol: system requires both verbal confirmations; for unconscious/inpatient samples requires wristband scan; protocol failures block collection.
  * Queue metrics: average wait = mean(called_at − issued_at) over the last 60 minutes, drives the "Average Phlebotomy Wait Time". Chair utilization and idle time are tracked for staffing decisions.
  * STAT alerts notify accessioning bench with the barcode IDs and send a socket event to the target department.
  * Home visit rows (rider "out on home draw") are derived from the dispatch service (Page 53).
* **Data, Permissions & Audit:**
  * Tables: `queue_token`, `phlebotomy_chair`, `specimen_event`, `identity_check`; permissions `specimen.collect`, `queue.manage`.
  * Audit: collection, identity checks (what was asserted), no-shows with reason.
* **Edge Cases & Validation:**
  * Difficult draw: the phlebotomist can pause, call a senior colleague, and record attempts (max 2 per phlebotomist, 3rd attempt requires another staff).
  * Token reassigned across chairs keeps its original position and wait time.
  * Pediatric collection requires guardian name confirmation.

---

## Page 35: Report Delivery & Physical Pickup Desk (Front Desk Receptionist)

* **Screen Title:** REPORT PICKUP VERIFICATION, PRINTING & DELIVERY CONFIRMATION
* **Search Ready Reports:**
  * Input: `Search by Patient Name, MRN, Token, or Delivery Receipt Passcode...`
  * Queried Patient: `Fatima Nawaz (MR-004522)`
* **Patient Report Status Dossier:**
  * Order Date: `05 Nov 08:30 PKT` | Referring Doctor: `Dr. Sara Malik`
  * Order Summary: `Complete Blood Count + ESR`
  * Verification Status: `✔ Fully Verified & Digitally Signed by Dr. Shireen Akram (10:14 PKT)`
  * Outstanding Financial Balance: `PKR 0.00 (Fully Paid - Invoice #INV-88123)`
* **Report Delivery Options:**
  * `[ (●) Print Official Hardcopy Envelope ]` (Embossed Certificate Paper with QR verification stamp)
  * `[ ( ) Resend PDF via WhatsApp ]` (Sends encrypted PDF to 0321-9988112)
  * `[ ( ) Send Secure Email Link ]` (To f.nawaz82@yahoo.com)
* **Delivery Confirmation Form:**
  * Delivered To: `(●) Self (Patient)` | `( ) Authorized Family Member`
  * Recipient Identity: `CNIC shown / Verbal confirmation of DOB`
  * Physical Signature: `[ Digital Signature Pad Capture on Counter Screen ]`
* **Action CTAs:**
  * `[ Print Official Report (F5) ]` | `[ Log Delivery Complete ]` | `[ View Digital PDF on Screen ]`


#### Logic Specification - Page 35 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Search accepts name, MRN, token, or passcode; results list only reports in `RELEASED` state. Ready reports show a green chip; reports on `HELD_FOR_PAYMENT` show a red lock with outstanding amount and a button to Page 36.
  * Delivery options map to server actions; selecting printing opens a preview with the QR seal and prints on certificate paper; `Print` is disabled if the hold is active. A family-member pickup requires entering the person's name, relationship and ID, and uploading/scanning the authorization (with patient consent flag).
  * Signature pad captures a vector signature; the delivery confirmation form cannot be saved without a recipient type and identity method (CNIC checked / DOB confirmed).
* **Backend Logic & API:**
  * `GET /api/v1/reports?status=RELEASED&q=`; `POST /api/v1/reports/{id}/deliveries` `{method: PRINT|WHATSAPP|EMAIL, recipient_type, recipient_name?, id_method, signature_key?}`; `GET /api/v1/reports/{id}/pdf` (watermarked "DUPLICATE" on reprint).
  * **Delivery policy:** only the latest `RELEASED` version is deliverable; `HELD_FOR_PAYMENT` (0.7.3) blocks patient channels but never blocks clinical safety communications (critical results). For minors, the guardian is the default recipient.
  * Delivery log: each event stores user, time, method, recipient identity evidence, IP/device; print count increments; the first physical delivery marks the report `DELIVERED` (for pickup tracking).
  * Encrypted PDF over WhatsApp/email: password is the patient's DOB (`DDMMYYYY`) or the configured scheme; links are signed and expire (0.7.10).
  * Amended report delivery: when a report version is amended after delivery, the system notifies the patient and doctor and marks the previous version as superseded in the portal.
* **Data, Permissions & Audit:**
  * Tables: `report`, `report_delivery`, `print_event`; permission `report.deliver`.
  * Audit: each delivery, print, override of holds.
* **Edge Cases & Validation:**
  * Reports not yet `RELEASED` return a friendly "In progress, expected at hh:mm" using the order ETA.
  * Wrong recipient flagged afterwards creates an incident (privacy breach workflow).
  * The phone/email used for digital delivery must match the patient's verified contact; changes require OTP.

---

## Page 36: Front Desk Patient Dues Collection Terminal (Front Desk Receptionist)

* **Title:** FRONT DESK OUTSTANDING DUES RECOVERY & CLEARANCE
* **Search Patient Dues:**
  * Input: `Search MRN or Phone with Pending Balance...`
  * Selected Patient: `Tariq Mehmood (MR-004120)` | Phone: `0300-4129841`
* **Account Balance Snapshot:**
  * Total Accumulated Charges: `PKR 6,500.00`
  * Past Payments Received: `PKR 2,000.00 (On 18 Oct 2026)`
  * **Current Outstanding Due:** `PKR 4,500.00`
* **Associated Diagnostic Order:**
  * Invoice: `INV-2026-09142` | Test: `Biopsy Histopathology & Special Stains`
  * Report Status: `Completed & Ready - HELD FOR PAYMENT CLEARANCE`
* **Payment Recovery Input:**
  * Amount Being Paid Today: `[ PKR 4,500.00 ]` (Full Settlement)
  * Payment Method: `[ (●) Cash ]` `[ ( ) Card POS ]` `[ ( ) Mobile Wallet ]`
  * Cash Tendered: `PKR 5,000.00` | Return Change: `PKR 500.00`
* **Automatic System Unlocking:**
  * "Notice: Once payment of PKR 4,500 is confirmed, digital report lock on Biopsy Histopathology report will automatically release for online and counter printing."
* **Action Buttons:**
  * `[ Confirm Payment & Release Report (Enter) ]` | `[ Print Payment Clearance Receipt ]` | `[ Cancel ]`


#### Logic Specification - Page 36 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Patient lookup restricted to accounts with due > 0; selecting a patient loads invoices; a multi-invoice list lets the user choose which invoices to pay; default is oldest first.
  * Payment inputs enforce `amount ≤ due`; cash tendered shows change; non-cash methods follow Page 32 behaviours. The "report lock will release" notice only displays if payment brings the invoice due to 0, otherwise shows "Partial payment: report remains on hold".
  * Confirm button requires drawer session to be open and shows a receipt preview.
* **Backend Logic & API:**
  * `GET /api/v1/receivables?patient=`; `POST /api/v1/receivables/payments` `{allocations[{invoice_id, amount}], splits[]}` (Idempotency-Key).
  * Application rules: allocation total must equal sum of splits (minus change for cash); each invoice is updated atomically; invoices cannot be overpaid; payment on invoices older than the closed business day posts to the current drawer session with reference to the original invoice date.
  * Hold release: after the transaction commits, if the invoice's `due == 0` the system emits `payment.dues_cleared` and the report service clears `HELD_FOR_PAYMENT`, notifying the patient (WhatsApp) and updating doctor portal. In the sample, paying PKR 4,500 clears the Biopsy report hold.
  * Commission: accrual for the collected portion (0.7.7) with the original invoice rule version; the ledger line references the original accrual.
  * Receipt: "Payment Clearance Receipt" with invoice references, previous balance, amount paid, balance after.
* **Data, Permissions & Audit:**
  * Tables: `invoice`, `payment`, `drawer_entry`, `commission_accrual`; permission `dues.collect`.
  * Audit: payment, allocations, hold release.
* **Edge Cases & Validation:**
  * The cash drawer expected total (Page 37) includes dues receipts; they are reported as a separate line ("Dues Collected").
  * Negative balances or credits are not supported; excess payment is refused.
  * If the wallet/card payment is pending, release is deferred until confirmation.

---

## Page 37: End-of-Day Cash Summary & Shift Balancing (Front Desk Receptionist)

* **Header:** CASHIER SHIFT CLOSING, DRAWER RECONCILIATION & SAFE TRANSFER
* **Cashier Metadata:**
  * Staff: `Hina Shah (Counter #1)` | Facility: `Lahore Main Hub` | Shift: `Morning Shift`
  * Shift Timings: `07:00 - 15:00 PKT` | Closing Time: `14:55 PKT`
* **System-Calculated Transaction Totals:**
  | Payment Channel | Number of Transactions | Expected Amount (PKR) |
  | :--- | :--- | :--- |
  | **Cash Desk Transactions** | 82 Transactions | 280,000.00 |
  | **Credit / Debit Cards (POS Machine)** | 41 Transactions | 190,000.00 |
  | **Mobile Wallets (JazzCash / EasyPaisa QR)**| 28 Transactions | 95,400.00 |
  | **Dues Collected Today** | 4 Transactions | 18,500.00 |
  | **Patient Refunds Disbursed (Cash)** | 1 Transaction | -1,800.00 |
  | **Total Net Cash Expected in Drawer** | — | **PKR 296,700.00** |
* **Physical Cash Count Form (Denomination Breakdown):**
  * PKR 5,000 x `40` Notes = `PKR 200,000.00`
  * PKR 1,000 x `85` Notes = `PKR 85,000.00`
  * PKR 500 x `20` Notes = `PKR 10,000.00`
  * PKR 100 x `17` Notes = `PKR 1,700.00`
  * **Total Physical Cash Counted:** `PKR 296,700.00`
  * **Discrepancy / Variance:** `PKR 0.00 (Balanced / Zero Error)`
* **Cash Handover Formalities:**
  * Cash Enclosed in Tamper-Proof Seal Bag: `BAG-LHR-8821`
  * Handed Over to Shift Supervisor: `Asim Rauf (Admin ID: ADM-012)`
* **CTAs:**
  * `[ Finalize & Lock Cash Drawer ]` | `[ Print Cash Balancing Sheet ]` | `[ Clock Out Shift ]`


#### Logic Specification - Page 37 (Frontend, Backend & Data)

* **Frontend Logic:**
  * The expected totals table is read-only and server-calculated. The user enters the denomination counts; subtotals and total update live; the variance line turns red if non-zero and reveals a reason field.
  * Seal bag number: scan or type; format validated (`BAG-<branch>-<n>`) and uniqueness is checked. The handover section requires the supervisor to be selected from the on-duty roster; they must authenticate (PIN/MFA) to accept the bag.
  * `Finalize & Lock Cash Drawer` summarises a final confirmation; after finalization all values are locked and print is enabled. `Clock Out Shift` becomes available after finalization.
* **Backend Logic & API:**
  * `GET /api/v1/drawer-sessions/{id}/expected`; `POST /api/v1/drawer-sessions/{id}/count` `{denominations, notes}`; `POST /api/v1/drawer-sessions/{id}/finalize` `{bag_no, supervisor_id, supervisor_auth}`.
  * **Expected cash** = opening float + cash receipts + cash dues − cash refunds − petty cash (0.7.3). In the sample: 280,000 + 18,500 − 1,800 = **296,700**; cards (190,000) and wallets (95,400) are reconciled against POS/gateway settlement reports, not counted in the drawer.
  * Denomination validation: only PKR 10, 20, 50, 100, 500, 1,000, 5,000 notes (and coins as a lump); arithmetic recomputed server-side. Variance rules per Page 11.
  * Finalization writes `drawer_session.status=CLOSED`, produces the cash balancing sheet, creates a deposit task, locks payments for the session and informs the branch admin (Page 11). Post-close corrections require an adjustment entry authorized by the admin.
  * Reconciliation with POS machine batch closing: card total must match the terminal's batch report; mismatch creates a `pos_variance` task.
  * Clock-out triggers the cashier's shift end event; the next cashier opens a new session with an opening float (usually zero or fixed).
* **Data, Permissions & Audit:**
  * Tables: `drawer_session`, `cash_count`, `deposit`, `pos_batch`; permission `drawer.close`.
  * Audit: counts, variance, supervisor acceptance, finalization.
* **Edge Cases & Validation:**
  * Re-counting before finalization is allowed; each count is retained.
  * Large variance (> PKR 1,000) blocks clock-out until the admin reviews.
  * Closing without a supervisor on the roster requires Lab Admin remote approval.

---

## Page 38: Referring Doctor Overview Dashboard (Doctor Portal)

* **Screen Title:** DOCTOR CLINICAL REQUISITION, RESULT VAULT & COMMISSION PORTAL
* **Clinician Header:**
  * Welcome: `Dr. Asif Khan, MBBS, FCPS (Consultant Physician)`
  * Affiliation: `Khan Clinic & Maternity Hospital, Lahore` | PMDC: `45812-S`
* **Clinical & Operational Glance Counters:**
  * **Patients Referred This Month:** 48 Patients `(+8 vs last month)`
  * **Diagnostic Reports Completed Today:** 12 Reports Ready
  * **Critical Value Alerts:** 0 Unread `(1 Acknowledged Today)`
  * **Accrued Referral Revenue Share (MTD):** PKR 22,200 `(Pending Settlement: PKR 12,200)`
* **Recent Referred Patient Activity Feed:**
  | Date / Time | Patient Name | MR Number | Ordered Tests | Current Status | Critical Flag | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 05 Nov 11:22 | Muhammad Ali | `MR-004521` | CBC, LFT, Lipid Profile | `In Laboratory Process` | `None` | `[ Track Progress ]` |
  | 05 Nov 08:15 | Farooq Azam | `MR-004525` | STAT Troponin-I + CBC | `Verified & Ready` | `🔴 High Troponin`| `[ View Report PDF ]` |
  | 04 Nov 16:40 | Tahira Bibi | `MR-004480` | HbA1c, Renal Profile | `Delivered` | `None` | `[ View Report PDF ]` |
  | 04 Nov 10:10 | Kamran Butt | `MR-004450` | Dengue NS1 & CBC | `Delivered` | `Low Platelets` | `[ View Report PDF ]` |
* **Fast Navigation Buttons:**
  * `[ + Order Tests for New Patient (CPOE) ]` | `[ View All Referred Patients (48) ]`
  * `[ Download Monthly Commission Statement ]` | `[ Contact Lab Pathologist ]`


#### Logic Specification - Page 38 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Counters link to filtered lists (referred patients, ready reports, critical alerts, commission). The activity feed updates in real time using the doctor's user room, showing status transitions (`Registered` → `In Laboratory Process` → `Verified & Ready` → `Delivered`).
  * Critical flags display a red badge; opening them shows the acknowledgement trail (who was notified, when, read-back). Unread critical alerts demand acknowledgement in-portal (`I acknowledge`) with timestamp, but never replace the phone call.
  * `Download Monthly Commission Statement` appears only if the doctor has an active commission rule; otherwise hidden.
* **Backend Logic & API:**
  * `GET /api/v1/doctor/dashboard`; `GET /api/v1/doctor/referrals?cursor=`; `POST /api/v1/doctor/critical-alerts/{id}/ack`.
  * Data scoping: all queries filter by `order.referring_doctor_id = current doctor` (relationship scope, 0.3.2); patients not referred by this doctor are never returned, even by direct ID (returns 404).
  * Status mapping for doctors: `Registered/Awaiting sample`, `In Laboratory Process`, `Pending verification`, `Verified & Ready`, `Delivered`; internal sub-states (QC hold, rerun) are not exposed.
  * Result visibility: result values are visible to the doctor only after `RELEASED`. Reports held for payment remain visible to the doctor if the tenant policy allows (0.7.3).
  * Monetary figures: MTD accrued commission and pending settlement from the commission ledger (Page 13); numbers match Page 41.
  * Notifications: report-ready WhatsApp/push per preferences (Page 43), critical call attempts are logged and visible.
* **Data, Permissions & Audit:**
  * Reads `order`, `report`, `commission_accrual`, `critical_alert`; permissions `doctor.portal` + `report.read` (own referrals), `commission.ledger.read` (own).
  * Audit: report views and downloads (PHI access log), critical acknowledgements.
* **Edge Cases & Validation:**
  * A doctor who is also a patient sees own results in the patient portal, not through referrals (separate identity link).
  * If the doctor's PMDC/registration expires, ordering is disabled and a banner explains the renewal.
  * Deactivated doctors lose access immediately; historical reports remain accessible to patients.

---

## Page 39: Electronic Order Entry / CPOE (Doctor Portal)

* **Header:** COMPUTERIZED PHYSICIAN ORDER ENTRY (CPOE) & DIGITAL REFERRAL SLIP
* **Patient Lookup & Fast Registration:**
  * Search by Mobile / CNIC: `[ 0300-9876543 ]` `[ Search / New Patient ]`
  * Patient Name: `[ Saima Tariq ]` | Age: `[ 34 ] Years` | Gender: `( ) Male (●) Female`
* **Diagnostic Test Selection Desk:**
  * Search Test Catalog: `Type test name... (e.g. Thyroid, CBC, Vitamin D)`
  * Clinician's Frequent Favorites:
    * `[✓] Complete Blood Count (CBC)`
    * `[✓] Serum Thyroid Stimulating Hormone (TSH Ultrasensitive)`
    * `[✓] 25-Hydroxy Vitamin D Total`
    * `[ ] Serum Ferritin & Iron Studies`
* **Clinical Indication & Diagnosis Code (ICD-10):**
  * ICD-10 Code: `E03.9 (Hypothyroidism, unspecified)` | `R53.83 (Other fatigue)`
  * Special Instructions for Lab: *"Patient has history of subclinical hypothyroidism on Thyroxine 50mcg. Please draw fasting blood in morning."*
* **Priority & Collection Preference:**
  * Urgency: `(●) Routine ( ) STAT Urgent`
  * Sampling Location: `(●) Patient will visit MedLab Main Hub ( ) Request Home Sample Collection`
* **Order Generation Action:**
  * `[ Transmit Digital Order to MedLab Worklist (Enter) ]` | `[ Print Requisition for Patient ]`


#### Logic Specification - Page 39 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Patient search by mobile/CNIC; results show existing patients or `Create New Patient` inline with minimum fields (name, sex, age/DOB, mobile). Duplicate prevention prompts appear exactly as on Page 29 (soft/hard).
  * Test picker has Favorites, order sets, and search; adding a profile shows its included analytes. Contraindication hints (for example fasting required, medication interference) appear inline.
  * ICD-10 field is a typeahead on a local code table; free-text instructions are limited to 500 characters and scanned for PHI of other patients.
  * Urgency STAT requires a reason and shows lab-confirmation expectations; Home Sample Collection reveals address and slot selection.
  * Submit shows a confirmation with order number, instructions for the patient, and the printable requisition (with QR to pre-fill the front-desk lookup).
* **Backend Logic & API:**
  * `POST /api/v1/doctor/orders` `{patient|new_patient, lines[], icd10[], notes, priority, collection:{type, address?, slot?}}` with `Idempotency-Key`; `GET /api/v1/doctor/favorites`; `PUT /api/v1/doctor/favorites`.
  * CPOE order creates an `order` with `source=CPOE`, status `AWAITING_PAYMENT_OR_ARRIVAL`; no invoice is final until the front desk or patient completes payment; price quote returned for information (patient price list). The order is visible on the front-desk "Expected patients" list and appears in the patient's portal.
  * Validation: doctor must be `active` with valid PMDC; maximum 30 lines per order; fasting/age/sex checks; sex-specific tests; duplicate order detection within 24 h; no STAT for tests not marked STAT-capable.
  * New patient creation via CPOE creates `patient` with `registered_via=DOCTOR`, mobile unverified until OTP at first visit.
  * Home collection request creates a `home_visit` in `REQUESTED` and goes through Page 45 logic (slot availability, geo-coverage check).
  * Order expiry: unpaid CPOE orders expire after 14 days (configurable) and notify the doctor.
* **Data, Permissions & Audit:**
  * Tables: `order`, `order_line`, `patient`, `home_visit`, `doctor_favorite`; permission `order.create` (DR via CPOE).
  * Audit: order creation by doctor, STAT justification.
* **Edge Cases & Validation:**
  * Doctor ordering for a patient already linked to another referring doctor is allowed; the order carries its own referral link (commission follows the order).
  * Mobile numbers are normalized; an invalid number blocks submit.
  * Offline: CPOE does not work offline (needs validation); a clear message is shown.

---

## Page 40: Doctor Patient Result Roster & Cumulative View (Doctor Portal)

* **Title:** REFERRED PATIENT RESULTS ARCHIVE & MULTI-PATIENT ROSTER
* **Search & Filter Controls:**
  * Date Filter: `[ Past 30 Days (05 Oct - 05 Nov 2026) ▼ ]`
  * Status: `[ All (48 Patients) ▼ ]` | Search: `Filter by Patient Name, MRN, or Diagnosis...`
* **Referred Patients Diagnostic Table:**
  | Order Date | Patient Name | MRN | Tests Ordered | Result Status | Verifying Pathologist | Diagnostic Summary / Key Findings | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 05 Nov | Farooq Azam | `MR-004525` | Troponin-I, CK-MB | `Verified` | Dr. Shireen Akram | **Troponin 4.82 ng/mL (Acute Infarct Pattern)** | `[ Download PDF ]` `[ Cumulative ]` |
  | 04 Nov | Tahira Bibi | `MR-004480` | HbA1c, Creatinine | `Verified` | Dr. Shireen Akram | HbA1c 8.4% (Suboptimal), Creat 1.1 mg/dL | `[ Download PDF ]` `[ Cumulative ]` |
  | 03 Nov | Kamran Butt | `MR-004450` | Dengue NS1, CBC | `Verified` | Dr. Shireen Akram | Dengue NS1 Positive, Platelets 85,000 | `[ Download PDF ]` `[ Cumulative ]` |
  | 01 Nov | Zubair Qasim | `MR-004412` | Lipid Profile | `Verified` | Dr. Shireen Akram | Total Chol 248 mg/dL, LDL 162 mg/dL | `[ Download PDF ]` `[ Cumulative ]` |
* **Cumulative Longitudinal Panel (Patient: Tahira Bibi - `MR-004480`):**
  * Historical HbA1c Tracking (Comparing 4 Tests over 18 Months):
    * 04 Nov 2026: `8.4%` (Current)
    * 12 Jul 2026: `7.8%`
    * 10 Feb 2026: `7.2%`
    * 14 Aug 2025: `6.9%`
  * Automated Trend Flag: `▲ Upward Glycemic Drift (+1.5% over 14 months)`.
* **Action CTAs:**
  * `[ Batch Download Selected Reports (ZIP) ]` | `[ Print Cumulative Flowsheet ]` | `[ Send Patient SMS Reminder ]`


#### Logic Specification - Page 40 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Table with server-side filters (date range, status, free text) and sorting; "Key findings" are system-generated summaries from flagged results (no free-text editing). Row click expands to show result summary and cumulative chart.
  * Cumulative panel: line chart per analyte with reference band; points tooltip show date, value, flag; trend arrow computed server-side; the doctor can switch analytes.
  * Batch download selects up to 50 reports; the UI shows progress and warns if some are not yet released.
  * `Send Patient SMS Reminder` opens a template picker (follow-up test due) and sends through the lab's `notify` service with the doctor's name; the patient's opt-out is honored.
* **Backend Logic & API:**
  * `GET /api/v1/doctor/results?from=&to=&status=&q=&cursor=`; `GET /api/v1/doctor/patients/{id}/cumulative?analytes=`; `POST /api/v1/doctor/reports/batch-download` (job → ZIP) ; `POST /api/v1/doctor/patients/{id}/reminders`.
  * Relationship scope applies; cumulative data returns only results from orders referred by this doctor **plus** results the patient consented to share (`patient_share_grant`), otherwise only own-referral results.
  * "Key findings" generator: selects up to 3 most significant flagged analytes (critical > abnormal by deviation), formatted with unit and flag; pending items shown as "Awaiting".
  * **Trend flag logic:** linear regression slope over the last `n ≥ 3` values in a configurable window; flag `Upward/Downward drift` when |slope| × time exceeds the analyte's clinical delta threshold (for HbA1c, > 0.5 % per year). The sample shows 6.9 → 8.4 as `+1.5 % over 14 months`.
  * Batch ZIP: only `RELEASED` reports; includes a manifest with hashes; link expires in 24 h.
  * Reminder rate-limits: 1 reminder per patient per 7 days per doctor.
* **Data, Permissions & Audit:**
  * Reads `report`, `result`, `patient_share_grant`; permissions `report.read` (own referrals).
  * Audit: PHI access per patient view and per download, reminder sends.
* **Edge Cases & Validation:**
  * Units changing over time (mmol/mol vs %) are normalized for charts with a conversion note.
  * Amended results show the amended value with an "Amended" badge and link to the history.
  * Very long histories are downsampled in chart rendering but tables remain exact.

---

## Page 41: Doctor Commission Ledger & Payout Statements (Doctor Portal)

* **Header:** CLINICIAN REFERRAL REVENUE SHARE & HISTORICAL PAYOUT STATEMENTS
* **Partner Agreement Terms (Read-Only):**
  * Active Model: `Standard Medical Partner - Percentage Share (15.0% Net Collected)`
  * Registered IBAN: `Habib Bank Limited (HBL) - PK36HABB00012345678901`
* **Account Balance Card:**
  * Accrued Commission (MTD November): `PKR 22,200.00`
  * Paid Out via Bank Transfer: `PKR 10,000.00 (On 15 Oct 2026)`
  * **Current Unsettled Balance:** `PKR 12,200.00`
* **Referral Transaction Statement Table (November 2026):**
  | Date / Time | Patient Name | MR Number | Ordered Tests | Total Bill (PKR) | Applied Share % | Commission Accrued (PKR) | Payment Status |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 05 Nov 11:22 | Muhammad Ali | `MR-004521` | CBC, LFT, Lipid Profile | 4,905.00 | 15.0% | 735.75 | `Accrued / Unsettled` |
  | 05 Nov 08:15 | Farooq Azam | `MR-004525` | STAT Troponin-I, CBC | 4,450.00 | 15.0% | 667.50 | `Accrued / Unsettled` |
  | 04 Nov 16:40 | Tahira Bibi | `MR-004480` | HbA1c, Renal Profile | 3,200.00 | 15.0% | 480.00 | `Accrued / Unsettled` |
  | 03 Nov 10:15 | Kamran Butt | `MR-004450` | Dengue Serology | 2,100.00 | 15.0% | 315.00 | `Accrued / Unsettled` |
* **Historical Payout Disbursements:**
  * 15 Oct 2026: `PKR 10,000.00` via HBL IBFT Ref #HBL-992144 `[ Download Voucher ]`
  * 01 Oct 2026: `PKR 18,400.00` via HBL IBFT Ref #HBL-881200 `[ Download Voucher ]`
* **Actions:**
  * `[ Download Monthly PDF Statement ]` | `[ Dispute / Query Transaction ]` | `[ Update Bank Details ]`


#### Logic Specification - Page 41 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Read-only view of the agreement terms. Balance cards are formatted from server values. The statement table lists the latest transactions with pagination ("Showing latest 4 of 48 referral transactions this month"); each row has a `Query` button that opens the dispute form.
  * Dispute form: select line(s), reason (Wrong rate, Excluded test, Missing invoice, Other), message and optional attachment. The form shows the rule applied to that line (rule ID, rate, exclusions) so the doctor sees the explanation first.
  * Bank detail update: requires OTP + document upload (cancelled cheque/IBAN letter); the change goes to `PENDING_VERIFICATION` and is not usable for settlement until verified by finance (and name-match passes).
* **Backend Logic & API:**
  * `GET /api/v1/doctor/commission/summary`; `GET /api/v1/doctor/commission/lines?month=&cursor=`; `GET /api/v1/doctor/commission/statements`; `GET /api/v1/doctor/commission/vouchers/{id}.pdf`; `POST /api/v1/doctor/commission/disputes`; `PUT /api/v1/doctor/bank-account` (step-up).
  * Doctors see only their own lines; patient names are limited to name + MRN already known to the doctor (the referral). Detailed prices of tests that are excluded by rule are still shown (transparency) with the exclusion marked.
  * Values come from the same ledger as Page 13 (single source of truth); balances: Accrued = Σ lines, Paid = Σ settled items, Unsettled = Accrued − Paid ± adjustments.
  * Sample arithmetic: 15 % of 4,905.00 = 735.75 and 15 % of 4,450.00 = 667.50; the month total includes all 48 referral lines.
  * Bank account change flow: new IBAN validated (0.7.8), name must match the doctor's registered name (fuzzy ≥ 0.85) or require finance override; changes within 7 days before a settlement flag the item for approver acknowledgement. Previous account retained for audit.
  * Statements: monthly PDF generated at month close and on demand; vouchers link to settlement items.
* **Data, Permissions & Audit:**
  * Tables: `commission_accrual`, `settlement_item`, `voucher`, `commission_dispute`, `doctor_bank_account`; permissions `commission.ledger.read` (own), `doctor.bank.update`.
  * Audit: statement downloads, bank changes (masked values), disputes.
* **Edge Cases & Validation:**
  * Commission data is never available to technicians or receptionists.
  * If the doctor's rule changes mid-month, the statement lists both rules by date range.
  * Currency amounts are right-aligned; negative adjustments are shown in brackets.

---

## Page 42: Doctor Clinical Analytics & Referral Intelligence (Doctor Portal)

* **Screen Title:** REFERRAL PATTERNS, EPIDEMIOLOGICAL TRENDS & TAT METRICS
* **Clinician Performance Overview:**
  * Monthly Patient Volume: 48 Patients | Most Frequent Test: Complete Blood Count (62% of orders)
  * Average Lab Turnaround Time for My Patients: 1 Hour 38 Minutes
* **Diagnostic Breakdown Charts & Distribution:**
  * Top Diagnostic Profiles Ordered:
    1. Complete Blood Count (CBC): `32 Orders (41%)`
    2. Liver Function Tests (LFT): `18 Orders (23%)`
    3. Glycated Hemoglobin (HbA1c): `14 Orders (18%)`
    4. Lipid Profile Complete: `10 Orders (13%)`
    5. Thyroid & Special Hormones: `4 Orders (5%)`
* **Local Disease Prevalence Alerts (Based on Anonymized Lab Big Data):**
  * *"Seasonal Alert for Lahore - Gulberg Zone: Dengue NS1 positivity rate has increased from 4.2% to 18.5% over the past 14 days. Please consider full CBC with daily hematocrit tracking for febrile patients."*
* **Patient Demographic Distribution:**
  * Age Bands: 0–18 (10%) | 19–40 (45%) | 41–65 (35%) | >65 (10%)
  * Gender Ratio: 54% Male | 46% Female
* **Action CTAs:**
  * `[ Export Clinical Audit Summary ]` | `[ View Lab Quality & Accreditation Certificates ]`


#### Logic Specification - Page 42 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Period selector (30/90/365 days). Charts are accessible (data table toggle). Percentages are shown with counts.
  * Epidemiological alerts show source and date, with a disclaimer; the doctor can mute a category.
  * Export creates a PDF with only the doctor's own data.
* **Backend Logic & API:**
  * `GET /api/v1/doctor/analytics?period=`; `GET /api/v1/doctor/alerts/epidemiology`; `POST /api/v1/doctor/analytics/export`.
  * Metrics: patient volume = distinct patients referred; top profiles = order lines by profile for the doctor in the period (percentages sum to 100 over the listed set); average TAT = mean of released TAT for the doctor's orders; demographic distribution uses age at collection.
  * **Prevalence alerts (anonymized):** computed nightly from aggregated positives by test and zone; an alert fires when positivity rate over 14 days exceeds baseline (previous 8-week mean) by a configured multiplier (for example 2×) with a minimum sample size (n ≥ 30) and k-anonymity (cells with < 10 patients suppressed). Alerts include a link to guidelines; no patient-level data is exposed.
  * Lab accreditation certificates (static documents) are served from the compliance store with expiry-aware links.
  * All figures are computed from the doctor's own referrals; comparisons to peers are shown only as anonymized percentile bands if the tenant enables it.
* **Data, Permissions & Audit:**
  * Reads `mv_doctor_daily`, `epi_signal`; permission `doctor.analytics.read`.
  * Audit: exports.
* **Edge Cases & Validation:**
  * Doctors with < 10 referrals see counts but not percentage charts (avoid misleading statistics).
  * Disease alert text is authored by pathologists/admins, versioned and time-limited.
  * Zone mapping uses the lab branch catchment, not the patient's address (privacy).

---

## Page 43: Doctor Profile & Digital Signature Authorization (Doctor Portal)

* **Header:** CLINICIAN PROFILE, PMDC CREDENTIALS & NOTIFICATION RULES
* **Doctor Profile Details:**
  * Full Name: `Dr. Asif Khan` | PMDC Registration: `45812-S` | Qualification: `MBBS, FCPS (Internal Medicine)`
  * Clinic Name: `Khan Clinic & Maternity Care Center`
  * Physical Address: `Plot 18, Commercial Zone, Main Boulevard Gulberg, Lahore`
  * Phone Number: `0300-4581290` | Email: `dr.asif.khan@gmail.com`
* **Notification Preferences Matrix:**
  * `[✓] WhatsApp Instant Alerts on Report Verification` (Push immediately upon Pathologist sign-off)
  * `[✓] Immediate Telephone Call on Critical Life-Threatening Values` (e.g. Troponin, K+ > 6.5)
  * `[✓] Monthly Commission Settlement Summary via Email`
  * `[ ] Weekly Epidemiological Bulletin`
* **Security & Session Management:**
  * Password Security: `Last changed 45 days ago`
  * Two-Factor Authentication (MFA): `[ Enforced via SMS to 0300-4581290 ]`
* **Action Buttons:**
  * `[ Save Profile Updates ]` | `[ Change Password ]` | `[ Log Out of Portal ]`


#### Logic Specification - Page 43 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Profile form with read-only verified credentials (PMDC number, name) and editable contact/clinic fields. Changes to name/PMDC create a verification request rather than editing directly.
  * Notification matrix toggles per event and channel; turning off *critical value call* is not allowed (the checkbox is locked with the policy explanation). Quiet hours selector excludes critical.
  * Security: change password requires current password; MFA method management shows enrolled devices with `Remove` (requires another active method).
* **Backend Logic & API:**
  * `GET/PATCH /api/v1/doctor/profile`; `PUT /api/v1/doctor/notification-preferences`; `POST /api/v1/auth/password/change`; `POST /api/v1/auth/mfa/enroll|remove`; `POST /api/v1/doctor/credential-change-requests`.
  * Credential verification: PMDC number validated against the council register (manual verification workflow in Page 46/admin side); status `VERIFIED/PENDING/EXPIRED`; expiry notifications 60/30/7 days.
  * Preferences stored per channel and event; the notification service enforces them, with mandatory events (critical call, security alerts, settlement vouchers) overriding opt-outs.
  * Digital signature authorization (as per title): doctors may upload a signature/stamp image used on requisition slips only; it is stored encrypted, requires verification, and can be revoked. Lab report signatures remain exclusively the pathologist's PKI signature.
  * Password policy as 0.3.1; MFA changes notify the doctor on all channels.
* **Data, Permissions & Audit:**
  * Tables: `doctor`, `doctor_credential`, `notification_preference`, `mfa_device`; permission `doctor.profile.manage` (self).
  * Audit: profile changes, preference changes, security events.
* **Edge Cases & Validation:**
  * Phone number change requires OTP to the new number.
  * Clinic address changes affect report delivery routing and courier tasks only after save.
  * Logging out terminates the session across tabs (broadcast channel).

---

## Page 44: Patient Home Dashboard (Patient Portal / Mobile Web App)

* **Screen Title:** MEDLAB PERSONAL HEALTH PORTAL — PATIENT COMMAND CENTER
* **Patient Greeting:**
  * "Assalam-o-Alaikum, Muhammad Ali. Welcome to your personal diagnostic health vault."
  * Patient MRN: `MR-004521` | Linked Phone: `0300-1234567`
* **Live Diagnostic Status Tracker (Today's Visit):**
  * Active Order: `ORD-2026-99214 (CBC, LFT, Lipid Profile)`
  * Live Stage: `[ Step 3 of 4: Results Being Analyzed in Laboratory ]`
  * Visual Progress Pipeline:
    * `[✓] Order Placed (11:22 AM)` ➔ `[✓] Samples Drawn (11:30 AM)` ➔ `[●] Lab Analysis in Progress` ➔ `[ ] Final Pathologist Verification`
  * Expected Report Readiness: `Today by 03:00 PM PKT`
* **Quick Access Health Cards:**
  * **Diagnostic Report Vault:** 4 Historical Reports Available `[ View Reports ]`
  * **Book Home Blood Sampling:** Phlebotomist to your doorstep `[ Book Home Draw ]`
  * **Longitudinal Health Trackers:** Blood Sugar & Cholesterol Graphs `[ View Trends ]`
  * **Upcoming Lab Appointments:** None scheduled `[ Find a Branch ]`
* **Health Advisory Banner:**
  * *"Tip from MedLab Pathologists: Your HbA1c from August was 6.8%. Routine 3-month follow-up is recommended to maintain glycemic control."*
* **Navigation Dock (Mobile Bottom Bar):**
  * `[ Home (Active) ]` | `[ My Reports ]` | `[ Book Test ]` | `[ Health Trends ]` | `[ Profile ]`


#### Logic Specification - Page 44 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Status tracker shows the active order's stage with timestamps; steps update in real time via the patient's socket/push. Expected-ready time shows a confidence label (On time / Slightly delayed) and updates if the lab revises ETA (for example due to rerun).
  * Cards link to subpages. The health advisory is educational text selected by rule and always carries a "Not medical advice" label with the doctor's contact.
  * PWA: installable, offline shell; cached report list available offline (encrypted); PHI is cleared on logout. Biometric unlock on mobile.
  * Language toggle English/Urdu; large-text mode.
* **Backend Logic & API:**
  * `GET /api/v1/patient/home`; `GET /api/v1/patient/orders/active`; socket `patient:{id}:order` events.
  * Stage mapping: `Order Placed` (invoice paid or order created), `Samples Drawn` (all tubes collected), `Lab Analysis in Progress` (any line `RECEIVED/IN_PROCESS`), `Final Pathologist Verification` (lines `PENDING_VERIFICATION`), `Report Ready` (released). The percent is derived from stage, not from guessed times.
  * ETA = max(line ETA) from 0.7.13 recalculated on delays; large delay (> 30 min over ETA) triggers a proactive notification.
  * Advisory engine: rules like "HbA1c ≥ 6.5 % and last test > 90 days → recommend follow-up"; only based on released results and approved wording by pathologists; the patient can dismiss.
  * Access control: patients can see only their own record and family members linked via verified consent (`family_link`); minors' records are accessible to guardians until the child reaches 18, then access is revoked unless re-consented.
  * Authentication: mobile OTP or password + OTP; sessions 8 hours; sensitive actions (download all, share link) require fresh OTP.
* **Data, Permissions & Audit:**
  * Reads `order`, `specimen`, `report`; permissions `patient.portal`, `report.read` (own, released).
  * Audit: portal logins, report views/downloads.
* **Edge Cases & Validation:**
  * Multiple active orders show as a carousel; completed ones go to history.
  * If the patient's phone number changed, they must re-verify identity (CNIC + OTP to the old/new number via front desk).
  * No clinical values are shown on the dashboard until released.

---

## Page 45: Patient Self-Registration & Home Sampling Booking (Patient Portal)

* **Header:** BOOK HOME SAMPLE COLLECTION & BLOOD DRAW
* **Step 1: Patient Details & Collection Address:**
  * Select Patient: `(●) Myself (Muhammad Ali, 38M)` | `( ) Family Member (+ Add Family Member)`
  * Home Address: `House 14, Street 8, Gulberg III, Lahore`
  * GPS Location Pin: `Lat 31.5204° N, Long 74.3587° E (Auto-detected via browser GPS)`
  * Nearest Landmark: `Near Mini Market Roundabout`
* **Step 2: Diagnostic Tests Selection:**
  * Search Tests: `[ Lipid Profile Complete ]` `[ Glycated Hemoglobin (HbA1c) ]`
  * Fasting Requirements: `⚠ 10-12 Hours Fasting Required (Water allowed)`
* **Step 3: Appointment Date & Time Window:**
  * Date: `[ Friday, 06 Nov 2026 ]`
  * Time Slot: `(●) 07:00 AM - 08:00 AM (Recommended for Fasting)` | `( ) 08:00 AM - 09:00 AM` | `( ) 09:00 AM - 10:00 AM`
* **Step 4: Fee Summary & Home Service Charges:**
  * Diagnostic Tests Total: `PKR 3,600.00`
  * Home Phlebotomist Sampling Fee: `PKR 300.00 (Waived for orders > PKR 3,000)` = `PKR 0.00`
  * **Total Payable:** `PKR 3,600.00`
* **Payment Method Selection:**
  * `(●) Cash upon Sample Collection` | `( ) Pay Online via JazzCash / EasyPaisa / Credit Card`
* **Action CTAs:**
  * `[ Confirm Home Blood Sampling Booking ]` | `[ Cancel ]`


#### Logic Specification - Page 45 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Multi-step booking wizard with progress indicator; each step validates before proceeding. Address step uses map pin + autocomplete; GPS auto-detect requires permission and falls back to manual pin. Out-of-coverage areas show an inline error and suggest nearest branch.
  * Test step shows fasting instructions and sample requirements; selecting tests updates the fee in real time via quote; packages show savings. Slot step lists only available slots (grayed unavailable with reason) for the next 14 days.
  * Payment selection: online payment opens the gateway; cash on collection shows a note about exact change. Confirmation screen shows booking ID and cancellation policy.
* **Backend Logic & API:**
  * `POST /api/v1/patient/home-visits/quote` `{address, lines[]}`; `GET /api/v1/patient/home-visits/slots?date=&lat=&lng=`; `POST /api/v1/patient/home-visits` (Idempotency-Key); `POST /api/v1/patient/home-visits/{id}/cancel|reschedule`.
  * **Coverage:** geo-fence polygons per branch; address must fall inside a polygon, otherwise 422 `OUT_OF_COVERAGE`. **Capacity:** each slot has capacity = available phlebotomists × visits/hour for the zone (default 3); booking decrements capacity atomically with row locks to prevent overbooking; fasting-friendly early slots are limited.
  * **Fee:** home service fee PKR 300 waived if tests total > PKR 3,000 (sample: 3,600 → fee 0.00; total 3,600.00). The rule is configurable per tenant (threshold, fee, zone surcharge).
  * Creates order (`source=HOME`), a `home_visit` in `CONFIRMED` state, an unpaid/prepaid invoice (online payment creates payment intent; cash leaves `due` to be collected by the phlebotomist, Page 54), and notifications to the patient with preparation instructions.
  * Rescheduling is allowed up to 2 hours before the slot without charge; later cancellations may incur the home fee (policy). Cancelling after dispatch notifies the rider.
  * Family members: stored as dependents with their own MRN; the booking can include multiple patients at the same address (one visit, multiple orders).
  * Safety: for patients flagged high-risk (infectious isolation, difficult veins), the dispatch assigns senior phlebotomist.
* **Data, Permissions & Audit:**
  * Tables: `home_visit`, `slot_capacity`, `coverage_zone`, `order`, `invoice`, `family_link`; permission `patient.book`.
  * Audit: bookings, cancellations, consent captures.
* **Edge Cases & Validation:**
  * Duplicate booking for the same patient/time returns existing booking.
  * Address changes after assignment require re-validation and may reassign the rider.
  * Late payment gateway confirmation after booking cancellation triggers an automatic refund.

---

## Page 46: Real-Time Phlebotomist GPS Tracking Screen (Patient Mobile App)

* **Screen Title:** LIVE PHLEBOTOMIST ARRIVAL TRACKER & SAMPLING APPOINTMENT
* **Appointment Context:**
  * Date / Time: `Friday 06 Nov 2026 | 07:30 AM Slot`
  * Destination: `House 14, Street 8, Gulberg III, Lahore`
* **Phlebotomist Dossier & Health Badge:**
  * Phlebotomist: `Kamran Baig (Senior Mobile Phlebotomist)`
  * Official Staff ID: `EMP-4012` | Vehicle: `Honda CD-70 (Reg: LEB-2026-9912)`
  * Mobile Phone: `0321-4455667` `[ Call Rider ]`
  * Vaccination & Health Status: `✔ Fully Vaccinated (Hep B, Typhoid) | Clean Mask Worn`
* **Live GPS Interactive Map Interface:**
  * Map rendering current phlebotomist bike icon moving on route.
  * Current Distance: `1.4 km away (Approx. 6 minutes)`
  * Live Status: `● EN ROUTE TO YOUR ADDRESS`
* **Four-Stage Journey Milestone Tracker:**
  * `[✓] Assigned (07:00 AM)` ➔ `[✓] Dispatched from Main Hub (07:12 AM)` ➔ `[●] En Route (Arriving ~07:28 AM)` ➔ `[ ] Arrived at Doorstep`
* **Preparation Instructions for Patient:**
  * *"Please sit in a comfortable, well-lit chair. Have your glass of water ready. Our phlebotomist will arrive with sterile, single-use BD Vacutainer needles and vacuum tubes."*
* **Actions:**
  * `[ Share Live Location with Family ]` | `[ Reschedule Visit ]` | `[ Emergency Cancel ]`


#### Logic Specification - Page 46 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Map is driven by WebSocket location updates (every 5 s while en route, 30 s otherwise); marker animates smoothly between points (interpolation) and the route polyline updates only when the rider deviates > 200 m. The distance/ETA card shows "Updated 4 s ago"; if no update for 60 s it says "Location temporarily unavailable" and falls back to last known ETA.
  * Milestone tracker maps to server statuses; `Arrived at Doorstep` is set automatically by geofence (within 100 m of address) or manually by the rider. The patient can tap `I'm ready` to notify the rider.
  * Actions: `Share Live Location` creates a time-limited link (visible only until the visit completes); `Reschedule` and `Emergency Cancel` obey the policy windows shown in the confirmation dialog.
  * Rider contact is a masked-number call (proxy number), not the rider's personal mobile.
* **Backend Logic & API:**
  * `GET /api/v1/patient/home-visits/{id}`; WebSocket `visit:{id}:gps` (patient subscription authorised only for own visit); rider app `POST /api/v1/dispatch/location` batches `{lat,lng,speed,ts}` every 5 s; `POST /api/v1/patient/home-visits/{id}/share-link`.
  * **ETA:** computed by the routing service using current traffic; recalculated on every location update (smoothed with exponential average). Status transitions: `ASSIGNED → DISPATCHED` when rider starts; `EN_ROUTE` when moving toward the address; `ARRIVED` by geofence.
  * Privacy: location is shared with the patient only from `DISPATCHED` until `ARRIVED`; after the visit, track points are retained for 30 days for dispute handling and then anonymized (aggregate only). The rider's live location is never exposed outside this relationship.
  * Staff data shown (name, ID, vaccination status) comes from the staff profile and is only what the lab has verified; the vaccination information is displayed only if the rider consented.
  * Rescheduling: re-runs slot logic from Page 45; cancel notifies the rider and updates the dispatch route plan.
  * Safety: SOS from rider triggers admin alert; patient-side emergency cancel triggers a call-back task.
* **Data, Permissions & Audit:**
  * Tables: `home_visit`, `visit_location`, `share_link`, `staff_profile`; permission `patient.track` (own).
  * Audit: share link creation, reschedule/cancel.
* **Edge Cases & Validation:**
  * Mobile app in background: patient receives push notifications at milestone changes instead of live map.
  * Wrong address detected (rider arrives and finds mismatch): rider updates the pin; patient is asked to confirm.
  * GPS spoofing detection flags impossible jumps (> 120 km/h) to the admin.

---

## Page 47: Patient Diagnostic Report Vault & Document Downloads (Patient Portal)

* **Header:** DIAGNOSTIC REPORT VAULT & VERIFIED CLINICAL ARCHIVE
* **Patient Context:** `Muhammad Ali (MRN: MR-004521)` | Total Reports on File: `4 Reports`
* **Available Diagnostic Reports Archive Table:**
  | Test Date | Diagnostic Profile / Investigation | Ordering Doctor | Testing Branch | Report Status | Official Authenticity Code | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **05 Nov 2026** | Complete Blood Count, LFT, Lipid Profile | Dr. Asif Khan | Lahore Main Hub | `● Completed (14:15 PKT)`| `MED-7K3Q-M9TX` | `[ View PDF ]` `[ Share QR ]` |
  | **18 Aug 2026** | Fasting Blood Glucose & HbA1c | Dr. Asif Khan | Lahore Main Hub | `● Completed` | `MED-9F2L-T4RB` | `[ View PDF ]` `[ Share QR ]` |
  | **12 May 2026** | Complete Blood Count with ESR | Dr. Sara Malik | Gulberg Branch | `● Completed` | `MED-2M7B-W5QF` | `[ View PDF ]` `[ Share QR ]` |
  | **10 Jan 2026** | Serum Vitamin D3 Total | Dr. Asif Khan | Lahore Main Hub | `● Completed` | `MED-6C4M-P2VR` | `[ View PDF ]` `[ Share QR ]` |
* **Secure Document Sharing Engine:**
  * Feature: "Generate Temporary Clinician Access Link"
  * Expiration: Link expires automatically in `48 Hours`.
  * Security: Direct read-only web view without requiring account creation.
* **Instant Digital Actions:**
  * `[ Download Official PDF with QR Seal ]` | `[ WhatsApp Report to My Doctor ]` | `[ Print Report ]`


#### Logic Specification - Page 47 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Report list shows only `RELEASED`/`AMENDED` reports. `View PDF` opens an in-app viewer; download is a signed URL. A newer amended version shows a banner: "A corrected version is available".
  * Share dialog: choose recipient type (doctor/other), expiry (default 48 h, max 7 days), whether to include full report or summary; link is copied with QR. Active links are listed with `Revoke`.
  * WhatsApp share uses the OS share sheet with a signed link, never attaching the PDF content directly if the tenant policy prefers links.
* **Backend Logic & API:**
  * `GET /api/v1/patient/reports?cursor=`; `GET /api/v1/patient/reports/{id}/pdf` (signed URL, 5 min); `POST /api/v1/patient/reports/{id}/share-links` `{audience, expires_in}`; `DELETE /api/v1/patient/share-links/{id}`; `GET /share/{token}` (public read-only view with access log).
  * Authorization: patient sees reports where they are the subject (or a family-linked subject) and where state is released and not `HELD_FOR_PAYMENT`; held reports show "Pending payment: PKR X" with pay-now link.
  * Share link properties: random 256-bit token, bound to a single report version, access count limit (default 20), expiry, optional PIN/DOB challenge; all views are logged with IP/UA and shown to the patient.
  * The authenticity code (`MED-XXXX-XXXX`) is the public verification code (0.1, 0.7.11); sharing the QR gives third parties only the verification page content (PII-minimized), not the PDF.
  * Print/download events create access log entries; reports older than the online retention window are retrieved from cold storage with an "available shortly" message.
* **Data, Permissions & Audit:**
  * Tables: `report`, `report_access_log`, `share_link`; permissions `report.read` (own).
  * Audit: PHI access, share creation/revocation.
* **Edge Cases & Validation:**
  * Revoked/expired links show a generic "link not available" page without revealing existence.
  * Superseded report versions remain downloadable but watermarked "SUPERSEDED".
  * Patient name changes after release do not alter old reports (immutable), but the new name is used on subsequent reports.

---

## Page 48: Longitudinal Health Profiles & Biomarker Visualizer (Patient Portal)

* **Screen Title:** LONGITUDINAL BIOMARKER TRENDS & CHRONIC DISEASE INSIGHTS
* **Analyte Selection Tabs:**
  * `[ Glycated Hemoglobin (HbA1c) (Active) ]` | `[ Total Cholesterol ]` | `[ Serum ALT / SGPT ]` | `[ Hemoglobin ]`
* **Longitudinal Data Chart (HbA1c Over 24 Months):**
  * Biological Normal Benchmark: `< 5.7% (Normal)` | `5.7 - 6.4% (Prediabetes)` | `>= 6.5% (Diabetes)`
  * Visual Trend Line:
    * 10 Jan 2025: `6.2% (Prediabetic baseline)`
    * 14 Aug 2025: `6.5% (Threshold breach)`
    * 18 Feb 2026: `6.9% (Peak elevation)`
    * 18 Aug 2026: `6.8% (Current stabilized)`
* **Clinical Interpretation Guidance:**
  * "Your HbA1c has remained stable at 6.8% over the past 6 months. While below your peak of 6.9%, it remains above the optimal target of 6.5%. Please continue prescribed lifestyle and dietary modifications under Dr. Asif Khan's supervision."
* **Comparative Multi-Marker Snapshot Table:**
  | Health Marker | Historical Baseline (Early 2026) | Most Recent Value (Date) | Trend Status | Reference Goal |
  | :--- | :--- | :--- | :--- | :--- |
  | **HbA1c** | 6.9 % | 6.8 % (18 Aug 2026) | `↔ Stable` | `< 6.5 %` |
  | **Fasting Blood Glucose** | 134 mg/dL | 118 mg/dL (18 Aug 2026) | `🟢 Improving (-16 mg/dL)` | `70 - 100 mg/dL` |
  | **Total Cholesterol** | 224 mg/dL | 198 mg/dL (05 Nov 2026) | `🟢 Improving (-26 mg/dL)` | `< 200 mg/dL` |
  | **Serum ALT (SGPT)** | 48 U/L | 36 U/L (05 Nov 2026) | `🟢 Normalized` | `< 41 U/L` |
* **Action CTAs:**
  * `[ Download Longitudinal Health Summary PDF ]` | `[ Schedule Follow-Up Test ]`


#### Logic Specification - Page 48 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Analyte tabs load the series for the chosen biomarker; the chart shows reference zones (bands), data points with tooltips (date, value, lab, flag) and a trend line. Range selector (6 m / 12 m / 24 m / all). The table "Most Recent Value" shows the date of that value because different analytes were measured on different days.
  * Interpretation text is generated from approved templates based on the trend; always labelled as general information with a prompt to consult the doctor. No treatment advice is generated.
  * Download creates a PDF summary with charts and a QR verification code. Scheduling a follow-up prefills the booking wizard (Page 45) with the analyte's test.
* **Backend Logic & API:**
  * `GET /api/v1/patient/biomarkers?analyte=&from=&to=`; `GET /api/v1/patient/biomarkers/summary`; `POST /api/v1/patient/health-summary` (job).
  * Data comes from released numeric results; qualitative results are excluded from charts. Values with different units are normalized with conversion factors from the catalogue; method changes show a marker.
  * **Trend classification:** compare the latest value with the previous (same analyte): `Stable` if |Δ| ≤ analytical variation (CV-based tolerance, e.g. 0.3 % for HbA1c); `Improving` if moving toward the reference range; `Worsening` if away; `Normalized` if now inside range after previously outside. The sample table values (HbA1c 6.9 → 6.8 Stable; FBG 134 → 118 improving; cholesterol 224 → 198 improving; ALT 48 → 36 normalized) follow these rules.
  * HbA1c classification zones (<5.7, 5.7–6.4, ≥6.5) come from the analyte's interpretive bands in the catalogue (configurable by pathologists).
  * Consent: the patient can hide specific results from the doctor-share features; hidden items remain in the lab record.
  * Rate-limited to prevent bulk scraping (60 requests/min).
* **Data, Permissions & Audit:**
  * Reads `result`, `reference_range`, `analyte_band`; permission `report.read` (own).
  * Audit: summary downloads.
* **Edge Cases & Validation:**
  * Fewer than 2 data points: show the value only, with "Not enough data for a trend".
  * Results under amendment are excluded until the corrected version is released.
  * Pediatric patients show age-adjusted references.

---

## Page 49: Pathologist Senior Verification Dashboard (Pathologist)

* **Header:** PATHOLOGIST SENIOR RESULT REVIEW, QC APPROVAL & RELEASE QUEUE
* **Pathologist On-Duty:** `Dr. Shireen Akram, MBBS, M.Phil, FRCPath (Consultant Pathologist)`
* **Verification Queue Priority Counters:**
  * **Critical Value Holds (Highest Priority):** 2 Cases `(Flagged Red)`
  * **Delta-Check Failures:** 4 Cases `(Flagged Amber)`
  * **Morphology & Smears Requiring Narrative:** 6 Cases `(Smears Ready on Microscope)`
  * **Routine Batch Verification Queue:** 72 Cases `(Auto-checked by AI rules)`
* **High-Priority Case Triage Matrix:**
  | Urgency | Barcode | MRN | Patient Name | Age/Sex | Test Profile | Flag Type | Triggered Finding | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `🔴 CRITICAL` | `BC-99218-01` | `MR-004525` | Farooq Azam | 58M | Troponin-I + CK-MB | `Critical Life-Threat`| Troponin `4.82 ng/mL` | `[ Review & Sign ]` |
  | `🔴 CRITICAL` | `BC-99204-01` | `MR-004522` | Fatima Nawaz | 28F | CBC + Platelets | `Severe Thrombocytopenia`| Platelets `42 x10^3/uL` | `[ Review Smear ]` |
  | `🟡 DELTA` | `BC-99190-01` | `MR-004310` | Shaukat Ali | 62M | Serum Creatinine | `Acute Kidney Shift` | 1.1 ➔ `3.4 mg/dL` (72h) | `[ Check History ]` |
  | `🟡 QC HOLD` | `BC-99182-01` | `MR-004290` | Ayesha Siddiqa | 45F | Serum Potassium (ISE) | `Instrument Drift Flag` | K+ `6.8 mEq/L` (Rerun) | `[ Confirm Rerun ]` |
  | `⚪ ROUTINE` | `BC-99214-01` | `MR-004521` | Muhammad Ali | 38M | CBC, LFT, Lipid Profile | `All Within Normal` | Auto-rules passed | `[ Batch Release ]` |
* **Pathologist Fast-Action Buttons:**
  * `[ Batch Approve All 72 Cleared Routine Cases ]` | `[ Emergency Doctor Call Direct Dial ]` | `[ View Live QC Status ]`


#### Logic Specification - Page 49 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Queue shows counters per category; clicking filters the triage matrix. The matrix is sorted by clinical priority (critical → delta/QC hold → morphology → routine) and, within each, by oldest first. Rows load lazily; opening a row reserves it for the pathologist (soft lock) to avoid duplicate work; the lock shows "Opened by Dr. X" to others.
  * `Batch Approve All 72 Cleared Routine Cases` opens a confirmation listing criteria passed and a random preview sample (5 cases); button disabled if the QC state of any involved instrument is not `IN_CONTROL`. After approval a result toast lists successes and any failures with reasons.
  * Direct dial button integrates with telephony; otherwise copies the number.
  * Keyboard navigation: `J/K` next/previous case, `Enter` open, `A` approve (in detail view), `R` request rerun.
* **Backend Logic & API:**
  * `GET /api/v1/verification/queue?category=&cursor=`; `POST /api/v1/verification/{lineId}/open` (lock lease 10 min); `POST /api/v1/verification/batch-release` `{line_ids[]}`.
  * **Queue composition:** result lines in `PENDING_VERIFICATION` plus held items. Categories: Critical hold (open critical alert), Delta failure, QC hold (instrument/analyte quarantine), Morphology required, Routine (auto-checked). Priority score = base category weight + minutes beyond TAT + STAT bonus.
  * Batch release server logic: re-evaluates every line against auto-check rules (0.7.5 minus the auto-verify flag since pathologist is the verifier), refuses lines with unresolved holds, and signs and releases each report in a loop with individual audit entries. Max 100 lines per call. A pathologist may batch-release routine results without opening each, only when the lab's policy for "batch verification" is enabled and results satisfy criteria.
  * The AI-assist flag ("Auto-checked by AI rules") is a rule-engine/ML score: models only prioritise and highlight; they never release results. Model version and score are stored for audit.
  * Locks and counters update via socket; stale locks expire.
  * Pathologist workload analytics: cases per hour, average review time; these metrics are visible to admins.
* **Data, Permissions & Audit:**
  * Tables: `result`, `critical_alert`, `qc_hold`, `verification_lock`, `report`; permissions `result.verify`, `result.release`.
  * Audit: batch releases (IDs), rejections, lock overrides.
* **Edge Cases & Validation:**
  * Pathologist cannot verify results they entered themselves as technologist (segregation of duties) unless policy allows with a reason.
  * If the pathologist's credentials are expired, the screen is read-only.
  * The sample row for Ayesha Siddiqa: potassium 6.8 on a possibly drifting ISE module remains blocked until a passing QC and a rerun are recorded.

---

## Page 50: Clinical Result Verification & Digital Signature Station (Pathologist)

* **Screen Title:** CLINICAL RESULT VALIDATION, INTERPRETATION & DIGITAL SIGNATURE
* **Case Context:** `Farooq Azam (MR-004525)` | Age/Sex: `58Y / Male` | Ref Dr: `Dr. Farhan Riaz`
* **Raw Analyzer & Calculated Data Review:**
  | Investigation Parameter | Observed Machine Value | Biological Normal Interval | Past Baseline (12 Jan 2026) | Diagnostic Variance Flag |
  | :--- | :--- | :--- | :--- | :--- |
  | **Troponin-I (High Sensitivity)** | **4.82 ng/mL** | `< 0.04 ng/mL` | `< 0.01 ng/mL` | `🔴 CRITICAL HIGH (> 100x Upper Limit)` |
  | **CK-MB Mass Concentration** | **48.6 ng/mL** | `0.0 - 5.0 ng/mL` | `1.4 ng/mL` | `🔴 CRITICAL HIGH` |
  | **Total Creatine Kinase (CK)** | **520 U/L** | `24 - 190 U/L` | `88 U/L` | `🔴 MARKEDLY ELEVATED` |
* **Critical Communication Audit Stamp:**
  * Telephonic Read-Back Confirmed: `✔ Yes | Dr. Farhan Riaz notified by Tech Zubair at 13:28 PKT.`
* **Pathologist Clinical Interpretive Narrative (Rich Text Editor):**
  * Narrative Text:
    > *"Markedly elevated high-sensitivity Troponin-I and CK-MB levels in this clinical setting are highly diagnostic of acute myocardial injury / Non-ST or ST-Elevation Myocardial Infarction. Immediate cardiology evaluation and intensive coronary monitoring are urgently advised."*
* **Digital Cryptographic Signing & Release Mechanism:**
  * Signing Identity: `Dr. Shireen Akram (PMDC Reg: 12890-P | FRCPath UK)`
  * Digital Signature Certificate: `X.509 PKI Token Valid (Thumbprint: a891fe02...)`
* **Execution CTAs:**
  * `[ Digitally Sign & Immediately Release Final PDF Report ]` | `[ Order Immediate Re-Extraction ]` | `[ Reject Report ]`


#### Logic Specification - Page 50 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Layout shows result table, historical baseline, delta and calculators; variance flags are visible and cannot be hidden. The narrative editor supports templates (snippets) and structured insertion of values; narrative is saved as draft every 10 s.
  * The sign action opens a summary dialog showing exactly what will be signed: patient, tests, flagged results, critical notification status. The pathologist authenticates (step-up TOTP or smartcard/PKI token) before signing; success shows the report hash and security code.
  * `Order Immediate Re-Extraction` opens a recollection request (Page 25 flow) with reason. `Reject Report` requires reason and returns the result lines to the technologist with comments.
  * Comparison view shows previous reports side-by-side for the same analyte.
* **Backend Logic & API:**
  * `GET /api/v1/verification/{lineId}`; `PUT /api/v1/verification/{lineId}/narrative`; `POST /api/v1/verification/{lineId}/sign` `{auth, release_with_pending_critical?: {reason}}`; `POST /api/v1/verification/{lineId}/reject` ; `POST /api/v1/verification/{lineId}/recollect`.
  * **Sign & release transaction:** validates (a) the user's `result.verify` permission and valid credentials; (b) no open QC lock for the analytes; (c) no unresolved delta/holds; (d) critical alert status: must be `ACKNOWLEDGED/CLOSED`, or `release_with_pending_critical` with reason; (e) all required analytes present and calculators computed. Then: set results `VERIFIED → RELEASED`; render PDF with PKI signature (PAdES), embed QR/security code; compute `sha256`; store report version; emit `report.released` (notifications to patient/doctor, delivery hold evaluation, portal updates, FHIR publish).
  * Digital signature: server-side signing with the user's key held in HSM/KMS; the user's authentication authorizes a single signing operation; certificate validity and revocation (OCSP) are checked.
  * Narrative stored as part of the report version, displayed to the doctor in the same PDF; AI-suggested text (if enabled) is labelled and requires explicit acceptance.
  * Reject creates a `verification_rejection` that affects technologist metrics (Page 10) and optionally the incident register.
  * Amendment after release (`result.amend` ✱): requires reason, creates a new report version, notifies the doctor/patient with a visible "Amended" marking and retains the original.
* **Data, Permissions & Audit:**
  * Tables: `result`, `report_version`, `signature_event`, `verification_rejection`; permission `result.verify`.
  * Audit: signature event (certificate thumbprint, report hash), rejections, amendments.
* **Edge Cases & Validation:**
  * Signing fails if the PKI token is expired; the pathologist must renew or delegate to another pathologist (with transfer note).
  * Session timeouts during narrative editing do not lose the draft.
  * Sample "past baseline" column uses the last released value before the current collection.

---

## Page 51: Morphology, Histopathology & Narrative Reporting Studio (Pathologist)

* **Header:** HISTOPATHOLOGY, BONE MARROW & PERIPHERAL BLOOD MORPHOLOGY
* **Target Case:** `Fatima Nawaz (MR-004522)` | Specimen: `Peripheral Blood Film (Slide # PBF-99204)`
* **High-Resolution Microscopic Camera Integration:**
  * Live Digital Pathology Feed: `Olympus BX53 Digital Camera (40x / 100x Oil Immersion Active)`
  * Captured Microscopic Image Viewport: `[ Peripheral_Smear_40x.png ]` `[ Capture Slide Area ]`
* **Differential Cell Count & Morphology Protocol:**
  * Red Blood Cells: `Microcytic, hypochromic with moderate anisopoikilocytosis. Occasional pencil cells seen.`
  * White Blood Cells: `Normal total count. Morphology mature. No blast cells or atypical mononuclear cells detected.`
  * Platelets (Target Area):
    * Automated Machine Value: `42 x 10^3 / uL`
    * Microscopic Manual Smear Evaluation: `Platelet clumps observed at film periphery due to EDTA-induced agglutination. Manual counting in unclumped fields yields estimated 180,000 - 200,000 / uL.`
* **Diagnostic Conclusion & Advisory Note:**
  * Diagnosis: `Pseudothrombocytopenia secondary to in-vitro EDTA platelet clumping. True platelet count is within normal limits.`
  * Recommendation: `Recommend repeat blood collection in Sodium Citrate tube if exact confirmation required.`
* **Report Release Actions:**
  * `[ Embed Photomicrograph into Report PDF ]` | `[ Sign & Release Morphology Report ]`


#### Logic Specification - Page 51 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Image viewer with zoom/pan, annotation tools (arrows, circles, scale bar), and a thumbnail strip of captured images. `Capture Slide Area` pulls a frame from the camera integration; images are stored with the slide ID and magnification.
  * Differential count tool: keyboard counter keys map to cell types (neutrophil, lymphocyte, monocyte, etc.), displays a running percentage, stops at the target count (100/200 cells) and populates the report differential. Manual counts override instrument differential only with reason.
  * Template-driven reporting: cell types and morphology terms are picklists from a controlled vocabulary (e.g. ICSH terms); free text allowed in comments.
  * Conclusion and recommendation fields support quick phrases; the final report preview includes embedded images.
* **Backend Logic & API:**
  * `GET /api/v1/morphology/{slideId}`; `POST /api/v1/morphology/{slideId}/images` (pre-signed upload) ; `PUT /api/v1/morphology/{slideId}/findings`; `POST /api/v1/morphology/{slideId}/sign`.
  * Rules: platelet clumps/pseudothrombocytopenia: when the automated platelet count is critical low and the morphology indicates clumping, the pathologist can issue a **corrected platelet value or comment**; the original instrument value is retained with `SUPERSEDED_BY_MANUAL`, and the corrected report is flagged with the method (manual estimate). In the sample the corrected value (≈ 180–200 × 10^3/µL estimate) is documented, and the critical alert from Page 52 is cancelled with reason "spurious".
  * Image handling: stored in object storage, hashed; image metadata (microscope, magnification, time) captured; max 20 images per slide; image included in the PDF at reduced resolution with link to full-resolution on request.
  * Histopathology cases follow `ACCESSIONED → GROSSING → PROCESSING → EMBEDDING → CUTTING → STAINING → SLIDE REVIEW → REPORTED → SIGNED` with turnaround tracking; synoptic templates (CAP-style) available for common specimens.
  * Peer review: configurable percentage of cases are routed for second-opinion; second opinion requires different pathologist; discrepancies recorded.
  * Reports are signed via the same PKI process as Page 50.
* **Data, Permissions & Audit:**
  * Tables: `morphology_case`, `morphology_image`, `differential_count`, `result_version`, `report_version`; permissions `morphology.report`, `result.verify`.
  * Audit: image capture, edits to findings, signature, second opinion.
* **Edge Cases & Validation:**
  * Differential percentages must total 100 ± 1 before save.
  * Recommending a sodium citrate recollection automatically creates a recollection request upon the pathologist's confirmation.
  * Camera not available: upload fallback with manual metadata.

---

## Page 52: Critical Value Management & Legal Notification Desk (Pathologist)

* **Screen Title:** CRITICAL VALUE TELEPHONIC READ-BACK & AUDIT LOG
* **Jurisdictional Standard:** "ISO 15189:2022 Clause 7.4.2 & PHC MSDS: Immediate notification of life-threatening laboratory results with auditable read-back confirmation."
* **Today's Critical Values Log Table:**
  | Alert Time | Patient MRN | Patient Name | Critical Analyte | Measured Value | Threshold | Clinician Notified | Contact Phone | Notification Method | Read-Back Confirmed | Closed By |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | 13:28 | `MR-004525` | Farooq Azam | Troponin-I | `4.82 ng/mL` | `> 0.50 ng/mL` | Dr. Farhan Riaz | 0300-8451290 | Telephonic Direct | `✔ Confirmed (13:29)` | Dr. Shireen Akram |
  | 11:15 | `MR-004490` | Baby of Saira | Serum Bilirubin | `21.4 mg/dL` | `> 18.0 mg/dL` | Dr. Nida Tahir | 0333-4128901 | Telephonic Direct | `✔ Confirmed (11:18)` | Dr. Shireen Akram |
  | 09:40 | `MR-004410` | Ghulam Rasool | Serum Potassium | `6.9 mEq/L` | `> 6.2 mEq/L` | Dr. Imran Baig | 0321-9988441 | Telephonic Direct | `✔ Confirmed (09:44)` | Zubair Hassan (Tech) |
* **Pending / Unclosed Critical Alerts Panel:**
  * `Alert 13:42` | Patient: `Ahmed Raza (MR-004523)` | Blood Glucose: `480 mg/dL (Critical High)`
  * Clinician: `Dr. Asif Khan (0300-4581290)`
  * Attempt #1 at 13:44: Line Busy. Auto-timer: 5-minute redial required.
* **Telephonic Documentation Modal:**
  * Call Recipient Name: `[ Dr. Asif Khan ]` | Role: `Consultant Attending`
  * Call Timestamp: `2026-11-05 13:48 PKT`
  * Action: `[ Record Successful Read-Back & Close Critical Alert ]`


#### Logic Specification - Page 52 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Table of today's alerts with status chips and SLA timers; the pending panel shows active alerts first with countdown to the 30-minute limit. Opening an alert shows the attempt timeline.
  * Call documentation modal prompts for contact name/role, channel, time (default now, editable within 10 minutes with reason) and read-back confirmation; saving closes the alert only if all mandatory fields are valid. A "No answer" outcome schedules a redial reminder in 5 minutes.
  * Escalation indicators appear when SLA thresholds pass (25 min = lab director notified, 30 min = breach). Users can add alternate contacts.
  * Export log for a date range as PDF/CSV.
* **Backend Logic & API:**
  * `GET /api/v1/critical-alerts?date=&status=`; `POST /api/v1/critical-alerts/{id}/attempts`; `POST /api/v1/critical-alerts/{id}/close`; `POST /api/v1/critical-alerts/{id}/cancel` (reason, pathologist only, for spurious results such as pseudothrombocytopenia); `GET /api/v1/critical-alerts/export`.
  * Threshold configuration per analyte: sample thresholds from the screen (Troponin-I > 0.50 ng/mL, Bilirubin (neonatal) > 18.0 mg/dL, Potassium > 6.2 mEq/L, Glucose critical > 450 mg/dL). Thresholds apply age-specific rules and are versioned.
  * Escalation job: runs every minute; on SLA step it creates notifications (pathologist, lab director), escalates in the UI, and records `ESCALATED`. The system calculates "time to notification" = acknowledgement time − measurement time and reports 95th percentile in compliance dashboards.
  * Closure rules: read-back confirmed true; contact has role in (`ordering clinician`, `ward nurse in charge`, `covering doctor`); closing by technician allowed only for alerts they notified and where policy permits; pathologist signs off all alerts daily.
  * Immutable log: alerts cannot be deleted; cancellation requires reason and stays visible.
  * Voice integration: if the PBX is integrated, attempts are populated from call detail records (CDR) with duration; manual entries are marked as such.
* **Data, Permissions & Audit:**
  * Tables: `critical_alert`, `critical_attempt`, `critical_threshold`; permissions `critical.close` (PA).
  * Audit: all attempts, closure, cancellations, threshold edits.
* **Edge Cases & Validation:**
  * Threshold shown "> 0.50" vs normal "< 0.04": clinically, critical vs abnormal are separate; both flags display.
  * Time zone/clock: attempts timestamped by server; user edits allowed with reason and within limits.
  * Multiple critical analytes for one patient are bundled in one call record but each analyte gets its own read-back confirmation.

---

## Page 53: Phlebotomist Mobile Dashboard & Today's Assignment List (Phlebotomist App)

* **Mobile App Header (Android / iOS React Native):**
  * App Name: `MedLab Phlebotomy Dispatch v3.8`
  * Officer: `Kamran Baig (Phleb ID: 4012)` | Current Shift: `Morning Field Shift (07:00 - 15:00)`
  * Equipment Kit: `Field Bag # 08 (Insulated Cold-Box + Vacutainer Kit)`
* **Shift Performance & Status Glance:**
  * **Assigned Today:** 12 Home Visits | **Completed:** 8 Visits | **Pending:** 4 Visits
  * Real-Time Duty Toggle: `[ ● ON DUTY - GPS SHARING ACTIVE ]`
  * Cold-Chain Bag Sensor: `Current Temperature: 3.8°C (Optimal Range: 2°C - 8°C)`
* **Active Order Queue (Sorted by Geographic Routing & Urgency):**
  | Sequence | Time Slot | Patient Name | Address / Zone | Tests to Draw | Tube Requirements | Status | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Next #9** | 12:45 PM | Sajjad Mehmood | House 22, St 4, DHA Phase 5 | Fasting Lipid, Blood Sugar | 1 Gold (Serum), 1 Grey (Fluoride)| `Dispatched` | `[ Start Navigation ]` |
  | **#10** | 01:15 PM | Begum Akhtar | Apt 4B, Gulberg Heights | CBC, ESR, CRP | 1 Lavender (EDTA), 1 Gold | `Pending` | `[ View Details ]` |
  | **#11** | 01:45 PM | Tariq Jameel | Model Town Block C | HbA1c, Renal Function | 1 Lavender, 1 Gold | `Pending` | `[ View Details ]` |
  | **#12** | 02:15 PM | Baby of Areeba | Faisal Town | Pediatric Serum Bilirubin | 1 Amber Microtainer | `Pending` | `[ View Details ]` |
* **Action CTAs:**
  * `[ Open Google Maps Route Navigation ]` | `[ Scan Collected Tubes at Doorstep ]` | `[ Emergency Support Call ]`


#### Logic Specification - Page 53 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Mobile-first UI with large tap targets, offline cache of today's assignments, and a duty toggle. Turning duty ON starts location sharing (permission prompt explained); turning OFF prompts for reason and returns remaining visits to the dispatcher.
  * Order list sorted by sequence from the routing optimizer; swipe actions: Navigate, Call patient (masked), Mark arrived. Tube requirements are shown as colour chips with counts, and the kit checklist verifies tubes are in the bag before leaving.
  * Cold-bag sensor data (Bluetooth) shows temperature in range; an out-of-range reading shows a banner and logs an excursion.
  * Pull-to-refresh, background sync, battery saver warnings.
* **Backend Logic & API:**
  * `GET /api/v1/dispatch/my/visits?date=`; `POST /api/v1/dispatch/duty` `{on, reason?}`; `POST /api/v1/dispatch/visits/{id}/status`; `POST /api/v1/dispatch/cold-bag/readings`; `POST /api/v1/dispatch/location`.
  * **Assignment algorithm:** dispatcher service assigns visits to riders by zone, slot, workload and skills (paediatric, difficult vein, infectious), using a vehicle routing heuristic that minimizes travel time while respecting slot windows; reassignments push to devices via notification and update ETAs for patients.
  * Visit statuses and metrics: assigned, completed, pending counters derive from the `home_visit` states (0.6); the rider's performance (on-time %, rejection rate) is calculated nightly.
  * Cold-chain: bag temperature acceptable 2–8 °C; sustained excursion > 10 min or > 10 °C creates an incident and instructs the rider to return/reject samples depending on stability rules.
  * Offline: assigned visits and patient info cached encrypted; actions queued (0.7.12); GPS continues to buffer.
  * Security: device bound to the rider; remote wipe; app requires biometrics; PHI minimal on list view (initial + area), full details after "Start visit".
* **Data, Permissions & Audit:**
  * Tables: `home_visit`, `rider_duty`, `visit_location`, `cold_bag_reading`, `kit_checklist`; permission `dispatch.rider`.
  * Audit: duty on/off, status changes, excursions.
* **Edge Cases & Validation:**
  * Rider accidentally marks arrived far away: geofence mismatch prompts confirmation.
  * Visit cancelled while en route: push alert with reason; route re-optimized.
  * Patients not answering: system tracks 3 call attempts, then `NO_ANSWER` and informs the patient and dispatcher.

---

## Page 54: Phlebotomist Bedside Collection & Barcode Scan Workflow (Phlebotomist App)

* **Screen Title:** PATIENT VERIFICATION, BEDSIDE PHLEBOTOMY & SPECIMEN SCAN
* **Target Patient Context:** `Sajjad Mehmood (Age: 52Y / M)` | Visit ID: `HV-2026-0912`
* **Bedside 3-Way Identity Verification:**
  * `[✓]` Verbal Confirmation: Patient states Full Name and Date of Birth.
  * `[✓]` Order Verification: Patient confirms Fasting status (12 hours).
* **Required Specimen Collection Checklist:**
  | Tube Type | Required Draw | Target Investigation | Pre-Printed Barcode | Scanned & Affixed at Bedside | Collection Timestamp |
  | :--- | :--- | :--- | :--- | :--- | :--- |
  | BD 3.5ml Gold (SST Gel) | 3.0 ml Blood | Fasting Lipid Profile | `BC-88912-01` | `✔ Scanned (F4)` | 12:48 PKT |
  | BD 2.0ml Grey (Fluoride) | 2.0 ml Blood | Fasting Blood Glucose | `BC-88912-02` | `✔ Scanned (F4)` | 12:49 PKT |
* **Sampling Procedure & Vein Quality Notes:**
  * Puncture Site: `Left Antecubital Fossa (Median Cubital Vein)`
  * Procedure Note: `Smooth venipuncture; first attempt; no hematoma.`
  * Tourniquet Time: `< 60 Seconds (Compliant with ISO 15189 standard)`
* **Cold Storage Transfer:**
  * Specimen placed into Cold-Chain Transport Carrier Bag #08.
  * Carrier Temp at Insertion: `3.9°C`.
* **Patient Digital Signature Confirmation:**
  * `[ Sign on Glass Pad: Sajjad Mehmood ]`
* **Action Buttons:**
  * `[ Complete Collection & Notify Lab Reception ]` | `[ Report Difficult Draw / Refusal ]`


#### Logic Specification - Page 54 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Wizard: verify identity (name + DOB verbal, ID check optional), confirm fasting/medication notes, scan each tube barcode (camera or Bluetooth scanner), record volume/site/tourniquet time, place tube in cold bag, capture patient signature (touch), finish.
  * The scan step highlights the next expected tube; scanning an out-of-order tube is allowed only if it belongs to the visit; a barcode from another patient triggers a blocking error with vibration.
  * Tourniquet timer starts at venipuncture start button; stops when blood flow established; > 60 s displays a warning and requires a note (ISO 15189 pre-analytical).
  * Cash collection (if cash on collection): amount input, change calculator, receipt printed to a portable printer or sent by WhatsApp.
  * `Report Difficult Draw / Refusal` records attempts, reason, and notifies dispatcher.
* **Backend Logic & API:**
  * `GET /api/v1/dispatch/visits/{id}`; `POST /api/v1/dispatch/visits/{id}/identity-check`; `POST /api/v1/dispatch/visits/{id}/collect` `{tubes[{barcode, volume_ml, site, collected_at}], tourniquet_sec, notes, signature_key, carrier_temp}`; `POST /api/v1/dispatch/visits/{id}/payment` `{method:'CASH', amount}`; `POST /api/v1/dispatch/visits/{id}/complete`.
  * Validation: each barcode must belong to the visit's order and tube type must match requirement; volumes ≥ minimum; fasting status recorded against test requirements (if a fasting test and patient not fasting, a warning is logged and the pathologist is informed).
  * On completion: specimen events `COLLECTED` with GPS stamp and carrier temperature; a handover task for the courier or lab; the lab TAT begins at handover (0.7.13). The patient is notified with ETA of report.
  * Cash payments on collection post to the rider's float (reconciled at shift end into a drawer session); receipts are numbered from a pre-allocated block for offline use.
  * Failed draw: after 2 unsuccessful attempts the rider must stop and requests a senior; refusal marks order lines `CANCELLED` (refund/credit rules apply).
  * Patient signature stored as an image with hash and attached to the visit record.
* **Data, Permissions & Audit:**
  * Tables: `home_visit`, `specimen`, `specimen_event`, `identity_check`, `payment`, `signature`; permissions `specimen.collect`, `payment.receive` (field cash).
  * Audit: identity verification content, collection, cash receipts, refusals.
* **Edge Cases & Validation:**
  * Duplicate barcode scanned twice is ignored with alert; wrong tube type warns and requires override with reason.
  * Offline collection stores everything locally and uploads on connectivity; the lab sees `IN_TRANSIT (unsynced)` only after sync.
  * Minors: guardian signs; the guardian's name is recorded.

---

## Page 55: Insurance & Corporate Client B2B Billing Portal (Finance / Accounts)

* **Header:** CORPORATE CLIENT ACCOUNTS, INSURANCE DIRECT BILLING & PANEL RCM
* **Corporate Client Profile:** `Packages Limited (Employee Annual Wellness Panel #CORP-014)`
* **Billing Overview:**
  * Active Corporate Panel Accounts: 18 Organizations | Total Outstanding B2B Claims: PKR 1,845,000
  * Current Billing Period: `October 2026 Consolidated Invoicing`
* **Corporate Diagnostic Invoicing Ledger (Packages Ltd):**
  | Employee ID | Employee Full Name | Date of Draw | Approved Test Package | Contract Rate (PKR) | Claim Status | Insurer Ref / Pre-Auth | Co-Pay Collected |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `PKG-4412` | Asim Zafar | 24 Oct 2026 | Executive Wellness Tier 1 | 4,500.00 | `Approved` | `EFU-HL-99214` | 0.00 |
  | `PKG-4418` | Naveed Akhtar | 25 Oct 2026 | Basic Screening Tier 2 | 2,200.00 | `Approved` | `EFU-HL-99218` | 0.00 |
  | `PKG-4422` | M. Usman | 26 Oct 2026 | Executive Wellness Tier 1 | 4,500.00 | `Approved` | `EFU-HL-99222` | 0.00 |
  | `PKG-4429` | Salman Butt | 28 Oct 2026 | Cardiac Panel Add-on | 3,800.00 | `Pending Audit` | `EFU-HL-99230` | 0.00 |
* **Consolidated Monthly Invoice Generator:**
  * Total Employees Tested: `48 Personnel` | Consolidated Billed Value: `PKR 184,200.00`
  * Applied Corporate Discount (15% Contractual): `- PKR 27,630.00`
  * **Net Corporate Invoice Total:** `PKR 156,570.00`
* **Claim Submission & Export Actions:**
  * `[ Generate Consolidated PDF Corporate Invoice ]` | `[ Export HL7 837 Electronic Insurance Claim Batch ]` | `[ Record B2B Payment Receipt ]`


#### Logic Specification - Page 55 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Client selector with contract summary (rate card, discount, payment terms). Ledger table has filter by status and period; selecting rows enables batch approve/dispute. Claim status chips: `Draft`, `Submitted`, `Approved`, `Rejected`, `Pending Audit`, `Paid`.
  * Invoice generator preview shows lines, discounts, taxes and totals with reconciliation checks (sum of employee claims = invoice). Export dialogs list included claims and file format.
  * Rejection reasons workflow: choose reason code, correct data, resubmit; history timeline per claim.
* **Backend Logic & API:**
  * `GET /api/v1/b2b/clients/{id}`; `GET /api/v1/b2b/claims?client=&period=&status=`; `POST /api/v1/b2b/claims/{id}/submit|approve|reject|resubmit`; `POST /api/v1/b2b/invoices/generate` `{client, period}`; `POST /api/v1/b2b/payments`; `POST /api/v1/b2b/claims/export` `{format}`.
  * **Claim creation:** at order registration, patient is linked to the corporate account via employee ID; the order lines are priced using the contract rate; eligibility check (`active`, benefit package, annual limits, pre-authorization number). Pre-auth required lines without number go `PENDING_AUDIT`.
  * Consolidated invoice: sums approved claims in the period at contract rates; contractual discount applied at invoice level (sample: 184,200 × 15 % = 27,630; net 156,570); tax per client config; invoice due date from payment terms; ageing for B2B receivables tracked separately (0.7.13 buckets).
  * Claim export formats: the screen mentions an "HL7 837" claim; in practice, X12 837 (professional) or the insurer's JSON/CSV spec; the export layer supports pluggable formats per payer. Remittance advice (835/CSV) import reconciles payments to claims and flags short-pays.
  * Co-pay collected at the desk is recorded on the invoice; the corporate portion remains receivable.
  * Revenue recognition: corporate revenue is recognized when the report is released; cash when payment is received (accrual accounting).
* **Data, Permissions & Audit:**
  * Tables: `corporate_client`, `contract`, `claim`, `claim_line`, `b2b_invoice`, `remittance`; permissions `b2b.manage` (FI, SA), `b2b.read` (LA).
  * Audit: claim status transitions, invoice generation, payments, contract changes.
* **Edge Cases & Validation:**
  * Duplicate claims for the same employee/test/date are blocked.
  * Claims older than the contract's filing window (e.g. 90 days) are flagged as late.
  * Currency, tax and rounding follow 0.1 rules; per-line rounding to avoid mismatches.

---

## Page 56: Multi-Branch Financial Consolidation & P&L Statement (Super Admin / Accounts)

* **Screen Title:** ENTERPRISE FINANCIAL CONSOLIDATION & MONTHLY PROFIT & LOSS (P&L)
* **Reporting Period:** `October 2026 (Full Month Closed)` | Currency: `PKR`
* **Enterprise Consolidated Revenue Streams:**
  | Revenue Stream | Lahore Main Hub | Gulberg Branch | Karachi Central | Islamabad Branch | Multan Branch | Consolidated Enterprise |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Walk-in Patient Cash & Cards** | 12,450,000 | 4,820,000 | 9,840,000 | 5,420,000 | 1,840,000 | **34,370,000** |
  | **Home Sampling Collections** | 2,120,000 | 1,450,000 | 1,890,000 | 850,000 | 220,000 | **6,530,000** |
  | **Corporate & Insurance Panels** | 3,450,000 | 890,000 | 2,840,000 | 1,200,000 | 380,000 | **8,760,000** |
  | **Gross Diagnostic Inflow** | 18,020,000 | 7,160,000 | 14,570,000 | 7,470,000 | 2,440,000 | **PKR 49,660,000** |
* **Enterprise Operating Expenditures (OPEX):**
  * Diagnostic Reagents & Analyzer Consumables: `PKR 6,450,000 (13.0% of revenue)`
  * Referring Doctor Commissions Disbursed: `PKR 5,840,000 (11.8% of revenue)`
  * Clinical Staff & Technologist Payroll: `PKR 11,200,000`
  * Facility Rent, Utilities & Generator Diesel: `PKR 4,850,000`
  * Courier Logistics, Bio-waste & Maintenance: `PKR 1,640,000`
  * **Total Enterprise Expenditures:** `PKR 29,980,000`
* **Net Profit & Operational Margin:**
  * **Operating Profit (EBITDA; before depreciation, interest & tax):** `PKR 19,680,000 (39.6% Net Operating Margin)`
* **Financial Action CTAs:**
  * `[ Export Board of Directors Financial Deck ]` | `[ Download Branch Comparative CSV ]` | `[ Lock Month Ledger ]`


#### Logic Specification - Page 56 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Period selector (month close view) with comparison to prior month/year. Matrix cells drill down to transactions; export options for Board deck (PDF/PPT) and CSV. Locked months display a lock icon and are read-only; unlocked months show a "Provisional" tag.
  * The `Lock Month Ledger` action presents a pre-close checklist (all drawers closed, settlements posted, accruals complete, payroll entered); items failing are blockers. Requires ✱ approval.
  * Expense entries can be drilled to categories and cost centers; user can add manual journal entries with attachments (finance role).
* **Backend Logic & API:**
  * `GET /api/v1/finance/consolidation?period=2026-10`; `POST /api/v1/finance/periods/{period}/lock` ✱; `POST /api/v1/finance/journals` ; `GET /api/v1/finance/pnl?period=&branches=`.
  * Consolidation: revenue streams from the ledger by `source` (walk-in, home, corporate) and branch; intercompany transfers (reference-lab work between branches) are eliminated: the receiving branch records cost, the originating branch revenue with a transfer-pricing rule; the consolidated view shows net of eliminations.
  * Metrics: reagents % = reagent cost ÷ gross inflow; commissions = disbursed commissions (sample: PKR 5,840,000, 11.8 %); the P&L uses the accrual basis (accrued commissions and reagent consumption) and discloses cash vs accrual differences. "EBITDA" in the sample equals revenue minus operating expenses (no depreciation/amortization listed); once depreciation and interest are entered, the statement shows EBITDA, EBIT, and Earnings Before Tax separately.
  * Revenue = net of discounts, refunds and write-offs; in the sample the "Gross Diagnostic Inflow" is a billing/collection figure (before commissions). Operating margin = operating profit ÷ revenue = 19,680,000 ÷ 49,660,000 = 39.6 %.
  * Locking a period freezes the ledger (no inserts with posting date in the period); corrections post to the next open period with reference. Unlocking requires SA + reason and re-closes through the checklist.
  * Currency: PKR only; multi-currency supported via exchange rate table if the tenant has foreign branches.
  * Franchise: royalty/revenue-share is calculated by contract and shown as an expense line for franchisee statements.
* **Data, Permissions & Audit:**
  * Tables: `ledger_entry`, `gl_account`, `cost_center`, `journal`, `period_lock`; permissions `finance.consolidation.read` (SA, FI), `finance.period.lock` ✱.
  * Audit: lock/unlock, manual journals, exports.
* **Edge Cases & Validation:**
  * Totals use sums of rounded entries; the matrix verifies column totals equal row totals (a reconciliation check badge appears).
  * Data from branches that failed to close is flagged "Incomplete" and prevents locking.
  * Board export includes metadata (generated by, time, locked/provisional).

---

## Page 57: Universal Staff Authentication, MFA & Biometric Gateway (Universal)

* **Screen Title:** SECURE USER AUTHENTICATION & SINGLE SIGN-ON (SSO) GATEWAY
* **Authentication Portal:** `https://lims.medlab.pk/auth/login`
* **Input Credentials Card:**
  * Username / Staff Employee ID: `[ EMP-2015 ]`
  * Password: `[ •••••••••••••••• ]`
  * Select Facility Context: `[ Lahore Main Processing Hub (BR-01) ▼ ]`
  * Security Checkbox: `[✓] I certify that I am accessing this system from an authorized clinical workstation.`
* **Two-Factor Authentication (MFA) Prompt:**
  * Verification Code Required:
  * "Enter the 6-digit verification code generated by your Authenticator App (Google Authenticator / Duo) or sent to 0300-***9214."
  * Input Field: `[ 8 4 9 2 0 1 ]`
* **Biometric Hardware Alternative (Bench Kiosks):**
  * `[ Scan Thumbprint on Optical Scanner (F12) ]`
* **Security & Session Policy Notice:**
  * Session auto-locks after 15 minutes of inactivity on bench terminals.
  * Unauthorized access to patient health data is prosecutable under Pakistan Electronic Crimes Act (PECA 2016) and PHC regulations.
* **Actions:**
  * `[ Sign In to Workstation (Enter) ]` | `[ Reset Forgotten Password ]` | `[ Emergency IT Helpdesk ]`


#### Logic Specification - Page 57 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Single entry point for all roles. Staff enter ID + password, select facility from branches they can access (default last used). After first factor the MFA step appears with a 6-digit field (auto-advance, paste support, 30 s countdown to resend OTP). Biometric option is shown only on registered kiosk devices.
  * Error messages are non-enumerating ("Invalid credentials or locked account"). After failures the UI shows remaining attempts only on MFA, never on the password stage.
  * "Authorized workstation" checkbox is recorded as acknowledgement; the policy notice is shown; links to reset password and IT helpdesk.
  * Keyboard accessible; password field supports show/hide; browsers' password managers are allowed.
* **Backend Logic & API:**
  * `POST /api/v1/auth/login` `{identifier, password, branch_id, workstation_id}` → `{mfa_required, challenge_id}`; `POST /api/v1/auth/mfa/verify` `{challenge_id, code|biometric_assertion}`; `POST /api/v1/auth/refresh`; `POST /api/v1/auth/logout`; `POST /api/v1/auth/password/reset-request|reset`.
  * Rules per 0.3.1: Argon2id verification with constant-time compare; lockout and rate limits; branch must be in the user's scope; workstation must be registered for bench terminals (device certificate or ID); session bound to workstation and IP range policy.
  * MFA: TOTP validated with ±1 step and replay protection (one-time use per step); SMS OTP stored hashed with expiry 5 minutes; biometrics validated on the kiosk against the enrolled template, producing a signed assertion.
  * Risk-based checks: new device/location or impossible travel triggers step-up or admin notification; after-hours logins by non-rostered staff are flagged.
  * On success: issue tokens, create `session` record (device, IP, user agent), write audit event; return role-based landing route (technologist → Page 19 if not clocked in).
  * Password reset: single-use token sent to registered email/phone, 15-minute expiry; resets revoke all sessions.
  * Failed attempts logged without storing the entered password; suspicious spikes alert security.
* **Data, Permissions & Audit:**
  * Tables: `user`, `session`, `mfa_device`, `login_attempt`, `workstation`; no permission needed (public endpoint with rate limits).
  * Audit: success/failure, MFA events, password resets, lockouts.
* **Edge Cases & Validation:**
  * Clock drift on TOTP: user guided to sync device time; server tolerance ±1 step only.
  * SMS delivery failure: fallback to voice OTP or admin-assisted reset.
  * Idle session lock on bench terminals shows a PIN re-entry screen instead of full logout (0.3.1).

---

## Page 58: Universal User Settings, Security & Preferences (Universal)

* **Header:** ACCOUNT SETTINGS, SECURITY TOKENS & SYSTEM PREFERENCES
* **User Profile Summary:**
  * User: `Zubair Hassan` | Role: `Senior Lab Technologist` | Employee ID: `EMP-2015`
  * Email: `z.hassan@medlab.pk` | Phone: `0300-8812901`
* **Security & Credential Management:**
  * Change Password: Current Password `[ •••••••• ]` | New Password `[ •••••••••••••••• ]`
  * Two-Factor Authentication Status: `Enabled (SMS & TOTP App)` `[ Reconfigure MFA ]`
  * Active Sessions:
    * `Hematology Bench PC 1 (192.168.1.88) - Active Now`
    * `Mobile Device Samsung A52 - Last active 2 hours ago`
* **Clinical Interface Display Preferences:**
  * Worklist Refresh Frequency: `(●) 5 Seconds (Real-time) ( ) 30 Seconds ( ) Manual`
  * High-Contrast Critical Colors: `[✓] Enabled (Red/Amber/Green enhanced for bench screens)`
  * Audio Alerts for STAT Samples: `[✓] Enabled (Chime alert on inbound STAT tube)`
* **Action CTAs:**
  * `[ Save Preference Changes ]` | `[ Terminate All Other Sessions ]` | `[ Back to Workbench ]`


#### Logic Specification - Page 58 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Settings grouped (Profile, Security, Display, Notifications). Each group saves independently with inline success feedback. Password change enforces strength meter and policy rules; the new password cannot equal the last 5.
  * Session list with device/IP/location and `Terminate` buttons; `Terminate All Other Sessions` confirms and logs out others immediately.
  * Display preferences apply instantly (client) and are persisted per user; "worklist refresh frequency" affects polling vs socket subscription (Real-time uses socket + 5 s fallback); high-contrast and audio alerts are accessibility settings.
  * Language and time-format selection; font size.
* **Backend Logic & API:**
  * `GET/PATCH /api/v1/me`; `POST /api/v1/me/password`; `GET /api/v1/me/sessions`; `DELETE /api/v1/me/sessions/{id}`; `POST /api/v1/me/sessions/terminate-others`; `GET/PUT /api/v1/me/preferences`; `POST /api/v1/me/mfa/*`.
  * Password policy and history enforced server-side; changing password revokes other sessions optionally. MFA reconfiguration requires current password + existing factor; at least one factor must remain active.
  * Preferences stored as JSON with schema validation; some preferences are admin-locked (for example critical alert sounds cannot be disabled for technologists on STAT).
  * Profile contact changes (email/phone) require verification and notify the old contact.
  * Audit: security-relevant changes (password, MFA, session termination) are written to the audit log; preferences are not audited.
* **Data, Permissions & Audit:**
  * Tables: `user`, `session`, `user_preference`, `mfa_device`; permissions: self-service for all authenticated users.
* **Edge Cases & Validation:**
  * Attempting to terminate the current session logs the user out gracefully.
  * Disabling real-time refresh on a bench with STAT workload shows a warning.
  * Role and employee ID are read-only (managed by admins).

---

## Page 59: Platform Error, Offline Mode & Maintenance States (Universal)

* **Screen Title:** SYSTEM STATUS, OFFLINE CACHE & ERROR CONTINGENCY CONSOLE
* **State 1: Offline Local Cache Active (Network Interruption):**
  * Banner (Flashing Amber): "OFFLINE MODE ENGAGED — Local Network Connectivity Disrupted. System operating on Local SQLite Buffer."
  * Local Cache Count: `14 Inbound Test Results Queued Locally`
  * Data Integrity Guarantee: "Continue entering observations. All records are cryptographically stored locally and will automatically synchronize with cloud central database upon connection restoration."
* **State 2: 404 - Clinical Resource Not Found:**
  * Heading: "SPECIMEN OR RECORD NOT LOCATED"
  * Subtitle: "The requested Specimen Barcode, MR Number, or Patient File does not exist or has been archived."
  * Fast Recovery Search: `[ Scan Another Barcode ]` | `[ Return to Active Worklist ]`
* **State 3: 500 - Server Exception Contingency:**
  * Heading: "DIAGNOSTIC SUBSYSTEM ENCOUNTERED AN EXCEPTION"
  * Incident Log Reference: `ERR-2026-1105-9941` (Auto-reported to DevOps on-call engineer).
  * Emergency Manual Protocol: "Refer to Physical Paper Downtime SOP (SOP-ADM-18). Use manual requisition slips until restored."
* **Actions:**
  * `[ Retry Connection ]` | `[ View Offline Synchronizer Queue ]` | `[ Call 24/7 IT Hotline ]`


#### Logic Specification - Page 59 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Global connectivity monitor: heartbeat every 10 s and on failed requests; two consecutive failures switch to Offline Mode. A persistent amber banner shows queue length; a sync drawer lists queued actions with status and allows retry/discard (discard requires reason for clinical actions and is audited).
  * In Offline Mode, only permitted actions remain enabled (0.7.12); disabled controls show a tooltip "Needs connection". Local drafts are marked with a "Not yet synced" badge until the server confirms.
  * 404/500 pages show a correlation ID with a copy button; the 500 page includes a prominent downtime-procedure link. Maintenance mode page shows planned window and contact info; staff with maintenance-bypass roles can still log in.
* **Backend Logic & API:**
  * `GET /api/v1/health/ping` (lightweight); `POST /api/v1/sync/batch` `{actions[]}` with per-action results `{client_id, status: APPLIED|CONFLICT|REJECTED, reason}`; `GET /api/v1/system/maintenance`.
  * Sync processing: actions are applied in client sequence per entity; each uses its idempotency key; business rules re-validated (e.g., a result entered offline for a specimen that was rejected meanwhile returns `CONFLICT`); conflicts never overwrite server data and are kept for human resolution.
  * Local encryption: SQLCipher key derived from the user session and device key; local data is wiped on logout after sync or kept encrypted for up to 24 h for unsynced items.
  * Error handling: server errors produce an incident ID (`ERR-<date>-<n>`), log stack trace and request context (no PHI), alert on-call via the monitoring system; circuit breakers prevent cascading failures; the API returns structured errors (0.4).
  * Maintenance windows are scheduled with notice (banner 24 h, 1 h), read-only mode available for reads during upgrade; DB migrations are backward compatible (expand/contract).
  * Downtime log: periods of offline/maintenance are recorded for QMS evidence and linked to back-entry records created later.
* **Data, Permissions & Audit:**
  * Tables: `sync_action`, `sync_conflict`, `maintenance_window`, `error_event`; permission: none (system screen).
  * Audit: offline entries are tagged `offline=true` with original and sync times; discards and conflicts are logged.
* **Edge Cases & Validation:**
  * Clock skew > 5 minutes between device and server flags offline entries for supervisor review.
  * Browser storage purge: the app warns before logout when unsynced items exist.
  * If the local queue exceeds capacity (e.g. 1,000 actions), the app blocks new non-urgent entries and instructs manual downtime procedure.

---

## Page 60: Public Tamper-Proof Credential & QR Verification Engine (Public / Universal)

* **Screen Title:** PUBLIC REPORT AUTHENTICATION & TAMPER-PROOF VERIFICATION PORTAL
* **Public URL:** `https://verify.medlab.pk`
* **Verification Input Box:**
  * Input: `Enter 12-Character Report Security Passcode or Scan Document QR...`
  * Queried Security Code: `MED-7K3Q-M9TX` `[ Verify Report Authenticity ]`
* **Verified Document Record Output Display:**
  * Document Status: `✔ OFFICIAL VERIFIED RECORD (Authentic & Unaltered)`
  * Issuing Facility: `MedLab Diagnostics - Lahore Main Processing Hub`
  * Patient Identifier: `Muhammad Ali (Age: 38Y / Gender: Male)`
  * Permanent Medical Record Number: `MR-004521`
  * Date of Collection: `05 Nov 2026 11:30 PKT` | Date of Verification: `05 Nov 2026 14:15 PKT`
  * Verifying Clinical Pathologist: `Dr. Shireen Akram, MBBS, M.Phil, FRCPath (PMDC # 12890-P)`
* **Verified Clinical Data Snapshot:**
  | Test Name | Result | Unit | Reference Range | Status |
  | :--- | :--- | :--- | :--- | :--- |
  | Hemoglobin | `14.2` | g/dL | 13.5 - 17.5 | `Normal` |
  | Total Leukocyte Count | `8.4` | 10^3/uL | 4.0 - 11.0 | `Normal` |
  | Platelet Count | `245` | 10^3/uL | 150 - 450 | `Normal` |
  | Serum ALT (SGPT) | `36` | U/L | `< 41` | `Normal` |
  | Serum Total Bilirubin | `0.8` | mg/dL | `0.2 - 1.2` | `Normal` |
  | Serum Total Cholesterol | `198` | mg/dL | `< 200` | `Normal` |
* **Anti-Fraud Security Watermark:**
  * Digital Hash: `SHA256: d8e8fca2dc6b129657f228f... (Matched Central Enterprise Blockchain Ledger)`
  * Security Statement: "This public ledger verification confirms that the physical paper or PDF presented corresponds exactly with the clinical database of MedLab Diagnostics."
* **Action CTAs:**
  * `[ Download Tamper-Proof Cryptographic Certificate ]` | `[ Report Fraudulent Alteration ]`


#### Logic Specification - Page 60 (Frontend, Backend & Data)

* **Frontend Logic:**
  * Public, unauthenticated page with minimal JS, mobile-first, bilingual. Accepts typed code (auto-format `MED-XXXX-XXXX`, case-insensitive, ambiguous characters rejected) or QR scan deep-link (`/v/<code>`). CAPTCHA appears after 5 failed attempts.
  * Result states: **Verified**, **Superseded** (shows link to newest version if the viewer has the code), **Revoked**, **Not found**; each with a distinct icon and text. The page never reveals whether a code format is "close".
  * A clear privacy notice states what is displayed. The data snapshot shows only tests flagged for public view (patient consent or tenant policy), otherwise a summary "Report authentic" without values.
  * `Report Fraudulent Alteration` opens a form (code, reporter contact, description) that reaches the compliance team.
* **Backend Logic & API:**
  * `GET /api/v1/public/verify/{code}` (rate limited 30/min/IP, CAPTCHA token required after threshold); `POST /api/v1/public/fraud-reports`; `GET /api/v1/public/verify/{code}/certificate.pdf`.
  * Lookup uses the unique `security_code`; response includes status, issuing facility, collection/verification dates, pathologist name and registration, a masked patient identifier (initials/age/sex; full name only with policy+consent), and the data snapshot if allowed. The document hash (`sha256`) is compared with the stored value, and the response includes the first 16 hex characters for visual confirmation; users can upload the PDF to verify the exact hash (client-side hashing, then hash sent to server, so file contents are not uploaded).
  * Integrity: every release writes the report hash into the audit chain (0.7.9), and the public hash is the same value; "Blockchain ledger" in the UI refers to this tamper-evident chain with external anchoring.
  * Status logic: `RELEASED/AMENDED(latest)` → verified; `SUPERSEDED` → shows notice and the date of the replacement; `REVOKED` → shows revoked with reason category; unknown → generic not found.
  * Certificate PDF: signed verification certificate containing code, status, timestamp of verification, hash; includes a unique verification event ID.
  * Anti-scraping: sequential code guessing is infeasible (entropy ≈ 31^8 ≈ 8.5 × 10^11); responses constant-time; logs of lookups (code hash, IP, timestamp) retained 12 months.
  * Fraud report: creates an incident (Page 18) of category `Document integrity`, notifies compliance, and may mark the code `UNDER_REVIEW` (verification page then shows "Under review").
* **Data, Permissions & Audit:**
  * Tables: `report`, `report_version`, `verification_log`, `fraud_report`; public endpoint with rate limiting and WAF.
  * Audit: verification events do not store result data; fraud reports and status changes are audited.
* **Edge Cases & Validation:**
  * Codes remain valid for the legal retention period; after retention expiry the page states "Record archived – contact the laboratory".
  * Patients may disable public data snapshot for their reports; verification still confirms authenticity.
  * Time shown in PKT with UTC in tooltip.

---
