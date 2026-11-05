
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
  * Visual plot display rendering $+3\sigma, +2\sigma, +1\sigma, 	ext{Mean}, -1\sigma, -2\sigma, -3\sigma$ lines with connecting points.
  * Westgard Automated Evaluation: `System Normal. Trend is Stable. No systematic 10x or 4-1s violation.`
* **Action CTAs:**
  * `[ Log Manual QC Run ]` | `[ Recalibrate Analyzer Module ]` | `[ Export Monthly QC Book for Inspection ]`

---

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
  | Health Marker | Historical Baseline (Jan 2026) | Most Recent Value (Nov 2026) | Trend Status | Reference Goal |
  | :--- | :--- | :--- | :--- | :--- |
  | **HbA1c** | 6.9 % | 6.8 % | `↔ Stable` | `< 6.5 %` |
  | **Fasting Blood Glucose** | 134 mg/dL | 118 mg/dL | `🟢 Improving (-16 mg/dL)` | `70 - 100 mg/dL` |
  | **Total Cholesterol** | 224 mg/dL | 198 mg/dL | `🟢 Improving (-26 mg/dL)` | `< 200 mg/dL` |
  | **Serum ALT (SGPT)** | 48 U/L | 36 U/L | `🟢 Normalized` | `< 41 U/L` |
* **Action CTAs:**
  * `[ Download Longitudinal Health Summary PDF ]` | `[ Schedule Follow-Up Test ]`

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
  * **Earnings Before Taxes (EBITDA):** `PKR 19,680,000 (39.6% Net Operating Margin)`
* **Financial Action CTAs:**
  * `[ Export Board of Directors Financial Deck ]` | `[ Download Branch Comparative CSV ]` | `[ Lock Month Ledger ]`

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
  | Fasting Blood Glucose | `92` | mg/dL | `70 - 100` | `Normal` |
  | Serum Total Cholesterol | `198` | mg/dL | `< 200` | `Normal` |
* **Anti-Fraud Security Watermark:**
  * Digital Hash: `SHA256: d8e8fca2dc6b129657f228f... (Matched Central Enterprise Blockchain Ledger)`
  * Security Statement: "This public ledger verification confirms that the physical paper or PDF presented corresponds exactly with the clinical database of MedLab Diagnostics."
* **Action CTAs:**
  * `[ Download Tamper-Proof Cryptographic Certificate ]` | `[ Report Fraudulent Alteration ]`

---
