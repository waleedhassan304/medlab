# -*- coding: utf-8 -*-
"""
Full Screen Specification Builder for MedLab LIMS.
Appends all 60 pages formatted precisely like dep_screen_specifications.md
"""
import os

OUT_PATH = r"D:\Lab software\lab_screen_specifications.md"

def append_text(text):
    with open(OUT_PATH, "a", encoding="utf-8") as f:
        f.write(text)

pages = []

# ================= PAGE 1 =================
pages.append("""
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
  * **Test Volumes Processed:** 4,892 Tests `(3,940 Routine | 812 STAT | 140 Outsourced Reference)`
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
  * **STAT Critical Escalation:** Patient MR-004518 Troponin-I `4.82 ng/mL` unconfirmed by Dr. Farhan after 25 mins. Telephonic redial engaged.
* **Master System Action Buttons:**
  * `[ Download Enterprise PDF Report ]` | `[ Export Financial CSV ]` | `[ System Health Diagnostics ]` | `[ Emergency Broadcast ]`

---
""")

# ================= PAGE 2 =================
pages.append("""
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

---
""")

# ================= PAGE 3 =================
pages.append("""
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

---
""")

# ================= PAGE 4 =================
pages.append("""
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
  * Deductions: Minus Reagent Cost `[ No ]` | Minus Disposable Sampling Kit (PKR 80) `[ Yes ]`
  * Cap Limit: Maximum commission per single high-ticket test: `PKR 1,500`
  * Valid Dates: `01 Jan 2026` to `31 Dec 2026` | Auto-renewal: `[ Checked ]`
* **Automated Audit Safeguards:**
  * Rule Change Log: "Super Admin updated Dr. Bilal Ahmed rate from 20% to 15% on 01 Oct 2026 to conform with QMS."
* **Action Buttons:**
  * `[ + Add Doctor Commission Rule ]` | `[ Run Audit Compliance Scan ]` | `[ Export Doctor Rate Agreements ]`

---
""")

# ================= PAGE 5 =================
pages.append("""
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
  OBR|1|ORD-9821|SYS-0912|58410-2^Complete Blood Count^LN|||20261105125500|||||||||DOC-0012^Dr Asif Khan
  OBX|1|NM|718-7^Hemoglobin^LN||14.2|g/dL|13.5-17.5|N|||F|||20261105131500|SYS_XN_01
  OBX|2|NM|6690-2^Leukocytes^LN||8.4|10*3/uL|4.0-11.0|N|||F|||20261105131500|SYS_XN_01
  OBX|3|NM|777-3^Platelets^LN||245|10*3/uL|150-450|N|||F|||20261105131500|SYS_XN_01
  ```
* **Message Routing Rules:**
  * Automatic Match by Barcode / Specimen ID (OBR-2 / OBR-3 mapped to Sample Tube ID).
  * Auto-populate Pending Worklist with verification status: `Auto-Populated (Awaiting Tech Review)`.
* **Action CTAs:**
  * `[ Test Instrument Ping ]` | `[ View Error Dead-Letter Queue (3) ]` | `[ Download Interoperability Audit Log ]`

---
""")

# ================= PAGE 6 =================
pages.append("""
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

---
""")

# ================= PAGE 7 =================
pages.append("""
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

---
""")

# ================= PAGE 8 =================
pages.append("""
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

---
""")

# ================= PAGE 9 =================
pages.append("""
## Page 9: Weekly Shift Management & Schedule Builder (Lab Administrator)

* **Header:** SHIFT MANAGEMENT, ROTATION PLANNER & BENCH ALLOCATION ENGINE
* **Schedule Configuration Bar:**
  * Active Week: `02 Nov 2026 - 08 Nov 2026` | Department: `[ All Laboratory Benches ▼ ]`
  * Status: `● Published & Live to Staff Mobile Devices` | Minimum Staffing Requirement: `4 Techs + 1 Pathologist / Shift`
* **Shift Calendar Grid (Department: Hematology & Accessioning):**
  | Staff Member | Monday 02 | Tuesday 03 | Wednesday 04 | Thursday 05 (Today) | Friday 06 | Saturday 07 | Sunday 08 |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | **Zubair Hassan** (Sr. Tech) | `M (07-15) Hem` | `M (07-15) Hem` | `M (07-15) Hem` | `M (07-15) Hem [Active]` | `M (07-15) Hem` | `OFF` | `OFF` |
  | **Nadia Khalid** (Technologist) | `M (07-15) Bio` | `M (07-15) Bio` | `M (07-15) Bio` | `M (07-15) Bio [Active]` | `E (15-23) Bio` | `M (07-15) Bio` | `OFF` |
  | **Rashid Minhas** (Technician) | `E (15-23) Hem` | `E (15-23) Hem` | `E (15-23) Hem` | `E (15-23) Hem [Upcoming]`| `E (15-23) Hem` | `E (15-23) Hem` | `OFF` |
  | **Sajid Vohra** (Night Tech) | `N (23-07) All` | `N (23-07) All` | `N (23-07) All` | `N (23-07) All [Upcoming]`| `OFF` | `N (23-07) All` | `N (23-07) All` |
  | **Omer Farooq** (Accessioning) | `M (07-15) Acc` | `M (07-15) Acc` | `M (07-15) Acc` | `M (07-15) Acc [Active]` | `M (07-15) Acc` | `OFF` | `OFF` |
* **Shift Conflict & Compliance Auto-Check:**
  * Double-booking errors: `0 Detected`
  * Rest period between shifts: `All > 12 Hours (Compliant with Pakistan Labor & PHC MSDS)`
  * Overtime warnings: `Rashid Minhas scheduled for 46 hours this week (Threshold: 48h)`
* **Shift Swap Request Inbox (1 Pending Review):**
  * Requester: `Nadia Khalid` requests swap with `Faiza Batool` on Friday 06 Nov (Evening for Morning).
  * Impact: Department coverage maintained (Bio bench occupied).
  * Action: `[ Approve Swap ]` | `[ Reject Swap ]`
* **Publishing Controls:**
  * `[ + Add Custom Shift Row ]` | `[ Copy Previous Week ]` | `[ Auto-Assign AI Rotation ]` | `[ Export PHC Roster PDF ]`

---
""")

# ================= PAGE 10 =================
pages.append("""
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

---
""")

# ================= PAGE 11 =================
pages.append("""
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
  * Physical Cash Counted in Drawer #1: `PKR 280,000`
  * System Calculated Cash Requirement: `PKR 280,000`
  * Variance: `PKR 0.00 (Balanced / Zero Discrepancy)`
  * Petty Cash Disbursed from Drawer: `PKR 3,500` *(Logged: Emergency Distilled Water Purchase - Receipt #441)*
* **Refunds & Billing Cancellations Logged:**
  * Refund #RF-12: `Muhammad Bilal (MR-004410)` - PKR 1,800 (Fasting Lipid cancelled by patient prior to sample draw - Approved by Admin).
* **Sign-Off & Handover Formalities:**
  * Cash Deposited to Safe Bag Code: `SAFE-LHR-9921`
  * Bank Courier Pickup Scheduled: `15:30 Allied Bank Cash Van`
* **Action CTAs:**
  * `[ Close & Seal Shift Financial Drawer ]` | `[ Print Bank Deposit Slip ]` | `[ Export Full Audit Reconciliation PDF ]`

---
""")

# ================= PAGE 12 =================
pages.append("""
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

---
""")

# ================= PAGE 13 =================
pages.append("""
## Page 13: Doctor & Referral Commission Ledger (Lab Administrator / Finance)

* **Header:** REFERRING DOCTOR COMMISSION LEDGER & PARTNER BALANCE SHEET
* **Monthly Partner Performance Summary:**
  * Total Referring Doctors Registered: 320 Clinicians
  * Active Partners This Month: 142 Clinicians
  * Total Referral Billing Generated (MTD): PKR 3,840,000
  * Accrued Commission Payable: PKR 482,500 `(12.56% Effective Revenue Share)`
  * Commission Disbursed (MTD): PKR 240,000 | Pending Settlement: PKR 242,500
* **Doctor Commission Statement Table:**
  | Doctor ID | Clinician Name | Specialization / Clinic | Patients Referred (MTD) | Gross Referral Value (PKR) | Rate Structure | Accrued Commission (PKR) | Paid Out (PKR) | Pending Balance (PKR) | Last Settlement Date | Action |
  | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
  | `DOC-0012` | Dr. Asif Khan | Consultant Physician, LHR | 48 | 148,000 | 15% Net | 22,200 | 10,000 | **12,200** | 15 Oct 2026 | `[ Settle ]` `[ Statement ]` |
  | `DOC-0045` | Dr. Sara Malik | Gynecologist, City Clinic | 62 | 210,000 | Flat PKR 250 | 15,500 | 15,500 | **0** | 01 Nov 2026 | `[ History ]` `[ Statement ]` |
  | `DOC-0108` | Dr. Bilal Ahmed | General Surgeon, KHI | 34 | 185,000 | 12% Net | 22,200 | 0 | **22,200** | 01 Oct 2026 | `[ Settle ]` `[ Statement ]` |
  | `DOC-0211` | Dr. Qasim Rizvi | Family Medicine, ISB | 29 | 68,000 | Flat PKR 150 | 4,350 | 0 | **4,350** | Never | `[ Settle ]` `[ Statement ]` |
* **Individual Referral Transaction Breakdown Drawer (Dr. Asif Khan):**
  * 05 Nov 11:20 | Patient: Muhammad Ali | CBC, LFT, Lipid | Bill: PKR 5,450 | Share: 15% = `PKR 817.50`
  * 04 Nov 16:40 | Patient: Tahira Bibi | HbA1c, Renal Profile | Bill: PKR 3,200 | Share: 15% = `PKR 480.00`
  * 03 Nov 10:15 | Patient: Kamran Butt | Dengue Serology | Bill: PKR 2,100 | Share: 15% = `PKR 315.00`
* **Dispute & Audit Controls:**
  * Dispute Flag: "Dr. Asif questioned excluding PCR COVID panel from commission. System referenced Rule #CR-12 (Excluded test per QMS policy)."
* **Action CTAs:**
  * `[ Open Bulk Settlement Console ]` | `[ Generate Monthly Doctor Tax Statements ]` | `[ Export CSV Ledger ]`

---
""")

# ================= PAGE 14 =================
pages.append("""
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

---
""")

# ================= PAGE 15 =================
pages.append("""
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

---
""")

# ================= PAGE 16 =================
pages.append("""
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

---
""")

# ================= PAGE 17 =================
pages.append("""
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

---
""")

# ================= PAGE 18 =================
pages.append("""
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

---
""")

# ================= PAGE 19 =================
pages.append("""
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

---
""")

# ================= PAGE 20 =================
pages.append("""
## Page 20: Active Shift Dashboard (Laboratory Technician)

* **Top Header & Live Counters:**
  * Technologist: `Zubair Hassan` | Bench: `Hematology Station 1` | Shift Time: `07:00 - 15:00 (Elapsed: 4h 15m)`
* **Active KPI Metrics Bar:**
  * **Assigned Samples in Queue:** 23 Samples `(3 STAT Urgent | 20 Routine)`
  * **Processed This Shift:** 78 Patients / 182 Tests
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

---
""")

# ================= PAGE 21 =================
pages.append("""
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
  | `[✓]` | Fasting Blood Glucose (FBG) | Biochemistry | 2ml Sodium Fluoride (Grey)| `Received` | `BC-99214-03` | `Acceptable` |
  | `[✓]` | Urine Complete Examination | Clinical Path | 30ml Sterile Urine Cup | `Received` | `BC-99214-04` | `Clear Amber / 25ml` |
* **Aliquot Barcode Label Generation:**
  * Direct Thermal Barcode Printer: `Zebra ZD410 (Status: Ready)`
  * Label Content: `[Code128 Barcode] | MR-004521 | Ali, M. | CBC / EDTA | 05-Nov 11:15`
* **Chain of Custody Timestamp Stamp:**
  * Received at Bench: `2026-11-05 11:25:14 PKT` by `Zubair Hassan (EMP-2015)`
* **Action CTAs:**
  * `[ Print 4 Aliquot Labels & Dispatch to Benches ]` | `[ Flag Sample Condition as Defective ]` | `[ Clear Scanner ]`

---
""")

# ================= PAGE 22 =================
pages.append("""
## Page 22: Dynamic Pending Worklist (Laboratory Technician)

* **Screen Header:** DYNAMIC REAL-TIME PENDING WORKLIST — HEMATOLOGY BENCH
* **Auto-Refresh Status:** `● Live WebSocket Connected | Auto-updating every 5 seconds`
* **Worklist Filters:**
  * Priority Filter: `[ All Priorities (3 STAT, 18 Routine) ▼ ]`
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
  * Green: TAT margin > 30 minutes remaining.
  * Amber: TAT margin < 15 minutes remaining.
  * Flashing Red: TAT expired or Critical STAT.
* **Control Actions:**
  * `[ Scan Tube to Jump to Entry Screen ]` | `[ Print Worklist Batch Sheet ]` | `[ Transfer Sample to Bio Bench ]`

---
""")

# ================= PAGE 23 =================
pages.append("""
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

---
""")

# ================= PAGE 24 =================
pages.append("""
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
  | 03 Nov 07:15 | `129.8` | $+1.14\sigma$ | $1_{2s}$ Warning (Single point $> 2\sigma$)| `▲ Warning` | `EMP-2015` | Systematic check; continued |
  | 02 Nov 07:20 | `125.4` | $+0.09\sigma$ | All rules passed | `✔ In Control` | `EMP-2088` | None required |
  | 01 Nov 07:30 | `124.2` | $-0.19\sigma$ | All rules passed | `✔ In Control` | `EMP-2088` | None required |
  | 31 Oct 07:14 | `123.8` | $-0.28\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 30 Oct 07:25 | `122.1` | $-0.69\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 29 Oct 07:19 | `124.9` | $-0.02\sigma$ | All rules passed | `✔ In Control` | `EMP-2015` | None required |
  | 28 Oct 07:40 | `134.8` | $+2.33\sigma$ | $1_{3s}$ Rejection Flag Triggered | `🔴 Out of Control` | `EMP-2015` | New reagent bottle loaded & recalibrated |
  | 28 Oct 08:15 (Rerun) | `125.2` | $+0.05\sigma$ | Recalibration passed | `✔ Restored` | `EMP-2015` | Analyzer unlocked for patient testing |
* **Interactive Levey-Jennings Visual Graph:**
  * Visual plot display rendering $+3\sigma, +2\sigma, +1\sigma, \text{Mean}, -1\sigma, -2\sigma, -3\sigma$ lines with connecting points.
  * Westgard Automated Evaluation: `System Normal. Trend is Stable. No systematic 10x or 4-1s violation.`
* **Action CTAs:**
  * `[ Log Manual QC Run ]` | `[ Recalibrate Analyzer Module ]` | `[ Export Monthly QC Book for Inspection ]`

---
""")

# ================= PAGE 25 =================
pages.append("""
## Page 25: Sample Rejection & Redraw Notification Workflow (Laboratory Technician)

* **Screen Title:** SPECIMEN REJECTION, REASON CODING & REDRAW INITIATION
* **Target Specimen Dossier:**
  * Specimen Barcode: `BC-99201-01` | Accession Date: `05 Nov 12:40 PKT`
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
  * Step 1: Status of `SAMP-99201` set to `Rejected - Redraw Mandatory`.
  * Step 2: Push Alert to Front Desk Reception: "Patient Zahid Mehmood requires redraw before leaving facility."
  * Step 3: Automated SMS to Patient: "MedLab: Sample redraw needed for Zahid Mehmood due to sample clotting. Please revisit sampling counter."
  * Step 4: Redraw notification dispatched to Referring Doctor Portal (`Dr. Bilal Ahmed`).
  * Step 5: Incident automatically posted to QA Non-Conformance Register.
* **Execution Buttons:**
  * `[ Confirm Specimen Rejection & Dispatch Notifications ]` | `[ Cancel & Return to Worklist ]`

---
""")

# ================= PAGE 26 =================
pages.append("""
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

---
""")

# ================= PAGE 27 =================
pages.append("""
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

---
""")

# ================= PAGE 28 =================
pages.append("""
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
  | 12:55 | `INV-88122` | `MR-004521` | Muhammad Ali | 5,450 | JazzCash QR | 0 | `Paid` | `[ Print Receipt ]` |
  | 12:40 | `INV-88121` | `MR-004520` | Shazia Perveen | 4,200 | Cash (Partial) | 1,200 | `Partial Due`| `[ Print Receipt ]` |
* **System Broadcast Notice:**
  * "Phlebotomist Kamran Baig currently available in In-Lab Room 2. Phlebotomist Tahir out on Home Draw."

---
""")

# ================= PAGE 29 =================
pages.append("""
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

---
""")

# ================= PAGE 30 =================
pages.append("""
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

---
""")

print("Pages 1 to 30 compiled successfully.")
append_text("".join(pages))

